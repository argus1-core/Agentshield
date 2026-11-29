"""
AgentShield Multi-Agent Protection Example.
Demonstrates circuit breaking and runaway loop prevention in multi-agent frameworks (CrewAI, LangGraph, AutoGen).
"""
import os
import requests

PROXY_URL = "http://127.0.0.1:8765/v1/chat/completions"

print("🛡️ Simulating an autonomous agent trapped in an infinite thought-action loop...")

payload = {
    "model": "gpt-4o-mini",
    "messages": [
        {"role": "system", "content": "You are an autonomous research agent."},
        {"role": "user", "content": "Check stock price of ACME corp recursively"}
    ]
}

# Simulate multiple fast repetitive calls
for i in range(1, 6):
    print(f"\n[Iteration #{i}] Agent sending query...")
    resp = requests.post(
        PROXY_URL,
        json=payload,
        headers={"Authorization": "Bearer sk-test-key"}
    )
    
    if resp.status_code == 200:
        print(f" -> Response Status: 200 OK (Cache: {resp.headers.get('X-AgentShield-Cache', 'MISS')})")
    elif resp.status_code == 429:
        print(" -> [CIRCUIT BREAKER TRIPPED!]:", resp.json())
        print("✓ AgentShield successfully stopped runaway loop before draining API wallet!")
        break
    else:
        print(f" -> Status: {resp.status_code}", resp.text[:100])
