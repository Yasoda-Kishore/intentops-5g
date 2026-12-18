"""Check one intent against live Prometheus KPIs and print PASS/FAIL per check."""
import json
import sys
import urllib.parse
import urllib.request

import yaml

OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: a == b}


def query(prom_url: str, promql: str) -> float | None:
    url = f"{prom_url}/api/v1/query?query={urllib.parse.quote(promql)}"
    with urllib.request.urlopen(url, timeout=5) as response:
        result = json.load(response)["data"]["result"]
    if not result:
        return None  # no data: the function may be down
    return sum(float(series["value"][1]) for series in result)


def main(path: str) -> int:
    intent = yaml.safe_load(open(path))
    print(f"Intent: {intent['id']} - {intent['description']}")
    all_ok = True
    for check in intent["checks"]:
        value = query(intent["prometheus_url"], check["query"])
        ok = value is not None and OPS[check["op"]](value, check["threshold"])
        all_ok &= ok
        shown = "no data" if value is None else f"{value:g}"
        print(f"  {'PASS' if ok else 'FAIL'}  {check['name']:<24} {shown:>8}  (want {check['op']} {check['threshold']})")
    print("INTENT OK" if all_ok else "INTENT VIOLATED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "intents/slice1-registration.yaml"))
