"""Benchmark: inject each fault N times and score baseline vs agent against the ground-truth labels.

Usage:  python eval/run_benchmark.py --runs 3
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime

import yaml

from intentops import agent, baseline
from intentops.kpi import ROOT, evaluate_intent, load_intent

FAULT_SH = ROOT / "faults" / "fault.sh"
LABELS = ROOT / "faults" / "labels"
RESULTS = ROOT / "eval" / "results"
# Subscriber data lives in MongoDB and is served by the UDR/UDM: any of these counts as correct.
ALIASES = {"udr": {"udr", "udm", "mongo"}}


def healthy() -> bool:
    return all(r["ok"] for r in evaluate_intent(load_intent()))


def wait_healthy(timeout: int = 90) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if healthy():
            return True
        time.sleep(5)
    return False


def fault(action: str, fault_id: str) -> str:
    out = subprocess.run([str(FAULT_SH), action, fault_id], check=False,
                         capture_output=True, text=True, timeout=400)
    return out.stdout + out.stderr


def is_correct(label: dict, diagnosis) -> bool:
    truth = label["root_cause"]
    accepted = ALIASES.get(truth["component"], {truth["component"]})
    return diagnosis.category == truth["category"] and diagnosis.component in accepted


def run_method(method: str):
    start = time.perf_counter()
    if method == "baseline":
        diagnosis, stats = baseline.diagnose(), {}
    else:
        diagnosis, stats = agent.diagnose()
    stats.setdefault("seconds", round(time.perf_counter() - start, 2))
    return diagnosis, stats


def summarize(rows: list[dict], fault_ids: list[str], methods: list[str], runs: int) -> str:
    """Correct / wrong / error are counted separately: a crash is never shown as a wrong answer."""
    lines = [f"Runs per fault: {runs}  (cells: correct/runs, E = errors)", "",
             "| Fault | " + " | ".join(methods) + " |", "|---|" + "---|" * len(methods)]
    for fid in fault_ids:
        cells = []
        for m in methods:
            rs = [r for r in rows if r["fault"] == fid and r["method"] == m]
            errors = sum("error" in r for r in rs)
            cell = f"{sum(r['correct'] for r in rs)}/{len(rs)}"
            cells.append(cell + (f" ({errors} E)" if errors else ""))
        lines.append(f"| {fid} | " + " | ".join(cells) + " |")
    lines += ["", "| Method | Correct | Wrong | Errors | Avg seconds | Avg tokens | Tool-call retries |",
              "|---|---|---|---|---|---|---|"]
    for m in methods:
        rs = [r for r in rows if r["method"] == m]
        if not rs:
            continue
        errors = sum("error" in r for r in rs)
        correct = sum(r["correct"] for r in rs)
        wrong = len(rs) - correct - errors
        ok = [r for r in rs if "error" not in r]
        avg_s = f"{sum(r['seconds'] for r in ok) / len(ok):.2f}" if ok else "-"
        avg_t = f"{sum(r.get('tokens_in', 0) + r.get('tokens_out', 0) for r in ok) / len(ok):.0f}" if ok else "-"
        retries = sum(r.get("tool_call_retries", 0) for r in rs)
        lines.append(f"| {m} | {correct}/{len(rs)} | {wrong} | {errors} | {avg_s} | {avg_t} | {retries} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--wait", type=int, default=20, help="seconds between injection and diagnosis")
    p.add_argument("--pause", type=int, default=60, help="seconds between runs (LLM rate limits)")
    p.add_argument("--methods", default="baseline,agent")
    p.add_argument("--faults", default="", help="comma-separated; default: all labels")
    a = p.parse_args()

    labels = {f.stem: yaml.safe_load(f.read_text()) for f in sorted(LABELS.glob("*.yaml"))}
    fault_ids = a.faults.split(",") if a.faults else list(labels)
    methods = a.methods.split(",")
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    raw_path = RESULTS / f"run-{stamp}.jsonl"
    rows: list[dict] = []

    for run in range(1, a.runs + 1):
        for fid in fault_ids:
            print(f"\n=== run {run}/{a.runs}  fault {fid}")
            if not wait_healthy():
                print("  lab not healthy: trying a full reset")
                fault("reset", "all")
            if not wait_healthy():
                print("Lab is not healthy before injection: stopping. Fix the lab, then run again.")
                sys.exit(1)
            fault("inject", fid)
            time.sleep(a.wait)
            effective = not healthy()
            if not effective:
                print("  WARNING: intent still OK after injection - the fault had no visible effect")
            for m in methods:
                row = {"run": run, "fault": fid, "method": m, "fault_effective": effective}
                try:
                    d, stats = run_method(m)
                    row |= {"component": d.component, "category": d.category, "confidence": d.confidence,
                            "correct": is_correct(labels[fid], d), "summary": d.summary, **stats}
                except Exception as error:  # noqa: BLE001 - a failed run is recorded, not hidden
                    row |= {"correct": False, "error": str(error)}
                    if "Error code: 429" in str(error):
                        print("  LLM rate limit reached: resetting the lab and stopping. Try again later.")
                        fault("reset", fid)
                        sys.exit(2)
                verdict = "OK " if row["correct"] else "BAD"
                print(f"  {m:<8} {verdict} {row.get('component')}/{row.get('category')}  {row.get('seconds', '-')} s")
                rows.append(row)
                with raw_path.open("a") as f:
                    f.write(json.dumps(row) + "\n")
            reset_out = fault("reset", fid)
            match = re.search(r"Healthy again after (\d+) s", reset_out)
            print(f"  reset: {match.group(0) if match else 'NOT healthy - check the lab'}")
            time.sleep(a.pause)

    summary = summarize(rows, fault_ids, methods, a.runs)
    (RESULTS / f"run-{stamp}.md").write_text(summary)
    print("\n" + summary + f"\nRaw results: {raw_path}")


if __name__ == "__main__":
    main()
