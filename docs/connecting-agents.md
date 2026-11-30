# Connecting agents

AgentShield speaks three APIs, so almost any agent connects by changing one URL.

| Client speaks | Point it at | Endpoints |
| :--- | :--- | :--- |
| OpenAI Chat Completions | `http://127.0.0.1:8765/v1` | `/v1/chat/completions`, `/v1/completions`, `/v1/embeddings`, `/v1/models` |
| OpenAI Responses (Agents SDK, Codex) | `http://127.0.0.1:8765/v1` | `/v1/responses` (+ retrieve/delete passthrough) |
| Anthropic Messages (Claude Code, Claude Agent SDK) | `http://127.0.0.1:8765` | `/v1/messages`, `/v1/messages/count_tokens` |

Streaming, tool calls and multimodal content work on all of them.

## Recipes for 50 tools

The dashboard's **Integration hub** (Connect section) has copy-paste setup for agent frameworks (CrewAI, LangChain, LangGraph, AutoGen, AG2, OpenAI Agents SDK, LlamaIndex, PydanticAI, Semantic Kernel, Haystack, DSPy, smolagents, Agno, CAMEL, MetaGPT, Browser Use, Mastra…), SDKs in 8 languages, coding agents and the MCP firewall (Claude Code, Codex CLI, Cline, Roo Code, Continue, Aider, OpenHands, Goose, Zed, Cursor) and apps (Open WebUI, n8n, Flowise, Langflow, Dify, LibreChat, AnythingLLM). From a terminal:

```bash
agentshield integrations              # list
agentshield integrations langgraph    # print the snippet
```

Zero-code option for most OpenAI-based tools: `export OPENAI_BASE_URL=http://127.0.0.1:8765/v1`.

## Name your agents

Agents are recognised from their headers (Claude Code, LangChain, Cline, OpenAI SDK…). For clear wallets, alerts and recordings, name them:

```python
OpenAI(base_url="http://127.0.0.1:8765/v1", default_headers={"X-AgentShield-Agent": "research-bot"})
```

Group a multi-step run into one recorder session with `X-AgentShield-Session: <id>` (otherwise sessions are detected automatically).

## Docker and other machines

Tools running in Docker reach the host gateway at `http://host.docker.internal:8765/v1`. Cursor calls custom endpoints from its own servers, so it needs a tunnel and an [access token](security.md#remote-access).

## Find running agents

**Auto-connect agents** (Connect section) scans processes and local AI ports (Ollama 11434, LM Studio 1234, vLLM 8000, LiteLLM 4000, Jan 1337, GPT4All 4891) and lists what it finds.
