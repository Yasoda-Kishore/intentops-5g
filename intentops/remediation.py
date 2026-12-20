"""Remediation planner: the LLM proposes a fix, but only from the allow-list (enforced by schema and executor)."""
from __future__ import annotations

import time
from typing import Literal

from pydantic import BaseModel

from intentops.actions import ACTION_IDS, RESTARTABLE, validate
from intentops.agent import _create
from intentops.llm import LLM_MODEL, extra_args
from intentops.models import Diagnosis

NF_CHOICES = (*RESTARTABLE, "none")
MAX_STEPS = 4
PLANNER_PROMPT = """You plan the fix for a diagnosed problem in a 5G core lab (Open5GS + UERANSIM).
You may ONLY use these actions:
- restart-nf: start or restart one core network function (set nf to that function).
- reconnect-ran (nf = none): restart the gNB, then the UE, so they attach again.
- reprovision-subscriber (nf = none): re-add the lab subscriber if it is missing.

Runbook:
- After restarting the AMF, reconnect the RAN.
- After restarting the UPF, also restart the SMF (to rebuild the PFCP link and sessions), then reconnect the RAN.
- After re-provisioning a subscriber, reconnect the RAN so the UE registers again.

Rules: use the fewest steps that fix the root cause, in the right order. Never invent actions.
If no allowed action fits the diagnosis, return an empty list of steps."""


class Step(BaseModel):
    action: Literal[ACTION_IDS]
    nf: Literal[NF_CHOICES]


class Plan(BaseModel):
    steps: list[Step]
    reason: str


PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {"type": "array", "items": {
            "type": "object",
            "properties": {"action": {"type": "string", "enum": list(ACTION_IDS)},
                           "nf": {"type": "string", "enum": list(NF_CHOICES)}},
            "required": ["action", "nf"], "additionalProperties": False}},
        "reason": {"type": "string"},
    },
    "required": ["steps", "reason"],
    "additionalProperties": False,
}


def plan(diagnosis: Diagnosis) -> tuple[Plan, dict]:
    start = time.perf_counter()
    stats = {"tokens_in": 0, "tokens_out": 0, "tool_call_retries": 0}
    messages = [{"role": "system", "content": PLANNER_PROMPT},
                {"role": "user", "content": "Diagnosis:\n" + diagnosis.model_dump_json(indent=2)}]
    response = _create(stats, model=LLM_MODEL, messages=messages, **extra_args(),
                       response_format={"type": "json_schema", "json_schema": {
                           "name": "Plan", "schema": PLAN_SCHEMA, "strict": True}})
    result = Plan.model_validate_json(response.choices[0].message.content)
    if len(result.steps) > MAX_STEPS:
        raise ValueError(f"plan has {len(result.steps)} steps; at most {MAX_STEPS} allowed")
    for step in result.steps:          # second check: the executor's own rules
        validate(step.action, step.nf)
    stats["seconds"] = round(time.perf_counter() - start, 2)
    return result, stats
