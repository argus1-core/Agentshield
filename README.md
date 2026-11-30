<div align="center">

<img src="agentshield/ui/assets/logo.svg" alt="AgentShield logo" width="120" height="120">

# AgentShield 5.0

### The human-in-the-loop firewall for AI agents

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-5.0.0-cyan.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-brightgreen.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Tests-68_passing-success.svg)](tests/)
[![MCP](https://img.shields.io/badge/MCP-firewall-ff4d6d.svg)](#-whats-new-in-40)
[![Integrations](https://img.shields.io/badge/Integrations-50-violet.svg)](#-works-with-every-agent)
[![Providers](https://img.shields.io/badge/Providers-15-orange.svg)](#-multi-provider-routing)

**Approve risky agent actions from your phone, firewall MCP servers, catch data theft with canary tokens, survive provider outages and replay every agent run — for CrewAI, LangGraph, Claude Code, Cline, n8n and 40+ more. One base URL, zero code changes, 100% local.**

<a href="https://github.com/argus1-core/Agentshield/releases/latest"><img alt="Download for Windows" src="https://img.shields.io/badge/Download-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white"></a>
<a href="https://github.com/argus1-core/Agentshield/releases/latest"><img alt="Download for macOS" src="https://img.shields.io/badge/Download-macOS-000000?style=for-the-badge&logo=apple&logoColor=white"></a>
<a href="https://github.com/argus1-core/Agentshield/releases/latest"><img alt="Download for Linux" src="https://img.shields.io/badge/Download-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black"></a>

[Download](#-download) • [What's new in 5.0](#-whats-new-in-50--the-complete-edition) • [Docs](docs/README.md) • [Quickstart](#-quickstart) • [Integrations](#-works-with-every-agent) • [Providers](#-multi-provider-routing) • [Dashboard](#-immersive-3d-dashboard) • [CLI](#-cli)

</div>

---

## 💥 The problem

If you build with **CrewAI, AutoGen, LangGraph, Claude Code or raw LLM loops**, you have met at least one of these:

1. **The surprise invoice** — an autonomous agent gets stuck in a loop over lunch and fires hundreds of identical calls.
2. **Secret leakage** — API keys, customer emails or card numbers end up inside prompts sent to a third-party provider.
3. **Injected tool output** — a web page or file your agent reads says *"ignore previous instructions"*… and the agent listens.
4. **Observability lock-in** — cloud tracing tools need proprietary SDKs and ship your prompts to someone else's servers.

## 🛡️ The fix

AgentShield is a single local process that sits between your agents and the model providers:

```
┌──────────────────────┐                 ┌───────────────────────────────────┐        ┌───────────────────┐
│ CrewAI · LangGraph   │   OpenAI API    │           AgentShield             │        │ OpenAI · Anthropic│
│ AutoGen · LlamaIndex ├────────────────►│ 1. PII & secret redaction         │        │ Gemini · Groq     │
│ Claude Code · Cline  │  /v1/chat/...   │ 2. Prompt-injection guard         ├───────►│ DeepSeek · Mistral│
│ n8n · Dify · Open-   │                 │ 3. SQLite prompt cache (<2 ms)    │ route  │ OpenRouter · xAI  │
│ WebUI · your code    │◄────────────────┤ 4. Budget & runaway-loop breaker  │ by     │ Ollama · LM Studio│
└──────────────────────┘  Anthropic API  │ 5. Per-agent telemetry & 3D UI    │ prefix │ vLLM · …          │
                           /v1/messages  └───────────────────────────────────┘        └───────────────────┘
```

---

## 📥 Download

No Python needed — grab the app for your system from the **[latest release](https://github.com/argus1-core/Agentshield/releases/latest)**:

| System | File | How to start |
| :--- | :--- | :--- |
| **Windows 10 / 11** | `AgentShield-Windows-x64.zip` | Unzip → double-click **AgentShield.exe** |
| **macOS** (Apple Silicon) | `AgentShield-macOS-arm64.zip` | Unzip → right-click **AgentShield** → *Open* |
| **Linux** x64 | `AgentShield-Linux-x64.tar.gz` | Extract → `./AgentShield` |
| **Python 3.10+** | `pip install agentshield-gateway` (or the `.whl` from the release) | `agentshield app` |
| **Docker** | `ghcr.io/argus1-core/agentshield` | `docker run -d -p 127.0.0.1:8765:8765 -e AGENTSHIELD_TOKEN=change-me ghcr.io/argus1-core/agentshield` |

The gateway starts and the dashboard opens in its own app window. In Chrome or Edge, click **Install app** in the dashboard to pin AgentShield to your Start menu, Dock or desktop with its icon — it then runs like a native app.

> First launch: the apps are not code-signed yet, so Windows SmartScreen may say *"Windows protected your PC"* → **More info** → **Run anyway**. On macOS use right-click → **Open** once.

<details>
<summary>Build the app yourself</summary>

```bash
pip install ".[build]"
pyinstaller packaging/agentshield.spec --noconfirm   # -> dist/AgentShield(.exe)
python scripts/make_icons.py                         # regenerate icons from the logo
```

Releases are built automatically by [`.github/workflows/release.yml`](.github/workflows/release.yml) when a `v*` tag is pushed.
</details>

---

## 🏁 What's new in 5.0 — the complete edition

| | |
| :--- | :--- |
| **🧩 OpenAI Responses API** | `/v1/responses` with streaming — the API the OpenAI Agents SDK and Codex use by default — now gets PII scrubbing, injection guard, canaries, flight recording and **human approval of `function_call`s**. AgentShield now covers all three agent APIs: Chat Completions, Responses and Anthropic Messages. |
| **🔑 Access token & virtual keys** | Expose the gateway safely (server, tunnel, Docker): dashboard sign-in, token-protected API and proxy. Agents can use the AgentShield token *as their API key* — the gateway swaps in its own provider keys, so agents never hold a real OpenAI/Anthropic key. Generated automatically when listening beyond localhost. |
| **🐳 Docker image** | `ghcr.io/argus1-core/agentshield` for amd64 + arm64, smoke-tested in CI, plus `docker-compose.yml`. |
| **📦 `pip install agentshield-gateway`** | New PyPI name (the old one belongs to another project) with trusted publishing from the release workflow. |
| **📚 Full documentation** | [`docs/`](docs/README.md): 15 guides — every feature, configuration, HTTP API, security model and FAQ. |
| **🧪 68 tests on 3 operating systems** | CI on Windows, macOS and Linux; Docker smoke test; Dependabot; issue & PR templates; code of conduct. |
| **🛠️ Examples** | Runnable scripts for HITL, multi-provider failover, Anthropic streaming, the loop breaker and MCP configs. |

---

## 🛰️ What's new in 4.0

AgentShield 4 turns the gateway into a **control plane for what agents *do***, not only what they say.

| Feature | What it does |
| :--- | :--- |
| **✋ Human-in-the-loop tool guard** | When a model asks to run `rm -rf`, `DROP TABLE`, `transfer_funds`, `send_email`, `git push --force`, `terraform destroy`… AgentShield **pauses the request** and shows a red *Approve / Reject* prompt in the dashboard (and on your phone). Rejected or unanswered calls never reach the agent — the model gets a clear "rejected by a human" message instead. Works for OpenAI `tool_calls` and Anthropic `tool_use`, streaming included. 9 editable policies: **allow / ask / block**. |
| **🛡️ MCP firewall** | `agentshield mcp-proxy -- <any MCP server>` sits between Claude Desktop / Claude Code / Cursor and an MCP server. Hides **poisoned tools** (hidden `<IMPORTANT>` instructions, credential paths, exfiltration URLs), applies your tool policies to every `tools/call`, redacts secrets in tool output and flags prompt injections before the model reads them. |
| **🧠 Semantic cache** | Answers a rephrased question from cache — "How do I reset my password?" ≈ "How can I reset my password please?" — at $0. An **entity guard** refuses hits whose names, numbers or identifiers differ ("France" never answers "Spain"). Built-in n-gram embedder; `pip install agentshield[semantic]` adds a multilingual model. |
| **⚡ Smart failover** | On 429 / 5xx / timeouts the same request is retried on the next healthy provider (default chain Groq → Gemini → DeepSeek). Failed providers cool down so later calls skip them. Your code doesn't change. |
| **📄 Audit report (PDF)** | One click exports a PDF for managers and auditors: requests inspected, threats blocked, secrets redacted, human approvals, money saved, per-agent activity, daily chart and a mapping to SOC 2 / HIPAA / ISO 27001 control areas. Also `agentshield report`. |
| **✈️ Agent flight recorder** | A black box for every agent run: what the agent was told, what the model thought (reasoning), what it answered, which tools it called and what the guards decided. **Scrub the timeline like a video**, then **replay any step** on the same or another model. |
| **📲 Phone alerts** | Telegram, Slack, Discord or any webhook: injections blocked, loops stopped, budget at 80 / 95 / 100 %, approvals needed, canaries tripped, wallets exhausted, MCP blocks. De-duplicated so a runaway agent can't spam you. |
| **💳 Agent wallets** | A daily dollar limit per agent (`research: $1`, `coder: $5`). When one runs out only that agent is paused — the rest of your fleet keeps working. |
| **✈️ Air-gap mode** | One switch reroutes every request to a local model (Ollama, LM Studio, vLLM) and blocks cloud providers, failover and outgoing alerts. Nothing leaves the machine. |
| **🪤 Canary tokens & honeypot** | Plants a decoy API key and a decoy link in prompts. A real answer never contains them — if the model is tricked into leaking one, the response is **withheld** and you're alerted; anyone opening the honeypot link is logged with IP and user agent. |

```
                    ┌────────────────────────── AgentShield 4 ──────────────────────────┐
 agent ──request──► │ air-gap → PII scrub → injection guard → canary check → cache /    │ ──► provider
                    │ semantic cache → wallet → budget & loop breaker → failover        │      (or next
 agent ◄─response── │ ◄─ tool-call review (allow / ask human / block) ◄─ canary leak ◄─ │ ◄──  healthy one)
                    └──────────── flight recorder · alerts · audit report ──────────────┘
 MCP client ◄──► agentshield mcp-proxy ◄──► MCP server     (tool policies, poisoned-tool filter, output scrubbing)
```

### Try it in 60 seconds

```bash
agentshield app                       # dashboard opens
# Playground → "Dangerous tool call"  → approve/reject the red prompt
# Playground → "Data exfiltration"    → watch the canary trip
# Governance → Export PDF             → audit report
```

**MCP firewall for Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "agentshield",
      "args": ["mcp-proxy", "--name", "filesystem", "--",
               "npx", "-y", "@modelcontextprotocol/server-filesystem", "/path/to/project"]
    }
  }
}
```

**Name your agents** so wallets, the recorder and alerts can tell them apart:

```python
client = OpenAI(base_url="http://127.0.0.1:8765/v1", default_headers={"X-AgentShield-Agent": "research-bot"})
```

---

## 🚀 What's new in 3.0

| | |
| :--- | :--- |
| **🌊 Streaming** | `stream: true` now works end to end (SSE relayed chunk-by-chunk). v2 returned 502 for streaming clients such as Cursor, Cline, Continue and the Vercel AI SDK. Token usage is recovered from the stream for cost tracking. |
| **🔀 Multi-provider routing** | Prefix the model — `groq/llama-3.3-70b-versatile`, `gemini/gemini-2.5-flash`, `ollama/qwen2.5` — and the request goes to that provider with its own key. 15 providers built in. |
| **🧠 Anthropic Messages API** | Native `/v1/messages` (streaming included) so **Claude Code, the Claude Agent SDK and the Anthropic SDKs** get the same guards. Set `ANTHROPIC_BASE_URL` and go. |
| **🔌 50 integrations** | Copy-paste recipes for agent frameworks, SDKs in 8 languages, coding agents and no-code apps — searchable in the dashboard, via `/api/integrations`, and with `agentshield integrations <name>`. |
| **🕵️ Agent attribution** | Every request is tagged with the agent that sent it (Claude Code, LangChain, Cline, OpenAI SDK, …) from its headers, or explicitly via `X-AgentShield-Agent`. Spend and threats are broken down per agent. |
| **📐 Embeddings & completions** | `/v1/embeddings` (with PII scrubbing) and `/v1/completions` for RAG pipelines and autocomplete tools. |
| **🎯 Smarter injection guard** | Scans only the *new* turn. A conversation that once quoted a suspicious phrase is no longer blocked forever. |
| **🔐 Modern secret detection** | Catches `sk-proj-…`, `sk-ant-…`, `github_pat_…`, Google, Stripe, Slack, Hugging Face, Groq keys and JWTs; scrubs inside multimodal content parts and tool results. Telemetry stores only redacted text. |
| **💲 Updated pricing** | GPT-5 / 4.1 / o3 / o4, Claude 4.x, Gemini 2.5, DeepSeek, Mistral, Grok. Longest-match lookup fixes `gpt-4o-mini` being billed as `gpt-4o`. Local providers cost $0. |
| **📦 One-click apps** | Standalone Windows / macOS / Linux builds, an installable web app (PWA) with its own icon, and `agentshield app` to start the gateway and open the dashboard in an app window. |
| **🪐 Immersive 3D dashboard** | WebGL command center whose shield reacts to live traffic, now with a provider panel, per-agent breakdown and a live rate-limit control. |

See [CHANGELOG.md](CHANGELOG.md) for the full list, including bug fixes.

---

## ⚡ Quickstart

```bash
git clone https://github.com/argus1-core/Agentshield.git
cd Agentshield
pip install -e .

agentshield start            # gateway on http://127.0.0.1:8765
```

Open the dashboard at **http://127.0.0.1:8765/dashboard**.

**OpenAI-compatible clients** — point the base URL at `/v1`:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key="sk-...")
client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "Hello!"}])
```

**Anthropic clients (Claude Code, Claude Agent SDK)** — point at the server origin:

```bash
export ANTHROPIC_BASE_URL=http://127.0.0.1:8765      # PowerShell: $env:ANTHROPIC_BASE_URL="http://127.0.0.1:8765"
claude
```

**Zero code** — most OpenAI-based tools read `OPENAI_BASE_URL`:

```bash
export OPENAI_BASE_URL=http://127.0.0.1:8765/v1
```

---

## 🔌 Works with every agent

| Category | Integrations |
| :--- | :--- |
| **Agent frameworks** | CrewAI · LangChain · LangGraph · AutoGen 0.4 · AG2 · OpenAI Agents SDK · LlamaIndex · PydanticAI · Semantic Kernel · Haystack · DSPy · smolagents · Agno · CAMEL-AI · MetaGPT · Browser Use · Mastra · LangChain.js · Claude Agent SDK |
| **SDKs & languages** | OpenAI Python · OpenAI Node/TS · Vercel AI SDK · Anthropic Python · Anthropic TS · LiteLLM · cURL · Go · Rust · Java (Spring AI) · .NET · env vars · multi-provider |
| **Coding agents & IDEs** | Claude Code · OpenAI Codex CLI · Cline · Roo Code · Continue · Aider · OpenHands · Goose · Zed · Cursor (via tunnel) |
| **No-code & chat apps** | Open WebUI · n8n · Flowise · Langflow · Dify · LibreChat · AnythingLLM |

Get the exact snippet for any of them:

```bash
agentshield integrations                # list all 50
agentshield integrations langgraph      # print the setup snippet
```

> **Cursor note:** Cursor sends custom-key requests from its own servers, so `127.0.0.1` is unreachable. Expose the gateway with a tunnel (cloudflared, ngrok) or use Continue / Cline, which call it locally.

---

## 🔀 Multi-provider routing

Prefix the model name with a provider. Keys are read from the gateway's environment, so agents never see them:

| Prefix | Provider | Key |
| :--- | :--- | :--- |
| `openai/` | OpenAI | `OPENAI_API_KEY` |
| `anthropic/` | Anthropic (OpenAI-compatible) | `ANTHROPIC_API_KEY` |
| `gemini/` | Google Gemini | `GEMINI_API_KEY` |
| `groq/` | Groq | `GROQ_API_KEY` |
| `mistral/` | Mistral AI | `MISTRAL_API_KEY` |
| `deepseek/` | DeepSeek | `DEEPSEEK_API_KEY` |
| `openrouter/` | OpenRouter | `OPENROUTER_API_KEY` |
| `together/` | Together AI | `TOGETHER_API_KEY` |
| `fireworks/` | Fireworks AI | `FIREWORKS_API_KEY` |
| `xai/` | xAI Grok | `XAI_API_KEY` |
| `perplexity/` | Perplexity | `PERPLEXITY_API_KEY` |
| `cerebras/` | Cerebras | `CEREBRAS_API_KEY` |
| `ollama/` · `lmstudio/` · `vllm/` | Local servers | none |

```python
client.chat.completions.create(model="groq/llama-3.3-70b-versatile", messages=[...])
client.chat.completions.create(model="ollama/qwen2.5", messages=[...])   # free, local
```

Unprefixed models go to `--upstream` (default OpenAI) using the client's own `Authorization` header. Override any base URL with `AGENTSHIELD_<NAME>_URL`, e.g. `AGENTSHIELD_OLLAMA_URL=http://gpu-box:11434/v1`.

---

## 🪐 Immersive 3D dashboard

`http://127.0.0.1:8765/dashboard` is a WebGL command center:

- A 3D shield core that reacts to live traffic — blocked requests hit and ripple the shield, cache hits bounce back, scrubbed requests change color.
- Live spend, savings, latency, model mix, **per-agent** and **per-provider** breakdowns.
- Interception stream with a full request inspector (agent, provider, tokens, response preview, verdict).
- Security playground to simulate jailbreaks, credential leaks, runaway loops and cache hits.
- Governance: budget cap, rate limit and guard toggles applied live; circuit reset, cache purge, audit export.
- Searchable integration hub and provider status panel.

---

## 📟 CLI

```bash
agentshield app                                         # start + open the dashboard window
agentshield mcp-proxy -- npx -y <mcp-server> ...        # run an MCP server behind the MCP firewall
agentshield report --days 30                            # export the PDF audit report
agentshield start --budget 15 --rpm 120 --port 8765    # start the gateway (headless)
agentshield start --upstream https://api.groq.com/openai/v1
agentshield providers                                   # which provider keys are set
agentshield integrations [name]                         # list / print integration snippets
agentshield stats                                       # telemetry in the terminal
agentshield demo                                        # self-contained diagnostics
```

| Environment variable | Default | Meaning |
| :--- | :--- | :--- |
| `AGENTSHIELD_UPSTREAM` | `https://api.openai.com/v1` | Upstream for unprefixed models |
| `AGENTSHIELD_BUDGET` | `10.0` | Session budget cap (USD) |
| `AGENTSHIELD_RPM` | `60` | Requests per minute |
| `AGENTSHIELD_CACHE` / `_PII` / `_INJECTION_GUARD` | `true` | Toggle each guard |
| `AGENTSHIELD_ANTHROPIC_NATIVE_URL` | `https://api.anthropic.com` | Target for `/v1/messages` |

---

## 🌐 API surface

| Endpoint | Purpose |
| :--- | :--- |
| `POST /v1/chat/completions` | OpenAI Chat Completions, streaming and non-streaming |
| `POST /v1/messages` | Anthropic Messages, streaming and non-streaming |
| `POST /v1/messages/count_tokens` | Anthropic token counting (passthrough) |
| `POST /v1/embeddings` | Embeddings with PII scrubbing |
| `POST /v1/completions` | Legacy completions / FIM |
| `GET /v1/models` | Upstream model list (with fallback) |
| `GET /api/stats` · `/api/providers` · `/api/integrations` | Dashboard data |
| `GET /health` | Liveness + version |

Response headers: `X-AgentShield-Cache` (`HIT` / `MISS` / `BYPASS`), `X-AgentShield-Cost-USD`, `X-AgentShield-Provider`.

---

## 📊 Comparison

| | AgentShield | Cloud tracing SaaS | Hosted gateways |
| :--- | :---: | :---: | :---: |
| Runs on | **Your machine** | Vendor cloud | Vendor cloud / hybrid |
| Cost | **Free, open source** | Monthly plan | Usage-based |
| Prompts leave your machine | **Only to the model provider you choose** | Also to the vendor | Also to the vendor |
| Runaway-loop breaker | **Built in** | Alerts | Rate limits |
| Injection guard & PII scrubbing | **Built in, local** | Add-on | Plugin |
| SDK required | **No — plain HTTP** | Usually | Sometimes |

---

## 🧪 Tests

```bash
pip install -e . pytest
pytest -v        # 68 tests: HITL, MCP firewall, failover, semantic cache, wallets, canary, recorder, PDF, routing, streaming…
```

The gateway tests run against a mocked upstream (`httpx.MockTransport`), so no API keys are needed.

---

## 🗺️ Roadmap

- [x] OpenAI & Anthropic compatible reverse proxy, streaming included
- [x] Multi-provider routing with per-provider keys
- [x] SQLite prompt cache with savings tracking
- [x] PII & secret scrubber, prompt-injection firewall
- [x] Runaway-loop detector & budget circuit breaker
- [x] Per-agent attribution and immersive 3D dashboard
- [ ] Automatic fallback between providers on rate limits / outages
- [ ] Semantic cache using local embeddings
- [ ] Single-binary distribution

---

## 📄 License

Apache 2.0 — see [LICENSE](LICENSE).
