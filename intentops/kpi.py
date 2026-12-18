"""Live KPIs for an intent: Prometheus queries plus an active user-plane probe."""
from __future__ import annotations

import json
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INTENT = ROOT / "intents" / "slice1-registration.yaml"
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: a == b}


def prom_query(prom_url: str, promql: str) -> float | None:
    """Sum of all series for a PromQL query, or None if there is no data."""
    url = f"{prom_url}/api/v1/query?query={urllib.parse.quote(promql)}"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            result = json.load(response)["data"]["result"]
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
        return None
    if not result:
        return None
    return sum(float(series["value"][1]) for series in result)


def probe(target: str, count: int = 3) -> float:
    """Ping from the UE through the 5G tunnel; returns % of replies (0 if unreachable)."""
    command = ["docker", "exec", "nr_ue", "ping", "-I", "uesimtun0", "-c", str(count), "-W", "2", "-q", target]
    try:
        out = subprocess.run(command, check=False, capture_output=True, text=True, timeout=15).stdout
    except subprocess.TimeoutExpired:
        return 0.0
    match = re.search(r"(\d+) packets transmitted, (\d+) received", out)
    if not match:
        return 0.0
    return 100.0 * int(match.group(2)) / int(match.group(1))


def load_intent(path: Path | str = DEFAULT_INTENT) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def evaluate_intent(intent: dict) -> list[dict]:
    """One result per check: name, value, ok, want."""
    results = []
    for check in intent["checks"]:
        if check.get("type") == "probe":
            value = probe(check["target"])
        else:
            value = prom_query(intent["prometheus_url"], check["query"])
        ok = value is not None and OPS[check["op"]](value, check["threshold"])
        results.append({"name": check["name"], "value": value, "ok": ok,
                        "want": f"{check['op']} {check['threshold']}"})
    return results
