"""One client, many providers. Keys live on the gateway, not in this script.

    # where the gateway runs:
    export GROQ_API_KEY=... GEMINI_API_KEY=...      # whichever you have
    custos start

    python examples/multi_provider.py
"""
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key="unused-keys-are-on-the-gateway")

for model in ["groq/llama-3.3-70b-versatile", "gemini/gemini-2.5-flash", "deepseek/deepseek-chat", "ollama/llama3.2"]:
    try:
        raw = client.chat.completions.with_raw_response.create(
            model=model, messages=[{"role": "user", "content": "Say hi in five words."}], max_tokens=30)
        r = raw.parse()
        via = raw.headers.get("x-custos-provider")
        failover = raw.headers.get("x-custos-failover")
        print(f"{model:32s} -> {r.choices[0].message.content!r}  (provider: {via}{', failover ' + failover if failover else ''})")
    except Exception as e:  # missing key, local server not running, ...
        print(f"{model:32s} -> skipped: {e.__class__.__name__}")

print("\nIf a provider is down (429/5xx), Custos retries the next one in Governance > Smart failover.")
