"""
Model pricing calculator & token economics engine.

Prices are USD per 1,000,000 tokens (input, output), list prices at time of
release. They are estimates for budgeting — check your provider's invoice for
exact billing. Unknown models fall back to ``default``.
"""
from typing import Dict, Tuple

MODEL_PRICING: Dict[str, Tuple[float, float]] = {
    # OpenAI
    "gpt-5": (1.25, 10.00),
    "gpt-5-mini": (0.25, 2.00),
    "gpt-5-nano": (0.05, 0.40),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-4": (30.00, 60.00),
    "gpt-3.5-turbo": (0.50, 1.50),
    "o1": (15.00, 60.00),
    "o1-mini": (1.10, 4.40),
    "o3": (2.00, 8.00),
    "o3-mini": (1.10, 4.40),
    "o4-mini": (1.10, 4.40),
    "text-embedding-3-small": (0.02, 0.0),
    "text-embedding-3-large": (0.13, 0.0),
    # Anthropic
    "claude-opus-4": (15.00, 75.00),
    "claude-sonnet-4": (3.00, 15.00),
    "claude-haiku-4": (1.00, 5.00),
    "claude-3-7-sonnet": (3.00, 15.00),
    "claude-3-5-sonnet": (3.00, 15.00),
    "claude-3-5-haiku": (0.80, 4.00),
    "claude-3-opus": (15.00, 75.00),
    "claude-3-haiku": (0.25, 1.25),
    # Google
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-pro": (1.25, 5.00),
    "gemini-1.5-flash": (0.075, 0.30),
    # DeepSeek / Mistral / xAI
    "deepseek-chat": (0.27, 1.10),
    "deepseek-reasoner": (0.55, 2.19),
    "mistral-large": (2.00, 6.00),
    "mistral-small": (0.20, 0.60),
    "codestral": (0.30, 0.90),
    "grok-3": (3.00, 15.00),
    "grok-3-mini": (0.30, 0.50),
    # Open models on hosted inference (Groq / Together / Fireworks typical)
    "llama-3.3-70b": (0.59, 0.79),
    "llama-3.1-70b": (0.59, 0.79),
    "llama-3.1-8b": (0.05, 0.08),
    "qwen": (0.20, 0.60),
    # Default fallback
    "default": (1.00, 2.00),
}

LOCAL_PROVIDERS = {"ollama", "lmstudio", "vllm"}


def normalize_model_name(model_name: str) -> str:
    """Map a model id (possibly dated or provider-prefixed) to a pricing key.

    The longest matching key wins, so ``gpt-4o-mini-2024-07-18`` maps to
    ``gpt-4o-mini`` rather than ``gpt-4o``.
    """
    name = (model_name or "").lower().strip()
    if "/" in name:
        name = name.split("/")[-1]
    best = "default"
    for key in MODEL_PRICING:
        if key != "default" and key in name and len(key) > len(best if best != "default" else ""):
            best = key
    return best


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int, provider: str = "") -> Tuple[float, float, float]:
    """Returns (input_cost_usd, output_cost_usd, total_cost_usd). Local providers are free."""
    if provider in LOCAL_PROVIDERS:
        return 0.0, 0.0, 0.0
    in_rate, out_rate = MODEL_PRICING[normalize_model_name(model)]
    in_cost = (prompt_tokens / 1_000_000.0) * in_rate
    out_cost = (completion_tokens / 1_000_000.0) * out_rate
    return round(in_cost, 6), round(out_cost, 6), round(in_cost + out_cost, 6)
