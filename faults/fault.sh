#!/usr/bin/env bash
# Inject or reset a lab fault.  Usage: faults/fault.sh inject|reset <fault-id>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMSI=001010123456790

reconnect_ran() {            # restart the gNB, then the UE, so they attach again
  docker restart nr_gnb >/dev/null; sleep 5
  docker restart nr_ue  >/dev/null
}

wait_healthy() {             # wait until the intent is OK again; print the time it took
  local start=$(date +%s)
  for i in $(seq 1 24); do
    if "$ROOT/.venv/bin/python" "$ROOT/eval/check_intent.py" >/dev/null 2>&1; then
      echo "Healthy again after $(( $(date +%s) - start )) s"; return 0
    fi
    sleep 5
  done
  echo "NOT healthy after $(( $(date +%s) - start )) s"; return 1
}

action="${1:?inject or reset}"; fault="${2:?fault id}"
case "$action:$fault" in
  inject:amf-crash)          docker stop amf ;;
  reset:amf-crash)           docker start amf; sleep 5; reconnect_ran; wait_healthy ;;

  inject:upf-down)           docker stop upf ;;
  reset:upf-down)            docker start upf; sleep 5; docker restart smf; sleep 5; reconnect_ran; wait_healthy ;;

  inject:subscriber-missing)
    docker exec mongo mongosh open5gs --quiet --eval "db.subscribers.deleteOne({imsi:'$IMSI'})"
    docker restart nr_ue ;;  # the UE must re-register to hit the fault
  reset:subscriber-missing)  "$ROOT/lab/provision-subscriber.sh"; docker restart nr_ue; wait_healthy ;;

  *) echo "Unknown: $action $fault"; exit 2 ;;
esac
