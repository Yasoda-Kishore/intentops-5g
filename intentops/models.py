"""The structured answer every diagnosis method must return."""
from typing import Literal

from pydantic import BaseModel, field_validator

COMPONENTS = ("amf", "smf", "upf", "nrf", "ausf", "udm", "udr", "pcf", "nssf", "bsf", "scp",
              "mongo", "gnb", "ue", "unknown")
CATEGORIES = ("nf-down", "subscriber-data", "config-error", "network", "unknown")


class Diagnosis(BaseModel):
    component: Literal[COMPONENTS]
    category: Literal[CATEGORIES]
    confidence: float
    evidence: list[str]
    summary: str

    @field_validator("confidence")
    @classmethod
    def clamp(cls, v: float) -> float:
        if v > 1:          # some models answer 85 instead of 0.85
            v = v / 100
        return max(0.0, min(1.0, v))


DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "component": {"type": "string", "enum": list(COMPONENTS)},
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "confidence": {"type": "number"},
        "evidence": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["component", "category", "confidence", "evidence", "summary"],
    "additionalProperties": False,
}
