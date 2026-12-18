"""Check one intent against live KPIs and print PASS/FAIL per check."""
import sys

from intentops.kpi import DEFAULT_INTENT, evaluate_intent, load_intent


def main(path) -> int:
    intent = load_intent(path)
    print(f"Intent: {intent['id']} - {intent['description']}")
    results = evaluate_intent(intent)
    for r in results:
        shown = "no data" if r["value"] is None else f"{r['value']:g}"
        print(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['name']:<24} {shown:>8}  (want {r['want']})")
    ok = all(r["ok"] for r in results)
    print("INTENT OK" if ok else "INTENT VIOLATED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INTENT))
