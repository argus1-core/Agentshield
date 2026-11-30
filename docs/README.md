# Custos documentation

Custos is a local gateway that sits between AI agents and model providers. It decides what agents may *say* (PII scrubbing, injection guard), what they may *do* (human approval of risky tool calls, MCP firewall) and what they may *spend* (budgets, wallets, caching) — and records all of it.

## Start here
- [Getting started](getting-started.md) — install (app, pip, Docker), first request, dashboard tour
- [Connecting agents](connecting-agents.md) — OpenAI, Anthropic and Responses clients, 50 framework recipes, naming agents

## Control what agents do
- [Human-in-the-loop tool guard](human-in-the-loop.md)
- [MCP firewall](mcp-firewall.md)
- [Canary tokens & honeypot](canary-tokens.md)

## Control cost and reliability
- [Providers, failover & air-gap mode](providers-failover-offline.md)
- [Caching (exact + semantic)](caching.md)
- [Budgets, wallets & alerts](budgets-wallets-alerts.md)

## See what happened
- [Flight recorder](flight-recorder.md)
- [Audit report (PDF)](audit-report.md)

## Reference
- [Limitations, threat model & production readiness](limitations.md) — read before relying on Custos
- [Security model & remote access](security.md)
- [Configuration (CLI, env vars, settings)](configuration.md)
- [HTTP API](api.md)
- [FAQ & troubleshooting](faq.md)
