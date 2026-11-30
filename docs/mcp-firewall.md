# MCP firewall

MCP servers give AI clients tools — and a new attack surface: tool descriptions can carry hidden instructions ("tool poisoning"), and tool output can carry prompt injections or leak secrets. `agentshield mcp-proxy` wraps any **stdio** MCP server and inspects every JSON-RPC message.

## Setup

Replace the server command in your client config with `agentshield mcp-proxy … -- <original command>`:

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

Works with Claude Desktop, Claude Code (`claude mcp add`), Cursor, Cline and any client that launches stdio servers. Keep the gateway running (`agentshield app`) so approvals and events reach the dashboard.

## What it does

| Direction | Message | Protection |
| :--- | :--- | :--- |
| client → server | `tools/call` | Your [tool policies](human-in-the-loop.md): allow, **ask a human** (dashboard approval) or block |
| server → client | `tools/list` | Hides tools whose description contains hidden-instruction tags, "don't tell the user", credential paths, exfiltration URLs, "ignore previous instructions", "secretly"… |
| server → client | `tools/call` result | Redacts secrets/PII in text output; flags prompt injections with a warning the model sees (or withholds the output when *block injected results* is on) |

Every intervention appears under **Control → MCP firewall** and can trigger an alert.

## Options

```
agentshield mcp-proxy [--name NAME] [--gateway http://127.0.0.1:8765] [--timeout 120] [--token TOKEN] -- <command...>
```

- If the gateway can't be reached, **ask** becomes **block** (fail closed).
- `settings.json → mcp.block_injected_results` (default `false`) and `mcp.hide_poisoned_tools` (default `true`).
- Tool calls waiting for approval don't block other MCP messages.

## Limits

Only stdio transport is proxied. For remote (HTTP) MCP servers, run the server locally via its stdio entry point where possible. Poisoning detection is pattern-based; review tools from sources you don't trust.
