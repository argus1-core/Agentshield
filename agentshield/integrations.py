"""
Integration catalog & agent fingerprinting (v3).

One source of truth for:
  * the dashboard Integration Hub (served at /api/integrations)
  * the ``agentshield integrations`` CLI command
  * attributing intercepted traffic to the agent / framework that sent it
  * the local process scanner used by /api/auto-connect

Snippet placeholders:
  {gateway} -> OpenAI-compatible base URL, e.g. http://127.0.0.1:8765/v1
  {origin}  -> server origin without /v1 (Anthropic-style clients), e.g. http://127.0.0.1:8765
"""
import re
from typing import Dict, List, Mapping, Optional, Tuple

CATEGORIES = [
    ("frameworks", "Agent frameworks"),
    ("sdks", "SDKs & languages"),
    ("coding", "Coding agents & IDEs"),
    ("apps", "No-code & chat apps"),
]


def _i(id, name, category, lang, code, desc, note=""):
    return {"id": id, "name": name, "category": category, "lang": lang, "code": code.strip("\n"), "desc": desc, "note": note}


INTEGRATIONS: List[Dict[str, str]] = [
    # ------------------------------------------------------------------ frameworks
    _i("crewai", "CrewAI", "frameworks", "python", '''
from crewai import Agent, LLM

llm = LLM(
    model="openai/gpt-4o",
    base_url="{gateway}",
    api_key="your-api-key",
)

researcher = Agent(role="Researcher", goal="Find facts", backstory="Analyst", llm=llm)
''', "Every agent thought, tool call and task handoff in your crew goes through the gateway."),
    _i("langchain", "LangChain", "frameworks", "python", '''
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o",
    base_url="{gateway}",
    api_key="your-api-key",
)
''', "Chains, agents and retrievers are cached and guarded automatically."),
    _i("langgraph", "LangGraph", "frameworks", "python", '''
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

llm = ChatOpenAI(model="gpt-4o", base_url="{gateway}", api_key="your-api-key")
agent = create_react_agent(llm, tools=[])
agent.invoke({"messages": [("user", "Hello!")]})
''', "Runaway graph cycles trip the loop breaker before they drain your budget."),
    _i("autogen", "AutoGen (0.4+)", "frameworks", "python", '''
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient

client = OpenAIChatCompletionClient(
    model="gpt-4o",
    base_url="{gateway}",
    api_key="your-api-key",
)
agent = AssistantAgent("assistant", model_client=client)
''', "Ping-pong between AutoGen agents is cut off by the circuit breaker."),
    _i("ag2", "AG2 (classic AutoGen)", "frameworks", "python", '''
config_list = [{
    "model": "gpt-4o",
    "base_url": "{gateway}",
    "api_key": "your-api-key",
}]

# assistant = AssistantAgent("assistant", llm_config={"config_list": config_list})
''', "Works with ConversableAgent, AssistantAgent and GroupChat."),
    _i("openai-agents", "OpenAI Agents SDK", "frameworks", "python", '''
from openai import AsyncOpenAI
from agents import Agent, Runner, set_default_openai_client, set_tracing_disabled

# The gateway speaks the Responses API, so tool calls get human-in-the-loop review.
set_default_openai_client(AsyncOpenAI(base_url="{gateway}", api_key="your-api-key"))
set_tracing_disabled(True)

agent = Agent(name="Assistant", instructions="Be helpful.")
print(Runner.run_sync(agent, "Hello!").final_output)
''', "Responses API traffic is redacted, injection-checked, recorded and its tool calls reviewed."),
    _i("llamaindex", "LlamaIndex", "frameworks", "python", '''
from llama_index.core import Settings
from llama_index.llms.openai import OpenAI

Settings.llm = OpenAI(
    model="gpt-4o",
    api_base="{gateway}",
    api_key="your-api-key",
)
''', "Query engines, agents and workflows inherit the gateway through Settings.llm."),
    _i("pydantic-ai", "PydanticAI", "frameworks", "python", '''
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.providers.openai import OpenAIProvider

model = OpenAIModel(
    "gpt-4o",
    provider=OpenAIProvider(base_url="{gateway}", api_key="your-api-key"),
)
agent = Agent(model, system_prompt="Be concise.")
''', "Typed agents keep their validation; the gateway adds cost and safety controls."),
    _i("semantic-kernel", "Semantic Kernel (Python)", "frameworks", "python", '''
from openai import AsyncOpenAI
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion

kernel = Kernel()
kernel.add_service(OpenAIChatCompletion(
    ai_model_id="gpt-4o",
    async_client=AsyncOpenAI(base_url="{gateway}", api_key="your-api-key"),
))
''', "Plugins, planners and agents in the kernel all route through AgentShield."),
    _i("haystack", "Haystack", "frameworks", "python", '''
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.utils import Secret

generator = OpenAIChatGenerator(
    model="gpt-4o",
    api_base_url="{gateway}",
    api_key=Secret.from_env_var("OPENAI_API_KEY"),
)
''', "RAG pipelines get prompt caching for repeated retrieval questions."),
    _i("dspy", "DSPy", "frameworks", "python", '''
import dspy

lm = dspy.LM("openai/gpt-4o", api_base="{gateway}", api_key="your-api-key")
dspy.configure(lm=lm)
''', "Optimizer runs repeat prompts heavily — the cache makes them far cheaper."),
    _i("smolagents", "smolagents", "frameworks", "python", '''
from smolagents import CodeAgent, OpenAIServerModel

model = OpenAIServerModel(
    model_id="gpt-4o",
    api_base="{gateway}",
    api_key="your-api-key",
)
agent = CodeAgent(tools=[], model=model)
''', "Hugging Face code agents are guarded against injected tool output."),
    _i("agno", "Agno (Phidata)", "frameworks", "python", '''
from agno.agent import Agent
from agno.models.openai.like import OpenAILike

agent = Agent(model=OpenAILike(
    id="gpt-4o",
    base_url="{gateway}",
    api_key="your-api-key",
))
''', "Agno agents and teams route through the gateway with one model change."),
    _i("camel", "CAMEL-AI", "frameworks", "python", '''
from camel.models import ModelFactory
from camel.types import ModelPlatformType

model = ModelFactory.create(
    model_platform=ModelPlatformType.OPENAI_COMPATIBLE_MODEL,
    model_type="gpt-4o",
    url="{gateway}",
    api_key="your-api-key",
)
''', "Role-playing societies of agents stay within your budget cap."),
    _i("metagpt", "MetaGPT", "frameworks", "yaml", '''
# ~/.metagpt/config2.yaml
llm:
  api_type: "openai"
  model: "gpt-4o"
  base_url: "{gateway}"
  api_key: "your-api-key"
''', "Software-company simulations log every role's spend in the dashboard."),
    _i("browser-use", "Browser Use", "frameworks", "python", '''
from browser_use import Agent, ChatOpenAI

llm = ChatOpenAI(model="gpt-4o", base_url="{gateway}", api_key="your-api-key")
agent = Agent(task="Find the latest AI news", llm=llm)
''', "Web pages are untrusted input — the injection guard checks every new turn."),
    _i("mastra", "Mastra", "frameworks", "ts", '''
import { createOpenAI } from "@ai-sdk/openai";
import { Agent } from "@mastra/core/agent";

const openai = createOpenAI({ baseURL: "{gateway}", apiKey: process.env.OPENAI_API_KEY });

export const assistant = new Agent({
  name: "assistant",
  instructions: "Be helpful.",
  model: openai.chat("gpt-4o"),   // .chat() = Chat Completions API
});
''', "TypeScript agents and workflows, routed via the AI SDK provider."),
    _i("langchainjs", "LangChain.js", "frameworks", "ts", '''
import { ChatOpenAI } from "@langchain/openai";

const llm = new ChatOpenAI({
  model: "gpt-4o",
  configuration: { baseURL: "{gateway}" },
});
''', "Works for LangGraph.js too — pass the same model instance."),
    _i("claude-agent-sdk", "Claude Agent SDK", "frameworks", "bash", '''
# The Claude Agent SDK runs on Claude Code — point it at the gateway:
export ANTHROPIC_BASE_URL="{origin}"
export ANTHROPIC_API_KEY="your-anthropic-key"

python my_agent.py      # uses claude_agent_sdk.query(...)
''', "Anthropic Messages traffic is inspected on /v1/messages, including streaming."),

    # ------------------------------------------------------------------ SDKs
    _i("python", "OpenAI Python SDK", "sdks", "python", '''
from openai import OpenAI

client = OpenAI(base_url="{gateway}", api_key="your-api-key")

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello!"}],
)
''', "Drop-in: change base_url. Streaming and tool calls are supported."),
    _i("nodejs", "OpenAI Node / TypeScript", "sdks", "ts", '''
import OpenAI from "openai";

const openai = new OpenAI({ baseURL: "{gateway}", apiKey: process.env.OPENAI_API_KEY });

const completion = await openai.chat.completions.create({
  model: "gpt-4o",
  messages: [{ role: "user", content: "Hello!" }],
});
''', "Works in Next.js, Express, Fastify, NestJS, Bun and Deno."),
    _i("vercel-ai", "Vercel AI SDK", "sdks", "ts", '''
import { createOpenAI } from "@ai-sdk/openai";
import { generateText } from "ai";

const openai = createOpenAI({ baseURL: "{gateway}", apiKey: process.env.OPENAI_API_KEY });

const { text } = await generateText({
  model: openai.chat("gpt-4o"),
  prompt: "Hello!",
});
''', "streamText works too — the gateway streams Server-Sent Events end to end."),
    _i("anthropic-python", "Anthropic Python SDK", "sdks", "python", '''
from anthropic import Anthropic

client = Anthropic(base_url="{origin}", api_key="your-anthropic-key")

message = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello!"}],
)
''', "Native Messages API on /v1/messages — PII scrubbing, injection guard and cost tracking."),
    _i("anthropic-ts", "Anthropic TypeScript SDK", "sdks", "ts", '''
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic({ baseURL: "{origin}" });

const msg = await client.messages.create({
  model: "claude-sonnet-4-5",
  max_tokens: 1024,
  messages: [{ role: "user", content: "Hello!" }],
});
''', "Same native Messages endpoint, streaming included."),
    _i("litellm", "LiteLLM", "sdks", "python", '''
import litellm

response = litellm.completion(
    model="openai/gpt-4o",
    api_base="{gateway}",
    api_key="your-api-key",
    messages=[{"role": "user", "content": "Hello!"}],
)
''', "Use LiteLLM's interface with AgentShield's cache and guards underneath."),
    _i("multi-provider", "Any provider (v3 routing)", "sdks", "python", '''
from openai import OpenAI

client = OpenAI(base_url="{gateway}", api_key="unused-if-env-key-set")

# Prefix the model with a provider — keys come from env (GROQ_API_KEY, ...)
for model in ["groq/llama-3.3-70b-versatile",
              "deepseek/deepseek-chat",
              "gemini/gemini-2.5-flash",
              "ollama/qwen2.5"]:
    r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": "Hi"}])
''', "One client, 15 providers. Run `agentshield providers` to see which keys are set."),
    _i("env", "Environment variables", "sdks", "bash", '''
# Most OpenAI-compatible tools read these automatically
export OPENAI_BASE_URL="{gateway}"
export OPENAI_API_BASE="{gateway}"     # older libraries

# PowerShell
$env:OPENAI_BASE_URL = "{gateway}"
''', "The zero-code option: any tool using the default OpenAI client is routed."),
    _i("curl", "cURL / REST", "sdks", "bash", '''
curl {gateway}/chat/completions \\
  -H "Content-Type: application/json" \\
  -H "Authorization: Bearer $OPENAI_API_KEY" \\
  -d '{"model": "gpt-4o", "messages": [{"role": "user", "content": "Hello!"}]}'
''', "Any HTTP client works — the gateway speaks the OpenAI REST format."),
    _i("go", "Go (go-openai)", "sdks", "go", '''
config := openai.DefaultConfig(os.Getenv("OPENAI_API_KEY"))
config.BaseURL = "{gateway}"
client := openai.NewClientWithConfig(config)

resp, err := client.CreateChatCompletion(ctx, openai.ChatCompletionRequest{
    Model:    "gpt-4o",
    Messages: []openai.ChatCompletionMessage{{Role: "user", Content: "Hello!"}},
})
''', "github.com/sashabaranov/go-openai"),
    _i("rust", "Rust (async-openai)", "sdks", "rust", '''
use async_openai::{config::OpenAIConfig, Client};

let config = OpenAIConfig::new().with_api_base("{gateway}");
let client = Client::with_config(config);
''', "Works with any request type async-openai supports for chat completions."),
    _i("java", "Java (Spring AI)", "sdks", "yaml", '''
# application.yml
spring:
  ai:
    openai:
      base-url: {origin}
      api-key: ${OPENAI_API_KEY}
      chat:
        options:
          model: gpt-4o
''', "Spring AI appends /v1/chat/completions to base-url."),
    _i("dotnet", ".NET (OpenAI / Semantic Kernel)", "sdks", "csharp", '''
using OpenAI;
using System.ClientModel;

var client = new OpenAIClient(
    new ApiKeyCredential(Environment.GetEnvironmentVariable("OPENAI_API_KEY")!),
    new OpenAIClientOptions { Endpoint = new Uri("{gateway}") });

var chat = client.GetChatClient("gpt-4o");
''', "Pass the same client to Semantic Kernel or Microsoft.Extensions.AI."),

    # ------------------------------------------------------------------ coding agents
    _i("claude-code", "Claude Code", "coding", "bash", '''
# macOS / Linux
export ANTHROPIC_BASE_URL="{origin}"
claude

# Windows PowerShell
$env:ANTHROPIC_BASE_URL = "{origin}"
claude
''', "Every Claude Code request — including streaming — is inspected and costed."),
    _i("codex-cli", "OpenAI Codex CLI", "coding", "toml", '''
# ~/.codex/config.toml
model = "gpt-4o"
model_provider = "agentshield"

[model_providers.agentshield]
name = "AgentShield"
base_url = "{gateway}"
env_key = "OPENAI_API_KEY"
wire_api = "chat"
''', "Codex uses the Chat Completions wire API through the gateway."),
    _i("cline", "Cline", "coding", "text", '''
Cline settings → API Provider: "OpenAI Compatible"
  Base URL : {gateway}
  API Key  : your-api-key
  Model ID : gpt-4o        (or groq/llama-3.3-70b-versatile, ollama/qwen2.5 ...)
''', "Autonomous coding loops are the #1 source of runaway spend — the breaker stops them."),
    _i("roo-code", "Roo Code", "coding", "text", '''
Roo Code settings → API Provider: "OpenAI Compatible"
  Base URL : {gateway}
  API Key  : your-api-key
  Model    : gpt-4o
''', "Same setup as Cline; each mode's traffic shows up in the stream."),
    _i("continue", "Continue", "coding", "yaml", '''
# ~/.continue/config.yaml
models:
  - name: GPT-4o via AgentShield
    provider: openai
    model: gpt-4o
    apiBase: {gateway}
    apiKey: your-api-key
''', "Chat, edit and autocomplete in VS Code or JetBrains — repeated completions hit the cache."),
    _i("aider", "Aider", "coding", "bash", '''
aider --openai-api-base {gateway} --model openai/gpt-4o

# or via environment
export OPENAI_API_BASE="{gateway}"
aider --model openai/gpt-4o
''', "Pair-programming sessions get budget caps and secret scrubbing."),
    _i("openhands", "OpenHands", "coding", "text", '''
OpenHands → Settings → LLM → Advanced
  Custom Model : openai/gpt-4o
  Base URL     : http://host.docker.internal:{port}/v1
  API Key      : your-api-key

(OpenHands runs in Docker, so use host.docker.internal instead of 127.0.0.1)
''', "Long autonomous runs stay inside the budget you set under Governance."),
    _i("goose", "Goose", "coding", "bash", '''
export OPENAI_HOST="{origin}"
export OPENAI_API_KEY="your-api-key"
goose configure        # choose the OpenAI provider, model gpt-4o
''', "Block's open-source agent routes its OpenAI provider through the gateway."),
    _i("zed", "Zed", "coding", "json", '''
// ~/.config/zed/settings.json
{
  "language_models": {
    "openai": { "api_url": "{gateway}" }
  }
}
''', "Zed's assistant panel and inline assist go through AgentShield."),
    _i("mcp-firewall", "MCP firewall (any MCP server)", "coding", "json", '''
// claude_desktop_config.json, Cursor mcp.json, Cline MCP settings ...
{
  "mcpServers": {
    "filesystem": {
      "command": "agentshield",
      "args": ["mcp-proxy", "--name", "filesystem", "--gateway", "{origin}", "--",
               "npx", "-y", "@modelcontextprotocol/server-filesystem", "/path/to/project"]
    }
  }
}
''', "Hides poisoned tools, applies your tool policies with human approval, scrubs tool output."),
    _i("cursor", "Cursor", "coding", "text", '''
Cursor → Settings → Models → OpenAI API Key
  1. Enable "Override OpenAI Base URL"
  2. Base URL: https://<your-tunnel>/v1

Note: Cursor sends custom-key requests from its own servers, so 127.0.0.1
is not reachable. Expose the gateway with a tunnel (e.g. cloudflared or ngrok).
''', "Works through a tunnel; local-only tools like Continue or Cline need no tunnel."),

    # ------------------------------------------------------------------ apps
    _i("open-webui", "Open WebUI", "apps", "bash", '''
docker run -d -p 3000:8080 \\
  -e OPENAI_API_BASE_URL=http://host.docker.internal:{port}/v1 \\
  -e OPENAI_API_KEY=your-api-key \\
  ghcr.io/open-webui/open-webui:main
''', "Or set it under Admin Settings → Connections → OpenAI API."),
    _i("n8n", "n8n", "apps", "text", '''
n8n → Credentials → OpenAI
  API Key  : your-api-key
  Base URL : {gateway}
            (Docker: http://host.docker.internal:{port}/v1)
''', "AI Agent and OpenAI nodes in your workflows use the gateway."),
    _i("flowise", "Flowise", "apps", "text", '''
ChatOpenAI node → Additional Parameters
  BasePath : {gateway}
''', "Chatflows and agentflows built visually are cached and guarded."),
    _i("langflow", "Langflow", "apps", "text", '''
OpenAI model component → Advanced
  OpenAI API Base : {gateway}
''', "Visual agent graphs route through AgentShield."),
    _i("dify", "Dify", "apps", "text", '''
Settings → Model Providers → "OpenAI-API-compatible" → Add model
  Model name       : gpt-4o
  API endpoint URL : {gateway}
''', "Dify apps and agents use the gateway as a model provider."),
    _i("librechat", "LibreChat", "apps", "yaml", '''
# librechat.yaml
endpoints:
  custom:
    - name: "AgentShield"
      apiKey: "${OPENAI_API_KEY}"
      baseURL: "{gateway}"
      models:
        default: ["gpt-4o", "groq/llama-3.3-70b-versatile"]
''', "Expose every routed provider to LibreChat users from one endpoint."),
    _i("anythingllm", "AnythingLLM", "apps", "text", '''
Settings → LLM Preference → "Generic OpenAI"
  Base URL   : {gateway}
  Model      : gpt-4o
  API Key    : your-api-key
''', "Workspace chats and agents are routed through the gateway."),
]


