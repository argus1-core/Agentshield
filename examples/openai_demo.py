"""Basic call through Custos with the official OpenAI SDK.

    pip install openai
    python examples/openai_demo.py
"""
import os

from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("CUSTOS_URL", "http://127.0.0.1:8765/v1"),
    api_key=os.getenv("OPENAI_API_KEY", "set-OPENAI_API_KEY-on-the-gateway"),
    # Name your agent so wallets, alerts and the flight recorder can tell agents apart.
    default_headers={"X-Custos-Agent": "demo-assistant", "X-Custos-Session": "openai-demo"},
)

raw = client.chat.completions.with_raw_response.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "In one sentence: why should AI agents ask before deleting data? "
                                          "My email is jane@example.com"}],   # redacted before it leaves your machine
)
reply = raw.parse()
print(reply.choices[0].message.content)
print("cache:", raw.headers.get("x-custos-cache"), "| cost $", raw.headers.get("x-custos-cost-usd"))

# Same question again -> served from the local cache at $0
again = client.chat.completions.with_raw_response.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "In one sentence: why should AI agents ask before deleting data? "
                                          "My email is jane@example.com"}],
)
print("second call cache:", again.headers.get("x-custos-cache"))
print("Open http://127.0.0.1:8765/dashboard#recorder to replay this session.")
