# Limitations, threat model & production readiness

Custos reduces risk; it does not remove it. This page says plainly what Custos does **not** do, what has and has not been verified, and how to roll it out safely. Read it before relying on Custos for anything important.

---

## 1. Security audit status

**Custos has not had an independent security audit.** No third party has reviewed the code or tested the guards. Treat it as you would any young open-source security tool.

What *has* been done:

| Check | Where |
| :--- | :--- |
| 161 automated tests on Windows, macOS and Linux (Python 3.10 and 3.12) on every push | `tests/`, `.github/workflows/ci.yml` |
| Labelled attack / benign corpus with regression tests — a lost detection or a new false positive fails CI | `tests/guard_corpus.py`, `tests/test_guard_corpus.py` |
| Control-plane protection tests: cross-origin requests, DNS rebinding, access token, virtual keys | `tests/test_v4.py`, `tests/test_v5.py` |
| Docker image smoke test before every publish | `.github/workflows/docker.yml` |
| Overhead benchmark | `scripts/benchmark.py` |

Want to audit Custos? Please do — report findings privately ([SECURITY.md](../SECURITY.md)). Audit reports will be linked here.

---

## 2. Threat model

**Custos helps against**

- a model being talked into a destructive or irreversible tool call (human approval, block rules);
- secrets and personal data being sent to a model provider (redaction);
- known prompt-injection and jailbreak phrasing in new turns and tool output (pattern guard, MCP firewall);
- a manipulated model leaking context it was given (canary tokens);
- poisoned MCP tool descriptions (MCP firewall);
- runaway loops and overspending (budget, wallets, loop breaker);
- provider outages (failover);
- other web pages in your browser driving the dashboard API (origin checks, DNS-rebinding protection).

**Custos does not protect against**

- **agents that don't go through it** — a tool, script or SDK call that talks to the provider directly bypasses every guard;
- **actions an agent takes without asking a model** (hard-coded steps, cron jobs, tools invoked by code);
- **a compromised machine** — anyone who can read `~/.custos`, change its files or run code as your user can disable or bypass Custos;
- **a malicious or compromised model provider** — Custos sees responses but cannot verify them;
- **anyone with the dashboard or the access token** — they can approve actions and change settings; protect the token like a password;
- **attacks the guards don't recognise** (see below).

---

## 3. Prompt injection: no filter catches everything

The injection guard matches known patterns after normalising the text (Unicode NFKC, invisible and bidi characters removed, whitespace collapsed, leetspeak folded, base64 decoded). On our labelled corpus:

| Set | Result |
| :--- | :--- |
| 35 attacks (direct, role-play, extraction, delimiters, exfiltration, indirect, obfuscated) | 35 detected |
| 30 benign prompts chosen to look suspicious | 0 flagged |
| 4 documented hard attacks (translated, role-play game, social engineering, acrostic) | **0 detected** |

The corpus was written by the same people who wrote the patterns, so these numbers **overstate real-world detection**. Paraphrased, translated, multi-step or novel injections will get through. Run `python scripts/eval_guard.py` to reproduce, and add the misses you find to `tests/guard_corpus.py`.

That is why Custos does not rely on recognising the attack:

1. **Human approval** stops the *consequence* — a destructive tool call — no matter how the model was manipulated.
2. **Canary tokens** detect leaks even when the injection itself was invisible.
3. **Tool policies and least privilege**: give agents only the tools they need; set dangerous ones to *ask* or *block*.
4. **The MCP firewall** inspects tool output, where most indirect injections arrive.

---

## 4. False positives

Pattern guards and policies will sometimes stop legitimate work.

| Where | Example | What to do |
| :--- | :--- | :--- |
| Injection guard | Security training text that quotes "ignore all previous instructions" | Use **monitor mode** (detect, log and alert, but let it through): Governance → *When an injection is detected*, `--injection-mode monitor` or `CUSTOS_INJECTION_MODE=monitor` |
| Tool policies | `rm -rf ./node_modules` asks for approval | Approve it, narrow the policy pattern, or set the rule to *allow* (Control → Tool policies) |
| PII scrubber | A 16-digit order number looks like a card number; an email address the model needs | Turn PII redaction off for that deployment, or keep such data out of prompts |
| Semantic cache | A rephrased question gets an earlier answer that doesn't fit | The cache is **off by default**, only matches inside identical context and requires names/numbers to match; leave it off where answers must be fresh |
| Loop breaker | A legitimate polling agent repeats the same prompt | Raise the limit or vary the prompt; the exact cache answers identical prompts at $0 first |

Every block is visible in the stream, recorder and audit report, so false positives can be found and tuned.

---

## 5. Production readiness

Custos is tested with unit and integration tests against a mocked provider, and has been run manually against real clients. It has **not** been load-tested at scale or proven in long-running production deployments.

**Measured overhead** (`scripts/benchmark.py`, in-process, mocked provider, Windows laptop): about **2 ms p50 / 3 ms p95** per request for the full pipeline. Provider latency (hundreds of ms) dominates.

**Design limits to know**

- **Single instance.** No clustering or high availability. If Custos stops, agents pointed at it stop too.
- **Some state is in memory** and is lost on restart: pending approvals (those requests fail), the current session spend and loop history, alert de-duplication. Telemetry, recordings, caches, settings and wallets (daily spend is recomputed from telemetry) are on disk.
- **Held requests**: human approval keeps the HTTP request open; clients need a timeout longer than the approval window.
- **SQLite** storage on the local disk (WAL mode). Back up `~/.custos` if you need the history; don't put it on a network share.
- **Prices** used for budgets are list-price estimates — your invoice is the truth.

**Suggested rollout**

1. Run Custos in front of a test agent with the injection guard in **monitor mode** and tool policies on **ask**.
2. Watch the stream and recorder for a week: note false positives and misses, tune policies.
3. Switch the injection guard to **block**, keep risky tools on **ask**, set budgets and wallets.
4. Enable alerts, export a first audit report, back up `~/.custos`.
5. Keep agents' direct provider access closed (only the gateway holds the keys — use [virtual keys](security.md#virtual-keys)) so nothing bypasses Custos.

---

## 6. Desktop builds are not code-signed

The Windows and macOS apps are **not code-signed or notarized** yet (that needs paid certificates). Windows SmartScreen and macOS Gatekeeper will warn on first launch.

To trust a download without signing:

- **Checksums** — every release has `SHA256SUMS.txt`:
  `certutil -hashfile Custos-Windows-x64.zip SHA256` (Windows) or `shasum -a 256 Custos-macOS-arm64.zip` (macOS/Linux).
- **Build provenance** — every release file has a signed GitHub attestation proving it was built by this repository's release workflow:
  `gh attestation verify Custos-Windows-x64.zip --repo argus1-core/Custos`
- **Avoid binaries entirely** — `pip install custos-ai`, Docker, or build the app yourself (`pyinstaller packaging/custos.spec`).

Code signing will be added when certificates are available; the release workflow is ready for it.
