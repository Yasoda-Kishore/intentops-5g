# Findings log

## 2026-12-18: Detecting a crashed UE
- Stopping the UE container (`docker stop nr_ue`) left `ran_ue` at 1 for 3+ minutes:
  the UE disappears without deregistering, so control-plane KPIs do not change.
- Stopping the gNB was detected within 15 s (`gnb` and `ran_ue` dropped to 0, SCTP link closed).
  Registered subscribers and PDU sessions stayed at 1 (UE registered but unreachable).
- The UPF's GTP packet counters (`fivegs_ep_n3_gtp_indatapktn3upf`) stayed at 0 even with
  working traffic through uesimtun0, read from Prometheus and directly from the UPF. Not usable.
- My first detection test was invalid: the traffic check was already failing before the fault.
  Lesson: always confirm the system is healthy before injecting a fault.
- Fix: an active user-plane probe (3 pings from the UE through uesimtun0, % replies).
  Detection time for a crashed UE: 8 s (1 run)
