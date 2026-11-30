# Providers, failover & air-gap mode

## Provider routing

Prefix the model name with a provider; the key comes from the gateway's environment.

| Prefix | Provider | Key variable |
| :--- | :--- | :--- |
| `openai/` | OpenAI | `OPENAI_API_KEY` |
| `anthropic/` | Anthropic (OpenAI-compatible) | `ANTHROPIC_API_KEY` |
| `gemini/` | Google Gemini | `GEMINI_API_KEY` |
| `groq/` | Groq | `GROQ_API_KEY` |
| `mistral/` | Mistral | `MISTRAL_API_KEY` |
| `deepseek/` | DeepSeek | `DEEPSEEK_API_KEY` |
| `openrouter/` | OpenRouter | `OPENROUTER_API_KEY` |
| `together/` | Together AI | `TOGETHER_API_KEY` |
| `fireworks/` | Fireworks AI | `FIREWORKS_API_KEY` |
| `xai/` | xAI | `XAI_API_KEY` |
| `perplexity/` | Perplexity | `PERPLEXITY_API_KEY` |
| `cerebras/` | Cerebras | `CEREBRAS_API_KEY` |
| `ollama/` `lmstudio/` `vllm/` | Local servers | — |

Unprefixed models go to `--upstream` (default OpenAI) with the client's own `Authorization` header. Override a base URL with `AGENTSHIELD_<NAME>_URL` (e.g. `AGENTSHIELD_OLLAMA_URL=http://gpu-box:11434/v1`). `agentshield providers` shows which keys are set.

## Smart failover

When a Chat Completions / completions request gets **408, 409, 425, 429, 500, 502, 503, 504 or 529** — or the connection fails — AgentShield retries the same request on the next provider in the chain (**Governance → Smart failover**, default `groq/llama-3.3-70b-versatile`, `gemini/gemini-2.5-flash`, `deepseek/deepseek-chat`).

- Only providers with a configured key (or local servers) are tried.
- A provider that failed is skipped for the cool-down (30 s) — later requests go straight to a healthy one.
- Streams fail over before the first byte.
- Response headers: `X-AgentShield-Provider`, `X-AgentShield-Failover: openai->groq`; telemetry flag `FAILOVER:<provider>`; optional alert.
- The Responses API and Anthropic Messages are not failed over across providers (their formats differ).

Answers from a fallback model differ from the primary's. Pick fallbacks with similar quality, or disable failover for workloads that must use one model.

## Air-gap mode

**Governance → Air-gap mode** guarantees nothing leaves the machine:

- every OpenAI-style request (chat, completions, embeddings, responses) goes to the configured local model (default `ollama/llama3.2`) — or is refused with 503 if no local model is configured;
- Anthropic traffic is refused unless `AGENTSHIELD_ANTHROPIC_NATIVE_URL` points at a local server;
- failover and outgoing alerts are disabled;
- the top bar shows **AIR-GAP**.

The dashboard loads fonts and charting libraries from public CDNs; in a fully disconnected network it still works, without the 3D scene and charts.
