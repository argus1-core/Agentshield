# Flight recorder

The black box for agents. Every call through the gateway is stored as a **step**:

- what the agent was told (redacted messages — secrets never stored),
- what the model thought (reasoning / thinking, when the provider returns it),
- what it answered and which tools it called,
- the guard verdict (HITL decision, failover, canary), flags, status, tokens, cost and latency.

## Sessions

Steps are grouped into sessions — one agent run. AgentShield uses `X-AgentShield-Session` when the client sends it, otherwise a fingerprint of agent + system prompt + first user message (agents resend the conversation each turn, so a run stays together).

## Replay

In **Recorder**, pick a session and scrub the timeline (or press play). Each tick is coloured: cyan = normal, violet = tool call, red = blocked or error. For each step the panel shows only the messages that were new since the previous step.

**Replay step** re-sends that exact request through the full gateway pipeline — optionally on another model (e.g. compare `gpt-4o` with `groq/llama-3.3-70b-versatile`). Replays use the gateway's provider keys and are added to the same session.

## Storage

`~/.agentshield/recorder.db` (SQLite). Large fields are capped at ~120 KB per step. Clear with `DELETE /api/sessions`. The recorder stores redacted content only — but treat the file like any log containing prompts.
