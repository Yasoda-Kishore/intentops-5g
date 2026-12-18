#!/usr/bin/env bash
# Probe traffic: the UE pings 8.8.8.8 once per second through the 5G tunnel (uesimtun0).
# A user-plane KPI built on this detects a dead UE, which control-plane KPIs miss for minutes.
set -euo pipefail
docker exec nr_ue pkill -f "ping -I uesimtun0" 2>/dev/null || true
docker exec -d nr_ue ping -I uesimtun0 -i 1 8.8.8.8
echo "Probe traffic started in nr_ue"
