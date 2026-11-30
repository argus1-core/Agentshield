# Human-in-the-loop tool guard

Agents act through **tool calls** that the model emits. AgentShield inspects every tool call in the model's response *before* the agent receives it.

## How it works

1. The model answers with a tool call — OpenAI `tool_calls`, Responses `function_call` or Anthropic `tool_use`.
2. The call (tool name + argument values) is matched against your **policies**.
3. Depending on the strictest matching policy:
   - **allow** – the response passes through unchanged.
   - **ask** – the HTTP response is held. A red *Approval needed* prompt appears in the dashboard (and an alert is sent). Approve → the agent gets the tool call. Reject, or no answer before the timeout → the tool call is replaced by an assistant message saying it was rejected and must not be retried.
   - **block** – rejected immediately, no human needed.

Streaming responses that offer tools are buffered while they are reviewed (Governance → HITL *buffer streams*), so a dangerous call can never slip through mid-stream.

## Default policies

| Policy | Default | Examples |
| :--- | :--- | :--- |
| Destructive shell command | ask | `rm -rf`, `mkfs`, `dd if=`, `shutdown`, `Remove-Item -Recurse` |
| Destructive SQL | ask | `DROP TABLE`, `TRUNCATE`, `DELETE FROM x;` without `WHERE` |
| Money movement | ask | `transfer_funds`, `make_payment`, `refund`, Stripe payouts |
| Sends email or messages | ask | `send_email`, `send_sms`, `post_message`, `tweet` |
| Force-push or history rewrite | ask | `git push --force`, `git reset --hard` |
| Pipe remote script to shell | **block** | `curl … \| sh`, `Invoke-Expression` |
| Reads credentials or keys | ask | `~/.ssh`, `id_rsa`, `.aws/credentials`, `.env` |
| Opens permissions | ask | `chmod 777`, `icacls … everyone` |
| Destroys cloud resources | ask | `terraform destroy`, `kubectl delete`, `aws … delete` |

Change any policy to allow / ask / block or disable it in **Control → Tool policies**. Patterns are case-insensitive regular expressions stored in `~/.agentshield/settings.json` (`policies`). **Reset defaults** restores the list.

## Timeouts

**Wait for decision** (1–15 min) sets how long a request is held. Make sure your client's HTTP timeout is longer (the OpenAI SDK default is 10 minutes). On timeout the action is rejected — AgentShield fails closed.

## Approving from your phone

Configure [alerts](budgets-wallets-alerts.md#alerts): every approval request is pushed to Telegram/Slack/Discord with the tool, rule and exact command. Approve in the dashboard.

## What the agent sees when rejected

```
[AgentShield] The tool call `run_shell` was rejected by a human reviewer (policy: Destructive shell command).
Do not retry this action. Tell the user what you intended to do and ask how they want to proceed.
```

Response header `X-AgentShield-Tool-Review: allow | approved | rejected | expired`.

## Limits

The guard sees tool calls that pass through the gateway. Tools an agent runs without asking a model (hard-coded steps) are not covered — wrap those with the [MCP firewall](mcp-firewall.md) or your own checks.
