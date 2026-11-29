"""
Model pricing calculator & token economics engine.
Calculates costs per 1M tokens based on standard industry pricing.
"""
from typing import Dict, Tuple

# Price per 1,000,000 tokens (input, output) in USD
MODEL_PRICING: Dict[str, Tuple[float, float]] = {
    # OpenAI
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-4": (30.00, 60.00),
    "gpt-3.5-turbo": (0.50, 1.50),
    "o1": (15.00, 60.00),
    "o1-mini": (3.00, 12.00),
    "o3-mini": (1.10, 4.40),
    # Anthropic (via OpenAI compatible layer or direct)
    "claude-3-5-sonnet": (3.00, 15.00),
    "claude-3-opus": (15.00, 75.00),
    "claude-3-haiku": (0.25, 1.25),
    # Meta Llama (Groq / Together / DeepInfra)
    "llama-3.1-70b": (0.59, 0.79),
    "llama-3.1-8b": (0.05, 0.08),
    "llama-3.3-70b": (0.59, 0.79),
    # Default fallback
    "default": (1.00, 2.00)
}

def normalize_model_name(model_name: str) -> str:
    name = (model_name or "").lower().strip()
    for key in MODEL_PRICING:
        if key != "default" and key in name:
            return key
    return "default"

def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> Tuple[float, float, float]:
    """
    Returns: (input_cost_usd, output_cost_usd, total_cost_usd)
    """
    matched_key = normalize_model_name(model)
    in_rate, out_rate = MODEL_PRICING.get(matched_key, MODEL_PRICING["default"])
    
    in_cost = (prompt_tokens / 1_000_000.0) * in_rate
    out_cost = (completion_tokens / 1_000_000.0) * out_rate
    total = in_cost + out_cost
    
    return round(in_cost, 6), round(out_cost, 6), round(total, 6)
