# 5G lab

The 5G core and RAN simulator come from the open-source project
[herlesupreeth/docker_open5gs](https://github.com/herlesupreeth/docker_open5gs),
pinned to commit `da68435`, using its pre-built images.

- Core: Open5GS 5G SA (`sa-deploy.yaml`): AMF, SMF, UPF, NRF, AUSF, UDM, UDR, PCF, NSSF, BSF, SCP, MongoDB, WebUI
- Network: test PLMN MCC 001 / MNC 01
- Single-host setup: UPF_ADVERTISE_IP is the UPF container IP (gNB and UPF share one Docker network)
- Test subscriber: IMSI 001010123456790 (standard lab test values)

This project adds the fault injection, KPIs, agent and benchmark on top.

## Known issue (fixed)
The UE config `ueransim-ue.yaml` uses `opType: 'OP'`. Adding the subscriber with the key as OPc
makes registration fail with "SQN out of range" in the UE and "Re-synch MAC failed" in the UDM,
because the two sides derive different keys. `provision-subscriber.sh` stores the key as OP.
