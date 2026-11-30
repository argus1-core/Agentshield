# Budgets, wallets & alerts

## Session budget and loop breaker

- **Session budget** (Governance, `--budget`): when total spend passes the cap, the circuit trips and further upstream calls get HTTP 429 until you **Reset circuit breaker**.
- **Rate limit** (`--rpm`): sliding window across all agents.
- **Loop breaker**: the same prompt repeated 4+ times in the recent window trips the circuit — a stuck agent stops costing money.

## Agent wallets

A daily spend limit per agent (**Governance → Agent wallets**):

- a default limit for every agent (0 = unlimited) and per-agent overrides;
- when an agent's spend today reaches its limit, only that agent gets `429 agentshield_wallet_exhausted`; others keep running;
- wallets reset at local midnight.

Agents are identified automatically or via `X-AgentShield-Agent`.

## Alerts

**Governance → Phone alerts**: Telegram (bot token + chat id), Slack webhook, Discord webhook, or any webhook (receives JSON). Toggle which events notify you:

| Event | Example |
| :--- | :--- |
| Injections | 🚨 Prompt injection blocked (INSTRUCTION_OVERRIDE) · agent, IP, matched text |
| Loops | 🛑 Runaway loop stopped · session spend |
| Budget | ⚠️ Budget 80% / 95% / 100% used · $ left |
| Approvals | ✋ Approval needed: run_shell (`rm -rf …`) |
| Canary | 🪤 Canary secret leaked / honeypot opened · IP |
| Wallets | 💳 research-bot hit its daily wallet |
| MCP | 🛡️ Hid poisoned MCP tool / blocked MCP tool |
| Failover | ⚡ openai → groq (off by default) |

The same event is sent at most once per minute. **Send test** checks every channel. Alerts are not sent in air-gap mode. Tokens and webhooks are stored only in `~/.agentshield/settings.json` and are masked in the dashboard.

### Telegram in two minutes
1. Message **@BotFather** → `/newbot` → copy the bot token.
2. Send any message to your new bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
3. Paste both into AgentShield → **Save** → **Send test**.
