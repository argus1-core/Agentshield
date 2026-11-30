# Security model & remote access

## Defaults

- The gateway binds to **127.0.0.1**: only this computer can reach it.
- Everything is stored locally in `~/.agentshield/` (telemetry, caches, recorder, settings). There is no AgentShield cloud and no telemetry sent anywhere.
- Prompts go only to the model provider you route them to — after PII/secret redaction.

## Control-plane protection

The dashboard API (`/api/*`) answers only:

- same-origin requests from the dashboard itself, and
- local non-browser clients (CLI, MCP firewall).

Requests carrying another site's `Origin` get 403, so a malicious web page open in your browser cannot approve tool calls, change settings or read recordings. When bound to loopback, any `Host` other than localhost gets 403 (DNS-rebinding protection). The AI proxy (`/v1/*`) keeps permissive CORS so browser-based chat apps work.

## Access token

Set `AGENTSHIELD_TOKEN` or `--token`. It is **generated automatically** when you start on a non-loopback address (`--host 0.0.0.0`, Docker).

| Surface | How to authenticate |
| :--- | :--- |
| Dashboard | Open `/dashboard?token=…` once (sets an HttpOnly cookie for 30 days) or use the sign-in page |
| `/api/*` | Cookie, or header `X-AgentShield-Token` (CLI: `--token` / env var) |
| `/v1/*` when exposed | Header `X-AgentShield-Token`, **or** use the token as the API key |

### Remote access

Tunnels (cloudflared, ngrok) and servers should always run with a token. Health (`/health`), static assets and the canary honeypot stay public.

### Virtual keys

When a client sends the AgentShield token as its API key (`Authorization: Bearer <token>` or `x-api-key: <token>`), the token is stripped and the gateway's own provider keys are used. Agents — and tools like Cursor that run on someone else's servers — never hold your real OpenAI/Anthropic keys, and you can rotate the token without touching provider keys.

## Reporting vulnerabilities

See [SECURITY.md](../SECURITY.md).
