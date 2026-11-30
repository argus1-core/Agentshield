# Configuration

## CLI

```text
agentshield app          [--port 8765] [--no-browser]                start + open the dashboard window
agentshield start        [--host] [--port] [--upstream URL] [--budget USD] [--rpm N]
                         [--token TOKEN] [--no-cache] [--no-pii] [--no-guard]
agentshield mcp-proxy    [--name] [--gateway URL] [--timeout S] [--token] -- <server command>
agentshield report       [--days 30] [--out file.pdf] [--gateway URL] [--token]
agentshield providers                                              which provider keys are set
agentshield integrations [name]                                    list / print setup snippets
agentshield stats                                                  telemetry in the terminal
agentshield demo                                                   self-contained diagnostics
```

## Environment variables

| Variable | Default | Meaning |
| :--- | :--- | :--- |
| `AGENTSHIELD_HOST` / `AGENTSHIELD_PORT` | `127.0.0.1` / `8765` | Bind address (app launcher) |
| `AGENTSHIELD_UPSTREAM` | `https://api.openai.com/v1` | Upstream for unprefixed models |
| `AGENTSHIELD_BUDGET` | `10.0` | Session budget (USD) |
| `AGENTSHIELD_RPM` | `60` | Requests per minute |
| `AGENTSHIELD_CACHE` / `_PII` / `_INJECTION_GUARD` | `true` | Core guards |
| `AGENTSHIELD_TOKEN` | — | Access token ([security](security.md)) |
| `AGENTSHIELD_ANTHROPIC_NATIVE_URL` | `https://api.anthropic.com` | Target for `/v1/messages` |
| `AGENTSHIELD_<PROVIDER>_URL` | provider default | Override a provider base URL |
| `AGENTSHIELD_SEMANTIC_EMBEDDER` | `auto` | `hashing` forces the built-in embedder |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, … | — | Provider keys used for routing, failover and virtual keys |

## Files in `~/.agentshield/`

| File | Contents |
| :--- | :--- |
| `settings.json` | Runtime settings edited from the dashboard: `hitl`, `policies`, `semantic_cache`, `failover`, `alerts`, `wallets`, `offline`, `canary`, `mcp` |
| `telemetry.db` | Request log and security events |
| `cache.db`, `semantic.db` | Exact and semantic caches |
| `recorder.db` | Flight recorder |

`settings.json` is written atomically; edit it while the gateway is stopped, or use the dashboard / `PUT /api/settings`.
