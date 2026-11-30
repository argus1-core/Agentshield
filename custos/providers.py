"""
Multi-provider routing (v3).

Any OpenAI-compatible request can be routed to a different provider by
prefixing the model name, e.g. ``groq/llama-3.3-70b-versatile`` or
``ollama/qwen2.5``. Unprefixed models go to the configured default upstream.

Credentials are resolved per provider:
  * prefixed provider  -> provider env key first, client's Authorization header as fallback
  * default upstream   -> client's Authorization header first, OPENAI_API_KEY as fallback
Base URLs can be overridden with ``CUSTOS_<NAME>_URL`` (legacy ``AGENTSHIELD_<NAME>_URL`` also works).
"""
import os
from dataclasses import dataclass

from custos.compat import env
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    base_url: str
    key_env: Optional[str] = None
    local: bool = False

    @property
    def url(self) -> str:
        return (env(f"{self.name.upper()}_URL") or self.base_url).rstrip("/")

    @property
    def api_key(self) -> Optional[str]:
        return os.getenv(self.key_env) if self.key_env else None

    @property
    def configured(self) -> bool:
        return self.local or bool(self.api_key)


PROVIDERS: Dict[str, Provider] = {p.name: p for p in [
    Provider("openai", "OpenAI", "https://api.openai.com/v1", "OPENAI_API_KEY"),
    Provider("anthropic", "Anthropic (OpenAI-compatible)", "https://api.anthropic.com/v1", "ANTHROPIC_API_KEY"),
    Provider("gemini", "Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    Provider("groq", "Groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    Provider("mistral", "Mistral AI", "https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    Provider("deepseek", "DeepSeek", "https://api.deepseek.com/v1", "DEEPSEEK_API_KEY"),
    Provider("openrouter", "OpenRouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    Provider("together", "Together AI", "https://api.together.xyz/v1", "TOGETHER_API_KEY"),
    Provider("fireworks", "Fireworks AI", "https://api.fireworks.ai/inference/v1", "FIREWORKS_API_KEY"),
    Provider("xai", "xAI Grok", "https://api.x.ai/v1", "XAI_API_KEY"),
    Provider("perplexity", "Perplexity", "https://api.perplexity.ai", "PERPLEXITY_API_KEY"),
    Provider("cerebras", "Cerebras", "https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
    Provider("ollama", "Ollama (local)", "http://127.0.0.1:11434/v1", None, local=True),
    Provider("lmstudio", "LM Studio (local)", "http://127.0.0.1:1234/v1", None, local=True),
    Provider("vllm", "vLLM (local)", "http://127.0.0.1:8000/v1", None, local=True),
]}

ANTHROPIC_NATIVE_URL = "https://api.anthropic.com"


@dataclass
class Route:
    provider: str
    base_url: str
    model: str
    authorization: str


def resolve_route(model: str, default_upstream: str, client_auth: str = "") -> Route:
    """Pick upstream provider, upstream model name and Authorization header for a request."""
    model = model or ""
    if "/" in model:
        prefix, rest = model.split("/", 1)
        prov = PROVIDERS.get(prefix.lower())
        if prov and rest:
            key = prov.api_key
            auth = f"Bearer {key}" if key else client_auth
            return Route(prov.name, prov.url, rest, auth)

    auth = client_auth
    if not auth and os.getenv("OPENAI_API_KEY"):
        auth = f"Bearer {os.getenv('OPENAI_API_KEY')}"
    return Route(provider_for_url(default_upstream), default_upstream.rstrip("/"), model, auth)


def provider_for_url(url: str) -> str:
    u = (url or "").rstrip("/")
    for p in PROVIDERS.values():
        if p.base_url.rstrip("/") == u or p.url == u:
            return p.name
    return "custom"


def provider_status() -> List[Dict[str, object]]:
    return [
        {
            "name": p.name,
            "label": p.label,
            "base_url": p.url,
            "key_env": p.key_env,
            "local": p.local,
            "configured": p.configured,
            "prefix": f"{p.name}/",
        }
        for p in PROVIDERS.values()
    ]
