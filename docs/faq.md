# FAQ & troubleshooting

**Has Custos been security-audited?**
Not independently. See [limitations](limitations.md#1-security-audit-status) for what is tested and how to report findings.

**Will it stop every prompt injection?**
No. The pattern guard catches known phrasing (35/35 on our corpus) but misses translated or novel attacks. Human approval, canary tokens and the MCP firewall cover what it misses — see [limitations](limitations.md#3-prompt-injection-no-filter-catches-everything).

**It blocked something legitimate.**
Switch the injection guard to monitor mode (`CUSTOS_INJECTION_MODE=monitor`), or set the tool policy to *allow* / narrow its pattern. See [false positives](limitations.md#4-false-positives).

**Is it ready for production?**
Roll out in monitor mode first and read the [production checklist](limitations.md#5-production-readiness). It is a single instance without high availability.

**How do I know a download is genuine without code signing?**
Check `SHA256SUMS.txt` and run `gh attestation verify <file> --repo argus1-core/Custos`.

**Does my data leave my machine?**
Only the (redacted) request to the model provider you choose. No Custos servers, no telemetry. With [air-gap mode](providers-failover-offline.md#air-gap-mode) nothing leaves at all.

**The dashboard shows an old version.**
Another copy is running on the port, or `custos` points at an old install. Check `http://127.0.0.1:8765/health` (`version`), stop the old process, reinstall (`pip install -e .` in this repo or `pip install -U custos-ai`), then refresh with Ctrl+F5.

**`pip install custos` installs something else.**
That PyPI name belongs to a different project. Custos is published as **`custos-ai`**.

**Port 8765 is busy.**
`custos app` picks the next free port and prints it; `custos start --port 8790`.

**Windows: "Windows protected your PC".**
The executable isn't code-signed. Click *More info → Run anyway*.

**My agent hangs when a tool call needs approval.**
That's the human-in-the-loop guard holding the response. Approve/reject in the dashboard. Make sure the client's HTTP timeout is longer than *Wait for decision*.

**Requests return 401 `custos_unauthorized`.**
An access token is active and the gateway is exposed. Send `X-Custos-Token` or use the token as your API key ([security](security.md)).

**Requests return 403 from `/api`.**
Cross-origin or non-localhost request to the control plane — open the dashboard from the gateway's own URL.

**Requests return 429.**
`custos_circuit_breaker`: budget, rate limit or loop — reset under Governance. `custos_wallet_exhausted`: that agent's daily wallet is used up.

**Failover doesn't happen.**
Fallback providers need their key set where the gateway runs (`custos providers`). Responses API and Anthropic Messages don't fail over across providers.

**The semantic cache misses obvious paraphrases.**
The built-in embedder matches rephrasings, not deep paraphrases. Install `custos-ai[semantic]`. Names and numbers must match exactly by design.

**Ollama inside Docker isn't reachable.**
Use `CUSTOS_OLLAMA_URL=http://host.docker.internal:11434/v1` (see `docker-compose.yml`).

**Where are my logs?**
`~/.custos/` — see [configuration](configuration.md#files-in-custos).