def render(item: Dict[str, str], gateway: str) -> Dict[str, str]:
    """Return a copy of an integration with placeholders filled in."""
    origin = gateway[:-3] if gateway.endswith("/v1") else gateway
    port = origin.rsplit(":", 1)[-1] if origin.count(":") >= 2 else "8765"
    out = dict(item)
    for k in ("code", "desc", "note"):
        out[k] = out[k].replace("{gateway}", gateway).replace("{origin}", origin).replace("{port}", port)
    return out


def catalog(gateway: str) -> Dict[str, object]:
    return {
        "categories": [{"id": c, "label": l} for c, l in CATEGORIES],
        "integrations": [render(i, gateway) for i in INTEGRATIONS],
    }


# ---------------------------------------------------------------------- fingerprinting

# (needle in lowercase header value, display name) — checked in order.
_TITLE_HINTS: List[Tuple[str, str]] = [
    ("roo", "Roo Code"), ("cline", "Cline"), ("kilo", "Kilo Code"), ("continue", "Continue"),
    ("aider", "Aider"), ("openhands", "OpenHands"), ("librechat", "LibreChat"),
]
_UA_HINTS: List[Tuple[str, str]] = [
    ("claude-cli", "Claude Code"), ("claude-code", "Claude Code"),
    ("crewai", "CrewAI"), ("langchain", "LangChain"), ("langgraph", "LangGraph"),
    ("autogen", "AutoGen"), ("llama-index", "LlamaIndex"), ("llamaindex", "LlamaIndex"),
    ("litellm", "LiteLLM"), ("semantic-kernel", "Semantic Kernel"), ("haystack", "Haystack"),
    ("pydantic-ai", "PydanticAI"), ("dspy", "DSPy"), ("agents/python", "OpenAI Agents SDK"),
    ("ai-sdk", "Vercel AI SDK"), ("mastra", "Mastra"),
    ("zed/", "Zed"), ("continue", "Continue"), ("cursor", "Cursor"),
    ("n8n", "n8n"), ("flowise", "Flowise"), ("langflow", "Langflow"), ("dify", "Dify"),
    ("open-webui", "Open WebUI"), ("anythingllm", "AnythingLLM"),
    ("anthropic/python", "Anthropic Python SDK"), ("anthropic/js", "Anthropic TS SDK"),
    ("asyncopenai/python", "OpenAI Python SDK"), ("openai/python", "OpenAI Python SDK"),
    ("openai/js", "OpenAI Node SDK"), ("go-http-client", "Go client"), ("okhttp", "Java client"),
    ("reqwest", "Rust client"), ("curl/", "cURL"), ("python-requests", "Python requests"),
    ("python-httpx", "Python httpx"), ("node-fetch", "Node fetch"), ("node", "Node.js"),
]


