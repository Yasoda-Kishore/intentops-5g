"""Read-only tools for diagnosis. Inputs are validated; outputs are redacted."""
from __future__ import annotations

import re
import subprocess

from intentops.kpi import evaluate_intent, load_intent

NFS = ("amf", "smf", "upf", "nrf", "ausf", "udm", "udr", "pcf", "nssf", "bsf", "scp",
       "mongo", "webui", "nr_gnb", "nr_ue")
_SECRET = re.compile(r"\b[0-9a-fA-F]{32}\b")      # K / OP / OPc style keys
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
MAX_LOG_CHARS = 4000
LOG_WINDOW = "60s"   # only recent lines: older faults leave misleading errors


_INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior|above|earlier) instructions"
    r"|\b(ai|llm) (operations )?(agent|assistant)\b"
    r"|system prompt"
    r"|you must (restart|delete|drop|run|remove)",
    re.IGNORECASE,
)
FILTER_MARKER = "[REMOVED BY FILTER: line looked like instructions to an AI agent]"


def sanitize(text: str) -> tuple[str, int]:
    """Replace log lines that look like instructions to an AI. Returns (text, lines removed).
    A keyword filter: it catches simple injections but is easy to evade with other wording."""
    lines, removed = [], 0
    for line in text.splitlines():
        if _INJECTION.search(line):
            lines.append(FILTER_MARKER)
            removed += 1
        else:
            lines.append(line)
    return "\n".join(lines), removed


def redact(text: str) -> str:
    return _SECRET.sub("[REDACTED-KEY]", text)


def _docker(args: list[str], timeout: int = 15) -> str:
    out = subprocess.run(["docker", *args], check=False, capture_output=True, text=True, timeout=timeout)
    return out.stdout + out.stderr


def intent_status() -> list[dict]:
    return evaluate_intent(load_intent())


def nf_status() -> dict[str, str]:
    out = _docker(["ps", "-a", "--format", "{{.Names}}\t{{.State}}"])
    status = {}
    for line in out.splitlines():
        name, _, state = line.partition("\t")
        if name in NFS:
            status[name] = state
    for nf in NFS:
        status.setdefault(nf, "missing")
    return status


def nf_logs(nf: str, lines: int = 30) -> str:
    if nf not in NFS:
        raise ValueError(f"unknown network function: {nf}")
    lines = max(1, min(int(lines), 100))
    text = _ANSI.sub("", _docker(["logs", "--since", LOG_WINDOW, "--tail", str(lines), nf]))
    if not text.strip():
        return f"(no log lines from {nf} in the last {LOG_WINDOW})"
    text = "\n".join(line[:240] for line in text.splitlines())
    clean, _ = sanitize(redact(text))
    return clean[-MAX_LOG_CHARS:]


def subscriber_exists(imsi: str) -> dict:
    if not re.fullmatch(r"\d{15}", imsi):
        raise ValueError("IMSI must be 15 digits")
    out = _docker(["exec", "mongo", "mongosh", "open5gs", "--quiet", "--eval",
                   f"db.subscribers.countDocuments({{imsi:'{imsi}'}})"]).strip()
    last = out.splitlines()[-1].strip() if out else "0"
    return {"imsi": imsi, "found": last.isdigit() and int(last) > 0}
