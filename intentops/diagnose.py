"""Run one diagnosis method on the live lab:  python -m intentops.diagnose baseline|agent"""
import json
import sys
import time

from intentops import agent, baseline

method = sys.argv[1] if len(sys.argv) > 1 else "agent"
if method == "baseline":
    start = time.perf_counter()
    result, stats = baseline.diagnose(), {"seconds": round(time.perf_counter() - start, 2)}
else:
    result, stats = agent.diagnose()
print(json.dumps({"method": method, "diagnosis": result.model_dump(), "stats": stats}, indent=2))
