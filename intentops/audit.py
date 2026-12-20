"""Append-only audit log (JSON lines): every detection, proposal, decision and action is recorded."""
import json
import time

from intentops.kpi import ROOT

AUDIT_FILE = ROOT / "audit" / "audit.jsonl"


def audit(event: str, **fields) -> None:
    AUDIT_FILE.parent.mkdir(exist_ok=True)
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields}
    with AUDIT_FILE.open("a") as f:
        f.write(json.dumps(record, default=str) + "\n")
