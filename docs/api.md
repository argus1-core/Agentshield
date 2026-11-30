# HTTP API

## AI proxy

| Method & path | Notes |
| :--- | :--- |
| `POST /v1/chat/completions` | OpenAI Chat Completions; streaming; tools; provider prefixes; failover; HITL |
| `POST /v1/responses` | OpenAI Responses API; streaming; HITL on `function_call` items |
| `GET/DELETE/POST /v1/responses/{id…}` | Passthrough (retrieve, cancel, input items) |
| `POST /v1/messages` | Anthropic Messages; streaming; HITL on `tool_use` |
| `POST /v1/messages/count_tokens` | Passthrough |
| `POST /v1/completions` | Legacy completions / FIM |
| `POST /v1/embeddings` | PII-scrubbed input |
| `GET /v1/models` | Upstream list with fallback |

Request headers: `X-AgentShield-Agent`, `X-AgentShield-Session`, `X-AgentShield-Token`.
Response headers: `X-AgentShield-Cache`, `X-AgentShield-Similarity`, `X-AgentShield-Cost-USD`, `X-AgentShield-Provider`, `X-AgentShield-Failover`, `X-AgentShield-Tool-Review`, `X-AgentShield-Canary`.

Error types (`error.type`): `agentshield_security_block` (403), `agentshield_canary` (403), `agentshield_circuit_breaker` (429), `agentshield_wallet_exhausted` (429), `agentshield_offline` (503), `agentshield_upstream_error` (502), `agentshield_unauthorized` (401).

## Control plane (`/api`)

| Method & path | Purpose |
| :--- | :--- |
| `GET /api/stats` | Telemetry, caches, pending approvals, provider health |
| `GET /api/approvals` · `POST /api/approvals/{id}` `{"decision": "approve"\|"reject"}` | HITL queue |
| `POST /api/approvals/request` | Create an approval and wait for the decision (used by the MCP firewall) |
| `GET /api/settings` · `PUT /api/settings` | Runtime settings (secrets masked; masked values are ignored on write) |
| `GET /api/policies` · `POST /api/policies/reset` | Tool policies |
| `GET /api/wallets` | Per-agent daily spend and limits |
| `GET /api/sessions` · `GET /api/sessions/{id}` · `DELETE /api/sessions` | Flight recorder |
| `POST /api/traces/{id}/replay` `{"model": "…"}` | Replay a step |
| `GET /api/events?kind=` | Security events and recent alerts |
| `POST /api/mcp/events` | Event sink for the MCP firewall |
| `POST /api/alerts/test` | Send a test alert |
| `POST /api/canary/rotate` | New decoy key and URL |
| `GET /api/report.pdf?days=` · `GET /api/report.json?days=` | Audit report |
| `GET /api/integrations` · `GET /api/providers` | Catalog and provider status |
| `POST /api/config` · `POST /api/circuit/reset` · `POST /api/cache/clear` | Governance |
| `POST /api/auto-connect` · `POST /api/auto-disconnect` · `GET /api/export` | Scanner, audit JSON |
| `POST /api/simulate` `{"type": "injection"\|"pii"\|"loop"\|"cache"\|"hitl"\|"canary"}` | Playground |

Public: `GET /health`, `GET /canary/{id}`, `/assets/*`, `/manifest.webmanifest`, `/sw.js`.
