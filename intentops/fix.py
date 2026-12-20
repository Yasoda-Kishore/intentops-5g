"""One incident end to end: diagnose -> plan -> human approval -> execute -> verify.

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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true", help="auto-approve the plan")
    args = parser.parse_args()

    if healthy():
        print("Intent is OK: nothing to fix.")
        return
    audit("violation_detected")
    diagnosis, dstats = agent.diagnose()
    audit("diagnosis", diagnosis=diagnosis.model_dump(), stats=dstats)
    print(f"Diagnosis: {diagnosis.component} / {diagnosis.category} (confidence {diagnosis.confidence:.2f})")
    print(f"  {diagnosis.summary}")

    proposal, pstats = remediation.plan(diagnosis)
    audit("plan_proposed", plan=proposal.model_dump(), stats=pstats)
    if not proposal.steps:
        print("No allowed action fits. Escalating to a human; nothing was changed.")
        audit("escalated", reason="empty plan")
        return
    print("Proposed plan:")
    for i, step in enumerate(proposal.steps, 1):
        print(f"  {i}. {step.action} {'' if step.nf == 'none' else step.nf}")
    print(f"  Why: {proposal.reason}")

    if args.yes:
        approved_by = "auto"
    else:
        approved_by = "human" if input("Approve this plan? [y/N] ").strip().lower() == "y" else None
    audit("approval", approved=approved_by is not None, by=approved_by or "human")
    if not approved_by:
        print("Rejected. Nothing was changed.")
        return

    for step in proposal.steps:
        print(f"-> {step.action} {step.nf}")
        actions.execute(step.action, step.nf, approved_by=approved_by)
    seconds = verify()
    audit("verification", restored=seconds is not None, seconds=seconds)
    print(f"Intent restored after {seconds} s" if seconds is not None else "NOT restored: escalate to a human")


if __name__ == "__main__":
    main()
