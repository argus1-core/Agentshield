"""
AgentShield High-Performance FastAPI Reverse Proxy.
Drop-in replacement for OpenAI / Anthropic / Local LLM endpoints.
"""
import time
import json
import hashlib
from typing import Dict, Any, Optional
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pathlib import Path

from agentshield.config import ShieldConfig
from agentshield.cache.engine import PromptCache
from agentshield.security.pii import scrubber
from agentshield.security.injection import injection_guard
from agentshield.firewall.circuit import CircuitBreaker
from agentshield.firewall.cost import calculate_cost

def create_app(config: Optional[ShieldConfig] = None) -> FastAPI:
    cfg = config or ShieldConfig.from_env()
    app = FastAPI(title="AgentShield Gateway", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Initialize components
    cache = PromptCache(db_path=cfg.cache_db_path, ttl_seconds=cfg.cache_ttl_seconds)
    circuit = CircuitBreaker(
        max_budget_usd=cfg.max_budget_usd,
        max_identical_prompts=cfg.max_identical_prompts,
        max_requests_per_minute=cfg.max_requests_per_minute,
        telemetry_db=cfg.telemetry_db_path
    )
    
    # Pre-load dashboard template
    ui_path = Path(__file__).parent.parent / "ui" / "dashboard.html"

    @app.get("/health")
    async def health():
        return {
            "status": "healthy",
            "proxy": "AgentShield",
            "version": "0.1.0",
            "circuit_tripped": circuit.is_tripped,
            "upstream": cfg.upstream_url
        }

    @app.get("/api/stats")
    async def get_stats():
        cache_stats = cache.get_stats()
        telemetry_stats = circuit.get_summary_metrics()
        return {
            "cache": cache_stats,
            "telemetry": telemetry_stats,
            "config": {
                "budget_max_usd": cfg.max_budget_usd,
                "upstream_url": cfg.upstream_url,
                "pii_enabled": cfg.enable_pii_redaction,
                "injection_guard_enabled": cfg.enable_injection_guard,
                "cache_enabled": cfg.enable_cache
            }
        }

    @app.post("/api/circuit/reset")
    async def reset_circuit():
        circuit.reset()
        return {"status": "ok", "message": "Circuit breaker reset successfully"}

    @app.post("/api/cache/clear")
    async def clear_cache():
        cache.clear()
        return {"status": "ok", "message": "Prompt cache purged"}

    @app.get("/dashboard", response_class=HTMLResponse)
    async def serve_dashboard():
        if ui_path.exists():
            return HTMLResponse(content=ui_path.read_text(encoding="utf-8"))
        return HTMLResponse("<h2>AgentShield Dashboard Loading Error: dashboard.html missing.</h2>")

    @app.get("/v1/models")
    async def list_models(request: Request):
        # Forward or return standard list
        headers = {k: v for k, v in request.headers.items() if k.lower() in ("authorization", "content-type")}
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                resp = await client.get(f"{cfg.upstream_url}/models", headers=headers)
                return JSONResponse(status_code=resp.status_code, content=resp.json())
            except Exception:
                return {
                    "object": "list",
                    "data": [
                        {"id": "gpt-4o", "object": "model", "owned_by": "system"},
                        {"id": "gpt-4o-mini", "object": "model", "owned_by": "system"},
                        {"id": "claude-3-5-sonnet", "object": "model", "owned_by": "system"}
                    ]
                }

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request):
        start_time = time.time()
        body_bytes = await request.body()
        try:
            body = json.loads(body_bytes.decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON payload")

        model = body.get("model", "gpt-4o")
        messages = body.get("messages", [])
        temperature = float(body.get("temperature", 1.0))
        is_stream = bool(body.get("stream", False))
        
        # Flatten prompt text for analysis
        full_prompt_text = " ".join([str(m.get("content", "")) for m in messages])
        prompt_hash = hashlib.sha256(full_prompt_text.encode("utf-8")).hexdigest()
        security_flags = []

        # 1. PII Redaction / Audit
        if cfg.enable_pii_redaction:
            pii_findings = scrubber.scan(full_prompt_text)
            if pii_findings:
                security_flags.append(f"PII_DETECTED:{len(pii_findings)}")
                # Redact messages content in place
                for m in messages:
                    if isinstance(m.get("content"), str):
                        clean_text, count = scrubber.redact(m["content"])
                        m["content"] = clean_text
                body["messages"] = messages

        # 2. Prompt Injection Guard
        if cfg.enable_injection_guard:
            inj_result = injection_guard.scan(full_prompt_text)
            if inj_result:
                threat_tag = f"INJECTION:{inj_result['threat_type']}"
                security_flags.append(threat_tag)
                if cfg.block_on_injection:
                    circuit.record_request_end(
                        model=model,
                        prompt_preview=full_prompt_text[:120],
                        response_preview="BLOCKED: Malicious prompt injection detected",
                        prompt_tokens=0,
                        completion_tokens=0,
                        cost_usd=0.0,
                        latency_ms=(time.time() - start_time) * 1000,
                        is_cached=False,
                        security_flags=security_flags,
                        status="403 Forbidden"
                    )
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": {
                                "message": f"AgentShield Security Violation: Malicious prompt injection detected ({inj_result['threat_type']}). Request blocked.",
                                "type": "agentshield_security_block",
                                "threat": inj_result
                            }
                        }
                    )

        # 3. Cache Check (for non-streaming)
        if cfg.enable_cache and not is_stream:
            cached_resp = cache.get(model, messages, temperature)
            if cached_resp:
                latency_ms = (time.time() - start_time) * 1000
                p_tok = cached_resp.get("usage", {}).get("prompt_tokens", 50)
                c_tok = cached_resp.get("usage", {}).get("completion_tokens", 50)
                _, _, saved_usd = calculate_cost(model, p_tok, c_tok)
                
                circuit.record_request_end(
                    model=model,
                    prompt_preview=full_prompt_text[:120],
                    response_preview="[CACHE HIT] " + str(cached_resp.get("choices", [{}])[0].get("message", {}).get("content", ""))[:100],
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    cost_usd=0.0,
                    latency_ms=latency_ms,
                    is_cached=True,
                    security_flags=security_flags,
                    status="200 Cached"
                )
                headers = {
                    "X-AgentShield-Cache": "HIT",
                    "X-AgentShield-Saved-USD": str(saved_usd),
                    "Content-Type": "application/json"
                }
                return JSONResponse(content=cached_resp, headers=headers)

        # 4. Pre-flight Circuit Breaker & Loop Detection
        circuit.record_request_start(prompt_hash)
        is_safe, trip_err = circuit.check_pre_flight(prompt_hash)
        if not is_safe:
            circuit.record_request_end(
                model=model,
                prompt_preview=full_prompt_text[:120],
                response_preview=f"BLOCKED: {trip_err}",
                prompt_tokens=0,
                completion_tokens=0,
                cost_usd=0.0,
                latency_ms=(time.time() - start_time) * 1000,
                is_cached=False,
                security_flags=security_flags,
                status="429 Circuit Open"
            )
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "message": trip_err,
                        "type": "agentshield_circuit_breaker",
                        "status": "tripped"
                    }
                }
            )

        # 5. Forward to Upstream Provider
        auth_header = request.headers.get("authorization", "")
        fwd_headers = {
            "Content-Type": "application/json",
            "Authorization": auth_header
        }
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                upstream_resp = await client.post(
                    f"{cfg.upstream_url}/chat/completions",
                    headers=fwd_headers,
                    json=body
                )
                latency_ms = (time.time() - start_time) * 1000
                
                if upstream_resp.status_code != 200:
                    circuit.record_request_end(
                        model=model,
                        prompt_preview=full_prompt_text[:120],
                        response_preview=upstream_resp.text[:120],
                        prompt_tokens=0,
                        completion_tokens=0,
                        cost_usd=0.0,
                        latency_ms=latency_ms,
                        is_cached=False,
                        security_flags=security_flags,
                        status=f"{upstream_resp.status_code} Upstream Error"
                    )
                    return Response(
                        content=upstream_resp.content,
                        status_code=upstream_resp.status_code,
                        headers=dict(upstream_resp.headers)
                    )

                resp_data = upstream_resp.json()
                usage = resp_data.get("usage", {})
                p_tok = usage.get("prompt_tokens", len(full_prompt_text) // 4)
                c_tok = usage.get("completion_tokens", 50)
                _, _, call_cost = calculate_cost(model, p_tok, c_tok)

                # Store in cache
                if cfg.enable_cache and not is_stream:
                    cache.set(
                        model=model,
                        messages=messages,
                        response_data=resp_data,
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        cost_saved_usd=call_cost,
                        temperature=temperature
                    )

                response_content = str(resp_data.get("choices", [{}])[0].get("message", {}).get("content", ""))
                circuit.record_request_end(
                    model=model,
                    prompt_preview=full_prompt_text[:120],
                    response_preview=response_content[:120],
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    cost_usd=call_cost,
                    latency_ms=latency_ms,
                    is_cached=False,
                    security_flags=security_flags,
                    status="200 OK"
                )

                resp_headers = dict(upstream_resp.headers)
                resp_headers["X-AgentShield-Cost-USD"] = str(call_cost)
                resp_headers["X-AgentShield-Cache"] = "MISS"

                return JSONResponse(content=resp_data, headers=resp_headers)

            except Exception as e:
                latency_ms = (time.time() - start_time) * 1000
                circuit.record_request_end(
                    model=model,
                    prompt_preview=full_prompt_text[:120],
                    response_preview=f"Exception: {str(e)}",
                    prompt_tokens=0,
                    completion_tokens=0,
                    cost_usd=0.0,
                    latency_ms=latency_ms,
                    is_cached=False,
                    security_flags=security_flags,
                    status="502 Gateway Error"
                )
                return JSONResponse(
                    status_code=502,
                    content={"error": {"message": f"AgentShield Upstream Gateway Error: {str(e)}"}}
                )

    return app
