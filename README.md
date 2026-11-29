<div align="center">

# 🛡️ AgentShield 2.0 (Enterprise Edition)

### The Ultra-Fast, Local-First AI Agent Gateway, Cost Optimizer & Observability Firewall

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0.0_Enterprise-cyan.svg)](pyproject.toml)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-brightgreen.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Tests-Passing-success.svg)](tests/)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-ff69b4.svg)](CONTRIBUTING.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-Powered-009688.svg)](https://fastapi.tiangolo.com)

**Save up to 80% on LLM API bills, stop runaway agent loops, redact PII, and block prompt injections locally — with zero code changes.**

[Features](#-key-features) • [Quickstart](#-quickstart-in-30-seconds) • [Architecture](#-architecture) • [Benchmarks](#-comparison) • [Dashboard](#-embedded-dashboard)

---

</div>

## 💥 The Problem Every AI Engineer Faces

If you have built agents with **CrewAI, AutoGen, LangGraph, or raw LLM loops**, you have experienced this nightmare:
1. **The \$500 Surprise Invoice**: An autonomous agent gets caught in a recursive thought loop while you grab lunch, firing hundreds of repetitive GPT-4 calls.
2. **Data Leakage & Compliance Violations**: Sensitive API keys, customer emails, or private database connections get accidentally dumped into system prompts sent to third-party model providers.
3. **SaaS Observability Lock-in**: Cloud logging platforms (LangSmith, Arize, Braintrust) require proprietary SDKs, transmit your private prompts to third-party servers, and cost hundreds of dollars a month.

## 🛡️ The Solution: AgentShield

**AgentShield** is a single-binary / single-command local proxy that sits between your code and your LLM provider. 

```
                                      ┌─────────────────────────────────────┐
                                      │        AgentShield Gateway          │
┌──────────────┐                      │  ┌───────────────────────────────┐  │      ┌──────────────────┐
│  Your Agent  │  http://127.0.0.1:8765 │  │ 1. PII & Secret Redactor      │  │      │   OpenAI /       │
│   (CrewAI /  ├─────────────────────►│  │ 2. Prompt Injection Guard     ├──┼─────►│   Anthropic /    │
│  LangGraph / │                      │  │ 3. Sub-2ms SQLite Cache       │  │      │   Local LLM      │
│  OpenAI SDK) │◄─────────────────────┤  │ 4. Runaway Loop Breaker       │  │      │   Providers      │
└──────────────┘  Instant <2ms Cache   │  │ 5. Local Cyberpunk Dashboard  │  │      └──────────────────┘
                                      │  └───────────────────────────────┘  │
                                      └─────────────────────────────────────┘
```

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| **⚡ Sub-2ms Prompt Cache** | SQLite-powered exact & normalized prompt caching. Cuts development bills by up to **80%** and serves identical prompts in under 2ms. |
| **🛑 Runaway Loop Circuit Breaker** | Automatically detects when an agent is stuck in an infinite cycle and kills the loop before burning your wallet. |
| **🔒 Zero-Data Leakage PII Scrubber** | Real-time heuristic scanning that redacts API keys (`sk-...`, `ghp_...`), AWS tokens, credit cards, and emails before requests leave your computer. |
| **🚨 Prompt Injection Firewall** | Blocks jailbreak attempts, `ignore previous instructions`, and system prompt extraction attacks with HTTP 403. |
| **📊 Cyberpunk Web UI Dashboard** | Built-in real-time dark-mode dashboard at `http://127.0.0.1:8765/dashboard` with live request feeds and cost counters. |
| **🔌 Zero SDK Lock-In** | Works with **any** programming language and framework. Just change your `base_url`! |

---

## 🚀 Quickstart in 30 Seconds

### 1. Install & Launch Gateway

```bash
# Clone the repository
git clone https://github.com/argus1-core/Agentshield.git
cd Agentshield

# Install dependencies
pip install -e .

# Start the gateway
agentshield start
```

Your gateway is now active on `http://127.0.0.1:8765/v1` with the live Web Dashboard at `http://127.0.0.1:8765/dashboard`.

---

### 2. Drop into Any Existing Project

You don't need to rewrite a single line of your agent logic. Just point `base_url` to AgentShield:

#### Python (OpenAI SDK):
```python
import os
from openai import OpenAI

# Simply change the base_url!
client = OpenAI(
    base_url="http://127.0.0.1:8765/v1",
    api_key=os.environ.get("OPENAI_API_KEY")
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Analyze quarterly financial risks"}]
)
print(response.choices[0].message.content)
```

#### CrewAI / LangChain:
```python
import os
os.environ["OPENAI_API_BASE"] = "http://127.0.0.1:8765/v1"
```

#### TypeScript / Node.js:
```typescript
import OpenAI from "openai";

const openai = new OpenAI({
  baseURL: "http://127.0.0.1:8765/v1",
  apiKey: process.env.OPENAI_API_KEY,
});
```

---

## 📟 CLI Commands

```bash
# Start gateway with custom budget limit
agentshield start --budget 15.0 --port 8765

# View live savings & telemetry in your terminal
agentshield stats

# Run built-in self-contained diagnostics & verification suite
agentshield demo
```

---

## 📊 Comparison

| Feature | AgentShield (Local) | LangSmith / SaaS | Portkey |
| :--- | :---: | :---: | :---: |
| **Deployment** | **100% Local (Your Machine)** | Cloud SaaS | Cloud / Hybrid |
| **Monthly Cost** | **$0 (Free & Open-Source)** | $20 – $400 / mo | Usage-based |
| **Latency Added** | **< 1ms** | 50 – 150ms | 20 – 60ms |
| **Data Privacy** | **Zero Data Leaves Machine** | Stored on 3rd-party servers | Stored on Cloud |
| **Runaway Loop Killer** | **Built-in Circuit Breaker** | Manual Alert | Rate Limiter |
| **Prompt Injection Guard** | **Built-in & Local** | Extra Add-on | Cloud Plugin |
| **SDK Dependency** | **None (Standard HTTP)** | Proprietary SDK | Proprietary SDK |

---

## 🧪 Running the Verification Suite

```bash
pytest -v
```

Output:
```
tests/test_cache.py::test_cache_set_and_get PASSED                       [ 25%]
tests/test_circuit.py::test_circuit_breaker_loop_detection PASSED        [ 50%]
tests/test_security.py::test_pii_scrubber PASSED                         [ 75%]
tests/test_security.py::test_injection_guard PASSED                      [100%]
============================== 4 passed in 0.27s ==============================
```

---

## 🗺️ Roadmap
- [x] High-performance reverse proxy for OpenAI / Anthropic format
- [x] Sub-2ms SQLite prompt cache with automatic cost savings tracker
- [x] PII & Secret scrubber (API keys, AWS, emails, credit cards)
- [x] Prompt injection & adversarial jailbreak firewall
- [x] Runaway agent loop detector & budget circuit breaker
- [x] Embedded cyber dark-mode Web Dashboard
- [ ] Automatic multi-model fallback (e.g. switch to Groq if OpenAI rates limit)
- [ ] Semantic vector cache using local quantized embeddings
- [ ] Single-binary standalone distribution via PyInstaller

---

## 📄 License
AgentShield is open-source software licensed under the [Apache 2.0 License](LICENSE).
