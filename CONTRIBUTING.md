# Contributing to Custos 🛡️

Thanks for helping make AI agents safer and cheaper to run. Custos 3.0 is a small, readable codebase — most contributions touch one module and one test file.

## Quick setup

```bash
git clone https://github.com/argus1-core/Custos.git
cd Custos

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

pytest -v                          # 68 tests, no API keys needed
custos start --port 8765      # dashboard at http://127.0.0.1:8765/dashboard
```

The gateway tests run against a mocked upstream (`httpx.MockTransport`), so you never need a real provider key to develop or test.

## Project map

| Path | What lives there |
| :--- | :--- |
| `custos/proxy/server.py` | FastAPI gateway: `/v1/chat/completions`, `/v1/messages`, `/v1/embeddings`, `/v1/completions`, dashboard APIs |
| `custos/proxy/messages.py` | Text extraction & redaction across content shapes, SSE usage tracker |
| `custos/providers.py` | Provider registry and model-prefix routing |
| `custos/integrations.py` | The 50-entry integration catalog, agent fingerprinting, process scanner |
| `custos/security/` | PII / secret scrubber and prompt-injection guard |
| `custos/firewall/` | Budget & loop circuit breaker, telemetry, pricing table |
| `custos/cache/engine.py` | SQLite prompt cache |
| `custos/cache/semantic.py` | Semantic cache, embedders, entity guard |
| `custos/guard/` | Tool policies and human-in-the-loop approvals |
| `custos/mcp/firewall.py` | MCP stdio firewall |
| `custos/recorder.py` | Agent flight recorder |
| `custos/alerts.py`, `canary.py`, `failover.py`, `settings.py` | Alerts, canary tokens, failover, runtime settings |
| `custos/reports/` | PDF audit report |
| `custos/proxy/control.py` | Dashboard / control-plane APIs |
| `custos/proxy/access.py` | Access token, virtual keys, cross-origin protection |
| `docs/` | User documentation |
| `custos/ui/dashboard.html` | Single-file 3D dashboard (Three.js, Chart.js) |
| `custos/cli.py` | `start`, `stats`, `providers`, `integrations`, `demo` |
| `tests/` | Unit and end-to-end gateway tests |

## Common contributions

### Add an integration
Append one entry to `INTEGRATIONS` in `custos/integrations.py`:

```python
_i("my-framework", "My Framework", "frameworks", "python", '''
from my_framework import Agent
agent = Agent(base_url="{gateway}", api_key="your-api-key")
''', "One sentence on what gets protected."),
```

Use `{gateway}` for the OpenAI-style base URL (`…/v1`), `{origin}` for Anthropic-style clients and `{port}` for Docker setups. Test the snippet against the real library before opening the PR — the catalog is only useful if every recipe works. It appears automatically in the dashboard, `/api/integrations` and `custos integrations`.

To have traffic attributed to your framework, add a `User-Agent` hint to `_UA_HINTS` and, for the scanner, a command-line hint to `CMDLINE_HINTS`.

### Add a provider
Add a `Provider(...)` to `PROVIDERS` in `custos/providers.py` with its OpenAI-compatible base URL and key variable. Add a routing test in `tests/test_v3.py`.

### Update pricing
Edit `MODEL_PRICING` in `custos/firewall/cost.py` (USD per 1M tokens, input/output) and link the provider's pricing page in the PR. Lookups use the longest matching key, so add specific names (`gpt-4.1-mini`) alongside families (`gpt-4.1`).

### Improve detection
New PII patterns go in `custos/security/pii.py` (specific formats before generic ones); injection patterns in `custos/security/injection.py`. Include a test with a true positive **and** a realistic false-positive case.

## Pull request checklist

- [ ] `pytest -v` passes
- [ ] New behavior has a test
- [ ] No real API keys, tokens or personal data in code, tests or screenshots
- [ ] User-facing changes are noted in `CHANGELOG.md`
- [ ] README updated if you changed CLI flags, endpoints or env vars

Branch naming: `feature/…`, `fix/…`, `docs/…`. Keep PRs focused — one feature or fix per PR.

## Where help is most welcome

- Automatic provider fallback on rate limits and outages
- OpenAI Responses API (`/v1/responses`) support
- Semantic cache using local embeddings
- More injection heuristics with low false-positive rates
- Verifying integration recipes against the latest framework releases
- Single-binary packaging

## Reporting security issues

Please don't open public issues for vulnerabilities — see [SECURITY.md](SECURITY.md).

By contributing you agree that your contributions are licensed under the [Apache 2.0 License](LICENSE).
