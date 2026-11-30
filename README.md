<div align="center">

<img src="custos/ui/assets/logo.svg" alt="Custos logo" width="128" height="128">

# Custos

### Who watches your AI agents?

*Quis custodiet ipsos custodes?* — Custos (Latin: **guardian**) is the local-first firewall that watches every AI agent, stops what is dangerous, and asks a human before anything irreversible happens.

[![Version](https://img.shields.io/badge/version-6.1.0-4de2ff.svg)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10_|_3.11_|_3.12-brightgreen.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-161_passing-success.svg)](tests/)
[![CI](https://img.shields.io/badge/CI-Windows_|_macOS_|_Linux-8b7bff.svg)](.github/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/docker-ghcr.io%2Fargus1--core%2Fcustos-2496ED.svg)](#-install)

<a href="https://github.com/argus1-core/Custos/releases/latest"><img alt="Download for Windows" src="https://img.shields.io/badge/Download-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white"></a>
<a href="https://github.com/argus1-core/Custos/releases/latest"><img alt="Download for macOS" src="https://img.shields.io/badge/Download-macOS-000000?style=for-the-badge&logo=apple&logoColor=white"></a>
<a href="https://github.com/argus1-core/Custos/releases/latest"><img alt="Download for Linux" src="https://img.shields.io/badge/Download-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black"></a>

[Install](#-install) · [Features](#-what-custos-does) · [Connect agents](#-connect-any-agent) · [Dashboard](#-the-dashboard) · [Limitations](docs/limitations.md) · [Docs](docs/README.md) · [Changelog](CHANGELOG.md)

<img src="custos/ui/assets/social-preview.png" alt="Custos — Who watches your AI agents?" width="820">

</div>

---

## Why Custos?

AI agents no longer just write text. They **run shell commands, query databases, send email, move money and call other tools** — often in loops, often unattended. One injected web page, one hallucinated `rm -rf`, one runaway loop is enough.

Custos sits between your agents and the world as a single local process. Point any agent at it — no SDK, no code changes — and every request and every action passes through it:

```
                 ┌──────────────────────────────── Custos ────────────────────────────────┐
  agent ─request►│ air-gap → PII/secret scrub → injection guard → canary check → cache    │─► model provider
                 │ → semantic cache → wallet → budget & loop breaker → smart failover     │   (or next healthy one)
  agent ◄────────│ ◄ human approval of risky tool calls ◄ canary-leak check ◄ response    │◄─
                 └───────────────── flight recorder · alerts · audit report ──────────────┘
  MCP client ◄──► custos mcp-proxy ◄──► MCP server   (tool policies · poisoned-tool filter · output scrubbing)
```

Everything runs on your machine. No Custos cloud, no telemetry.

---

## ✨ What Custos does

### Control what agents **do**
| | |
| :--- | :--- |
| **✋ Human-in-the-loop** | When a model asks to run `rm -rf`, `DROP TABLE`, `transfer_funds`, `send_email`, `git push --force`, `terraform destroy`…, Custos **pauses the request** and shows a red *Approve / Reject* prompt (and pings your phone). Rejected or unanswered actions never reach the agent. 9 editable policies — allow, ask or block. Works for Chat Completions, the Responses API and Anthropic Messages, streaming included. |
| **🛡️ MCP firewall** | `custos mcp-proxy -- <server>` guards any MCP server: hides poisoned tools with hidden instructions, applies your tool policies to every call, redacts secrets in tool output and flags prompt injections before the model reads them. |
| **🪤 Canary tokens** | Decoy keys and a honeypot link are planted in prompts. If a manipulated model leaks one, the answer is withheld and you're alerted — honeypot visitors are logged with IP address. |

### Control what agents **say**
| | |
| :--- | :--- |
| **🔐 PII & secret scrubbing** | API keys (OpenAI, Anthropic, GitHub, Google, AWS, Stripe, Slack, Hugging Face…), JWTs, private keys, cards, emails and SSNs are redacted before a request leaves your machine — in text, multimodal parts, tool results and system prompts. |
| **🚨 Prompt-injection guard** | Jailbreaks, instruction overrides and system-prompt extraction in each new turn are blocked with HTTP 403. |

### Control what agents **spend**
| | |
| :--- | :--- |
| **⚡ Exact + semantic cache** | Repeated questions are answered locally at $0; rephrased ones too, with an entity guard so "France" never answers "Spain". |
| **🛑 Budget & loop breaker** | A session budget cap, a rate limit and automatic detection of agents stuck repeating themselves. |
| **💳 Agent wallets** | A daily dollar limit per agent — when one runs out, only that agent pauses. |
| **🔀 15 providers + failover** | Route with a model prefix (`groq/…`, `gemini/…`, `ollama/…`); on 429/5xx Custos retries the next healthy provider. |
| **✈️ Air-gap mode** | One switch keeps every request on local models (Ollama, LM Studio, vLLM). |

### See what happened
| | |
| :--- | :--- |
| **🎞️ Flight recorder** | Every agent run as a timeline: what it was told, what the model thought, what it answered, which tools it called and what the guards decided. Scrub through it and replay any step on another model. |
| **📲 Alerts** | Telegram, Slack, Discord or any webhook — injections, loops, budgets, approvals, canaries, wallets, MCP blocks. |
| **📄 Audit report** | One-click PDF for managers and auditors, with a mapping to SOC 2, HIPAA and ISO 27001 control areas. |
| **🔑 Access token & virtual keys** | Expose Custos safely (server, Docker, tunnel). Agents can use the Custos token as their API key — your real provider keys never leave the gateway. |

---

## 📥 Install

| | How |
| :--- | :--- |
| **Windows** | [Download](https://github.com/argus1-core/Custos/releases/latest) `Custos-Windows-x64.zip` → unzip → double-click **Custos.exe** |
| **macOS** (Apple Silicon) | [Download](https://github.com/argus1-core/Custos/releases/latest) `Custos-macOS-arm64.zip` → unzip → right-click **Custos** → *Open* |
| **Linux** | [Download](https://github.com/argus1-core/Custos/releases/latest) `Custos-Linux-x64.tar.gz` → extract → `./Custos` |
| **pip** | `pip install custos-ai` → `custos app` |
| **Docker** | `docker run -d -p 127.0.0.1:8765:8765 -e CUSTOS_TOKEN=change-me -e OPENAI_API_KEY=sk-... ghcr.io/argus1-core/custos` |
| **From source** | `git clone https://github.com/argus1-core/Custos.git && cd Custos && pip install -e .` |

The app starts the gateway and opens the dashboard in its own window. In Chrome or Edge, **Install app** pins it like a native application.

> The desktop builds aren't code-signed yet. Windows: *More info → Run anyway*. macOS: right-click → *Open* once. Every release ships `SHA256SUMS.txt` and a GitHub build-provenance attestation so you can [verify the download](docs/limitations.md#6-desktop-builds-are-not-code-signed).

---

## 🔌 Connect any agent

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key="sk-...",
                default_headers={"X-Custos-Agent": "research-bot"})     # optional: name your agent
```

```bash
export ANTHROPIC_BASE_URL=http://127.0.0.1:8765        # Claude Code, Claude Agent SDK, Anthropic SDKs
export OPENAI_BASE_URL=http://127.0.0.1:8765/v1        # most OpenAI-based tools, zero code
```

Copy-paste recipes for **50 tools**, in the dashboard or with `custos integrations <name>`:

| | |
| :--- | :--- |
| **Agent frameworks** | CrewAI · LangChain · LangGraph · AutoGen · AG2 · OpenAI Agents SDK · LlamaIndex · PydanticAI · Semantic Kernel · Haystack · DSPy · smolagents · Agno · CAMEL · MetaGPT · Browser Use · Mastra · LangChain.js · Claude Agent SDK |
| **SDKs** | OpenAI Python & Node · Vercel AI SDK · Anthropic Python & TS · LiteLLM · cURL · Go · Rust · Java · .NET |
| **Coding agents** | Claude Code · Codex CLI · Cline · Roo Code · Continue · Aider · OpenHands · Goose · Zed · Cursor · MCP firewall |
| **Apps** | Open WebUI · n8n · Flowise · Langflow · Dify · LibreChat · AnythingLLM |

APIs: OpenAI Chat Completions, **Responses**, completions, embeddings and **Anthropic Messages** — streaming and tool calls everywhere.

**MCP firewall** for Claude Desktop / Cursor / Claude Code:

```json
{ "mcpServers": { "filesystem": {
    "command": "custos",
    "args": ["mcp-proxy", "--name", "filesystem", "--", "npx", "-y", "@modelcontextprotocol/server-filesystem", "/path/to/project"] } } }
```

---

## 🪐 The dashboard

`http://127.0.0.1:8765/dashboard` — an immersive 3D command center whose shield reacts to live traffic.

| Section | |
| :--- | :--- |
| **Connect** | Gateway URL, agent scanner, integration hub, provider status |
| **Telemetry** | Spend, savings, latency, model mix, per-agent and per-provider breakdowns |
| **Control** | Approval queue, tool policies, MCP firewall, canary tokens |
| **Recorder** | Replay every agent run step by step |
| **Stream** | Every request with a full inspector |
| **Playground** | Simulate injections, leaks, loops, cache hits, dangerous tool calls and data exfiltration |
| **Governance** | Budget, rate limit, guards, wallets, failover, semantic cache, air-gap, alerts, PDF report |

Try it in a minute: **Playground → Dangerous tool call** → approve or reject the red prompt.

---

## 📟 CLI

```bash
custos app                                   # start + open the dashboard
custos start --budget 15 --rpm 120           # headless gateway
custos mcp-proxy -- <mcp server command>     # MCP firewall
custos report --days 30                      # PDF audit report
custos providers                             # which provider keys are set
custos integrations [name]                   # setup recipes
```

Configuration, environment variables and the full HTTP API are in **[docs/](docs/README.md)**.

---

## 📚 Documentation

[Getting started](docs/getting-started.md) · [Connecting agents](docs/connecting-agents.md) · [Human-in-the-loop](docs/human-in-the-loop.md) · [MCP firewall](docs/mcp-firewall.md) · [Canary tokens](docs/canary-tokens.md) · [Providers, failover & air-gap](docs/providers-failover-offline.md) · [Caching](docs/caching.md) · [Budgets, wallets & alerts](docs/budgets-wallets-alerts.md) · [Flight recorder](docs/flight-recorder.md) · [Audit report](docs/audit-report.md) · [Security](docs/security.md) · [Limitations](docs/limitations.md) · [Configuration](docs/configuration.md) · [HTTP API](docs/api.md) · [FAQ](docs/faq.md)

---

## ⚠️ Limitations — read before production

Custos lowers risk; it does not make agents safe on its own. In short (details in **[docs/limitations.md](docs/limitations.md)**):

| Question | Honest answer |
| :--- | :--- |
| **Has it been independently audited?** | **No.** There is no third-party security audit yet. It has 161 automated tests on 3 operating systems, a labelled attack corpus in CI and a Docker smoke test — but no outside review. Audits are welcome. |
| **Does it stop all prompt injection?** | **No — nothing does.** The pattern guard caught 35/35 attacks and 0/30 false alarms on our own corpus, and still misses translated, role-play and social-engineering injections. That's why Custos also uses layers that don't need to recognise the attack: human approval of risky actions, canary tokens, the MCP firewall and least-privilege tool policies. |
| **Can it block legitimate work?** | **Yes, sometimes.** Quoted attack phrases, `rm -rf ./node_modules`, card-like numbers. Use **monitor mode** (detect and alert without blocking), tune tool policies, and review the stream and recorder. |
| **Is it production-proven?** | **Not yet at scale.** About 2 ms overhead per request in our benchmark, but single instance, no HA, some state in memory, not load-tested at high volume. Roll out in monitor mode first ([checklist](docs/limitations.md#5-production-readiness)). |
| **Are the apps code-signed?** | **No.** Windows/macOS will warn. Verify with `SHA256SUMS.txt` and `gh attestation verify`, or use pip/Docker. |

Custos does **not** protect agents that bypass it, actions taken without asking a model, a compromised computer, or anyone holding the dashboard token.

---

## 🏛️ About the name

The Roman poet Juvenal asked *"Quis custodiet ipsos custodes?"* — who will guard the guards themselves? Today the guards are AI agents acting on our behalf. **Custos** is the guardian that watches them.

*Custos was called AgentShield until version 6.0. The `agentshield` command, `AGENTSHIELD_*` variables, `X-AgentShield-*` headers and your data in `~/.agentshield` keep working.*

---

## 🤝 Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). 161 tests run on Windows, macOS and Linux and need no API keys:

```bash
pip install -e . pytest && pytest -q
```

Security issues: please report privately ([SECURITY.md](SECURITY.md)).

## 📄 License

[Apache 2.0](LICENSE)
