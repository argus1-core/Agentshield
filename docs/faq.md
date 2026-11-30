# FAQ & troubleshooting

**Does my data leave my machine?**
Only the (redacted) request to the model provider you choose. No AgentShield servers, no telemetry. With [air-gap mode](providers-failover-offline.md#air-gap-mode) nothing leaves at all.

**The dashboard shows an old version.**
Another copy is running on the port, or `agentshield` points at an old install. Check `http://127.0.0.1:8765/health` (`version`), stop the old process, reinstall (`pip install -e .` in this repo or `pip install -U agentshield-gateway`), then refresh with Ctrl+F5.

**`pip install agentshield` installs something else.**
That PyPI name belongs to a different project. AgentShield is published as **`agentshield-gateway`**.

**Port 8765 is busy.**
`agentshield app` picks the next free port and prints it; `agentshield start --port 8790`.

**Windows: "Windows protected your PC".**
The executable isn't code-signed. Click *More info → Run anyway*.

**My agent hangs when a tool call needs approval.**
That's the human-in-the-loop guard holding the response. Approve/reject in the dashboard. Make sure the client's HTTP timeout is longer than *Wait for decision*.

**Requests return 401 `agentshield_unauthorized`.**
An access token is active and the gateway is exposed. Send `X-AgentShield-Token` or use the token as your API key ([security](security.md)).

**Requests return 403 from `/api`.**
Cross-origin or non-localhost request to the control plane — open the dashboard from the gateway's own URL.

**Requests return 429.**
`agentshield_circuit_breaker`: budget, rate limit or loop — reset under Governance. `agentshield_wallet_exhausted`: that agent's daily wallet is used up.

**Failover doesn't happen.**
Fallback providers need their key set where the gateway runs (`agentshield providers`). Responses API and Anthropic Messages don't fail over across providers.

**The semantic cache misses obvious paraphrases.**
The built-in embedder matches rephrasings, not deep paraphrases. Install `agentshield-gateway[semantic]`. Names and numbers must match exactly by design.

**Ollama inside Docker isn't reachable.**
Use `AGENTSHIELD_OLLAMA_URL=http://host.docker.internal:11434/v1` (see `docker-compose.yml`).

**Where are my logs?**
`~/.agentshield/` — see [configuration](configuration.md#files-in-agentshield).
