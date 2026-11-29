"""
Quickstart Example: Using OpenAI Python SDK with AgentShield Gateway.
Notice: Zero SDK lock-in! Only change `base_url`.
"""
import os
from openai import OpenAI

# 1. Point standard OpenAI SDK to local AgentShield proxy
client = OpenAI(
    base_url="http://127.0.0.1:8765/v1",
    api_key=os.getenv("OPENAI_API_KEY", "sk-mock-key-for-local-demo")
)

print("⚡ Sending request through AgentShield Gateway...")

try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful software engineering assistant."},
            {"role": "user", "content": "Explain the concept of zero-knowledge proofs in 2 sentences."}
        ],
        temperature=0.7
    )
    print("\n[AI Response]:")
    print(response.choices[0].message.content)
    print("\n✓ Check your AgentShield web dashboard at: http://127.0.0.1:8765/dashboard")

except Exception as e:
    print(f"\n[AgentShield Notice]: {e}")
