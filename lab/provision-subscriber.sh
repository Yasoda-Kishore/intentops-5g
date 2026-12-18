#!/usr/bin/env bash
# Adds the lab's test subscriber to Open5GS.
# The lab's UE config (ueransim-ue.yaml) uses opType 'OP', so the key is stored as OP, not OPc.
set -euo pipefail
IMSI=001010123456790
K=8baf473f2f8fd09487cccbd7097c6862
OP=8E27B6AF0E692E750F32667A3B14605D

docker exec webui misc/db/open5gs-dbctl add_ue_with_apn "$IMSI" "$K" "$OP" internet || true
docker exec mongo mongosh open5gs --quiet --eval \
  "db.subscribers.updateOne({imsi:'$IMSI'},{\$set:{'security.op':'$OP','security.opc':null}})"
echo "Subscriber $IMSI provisioned (key type: OP)"
