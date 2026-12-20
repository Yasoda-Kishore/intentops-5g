#!/usr/bin/env bash
# Inject or reset a lab fault.
# Usage: faults/fault.sh inject <fault-id> | reset <fault-id> | reset all
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
IMSI=001010123456790

reconnect_ran() {            # restart the gNB, then the UE, so they attach again
  docker restart nr_gnb >/dev/null; sleep 5
  docker restart nr_ue  >/dev/null
}

wait_healthy() {             # healthy for 2 checks in a row (10 s apart); prints the time it took
  local start=$(date +%s) streak=0
  for i in $(seq 1 30); do
    if "$PY" "$ROOT/eval/check_intent.py" >/dev/null 2>&1; then
      streak=$((streak + 1))
      if [ "$streak" -ge 2 ]; then
        echo "Healthy again after $(( $(date +%s) - start )) s"; return 0
      fi
      sleep 10
    else
      streak=0; sleep 5
    fi
  done
  echo "NOT healthy after $(( $(date +%s) - start )) s"; return 1
}

subscriber_missing() {
  [ "$(docker exec mongo mongosh open5gs --quiet --eval "db.subscribers.countDocuments({imsi:'$IMSI'})")" = "0" ]
}

action="${1:?inject or reset}"; fault="${2:?fault id or all}"
if [ "$action" = "inject" ]; then echo "$fault $(date +%s)" > "$ROOT/.last_injection"; fi
case "$action:$fault" in
  inject:amf-crash)          docker stop amf ;;
  reset:amf-crash)           docker start amf; sleep 5; reconnect_ran; wait_healthy ;;

  inject:upf-down)           docker stop upf ;;
  reset:upf-down)            docker start upf; sleep 5; docker restart smf; sleep 5; reconnect_ran; wait_healthy ;;

  inject:subscriber-missing)
    docker exec mongo mongosh open5gs --quiet --eval "db.subscribers.deleteOne({imsi:'$IMSI'})"
    docker restart nr_ue ;;  # the UE must re-register to hit the fault
  reset:subscriber-missing)  "$ROOT/lab/provision-subscriber.sh"; docker restart nr_ue; wait_healthy ;;

  reset:all)                 # full recovery: start every core NF, re-add the SIM if missing, reconnect the RAN
    for nf in mongo nrf scp ausf udm udr pcf nssf bsf amf smf upf; do docker start "$nf" >/dev/null; done
    if subscriber_missing; then "$ROOT/lab/provision-subscriber.sh"; fi
    sleep 5; reconnect_ran; wait_healthy ;;

  *) echo "Unknown: $action $fault"; exit 2 ;;
esac
