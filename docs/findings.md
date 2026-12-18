# Findings log

## 2026-12-18: Detecting a crashed UE
- Stopping the UE container (`docker stop nr_ue`) left `ran_ue` at 1 for 3+ minutes:
  the UE disappears without deregistering, so control-plane KPIs do not change.
- Stopping the gNB was detected within 15 s (`gnb` and `ran_ue` dropped to 0, SCTP link closed).
  Registered subscribers and PDU sessions stayed at 1 (UE registered but unreachable).
- Fix: probe traffic (1 ping/s through uesimtun0) plus a user-plane KPI,
  rate of GTP packets into the UPF >= 0.5/s.
