# Changelog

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