def detect_agent(headers: Mapping[str, str]) -> str:
    """Best-effort guess of which agent/framework sent a request."""
    h = {k.lower(): v for k, v in headers.items()}
    explicit = h.get("x-agentshield-agent", "").strip()
    if explicit:
        return explicit[:60]
    title = (h.get("x-title", "") + " " + h.get("http-referer", "")).lower()
    for needle, name in _TITLE_HINTS:
        if needle in title:
            return name
    ua = h.get("user-agent", "").lower()
    for needle, name in _UA_HINTS:
        if needle in ua:
            return name
    return "Unknown client"


# ---------------------------------------------------------------------- process scanner

# Executable name (lowercase, without .exe) -> (display name, type)
PROCESS_APPS: Dict[str, Tuple[str, str]] = {
    "cursor": ("Cursor", "AI IDE"),
    "windsurf": ("Windsurf", "AI IDE"),
    "zed": ("Zed", "AI IDE"),
    "ollama": ("Ollama", "Local LLM server"),
    "ollama_llama_server": ("Ollama", "Local LLM server"),
    "lm studio": ("LM Studio", "Local model runner"),
    "lmstudio": ("LM Studio", "Local model runner"),
    "jan": ("Jan", "Local model runner"),
    "gpt4all": ("GPT4All", "Local model runner"),
    "anythingllm": ("AnythingLLM", "AI app"),
    "msty": ("Msty", "AI app"),
    "claude": ("Claude Desktop / Claude Code", "AI agent"),
    "goose": ("Goose", "Coding agent"),
    "aider": ("Aider", "Coding agent"),
    "codex": ("OpenAI Codex CLI", "Coding agent"),
    "llama-server": ("llama.cpp server", "Local LLM server"),
}

