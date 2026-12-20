"""The allow-list: the ONLY code in IntentOps-5G that changes the lab. Every call is audited."""
from __future__ import annotations

import subprocess
import time

from intentops import audit as audit_log
from intentops import tools
from intentops.kpi import ROOT

KILL_SWITCH = ROOT / ".killswitch"
# Core functions that may be restarted. The database (mongo) is never restarted automatically.
RESTARTABLE = ("amf", "smf", "upf", "nrf", "ausf", "udm", "udr", "pcf", "nssf", "bsf", "scp")
ACTION_IDS = ("restart-nf", "reconnect-ran", "reprovision-subscriber")
LAB_IMSI = "001010123456790"


class ActionRefused(Exception):
    pass


def _run(cmd: list[str], timeout: int = 60) -> str:
    out = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=timeout)
    return (out.stdout + out.stderr).strip()


def validate(action: str, nf: str) -> None:
    if action not in ACTION_IDS:
        raise ActionRefused(f"action not on the allow-list: {action}")
    if action == "restart-nf" and nf not in RESTARTABLE:
        raise ActionRefused(f"not allowed to restart: {nf}")


def execute(action: str, nf: str = "none", *, approved_by: str) -> str:
    try:
        if KILL_SWITCH.exists():
            raise ActionRefused("kill switch is on")
        validate(action, nf)
    except ActionRefused as refused:
        audit_log.audit("action_refused", action=action, nf=nf, reason=str(refused))
        raise
    if action == "restart-nf":
        output = _run(["docker", "restart", nf])          # also starts a stopped container
    elif action == "reconnect-ran":
        output = _run(["docker", "restart", "nr_gnb"])
        time.sleep(5)
        output += "\n" + _run(["docker", "restart", "nr_ue"])
    elif tools.subscriber_exists(LAB_IMSI)["found"]:
        output = "subscriber already present: nothing to do"
    else:
        output = _run([str(ROOT / "lab" / "provision-subscriber.sh")])
    audit_log.audit("action_executed", action=action, nf=nf, approved_by=approved_by, output=output[-500:])
    return output
