"""Rule-based baseline: the simple rules an operations team would write first."""
from intentops.models import Diagnosis
from intentops.tools import intent_status, nf_status

CORE_ORDER = ("mongo", "nrf", "scp", "amf", "smf", "upf", "ausf", "udm", "udr", "pcf", "nssf", "bsf")
RAN = {"nr_gnb": "gnb", "nr_ue": "ue"}


def diagnose() -> Diagnosis:
    status = nf_status()
    for nf in (*CORE_ORDER, *RAN):
        if status.get(nf) != "running":
            return Diagnosis(component=RAN.get(nf, nf), category="nf-down", confidence=0.9,
                             evidence=[f"container {nf} is {status.get(nf)}"], summary=f"{nf} is not running")
    failing = sorted(r["name"] for r in intent_status() if not r["ok"])
    if "smf_upf_link" in failing:
        return Diagnosis(component="upf", category="network", confidence=0.6,
                         evidence=["SMF-UPF PFCP link is down"], summary="SMF lost its link to the UPF")
    if "gnb_connected" in failing:
        return Diagnosis(component="gnb", category="network", confidence=0.6,
                         evidence=["no gNB connected to the AMF"], summary="gNB is not connected")
    return Diagnosis(component="unknown", category="unknown", confidence=0.0,
                     evidence=failing, summary="No rule matched")
