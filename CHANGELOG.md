# Changelog

## 6.1.0 — honest limits, measured guards

### Added
- **Monitor mode** for the injection guard (`--injection-mode monitor`, `CUSTOS_INJECTION_MODE`, dashboard selector): detect, log and alert without blocking — for measuring false positives before enforcing.
- **Anti-obfuscation** in the injection guard: Unicode NFKC folding, invisible/bidi character removal, whitespace collapsing, leetspeak folding and base64 decoding before matching; new patterns for "do not follow your instructions", mode switches, "no restrictions" role-play, prompt-extraction questions, more special tokens and data-exfiltration instructions.
- **Labelled guard corpus** (`tests/guard_corpus.py`) with regression tests and `scripts/eval_guard.py`: 35/35 attacks detected, 0/30 benign flagged; documented misses and false positives.
- **Tool-policy regression tests** for everyday vs dangerous commands.
- **Overhead benchmark** (`scripts/benchmark.py`).
- **Release verification**: `SHA256SUMS.txt` and GitHub build-provenance attestations for every release file.
- **docs/limitations.md**: audit status, threat model, prompt-injection limits, false positives, production readiness, code signing. README "Limitations" section, SECURITY audit status, FAQ answers.

### Changed
- **~10x lower overhead**: one shared SQLite connection per database in WAL mode with `synchronous=NORMAL` instead of a new connection and fsync per write — about 2 ms p50 per request (was ~20 ms) in the benchmark.
- Latency wording in the dashboard and docs now reflects measured numbers.

## 6.0.0 — AgentShield is now **Custos**

*Quis custodiet ipsos custodes?* — Custos (Latin: guardian) watches your AI agents.

### Changed (renamed)
- Project, app, dashboard and docs: **Custos** (repository `argus1-core/Custos`).
- Python package `custos`, distribution **`custos-ai`**, commands `custos` and `custos-app`.
- Environment variables `CUSTOS_*`, headers `X-Custos-*`, error types `custos_*`, data folder `~/.custos`.
- Docker image `ghcr.io/<owner>/custos`; release assets `Custos-<OS>.zip/.tar.gz`.
- New banner and dashboard tagline: *Who watches your AI agents?*

### Kept for compatibility
- The `agentshield` command still works (alias of `custos`).
- `AGENTSHIELD_*` environment variables and `X-AgentShield-*` request headers are still read.
- On first start, `~/.agentshield` is copied to `~/.custos`; the old folder is left untouched.
- The MCP firewall prints the migration notice to stderr so the stdio protocol stays clean.