# Substring of a python/node command line -> display name
CMDLINE_HINTS: List[Tuple[str, str]] = [
    ("crewai", "CrewAI"), ("autogen", "AutoGen"), ("langgraph", "LangGraph"), ("langchain", "LangChain"),
    ("llama_index", "LlamaIndex"), ("llamaindex", "LlamaIndex"), ("semantic_kernel", "Semantic Kernel"),
    ("haystack", "Haystack"), ("dspy", "DSPy"), ("pydantic_ai", "PydanticAI"), ("smolagents", "smolagents"),
    ("agno", "Agno"), ("phidata", "Phidata"), ("camel", "CAMEL-AI"), ("metagpt", "MetaGPT"),
    ("browser_use", "Browser Use"), ("openhands", "OpenHands"), ("aider", "Aider"), ("letta", "Letta"),
    ("vllm", "vLLM"), ("litellm", "LiteLLM"), ("open_webui", "Open WebUI"), ("open-webui", "Open WebUI"),
    ("langflow", "Langflow"), ("flowise", "Flowise"), ("n8n", "n8n"), ("mastra", "Mastra"),
    ("@anthropic-ai/claude-code", "Claude Code"), ("claude-code", "Claude Code"), ("@openai/codex", "OpenAI Codex CLI"),
    ("claude_agent_sdk", "Claude Agent SDK"), ("openai-agents", "OpenAI Agents SDK"),
]

AI_PORTS: Dict[int, str] = {
    11434: "Ollama server",
    1234: "LM Studio API",
    8000: "vLLM / FastChat API",
    4000: "LiteLLM proxy",
    1337: "Jan API",
    4891: "GPT4All API",
    5000: "Local gateway",
}


def match_process(name: str, cmdline: str) -> Optional[Tuple[str, str]]:
    """Map a running process to a known AI app/agent, or None."""
    n = (name or "").lower()
    if n.endswith(".exe"):
        n = n[:-4]
    c = (cmdline or "").lower()
    if "agentshield" in c:
        return None
    if n in PROCESS_APPS:
        return PROCESS_APPS[n]
    if any(rt in n for rt in ("python", "node", "bun", "deno")) or n == "uv":
        for needle, label in CMDLINE_HINTS:
            if re.search(r"(?<![a-z])" + re.escape(needle) + r"(?![a-z])", c):
                return label, "Agent process"
    return None
