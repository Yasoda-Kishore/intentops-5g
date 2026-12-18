"""Check one intent against live KPIs and print PASS/FAIL per check.

Two check types:
- metric (default): a PromQL query against Prometheus
- probe: an active ping from the UE through the 5G tunnel (uesimtun0); value = % of replies
"""
import json
import re
import subprocess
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


def probe(target: str, count: int = 3) -> float:
    """Ping from the UE through the 5G tunnel. Returns % of replies (0 if the UE is unreachable)."""
    command = ["docker", "exec", "nr_ue", "ping", "-I", "uesimtun0", "-c", str(count), "-W", "2", "-q", target]
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=15).stdout
    except subprocess.TimeoutExpired:
        return 0.0
    match = re.search(r"(\d+) packets transmitted, (\d+) received", out)
    if not match:
        return 0.0  # container stopped, no tunnel, or ping failed to start
    sent, received = int(match.group(1)), int(match.group(2))
    return 100.0 * received / sent


def evaluate(check: dict, prom_url: str) -> float | None:
    if check.get("type") == "probe":
        return probe(check["target"])
    return query(prom_url, check["query"])


def main(path: str) -> int:
    with open(path) as f:
        intent = yaml.safe_load(f)
    print(f"Intent: {intent['id']} - {intent['description']}")
    all_ok = True
    for check in intent["checks"]:
        value = evaluate(check, intent["prometheus_url"])
        ok = value is not None and OPS[check["op"]](value, check["threshold"])
        all_ok &= ok
        shown = "no data" if value is None else f"{value:g}"
        print(f"  {'PASS' if ok else 'FAIL'}  {check['name']:<24} {shown:>8}  (want {check['op']} {check['threshold']})")
    print("INTENT OK" if all_ok else "INTENT VIOLATED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "intents/slice1-registration.yaml"))