### Fixed
- Docker image: the data directory is created and owned by the non-root user (5.0.0's container could not write its databases).

## 5.0.0 — complete edition

### Added
- **OpenAI Responses API** (`POST /v1/responses`, streaming, plus retrieve/cancel/delete passthrough) through the full pipeline: PII redaction of `input` and `instructions`, injection guard on the new turn, canary injection/leak detection, wallets, budget and loop breaker, flight recorder, and human-in-the-loop review of `function_call` output items (buffered when streaming).
- **Access token** (`AGENTSHIELD_TOKEN` / `--token`, generated automatically on non-loopback hosts): dashboard sign-in page and cookie, `X-AgentShield-Token` for the API and CLI, token required on the AI proxy when exposed.
- **Virtual keys**: clients may use the AgentShield token as their API key; it is replaced by the gateway's provider keys.
- **Docker**: multi-arch image `ghcr.io/<owner>/agentshield`, `docker-compose.yml`, CI smoke test (health, token-protected API).
- **PyPI**: distribution renamed to `agentshield-gateway`; release workflow publishes via trusted publishing once enabled.
- **Documentation**: `docs/` with 15 guides; refreshed runnable examples; MCP firewall entry in the integration catalog (50 integrations).
- Repository: CI on Windows/macOS/Linux, Dependabot, issue and PR templates, code of conduct.
- 10 new tests (68 total).

### Changed
- OpenAI Agents SDK recipe uses the Responses API directly.
- `agentshield mcp-proxy` and `agentshield report` accept `--token`.

## 4.0.0

### Added
- **Human-in-the-loop tool guard**: tool calls in model responses (OpenAI `tool_calls`, Anthropic `tool_use`, streaming included) are matched against editable policies (allow / ask / block). "Ask" pauses the request until a human approves or rejects it in the dashboard; timeouts reject (fail closed). Rejected calls are replaced with an explanatory assistant message. 9 default policies (destructive shell/SQL, money movement, outbound messages, force-push, remote script execution, credential access, permission changes, cloud destroy).
- **MCP firewall** (`agentshield mcp-proxy -- <server>`): stdio proxy that hides poisoned tools, applies tool policies to `tools/call` (with human approval through the gateway), redacts secrets in tool results and flags or blocks prompt injections in them.
- **Semantic cache** with a context hash, tool-call exclusion and an entity guard; built-in hashed n-gram embedder, optional FastEmbed multilingual model (`agentshield[semantic]`).
- **Smart failover** across providers on 429 / 5xx / timeouts with health cool-down (`X-AgentShield-Failover` header).
- **PDF security audit report** (`/api/report.pdf`, `agentshield report`) with a dependency-free PDF writer, plus `/api/report.json`.
- **Agent flight recorder**: every step stored with redacted request, reasoning, answer, tool calls, verdict, cost and latency; sessions (`X-AgentShield-Session` or automatic); timeline player and step replay on another model.
- **Alerts** to Telegram, Slack, Discord and webhooks with per-event toggles and de-duplication; budget alerts at 80 / 95 / 100 %.
- **Agent wallets**: per-agent daily spend limits that pause only the agent that ran out.
- **Air-gap mode**: reroute all traffic to a local model and block cloud traffic, failover and outgoing alerts.
- **Canary tokens & honeypot URL**: decoy secrets planted in prompts; leaks withhold the response; honeypot hits are logged with IP and user agent.
- Persistent runtime settings (`~/.agentshield/settings.json`) with masked secrets, security event log, new dashboard sections (Mission control, Flight recorder, expanded Governance), red approval overlay, two new playground scenarios.
- 33 new tests (58 total), including an end-to-end stdio MCP proxy test.

### Security
- The control plane (`/api/*`) now rejects cross-origin browser requests and, when bound to loopback, any Host other than localhost. Previously CORS `*` let any web page open in the user's browser call the dashboard API (approve tool calls, change settings, read recorded prompts). The AI proxy (`/v1/*`) keeps CORS for browser-based clients.

### Changed
- Gateway split into proxy pipeline (`proxy/server.py`) and control plane (`proxy/control.py`).
- Purging the cache also clears the semantic cache.

## 3.0.0

### Added
- **Downloadable apps**: standalone Windows, macOS and Linux executables built by a release workflow on every `v*` tag, plus wheel and sdist, published to GitHub Releases.
- **Installable web app (PWA)**: web manifest, service worker and icons; an *Install app* button in the dashboard pins AgentShield like a native app.
- **New logo** (SVG) with generated PNG / ICO icons and a GitHub social preview image (`scripts/make_icons.py`).
- `agentshield app` / `agentshield-app`: start the gateway and open the dashboard in an app window; reuses a running instance and picks a free port if needed.
- **Streaming** for `/v1/chat/completions`, `/v1/completions` and `/v1/messages`: Server-Sent Events are relayed chunk by chunk, and token usage is recovered from the stream for cost tracking.
- **Multi-provider routing** by model prefix (`groq/…`, `gemini/…`, `deepseek/…`, `ollama/…`, 15 providers). Prefixed providers use their own env key; base URLs can be overridden with `AGENTSHIELD_<NAME>_URL`.
- **Anthropic Messages API** at `/v1/messages` (+ `/v1/messages/count_tokens`) for Claude Code, the Claude Agent SDK and the Anthropic SDKs, with Anthropic-shaped error responses.
- `/v1/embeddings` (PII-scrubbed) and `/v1/completions` passthrough.
- **Integration catalog** of 49 frameworks, SDKs, coding agents and apps (`agentshield/integrations.py`), served at `/api/integrations` and printed by `agentshield integrations [name]`.
- **Agent attribution**: requests are tagged with the calling agent from `User-Agent` / `X-Title`, or explicitly with `X-AgentShield-Agent`. Telemetry gains `agent`, `provider` and `endpoint` columns (existing databases are migrated in place) plus per-agent and per-provider breakdowns.
- `/api/providers` and `agentshield providers` to show which provider keys are configured.
- Process scanner recognizes 30+ frameworks and apps and more local AI ports (LiteLLM 4000, Jan 1337, GPT4All 4891).
- Live rate-limit control (`--rpm`, `AGENTSHIELD_RPM`, dashboard Governance).
- Dashboard: searchable integration hub with categories, provider panel, agent/provider bars, agent column in the stream, richer request inspector.
- 20 new tests, including end-to-end gateway tests against a mocked upstream.

### Changed
- The injection guard scans only the newest turn (messages after the last assistant reply), so a conversation that once quoted a suspicious phrase is not blocked permanently.
- PII redaction now covers OpenAI content parts and Anthropic content blocks / tool results, plus the Anthropic `system` prompt.
- Telemetry stores the redacted prompt, never the raw one.
- Pricing table updated (GPT-5, GPT-4.1, o3/o4, Claude 4.x, Gemini 2.5, DeepSeek, Mistral, Grok); local providers are priced at $0.
- `psutil` is now a dependency so the scanner works out of the box. Python 3.10+.

### Fixed
- Streaming requests failed with 502 because the SSE body was parsed as JSON.
- Upstream `Content-Length` / `Content-Encoding` headers were copied onto re-serialized responses, which could corrupt them. Only an allow-list of upstream headers is relayed now.
- `gpt-4o-mini` (and other names sharing a prefix) was priced as `gpt-4o`; the longest matching model key now wins.
- The OpenAI key pattern was malformed, so `sk-proj-…` keys were not detected; email pattern accepted `|`.
- The CLI crashed on Windows consoles (`UnicodeEncodeError`) when printing the banner.
- The cache simulation in the playground never registered a real cache hit, so it showed $0 saved.

## 2.0.0
- Command-center dashboard, dynamic governance, simulation playground, audit export, local agent auto-connect.

## 0.1.0
- Initial release: OpenAI-compatible proxy, SQLite prompt cache, PII scrubber, injection guard, loop breaker.
