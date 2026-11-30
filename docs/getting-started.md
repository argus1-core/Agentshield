# Getting started

## 1. Install

| Option | Steps |
| :--- | :--- |
| **Desktop app** (no Python) | Download from [Releases](https://github.com/argus1-core/Agentshield/releases/latest): Windows `.zip` → `AgentShield.exe`; macOS `.zip` → right-click → Open; Linux `.tar.gz` → `./AgentShield` |
| **pip** | `pip install agentshield-gateway` (or the `.whl` from Releases) → `agentshield app` |
| **From source** | `git clone https://github.com/argus1-core/Agentshield && cd Agentshield && pip install -e .` |
| **Docker** | `docker run -d -p 127.0.0.1:8765:8765 -e AGENTSHIELD_TOKEN=change-me -e OPENAI_API_KEY=sk-... ghcr.io/argus1-core/agentshield:latest` |

`agentshield app` starts the gateway and opens the dashboard in its own window. `agentshield start` runs it headless.

> The desktop builds are not code-signed. On Windows choose *More info → Run anyway* the first time; on macOS right-click → *Open*.

## 2. Send a first request

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key="sk-...")
print(client.chat.completions.create(model="gpt-4o-mini",
      messages=[{"role": "user", "content": "Hello"}]).choices[0].message.content)
```

Claude Code / Anthropic SDKs: `ANTHROPIC_BASE_URL=http://127.0.0.1:8765`.

## 3. Tour the dashboard (`http://127.0.0.1:8765/dashboard`)

| Section | What you do there |
| :--- | :--- |
| Connect | Gateway URL, agent scanner, 50 integration recipes, provider status |
| Telemetry | Spend, savings, latency, model mix, per-agent and per-provider breakdown |
| Control | Approve/reject risky tool calls, edit tool policies, MCP firewall, canary tokens |
| Recorder | Replay any agent run step by step |
| Stream | Every request with a full inspector |
| Playground | Simulate injections, leaks, loops, cache hits, dangerous tool calls, exfiltration |
| Governance | Budget, rate limit, guards, wallets, failover, semantic cache, air-gap, alerts, PDF report |

In Chrome or Edge, **Install app** pins the dashboard like a native application.

## 4. Try the v4 features in a minute

1. Playground → **Dangerous tool call** → approve or reject the red prompt.
2. Playground → **Data exfiltration** → see the canary trip.
3. Governance → **Export PDF** → open the audit report.
