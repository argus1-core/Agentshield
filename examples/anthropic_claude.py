"""Anthropic SDK through AgentShield's native /v1/messages endpoint.

    pip install anthropic
    python examples/anthropic_claude.py

Claude Code works the same way: ANTHROPIC_BASE_URL=http://127.0.0.1:8765 claude
"""
import os

from anthropic import Anthropic

client = Anthropic(base_url="http://127.0.0.1:8765", api_key=os.getenv("ANTHROPIC_API_KEY", "gateway-key"),
                   default_headers={"X-AgentShield-Agent": "claude-demo"})

with client.messages.stream(
    model="claude-sonnet-4-5",
    max_tokens=200,
    messages=[{"role": "user", "content": "Explain prompt injection to a new engineer in three bullet points."}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
print("\n\nStreamed through AgentShield: PII scrubbed, injection-checked, costed and recorded.")
