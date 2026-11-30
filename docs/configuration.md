# Configuration

## CLI

```text
custos app          [--port 8765] [--no-browser]                start + open the dashboard window
custos start        [--host] [--port] [--upstream URL] [--budget USD] [--rpm N]
                         [--token TOKEN] [--no-cache] [--no-pii] [--no-guard] [--injection-mode block|monitor]
custos mcp-proxy    [--name] [--gateway URL] [--timeout S] [--token] -- <server command>
custos report       [--days 30] [--out file.pdf] [--gateway URL] [--token]
custos providers                                              which provider keys are set
custos integrations [name]                                    list / print setup snippets
custos stats                                                  telemetry in the terminal
custos demo                                                   self-contained diagnostics
```

## Environment variables

| Variable | Default | Meaning |
| :--- | :--- | :--- |
| `CUSTOS_HOST` / `CUSTOS_PORT` | `127.0.0.1` / `8765` | Bind address (app launcher) |
| `CUSTOS_UPSTREAM` | `https://api.openai.com/v1` | Upstream for unprefixed models |
| `CUSTOS_BUDGET` | `10.0` | Session budget (USD) |
| `CUSTOS_RPM` | `60` | Requests per minute |
| `CUSTOS_CACHE` / `_PII` / `_INJECTION_GUARD` | `true` | Core guards |
| `CUSTOS_INJECTION_MODE` | `block` | `monitor` = detect, log and alert without blocking |
| `CUSTOS_TOKEN` | — | Access token ([security](security.md)) |
| `CUSTOS_ANTHROPIC_NATIVE_URL` | `https://api.anthropic.com` | Target for `/v1/messages` |
| `CUSTOS_<PROVIDER>_URL` | provider default | Override a provider base URL |
| `CUSTOS_SEMANTIC_EMBEDDER` | `auto` | `hashing` forces the built-in embedder |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, … | — | Provider keys used for routing, failover and virtual keys |

## Files in `~/.custos/`

| File | Contents |
| :--- | :--- |
| `settings.json` | Runtime settings edited from the dashboard: `hitl`, `policies`, `semantic_cache`, `failover`, `alerts`, `wallets`, `offline`, `canary`, `mcp` |
| `telemetry.db` | Request log and security events |
| `cache.db`, `semantic.db` | Exact and semantic caches |
| `recorder.db` | Flight recorder |

`settings.json` is written atomically; edit it while the gateway is stopped, or use the dashboard / `PUT /api/settings`.
