"""Runaway-loop breaker: an agent stuck repeating itself is stopped.

    pip install openai
    python examples/crewai_demo.py

Uses the plain OpenAI SDK to imitate a stuck CrewAI / LangGraph / AutoGen
agent that keeps sending the same thought. After a few identical requests
AgentShield trips the circuit (HTTP 429) and sends an alert. Re-arm it under
Governance > Reset circuit breaker.

Note: when the first call succeeds, identical repeats are answered from the
prompt cache at $0 instead — also harmless. Turn the cache off under
Governance to watch the breaker itself trip.

For a real CrewAI crew:
    from crewai import LLM
    llm = LLM(model="openai/gpt-4o-mini", base_url="http://127.0.0.1:8765/v1")
"""
import os

from openai import APIStatusError, OpenAI

client = OpenAI(base_url="http://127.0.0.1:8765/v1", api_key=os.getenv("OPENAI_API_KEY", "gateway-key"),
                default_headers={"X-AgentShield-Agent": "stuck-crew"}, max_retries=0)

thought = [{"role": "user", "content": "Thought: I should check the weather again before deciding. Action: get_weather"}]
for step in range(1, 9):
    try:
        client.chat.completions.create(model="gpt-4o-mini", messages=thought, temperature=0.7)
        print(f"step {step}: model called")
    except APIStatusError as e:
        print(f"step {step}: HTTP {e.status_code} -> {e.message}")
        if e.status_code == 429:
            print("Loop stopped by AgentShield. No more money spent on this agent.")
            break
