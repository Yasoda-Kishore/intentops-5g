# IntentOps-5G

An intent-driven, closed-loop AI operations agent for a simulated 5G network.

An operator states an intent, for example "keep UE registration success >= 99% on slice 1".
The agent detects when the intent is broken, finds the root cause with read-only tools,
proposes a fix from an allow-list that a human approves, applies it, and checks that the
intent is restored. It is scored on a benchmark of injected 5G faults.

> Status: in progress (Week 1 of 6). All results in this README will be measured, never estimated.

## Planned architecture
- 5G lab: Open5GS core + UERANSIM (simulated base station and phones) in Docker Compose
- KPIs: Prometheus
- Agent tools: MCP servers (5G core, KPIs), read-only by default
- Safety: allow-listed actions, human approval, kill switch, audit log
- Evaluation: injected faults with ground-truth labels, rule-based baseline vs LLM agent
