# 🚀 Custos launch playbook

> How to introduce Custos to developers on GitHub, Hacker News, Reddit, X and Product Hunt.

---

## 🎯 The hook

**"Who watches your AI agents?"** — Agents now run shell commands, touch databases, send email and spend money. Custos is the open-source guardian in front of them: it pauses irreversible actions for a human, firewalls MCP servers, catches data theft with canary tokens and records every step.

Why it spreads:
1. **A fear every builder has** — an agent deleting prod, leaking a key or looping all night.
2. **Zero friction** — one base URL (`http://127.0.0.1:8765/v1`), or a one-click desktop app, or one Docker command.
3. **A moment people screenshot** — the red *Approval needed* prompt, the 3D shield reacting to an attack, the flight recorder replaying a run.
4. **Works with what they use** — 50 copy-paste recipes (CrewAI, LangGraph, Claude Code, Cline, n8n…), 15 providers.

---

## 📅 7-day plan

```
Day 1  GitHub polish ─► Day 2  Show HN ─► Day 3  Reddit ─► Day 4  X video
                                                               │
Day 7  Recap & roadmap ◄── Day 6  Docs/tutorial posts ◄── Day 5  Product Hunt
```

### Day 1 — GitHub polish
- [ ] Repository renamed to **Custos**; About text, website and topics set (see below)
- [ ] Social preview image uploaded: `custos/ui/assets/social-preview.png`
- [ ] Latest release has Windows/macOS/Linux apps, wheel and Docker image
- [ ] Private vulnerability reporting enabled (Settings → Security)
- [ ] Discussions enabled for questions

**About:** `Who watches your AI agents? Local-first, human-in-the-loop firewall for AI agents: approve risky tool calls, MCP firewall, canary tokens, failover, flight recorder.`
**Topics:** `ai-agents` `llm` `mcp` `human-in-the-loop` `ai-security` `prompt-injection` `llm-gateway` `openai` `anthropic` `claude-code` `crewai` `langgraph` `observability`

### Day 2 — Show HN (Tue/Wed, 8:00 AM US Eastern)
**Title:** `Show HN: Custos – a local firewall that asks you before your AI agent runs rm -rf`

**First comment:**
```
Hi HN! Custos is an open-source gateway that sits between AI agents and model providers.

The thing that pushed me to build it: agents now act — shells, databases, email,
payments — and nothing stops a hallucinated or injected action. Custos inspects the
tool calls a model returns. Risky ones (rm -rf, DROP TABLE, transfer_funds,
send_email, terraform destroy…) are held until a human approves them in a dashboard
or from Telegram/Slack. No answer = rejected.

It also: firewalls MCP servers (hides poisoned tools, scrubs tool output), plants
canary tokens to catch exfiltration, scrubs secrets before requests leave your
machine, caches (exact + semantic), fails over between 15 providers, and records
every run so you can replay it step by step. All local, Apache 2.0.

Works with any OpenAI- or Anthropic-compatible client (CrewAI, LangGraph, Claude Code,
Cline…) by changing the base URL. Feedback on the policy defaults very welcome.

https://github.com/argus1-core/Custos
```

### Day 3 — Reddit
| Subreddit | Angle |
| :--- | :--- |
| r/LocalLLaMA | Local-first, air-gap mode routes everything to Ollama/LM Studio |
| r/ClaudeAI, r/ChatGPTCoding | Claude Code / Cline / Cursor behind an approval gate and MCP firewall |
| r/Python | FastAPI gateway, 72 tests, single-file dashboard, PDF writer with no deps |
| r/netsec, r/cybersecurity | Canary tokens for prompt-injection exfiltration, MCP tool poisoning |

### Day 4 — X / LinkedIn video (45 s)
1. An agent in a terminal asks to `rm -rf /var/www/production`.
2. The dashboard turns red: **Approval needed** — the phone buzzes with a Telegram alert.
3. Click **Reject** — the agent replies "the action was rejected".
4. Flight recorder rewinds the run. End card: *Who watches your AI agents? Custos.*

### Day 5 — Product Hunt
- **Tagline:** Who watches your AI agents? The human-in-the-loop firewall.
- **Gallery:** approval prompt · flight recorder · MCP firewall · audit PDF · 3D dashboard
- **First comment:** why local-first, why human approval beats "more prompting".

### Day 6 — Tutorials
- "Put Claude Code behind an approval gate in 2 minutes"
- "Catching prompt-injection data theft with canary tokens"
- "Firewalling MCP servers: tool poisoning explained"

---

## 📈 What to measure
Stars per day, release downloads, Docker pulls, issues opened by new users, which integrations people ask for — and which default policies they change (that's the roadmap).

## 💼 Sustainability options (later)
- **GitHub Sponsors** and open-source grants.
- **Team edition**: shared dashboard, SSO, central policies and approvals for whole engineering teams; hosted audit storage.
- **Support & audits** for companies deploying agents in regulated settings.
