# Examples

Start the gateway first:

```bash
agentshield app          # or: agentshield start
```

| File | Shows |
| :--- | :--- |
| [`openai_demo.py`](openai_demo.py) | Basic OpenAI SDK call through the gateway, agent naming, response headers |
| [`hitl_tool_call.py`](hitl_tool_call.py) | A model asks to run `rm -rf` — you approve or reject it in the dashboard |
| [`multi_provider.py`](multi_provider.py) | One client, many providers (`groq/`, `gemini/`, `ollama/`) and failover |
| [`anthropic_claude.py`](anthropic_claude.py) | Anthropic SDK through `/v1/messages` |
| [`crewai_demo.py`](crewai_demo.py) | Runaway-loop breaker stopping a stuck agent |
| [`mcp/claude_desktop_config.json`](mcp/claude_desktop_config.json) | MCP servers behind the MCP firewall |

All examples read keys from the environment (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, ...).
Set them where the **gateway** runs to use virtual keys (see `docs/security.md`).
