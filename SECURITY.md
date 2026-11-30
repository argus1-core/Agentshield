# Security Policy

Custos is a security gateway: it scrubs secrets, blocks prompt injections and enforces budgets for AI agents. We take reports about it seriously.

## Supported versions

| Version | Supported |
| :------ | :-------- |
| 5.0.x   | ✅ Security fixes |
| 4.0.x   | ⚠️ Critical fixes only — please upgrade |
| < 4.0   | ❌ Not supported |

## Audit status

Custos has **not** been independently audited. It is covered by automated tests (including a labelled prompt-injection corpus and control-plane protection tests) on Windows, macOS and Linux, but no third party has reviewed it. See [docs/limitations.md](docs/limitations.md) for the threat model and known limits. If you audit Custos, we would be glad to link your report.

## Reporting a vulnerability

**Please do not open a public issue.** Report privately through GitHub:

1. Go to the repository's **Security** tab.
2. Click **Report a vulnerability** ([direct link](https://github.com/argus1-core/Custos/security/advisories/new)).
3. Include the Custos version, steps to reproduce, and a proof of concept if you have one.

We aim to acknowledge reports within 3 days and to ship a fix or mitigation for confirmed issues as quickly as severity requires. We'll credit you in the advisory unless you prefer to stay anonymous.

## In scope

- Secrets or PII reaching an upstream provider or the telemetry database despite redaction being enabled
- Bypasses of the prompt-injection guard that are practical and reproducible
- Ways to exceed the budget cap or rate limit, or to defeat the loop breaker
- Requests routed to an unintended provider, or provider keys exposed to clients
- Cross-site scripting or other injection in the dashboard
- Anything that lets a remote party use the gateway when it is bound to `127.0.0.1`
- Ways to make a dangerous tool call bypass the human-in-the-loop guard or the MCP firewall
- Approvals that can be decided by anyone other than the dashboard user

## Out of scope

- Heuristic misses that require unusual encodings and are already noted as limitations (the injection guard is pattern-based, not a model)
- Findings that require the gateway to be deliberately exposed on a public interface without authentication
- Vulnerabilities in upstream providers or third-party frameworks

## Deployment guidance

- Keep the default bind address `127.0.0.1`. When you expose the gateway (server, Docker, tunnel), an access token is required — keep it secret and rotate it like a password. See `docs/security.md`.
- Provider keys are read from the gateway's environment — don't commit them, and rotate any key that was ever pasted into a prompt, chat or log.
- Telemetry (`~/.custos/telemetry.db`) stores redacted prompt previews; protect it like any other log.
- The PII scrubber and injection guard reduce risk; they do not replace provider-side controls or least-privilege tool access for your agents.
