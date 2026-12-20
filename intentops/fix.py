"""One incident end to end: diagnose -> plan -> approval -> execute -> verify.

python -m intentops.fix          ask a human to approve
python -m intentops.fix --yes    auto-approve (recorded as "auto" in the audit log)
"""
import argparse
import time

from intentops import actions, agent, remediation
from intentops.audit import audit
from intentops.kpi import evaluate_intent, load_intent


def healthy() -> bool:
    return all(r["ok"] for r in evaluate_intent(load_intent()))


def verify(timeout: int = 150) -> float | None:
    """Seconds until the intent is OK for 2 checks in a row (10 s apart), or None."""
    start, streak = time.time(), 0
    while time.time() - start < timeout:
        if healthy():
            streak += 1
            if streak >= 2:
                return round(time.time() - start, 1)
            time.sleep(10)
        else:
            streak = 0
            time.sleep(5)
    return None


def handle_incident(auto_approve: bool = False) -> dict:
    """Run one incident. Returns the outcome and how long each stage took."""
    t0 = time.time()
    result: dict = {}
    diagnosis, dstats = agent.diagnose()
    audit("diagnosis", diagnosis=diagnosis.model_dump(), stats=dstats)
    result["diagnose_s"] = dstats["seconds"]
    print(f"Diagnosis: {diagnosis.component} / {diagnosis.category} (confidence {diagnosis.confidence:.2f})")
    print(f"  {diagnosis.summary}")

    proposal, pstats = remediation.plan(diagnosis)
    audit("plan_proposed", plan=proposal.model_dump(), stats=pstats)
    result["plan_s"] = pstats["seconds"]
    if not proposal.steps:
        print("No allowed action fits. Escalating to a human; nothing was changed.")
        audit("escalated", reason="empty plan")
        return result | {"outcome": "escalated"}
    print("Proposed plan:")
    for i, step in enumerate(proposal.steps, 1):
        print(f"  {i}. {step.action} {'' if step.nf == 'none' else step.nf}")
    print(f"  Why: {proposal.reason}")

    asked = time.time()
    if auto_approve:
        approved_by = "auto"
    else:
        approved_by = "human" if input("Approve this plan? [y/N] ").strip().lower() == "y" else None
    result["approval_wait_s"] = round(time.time() - asked, 1)
    audit("approval", approved=approved_by is not None, by=approved_by or "human")
    if not approved_by:
        print("Rejected. Nothing was changed.")
        return result | {"outcome": "rejected"}

    acted = time.time()
    for step in proposal.steps:
        print(f"-> {step.action} {step.nf}")
        try:
            actions.execute(step.action, step.nf, approved_by=approved_by)
        except actions.ActionRefused as refused:
            print(f"REFUSED: {refused}. Stopping here; the remaining steps were not run.")
            audit("aborted", reason=str(refused))
            return result | {"outcome": "refused"}
    result["actions_s"] = round(time.time() - acted, 1)

    seconds = verify()
    result["verify_s"] = seconds
    result["incident_s"] = round(time.time() - t0, 1)
    audit("verification", restored=seconds is not None, seconds=seconds)
    print(f"Intent restored ({seconds} s of verification)" if seconds is not None
          else "NOT restored: escalate to a human")
    return result | {"outcome": "restored" if seconds is not None else "not_restored"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true", help="auto-approve the plan")
    args = parser.parse_args()
    if healthy():
        print("Intent is OK: nothing to fix.")
        return
    audit("violation_detected")
    handle_incident(args.yes)


if __name__ == "__main__":
    main()
