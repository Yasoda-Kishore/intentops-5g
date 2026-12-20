"""Closed loop: check the intent every N seconds; on a violation, handle one incident.

python -m intentops.loop --interval 10          ask a human to approve each plan
python -m intentops.loop --interval 10 --yes    auto-approve (recorded in the audit log)
"""
import argparse
import time

from intentops.audit import audit
from intentops.fix import handle_incident, healthy
from intentops.kpi import ROOT

LAST_INJECTION = ROOT / ".last_injection"   # written by faults/fault.sh, used only to measure timing


def injection_since(after: float) -> tuple[str | None, float | None]:
    try:
        fault, ts = LAST_INJECTION.read_text().split()
        injected = float(ts)
    except (OSError, ValueError):
        return None, None
    return (fault, injected) if injected >= after else (None, None)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args()
    print(f"Watching the intent every {args.interval} s. Press Ctrl+C to stop.")
    watch_from = time.time()
    try:
        while True:
            tick = time.time()
            if healthy():
                print(time.strftime("%H:%M:%S"), "intent OK", flush=True)
            else:
                detected = time.time()
                fault, injected = injection_since(watch_from)
                ttd = round(detected - injected, 1) if injected else None
                note = f" (fault {fault}, detected {ttd} s after injection)" if ttd is not None else ""
                print(f"{time.strftime('%H:%M:%S')} INTENT VIOLATED{note}", flush=True)
                audit("violation_detected", fault=fault, time_to_detect_s=ttd)
                result = handle_incident(args.yes)
                if result["outcome"] == "restored" and injected:
                    ttr = round(time.time() - injected, 1)
                    print(f"   Time to restore, from injection: {ttr} s")
                    audit("incident_closed", fault=fault, time_to_detect_s=ttd, time_to_restore_s=ttr, **result)
                elif result["outcome"] != "restored":
                    print("   Not restored. Waiting 60 s before checking again.")
                    time.sleep(60)
                watch_from = time.time()
            time.sleep(max(0.0, args.interval - (time.time() - tick)))
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
