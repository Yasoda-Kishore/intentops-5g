# IntentOps-5G

[![CI](https://github.com/Yasoda-Kishore/intentops-5g/actions/workflows/ci.yml/badge.svg)](https://github.com/Yasoda-Kishore/intentops-5g/actions/workflows/ci.yml)

An intent-driven, closed-loop AI operations agent for a simulated 5G network.

An operator states an intent, for example "keep UE registration success >= 99% on slice 1".
The agent detects when the intent is broken, finds the root cause with read-only tools,
proposes a fix from an allow-list that a human approves, applies it, and checks that the
intent is restored. It is scored on a benchmark of injected 5G faults.

> Status: in progress (Week 2 of 6). All results in this README will be measured, never estimated.

## Planned architecture
- 5G lab: Open5GS core + UERANSIM (simulated base station and phones) in Docker Compose
- KPIs: Prometheus
- Agent tools: MCP servers (5G core, KPIs), read-only by default
- Safety: allow-listed actions, human approval, kill switch, audit log
- Evaluation: injected faults with ground-truth labels, rule-based baseline vs LLM agent

## Results so far (development faults, 3 runs each)

| Method | Correct root cause | Errors | Avg time | Avg tokens |
|---|---|---|---|---|
| Rule baseline | 6/9 | 0 | 0.28 s | 0 |
| LLM agent v1 | 3/9 | 2 | 6.4 s | 6,677 |
| LLM agent v2 | 9/9 | 0 | 3.75 s | 2,366 |

Faults: AMF crash, UPF down, subscriber record missing. The rule baseline cannot diagnose the
subscriber fault (all containers are running). Agent v2 was improved after seeing these faults,
so it must still be tested on new, unseen faults. Details: [docs/findings.md](docs/findings.md).

## Tools
Read-only diagnosis tools, also exposed as an MCP server: `python mcp_servers/core5g_server.py`.
