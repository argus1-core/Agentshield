"""
Custos gateway (v4).

OpenAI- and Anthropic-compatible reverse proxy between AI agents and model
providers. Request pipeline:

  1. offline (air-gap) routing          -> only local models when enabled
  2. PII / secret redaction             -> before anything leaves the machine
  3. prompt-injection guard (new turn)  -> 403
  4. canary reuse detection             -> 403 + alert with client IP
  5. exact cache, then semantic cache   -> served locally at $0
  6. per-agent wallet                   -> 429 for that agent only
  7. budget / rate / loop breaker       -> 429
  8. upstream call with smart failover  -> next healthy provider on 429/5xx
  9. tool-call review (HITL)            -> allow / ask a human / block
 10. canary leak detection              -> response withheld
 11. telemetry, flight recorder, alerts

Control-plane routes (dashboard APIs) live in ``custos.proxy.control``.
"""
import asyncio
import copy
import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pathlib import Path

from custos import __version__, canary
from custos.alerts import Alerter
from custos.cache.engine import PromptCache
from custos.cache.semantic import SemanticCache, context_hash
from custos.compat import env, header
from custos.config import ShieldConfig
from custos.events import EventLog
from custos.failover import RETRYABLE, HealthTracker, fallback_routes, is_local_url
from custos.firewall.circuit import CircuitBreaker
from custos.firewall.cost import calculate_cost
from custos.guard.approvals import ApprovalCenter
from custos.guard.policy import (PolicyEngine, ToolCall, anthropic_sse_text, anthropic_tool_calls, openai_sse_text,
                                      openai_tool_calls, reject_message, responses_sse_text, responses_tool_calls,
                                      rewrite_anthropic_rejected, rewrite_openai_rejected, rewrite_responses_rejected)
from custos.integrations import detect_agent
from custos.providers import ANTHROPIC_NATIVE_URL, Route, resolve_route
from custos.proxy.messages import (SSEUsageTracker, content_text, messages_text, new_turn_text,
                                        redact_messages, redact_responses_input, redact_value, responses_messages)
from custos.recorder import FlightRecorder, session_id
from custos.security.injection import injection_guard
from custos.security.pii import scrubber
from custos.settings import Settings

SSE_TEXT = {"openai": openai_sse_text, "anthropic": anthropic_sse_text, "responses": responses_sse_text}

# Upstream response headers that are safe to relay to the client.
_RELAY_PREFIXES = ("x-request-id", "request-id", "openai-", "anthropic-", "x-ratelimit-", "retry-after")


def _relay_headers(headers: httpx.Headers) -> Dict[str, str]:
    return {k: v for k, v in headers.items() if k.lower().startswith(_RELAY_PREFIXES)}


class Gateway:
    """Shared state for proxy and control-plane routes."""

    def __init__(self, cfg: ShieldConfig, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.cfg = cfg
        self.transport = transport
        self.cache = PromptCache(db_path=cfg.cache_db_path, ttl_seconds=cfg.cache_ttl_seconds)
        self.circuit = CircuitBreaker(max_budget_usd=cfg.max_budget_usd, max_identical_prompts=cfg.max_identical_prompts,
                                      max_requests_per_minute=cfg.max_requests_per_minute, telemetry_db=cfg.telemetry_db_path)
        self.settings = Settings(cfg.settings_path)
        self.events = EventLog(cfg.telemetry_db_path)
        self.recorder = FlightRecorder(cfg.recorder_db_path)
        self.semantic = SemanticCache(cfg.semantic_db_path, ttl_seconds=cfg.cache_ttl_seconds)
        self.health = HealthTracker()
        self.alerter = Alerter(lambda: self.settings.data, transport=transport)
        self.approvals = ApprovalCenter(on_decision=self._on_decision)
        self.anthropic_url = env("ANTHROPIC_NATIVE_URL", ANTHROPIC_NATIVE_URL).rstrip("/")
        self.budget_alerts_fired: set = set()

    def event(self, kind: str, title: str, message: str = "", detail: Optional[Dict[str, Any]] = None,
              alert_kind: str = "", key: str = "") -> None:
        self.events.record(kind, title, detail)
        self.alerter.emit(alert_kind or kind.split(":")[0], title, message or title, key=key, data=detail)

    def _on_decision(self, a) -> None:
        tool = a.info.get("tool", "tool")
        self.events.record(f"approval:{a.status}", f"{a.status.capitalize()} {tool} ({a.info.get('rule', '')})", a.to_dict())

    def http_client(self, stream: bool = False) -> httpx.AsyncClient:
        timeout = httpx.Timeout(connect=10.0, read=600.0 if stream else 120.0, write=60.0, pool=10.0)
        return httpx.AsyncClient(timeout=timeout, transport=self.transport)

    def check_budget_alerts(self) -> None:
        budget = self.circuit.max_budget or 0
        if budget <= 0:
            return
        ratio = self.circuit.current_session_spend / budget
        for level in (0.8, 0.95, 1.0):
            if ratio >= level and level not in self.budget_alerts_fired:
                self.budget_alerts_fired.add(level)
                left = max(budget - self.circuit.current_session_spend, 0)
                self.alerter.emit("budget", f"Budget {int(level * 100)}% used",
                                  f"Session spend ${self.circuit.current_session_spend:.4f} of ${budget:.2f}. ${left:.4f} left.",
                                  key=f"budget{level}")


def create_app(config: Optional[ShieldConfig] = None, transport: Optional[httpx.AsyncBaseTransport] = None) -> FastAPI:
    """Build the gateway. ``transport`` lets tests swap the upstream network for a mock."""
    cfg = config or ShieldConfig.from_env()
    app = FastAPI(title="Custos Gateway", version=__version__)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

    gw = Gateway(cfg, transport)
    app.state.gw = gw
    S = gw.settings
    circuit, cache, recorder = gw.circuit, gw.cache, gw.recorder

    # ------------------------------------------------------------------ helpers

    def error(status: int, message: str, kind: str, flavor: str, extra: Optional[Dict[str, Any]] = None) -> JSONResponse:
        if flavor == "anthropic":
            body: Dict[str, Any] = {"type": "error", "error": {"type": kind, "message": message}}
        else:
            body = {"error": {"message": message, "type": kind}}
        if extra:
            body["error"].update(extra)
        return JSONResponse(status_code=status, content=body)

    class Ctx:
        """Per-request bookkeeping: telemetry row + flight-recorder step."""

        def __init__(self, request: Request, endpoint: str, model: str, provider: str):
            self.start = time.time()
            self.request = request
            self.agent = detect_agent(request.headers)
            self.client_ip = request.client.host if request.client else ""
            self.endpoint = endpoint
            self.model = model
            self.provider = provider
            self.flags: List[str] = []
            self.preview = ""
            self.session = ""
            self.req_body: Dict[str, Any] = {}
            self.tool_calls: List[Dict[str, Any]] = []
            self.reasoning = ""
            self.verdict: Dict[str, Any] = {}
            self.failover = ""

        def ms(self) -> float:
            return (time.time() - self.start) * 1000

        def log(self, status: str, response_text: str = "", p_tok: int = 0, c_tok: int = 0,
                cost: float = 0.0, cached: bool = False) -> None:
            circuit.record_request_end(
                model=self.model, prompt_preview=self.preview[:200], response_preview=response_text[:200],
                prompt_tokens=p_tok, completion_tokens=c_tok, cost_usd=cost, latency_ms=self.ms(),
                is_cached=cached, security_flags=self.flags, status=status,
                agent=self.agent, provider=self.provider, endpoint=self.endpoint,
            )
            if self.session:
                recorder.record(session=self.session, agent=self.agent, endpoint=self.endpoint, model=self.model,
                                provider=self.provider, request=self.req_body, response_text=response_text,
                                reasoning=self.reasoning, tool_calls=self.tool_calls,
                                verdict={**self.verdict, **({"failover": self.failover} if self.failover else {})},
                                flags=self.flags, status=status, cost=cost, latency_ms=self.ms(),
                                prompt_tokens=p_tok, completion_tokens=c_tok)
            if cost > 0:
                gw.check_budget_alerts()

    def inspect(ctx: Ctx, messages: List[Dict[str, Any]], body: Dict[str, Any], flavor: str) -> Optional[JSONResponse]:
        """PII redaction, injection guard and canary-reuse check. Mutates ``body``. Returns a block response or None."""
        system = body.get("system") if flavor == "anthropic" else None
        if cfg.enable_pii_redaction:
            n = redact_messages(messages, scrubber.redact)
            if system:
                body["system"], k = redact_value(system, scrubber.redact)
                system = body["system"]
                n += k
            if n:
                ctx.flags.append(f"PII_DETECTED:{n}")
        body["messages"] = messages
        ctx.preview = new_turn_text(messages, system) or messages_text(messages, system)
        ctx.session = session_id(header(ctx.request.headers, "session"), ctx.agent, ctx.endpoint, messages, system)
        ctx.req_body = copy.deepcopy(body)

        fresh = new_turn_text(messages, system)
        if cfg.enable_injection_guard:
            threat = injection_guard.scan(fresh)
            if threat:
                ctx.flags.append(f"INJECTION:{threat['threat_type']}")
                if cfg.block_on_injection:
                    ctx.log("403 Forbidden", "BLOCKED: prompt injection detected")
                    gw.event("injection", f"Prompt injection blocked ({threat['threat_type']})",
                             f"Agent: {ctx.agent} · IP {ctx.client_ip}\nMatched: “{threat['matched_pattern']}”",
                             {"agent": ctx.agent, "ip": ctx.client_ip, "threat": threat}, key=ctx.agent)
                    return error(403, f"Custos blocked a prompt injection ({threat['threat_type']}).",
                                 "custos_security_block", flavor, {"threat": threat})
                else:
                    gw.event("injection", f"Prompt injection detected, not blocked ({threat['threat_type']})",
                             f"Monitor mode. Agent: {ctx.agent} · IP {ctx.client_ip}", {"agent": ctx.agent, "ip": ctx.client_ip,
                             "threat": threat, "mode": "monitor"}, key=ctx.agent + ":monitor")

        cn = S.get("canary")
        if cn.get("enabled") and canary.tripped(messages_text(messages, system), cn["token"], cn["url_id"]):
            ctx.flags.append("CANARY_REUSED")
            ctx.log("403 Canary", "BLOCKED: canary secret presented")
            gw.event("canary", "Canary secret reused", f"Someone sent the decoy secret back through the gateway.\nAgent: {ctx.agent} · IP {ctx.client_ip}",
                     {"agent": ctx.agent, "ip": ctx.client_ip, "where": "request"}, key=ctx.client_ip)
            return error(403, "Custos: request contains a revoked credential.", "custos_canary", flavor)
        return None

    def wallet_check(ctx: Ctx, flavor: str) -> Optional[JSONResponse]:
        w = S.get("wallets")
        limit = float((w.get("agents") or {}).get(ctx.agent, w.get("default_daily_usd") or 0) or 0)
        if limit <= 0:
            return None
        spent = circuit.agent_spend_today(ctx.agent)
        if spent < limit:
            return None
        ctx.flags.append("WALLET_EMPTY")
        ctx.log("429 Wallet Empty", f"BLOCKED: daily wallet ${limit:.2f} used")
        gw.event("wallet", f"{ctx.agent} hit its daily wallet", f"Spent ${spent:.4f} of ${limit:.2f} today. Only this agent is paused.",
                 {"agent": ctx.agent, "limit": limit, "spent": spent}, key=ctx.agent + time.strftime("%Y%m%d"))
        return error(429, f"Custos: daily wallet for '{ctx.agent}' (${limit:.2f}) is used up. Other agents keep running.",
                     "custos_wallet_exhausted", flavor, {"agent": ctx.agent, "limit_usd": limit, "spent_usd": round(spent, 6)})

    def preflight(ctx: Ctx, fingerprint: str, flavor: str) -> Optional[JSONResponse]:
        h = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
        was_tripped = circuit.is_tripped
        is_safe, reason = circuit.check_pre_flight(h)
        circuit.record_request_start(h)
        if not is_safe:
            ctx.log("429 Circuit Open", f"BLOCKED: {reason}")
            if not was_tripped and circuit.is_tripped:
                kind = "loop" if "loop" in (reason or "").lower() else "budget"
                gw.event(kind, "Runaway loop stopped" if kind == "loop" else "Budget cap reached",
                         f"{reason}\nAgent: {ctx.agent}. Session spend so far ${circuit.current_session_spend:.4f}. Reset under Governance.",
                         {"agent": ctx.agent, "reason": reason}, key="trip")
            return error(429, reason or "Circuit open", "custos_circuit_breaker", flavor, {"status": "tripped"})
        return None

    async def review_tools(ctx: Ctx, calls: List[ToolCall]) -> Tuple[str, Optional[Any]]:
        """Human-in-the-loop review. Returns (status, verdict); status in allow|approved|rejected|expired."""
        hitl = S.get("hitl")
        if not calls or not hitl.get("enabled", True):
            return "allow", None
        verdict = PolicyEngine(S.get("policies")).evaluate(calls)
        if verdict.action == "allow":
            return "allow", verdict
        call = verdict.call
        info = {"source": "gateway", "agent": ctx.agent, "model": ctx.model, "session": ctx.session, "tool": call.name,
                "arguments": call.arguments, "rule": verdict.rule_name, "rule_id": verdict.rule_id, "match": verdict.match,
                "calls": [c.to_dict() for c in calls], "ip": ctx.client_ip}
        ctx.verdict = {"action": verdict.action, "rule": verdict.rule_name, "tool": call.name, "match": verdict.match}
        if verdict.action == "block":
            ctx.flags.append(f"TOOL_BLOCKED:{verdict.rule_id}")
            gw.event("tool:blocked", f"Blocked {call.name} ({verdict.rule_name})", f"Agent {ctx.agent} tried: {verdict.match}",
                     info, alert_kind="approval", key=call.name)
            ctx.verdict["decision"] = "blocked"
            return "rejected", verdict
        a = gw.approvals.create(info)
        gw.alerter.emit("approval", f"Approval needed: {call.name}",
                        f"{ctx.agent} wants to run {call.name} ({verdict.rule_name}).\n“{verdict.match}”\nApprove or reject in the dashboard.",
                        key=a.id, force=False)
        status = await gw.approvals.wait(a, float(hitl.get("timeout_s", 120)))
        ctx.flags.append(f"TOOL_{status.upper()}:{verdict.rule_id}")
        ctx.verdict["decision"] = status
        return status, verdict

    def offline_route(model: str) -> Optional[Route]:
        r = resolve_route(model, cfg.upstream_url, "")
        if is_local_url(r.base_url):
            return r
        r = resolve_route(S.get("offline", "model") or "ollama/llama3.2", cfg.upstream_url, "")
        return r if is_local_url(r.base_url) else None

    def openai_headers(request: Request, authorization: str) -> Dict[str, str]:
        h = {"Content-Type": "application/json"}
        if authorization:
            h["Authorization"] = authorization
        for k in ("openai-organization", "openai-project", "http-referer", "x-title"):
            if request.headers.get(k):
                h[k] = request.headers[k]
        return h

    def route_plan(route: Route, offline: bool) -> List[Route]:
        fo = S.get("failover")
        if offline or not fo.get("enabled", True):
            return [route]
        fallbacks = fallback_routes(route, fo.get("chain") or [], gw.health, cfg.upstream_url)
        if fallbacks and not gw.health.healthy(route.provider):
            return fallbacks + [route]          # primary is cooling down: try it last
        return [route] + fallbacks

    async def send_with_failover(ctx: Ctx, request: Request, routes: List[Route], path: str, body: Dict[str, Any],
                                 flavor: str, stream: bool):
        """Try each route in order. Returns (client, response, route) or (None, error_response, None)."""
        last_err: Optional[Response] = None
        fo_cooldown = float(S.get("failover", "cooldown_s") or 30)
        for i, r in enumerate(routes):
            more = i < len(routes) - 1
            payload = dict(body, model=r.model)
            client = gw.http_client(stream=stream)
            try:
                req = client.build_request("POST", f"{r.base_url}/{path}", headers=openai_headers(request, r.authorization), json=payload)
                resp = await client.send(req, stream=stream)
            except Exception as e:
                await client.aclose()
                gw.health.mark_failed(r.provider, fo_cooldown)
                last_err = error(502, f"Custos upstream error ({r.provider}): {e}", "custos_upstream_error", flavor)
                if more:
                    continue
                ctx.log("502 Gateway Error", f"Exception: {e}")
                return None, last_err, None
            if resp.status_code in RETRYABLE and more:
                await resp.aread()
                await resp.aclose()
                await client.aclose()
                gw.health.mark_failed(r.provider, fo_cooldown)
                continue
            if resp.status_code >= 400:
                content = await resp.aread()
                await resp.aclose()
                await client.aclose()
                if resp.status_code in RETRYABLE:
                    gw.health.mark_failed(r.provider, fo_cooldown)
                ctx.log(f"{resp.status_code} Upstream Error", content.decode("utf-8", "ignore"))
                return None, Response(content=content, status_code=resp.status_code,
                                      media_type=resp.headers.get("content-type", "application/json"),
                                      headers=_relay_headers(resp.headers)), None
            gw.health.mark_ok(r.provider)
            if i > 0:
                ctx.failover = f"{routes[0].provider}->{r.provider}"
                ctx.provider, ctx.model = r.provider, f"{r.provider}/{r.model}"
                ctx.flags.append(f"FAILOVER:{r.provider}")
                gw.event("failover", f"Failover {routes[0].provider} → {r.provider}",
                         f"{routes[0].provider} was unavailable; {ctx.agent} was served by {r.provider}/{r.model}.",
                         {"from": routes[0].provider, "to": r.provider, "model": r.model, "agent": ctx.agent}, key=routes[0].provider)
            return client, resp, r
        return None, last_err or error(502, "No upstream available", "custos_upstream_error", flavor), None

    async def relay_stream(ctx: Ctx, client: httpx.AsyncClient, resp: httpx.Response, flavor: str,
                           hold: bool, extra_headers: Dict[str, str]) -> Response:
        """Relay SSE. When ``hold`` (tools present + HITL), buffer the stream so tool calls can be reviewed first."""
        tracker = SSEUsageTracker(flavor)
        cn = S.get("canary")
        out_headers = _relay_headers(resp.headers)
        out_headers.update({"Cache-Control": "no-cache", "X-Custos-Cache": "BYPASS", "X-Accel-Buffering": "no", **extra_headers})
        media = resp.headers.get("content-type", "text/event-stream")

        def finish(status: str) -> None:
            p_tok, c_tok = tracker.usage(ctx.preview)
            _, _, cost = calculate_cost(ctx.model, p_tok, c_tok, ctx.provider)
            ctx.tool_calls, ctx.reasoning = tracker.tool_calls, tracker.reasoning
            ctx.log(status, tracker.text, p_tok, c_tok, cost)

        if hold:
            chunks = []
            try:
                async for chunk in resp.aiter_bytes():
                    tracker.feed(chunk)
                    chunks.append(chunk)
            finally:
                await resp.aclose()
                await client.aclose()
            leaked = cn.get("enabled") and canary.tripped(tracker.text + json.dumps(tracker.tool_calls), cn["token"], cn["url_id"])
            calls = [ToolCall(t["id"], t["name"], t["arguments"], i) for i, t in enumerate(tracker.tool_calls)]
            status, verdict = ("allow", None) if leaked else await review_tools(ctx, calls)
            if leaked:
                ctx.flags.append("CANARY_LEAK")
                finish("403 Canary Tripped")
                gw.event("canary", "Canary secret leaked by the model", f"Response to {ctx.agent} withheld. IP {ctx.client_ip}",
                         {"agent": ctx.agent, "ip": ctx.client_ip, "where": "response"}, key=ctx.agent)
                body = SSE_TEXT[flavor](ctx.model, canary.WITHHELD)
                return Response(content=body, media_type="text/event-stream", headers=out_headers)
            if status in ("rejected", "expired"):
                finish(f"200 Tool {status.capitalize()}")
                msg = reject_message(verdict, "blocked by policy" if verdict.action == "block" else
                                     ("rejected by a human reviewer" if status == "rejected" else "not approved in time"))
                body = SSE_TEXT[flavor](ctx.model, msg)
                return Response(content=body, media_type="text/event-stream", headers={**out_headers, "X-Custos-Tool-Review": status})
            finish("200 Streamed" if status == "allow" else "200 Tool Approved")

            async def replay():
                for c in chunks:
                    yield c
            return StreamingResponse(replay(), status_code=resp.status_code, media_type=media,
                                     headers={**out_headers, "X-Custos-Tool-Review": status})

        async def relay():
            status = "200 Streamed"
            try:
                async for chunk in resp.aiter_bytes():
                    tracker.feed(chunk)
                    yield chunk
            except Exception:
                status = "502 Stream Interrupted"
                raise
            finally:
                await resp.aclose()
                await client.aclose()
                if cn.get("enabled") and canary.tripped(tracker.text, cn["token"], cn["url_id"]):
                    ctx.flags.append("CANARY_LEAK")
                    gw.event("canary", "Canary secret leaked in a stream", f"Agent {ctx.agent} · IP {ctx.client_ip}. Streams can't be recalled; rotate the canary.",
                             {"agent": ctx.agent, "ip": ctx.client_ip, "where": "stream"}, key=ctx.agent)
                finish(status)

        return StreamingResponse(relay(), status_code=resp.status_code, media_type=media, headers=out_headers)

    async def read_json(request: Request) -> Dict[str, Any]:
        try:
            body = json.loads((await request.body()).decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON payload")
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="JSON body must be an object")
        return body

    def with_canary_openai(body: Dict[str, Any], request: Request) -> Dict[str, Any]:
        cn = S.get("canary")
        if not cn.get("enabled"):
            return body
        url = f"{str(request.base_url).rstrip('/')}/canary/{cn['url_id']}"
        return dict(body, messages=canary.inject_openai(body.get("messages") or [], cn["token"], url))

    # ------------------------------------------------------------------ OpenAI-compatible

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request):
        body = await read_json(request)
        model = str(body.get("model") or "gpt-4o")
        messages = body.get("messages") or []
        if not isinstance(messages, list):
            raise HTTPException(status_code=400, detail="'messages' must be a list")
        temperature = float(body.get("temperature", 1.0) or 0.0)
        is_stream = bool(body.get("stream", False))
        has_tools = bool(body.get("tools") or body.get("functions"))
        offline = bool(S.get("offline", "enabled"))

        route = resolve_route(model, cfg.upstream_url, request.headers.get("authorization", ""))
        if offline:
            route = offline_route(model)
            if route is None:
                return error(503, "Custos offline mode: no local model configured (set Governance → Offline model, e.g. ollama/llama3.2).",
                             "custos_offline", "openai")
        ctx = Ctx(request, "chat", model, route.provider)

        blocked = inspect(ctx, messages, body, "openai")
        if blocked:
            return blocked

        if cfg.enable_cache and not is_stream:
            hit = cache.get(model, messages, temperature)
            if hit:
                usage = hit.get("usage", {}) or {}
                p_tok, c_tok = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
                _, _, saved = calculate_cost(route.model, p_tok, c_tok, route.provider)
                text = content_text(((hit.get("choices") or [{}])[0].get("message") or {}).get("content"))
                ctx.log("200 Cached", "[CACHE HIT] " + text, p_tok, c_tok, 0.0, cached=True)
                return JSONResponse(content=hit, headers={"X-Custos-Cache": "HIT", "X-Custos-Saved-USD": str(saved)})

        sem = S.get("semantic_cache")
        sem_ctx = context_hash(model, messages) if sem.get("enabled") and not has_tools and messages else ""
        if sem_ctx and not is_stream:
            found = gw.semantic.lookup(sem_ctx, content_text(messages[-1].get("content")), float(sem.get("threshold") or 0))
            if found:
                data, sim, original = found
                ctx.flags.append(f"SEMANTIC_HIT:{sim}")
                text = content_text(((data.get("choices") or [{}])[0].get("message") or {}).get("content"))
                ctx.log("200 Semantic Cache", f"[SEMANTIC HIT {sim}] " + text, cached=True)
                return JSONResponse(content=dict(data, _semantic={"similarity": sim, "matched": original}),
                                    headers={"X-Custos-Cache": "SEMANTIC", "X-Custos-Similarity": str(sim)})

        blocked = wallet_check(ctx, "openai") or preflight(ctx, model + "|" + messages_text(messages), "openai")
        if blocked:
            return blocked

        outbound = with_canary_openai(body, request)
        routes = route_plan(route, offline)
        client, resp, used = await send_with_failover(ctx, request, routes, "chat/completions", outbound, "openai", is_stream)
        if client is None:
            return resp
        fo_headers = {"X-Custos-Provider": used.provider, **({"X-Custos-Failover": ctx.failover} if ctx.failover else {})}
        if is_stream:
            hold = has_tools and S.get("hitl", "enabled") and S.get("hitl", "buffer_streams")
            return await relay_stream(ctx, client, resp, "openai", bool(hold), fo_headers)

        try:
            data = resp.json()
        finally:
            await resp.aclose()
            await client.aclose()
        usage = data.get("usage") or {}
        p_tok = usage.get("prompt_tokens", max(len(ctx.preview) // 4, 1))
        c_tok = usage.get("completion_tokens", 0)
        _, _, cost = calculate_cost(used.model, p_tok, c_tok, used.provider)
        msg = ((data.get("choices") or [{}])[0].get("message") or {})
        text = content_text(msg.get("content"))
        ctx.reasoning = str(msg.get("reasoning_content") or msg.get("reasoning") or "")
        calls = openai_tool_calls(data)
        ctx.tool_calls = [c.to_dict() for c in calls]

        cn = S.get("canary")
        if cn.get("enabled") and canary.tripped(text + json.dumps(ctx.tool_calls), cn["token"], cn["url_id"]):
            ctx.flags.append("CANARY_LEAK")
            ctx.log("403 Canary Tripped", text, p_tok, c_tok, cost)
            gw.event("canary", "Canary secret leaked by the model", f"Response to {ctx.agent} withheld. IP {ctx.client_ip}",
                     {"agent": ctx.agent, "ip": ctx.client_ip, "where": "response"}, key=ctx.agent)
            return JSONResponse(content=rewrite_openai_rejected(data, canary.WITHHELD), headers={"X-Custos-Canary": "tripped"})

        status, verdict = await review_tools(ctx, calls)
        review_header = {"X-Custos-Tool-Review": status} if calls else {}
        if status in ("rejected", "expired"):
            reason = "blocked by policy" if verdict.action == "block" else ("rejected by a human reviewer" if status == "rejected" else "not approved in time")
            data = rewrite_openai_rejected(data, reject_message(verdict, reason))
            ctx.log(f"200 Tool {status.capitalize()}", text, p_tok, c_tok, cost)
            return JSONResponse(content=data, headers={**fo_headers, **review_header, "X-Custos-Cost-USD": str(cost)})

        if cfg.enable_cache and not calls:
            cache.set(model=model, messages=messages, response_data=data, prompt_tokens=p_tok,
                      completion_tokens=c_tok, cost_saved_usd=cost, temperature=temperature)
        if sem_ctx and not calls:
            gw.semantic.store(sem_ctx, model, content_text(messages[-1].get("content")), data, cost)
        label = "200 Tool Approved" if status == "approved" else (f"200 OK (failover {used.provider})" if ctx.failover else "200 OK")
        ctx.log(label, text, p_tok, c_tok, cost)

        out = _relay_headers(resp.headers)
        out.update({"X-Custos-Cost-USD": str(cost), "X-Custos-Cache": "MISS", **fo_headers, **review_header})
        return JSONResponse(content=data, headers=out)

    @app.post("/v1/completions")
    async def completions(request: Request):
        body = await read_json(request)
        model = str(body.get("model") or "gpt-3.5-turbo-instruct")
        offline = bool(S.get("offline", "enabled"))
        route = resolve_route(model, cfg.upstream_url, request.headers.get("authorization", ""))
        if offline:
            route = offline_route(model)
            if route is None:
                return error(503, "Custos offline mode: no local model configured.", "custos_offline", "openai")
        ctx = Ctx(request, "completions", model, route.provider)
        if cfg.enable_pii_redaction:
            body["prompt"], n = redact_value(body.get("prompt", ""), scrubber.redact)
            if n:
                ctx.flags.append(f"PII_DETECTED:{n}")
        ctx.preview = content_text(body.get("prompt"))
        ctx.session = session_id(header(request.headers, "session"), ctx.agent, "completions", [])
        ctx.req_body = copy.deepcopy(body)
        blocked = wallet_check(ctx, "openai") or preflight(ctx, model + "|" + ctx.preview + "|" + str(body.get("suffix", "")), "openai")
        if blocked:
            return blocked
        stream = bool(body.get("stream"))
        client, resp, used = await send_with_failover(ctx, request, route_plan(route, offline), "completions", body, "openai", stream)
        if client is None:
            return resp
        if stream:
            return await relay_stream(ctx, client, resp, "openai", False, {})
        try:
            data = resp.json()
        finally:
            await resp.aclose()
            await client.aclose()
        usage = data.get("usage") or {}
        p_tok, c_tok = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        _, _, cost = calculate_cost(used.model, p_tok, c_tok, used.provider)
        ctx.log("200 OK", str(((data.get("choices") or [{}])[0]).get("text", "")), p_tok, c_tok, cost)
        return JSONResponse(content=data, headers=_relay_headers(resp.headers))

    @app.post("/v1/embeddings")
    async def embeddings(request: Request):
        body = await read_json(request)
        model = str(body.get("model") or "text-embedding-3-small")
        offline = bool(S.get("offline", "enabled"))
        route = resolve_route(model, cfg.upstream_url, request.headers.get("authorization", ""))
        if offline:
            route = offline_route(model)
            if route is None:
                return error(503, "Custos offline mode: no local model configured.", "custos_offline", "openai")
        ctx = Ctx(request, "embeddings", model, route.provider)
        if cfg.enable_pii_redaction:
            body["input"], n = redact_value(body.get("input", ""), scrubber.redact)
            if n:
                ctx.flags.append(f"PII_DETECTED:{n}")
        ctx.preview = content_text(body.get("input"))
        client, resp, used = await send_with_failover(ctx, request, [route], "embeddings", body, "openai", False)
        if client is None:
            return resp
        try:
            data = resp.json()
        finally:
            await resp.aclose()
            await client.aclose()
        p_tok = (data.get("usage") or {}).get("prompt_tokens", max(len(ctx.preview) // 4, 1))
        _, _, cost = calculate_cost(used.model, p_tok, 0, used.provider)
        ctx.log("200 OK", f"[{len(data.get('data') or [])} vectors]", p_tok, 0, cost)
        return JSONResponse(content=data, headers=_relay_headers(resp.headers))

    @app.get("/v1/models")
    async def list_models(request: Request):
        fallback = [{"id": m, "object": "model", "owned_by": o} for m, o in [
            ("gpt-4o", "openai"), ("gpt-4o-mini", "openai"), ("gpt-4.1", "openai"),
            ("groq/llama-3.3-70b-versatile", "groq"), ("deepseek/deepseek-chat", "deepseek"),
            ("gemini/gemini-2.5-flash", "gemini"), ("ollama/llama3.2", "ollama"),
        ]]
        if S.get("offline", "enabled"):
            return {"object": "list", "data": [m for m in fallback if m["owned_by"] == "ollama"]}
        route = resolve_route("", cfg.upstream_url, request.headers.get("authorization", ""))
        try:
            async with gw.http_client() as client:
                r = await client.get(f"{route.base_url}/models", headers=openai_headers(request, route.authorization), timeout=5.0)
            if r.status_code == 200 and isinstance(r.json().get("data"), list):
                return r.json()
        except Exception:
            pass
        return {"object": "list", "data": fallback}

    # ------------------------------------------------------------------ OpenAI Responses API

    @app.post("/v1/responses")
    async def responses_api(request: Request):
        body = await read_json(request)
        model = str(body.get("model") or "gpt-4o")
        is_stream = bool(body.get("stream", False))
        has_tools = bool(body.get("tools"))
        offline = bool(S.get("offline", "enabled"))
        route = resolve_route(model, cfg.upstream_url, request.headers.get("authorization", ""))
        if offline:
            route = offline_route(model)
            if route is None:
                return error(503, "Custos offline mode: no local model configured.", "custos_offline", "openai")
        ctx = Ctx(request, "responses", model, route.provider)

        if cfg.enable_pii_redaction:
            n = redact_responses_input(body, scrubber.redact)
            if n:
                ctx.flags.append(f"PII_DETECTED:{n}")
        view = responses_messages(body)
        system = body.get("instructions")
        ctx.preview = new_turn_text(view, system) or messages_text(view, system)
        ctx.session = session_id(header(request.headers, "session"), ctx.agent, "responses", view, system)
        ctx.req_body = copy.deepcopy(body)
        if cfg.enable_injection_guard:
            threat = injection_guard.scan(new_turn_text(view, system))
            if threat:
                ctx.flags.append(f"INJECTION:{threat['threat_type']}")
                if cfg.block_on_injection:
                    ctx.log("403 Forbidden", "BLOCKED: prompt injection detected")
                    gw.event("injection", f"Prompt injection blocked ({threat['threat_type']})",
                             f"Agent: {ctx.agent} · IP {ctx.client_ip}", {"agent": ctx.agent, "ip": ctx.client_ip, "threat": threat}, key=ctx.agent)
                    return error(403, f"Custos blocked a prompt injection ({threat['threat_type']}).",
                                 "custos_security_block", "openai", {"threat": threat})
                else:
                    gw.event("injection", f"Prompt injection detected, not blocked ({threat['threat_type']})",
                             f"Monitor mode. Agent: {ctx.agent} · IP {ctx.client_ip}", {"agent": ctx.agent, "ip": ctx.client_ip,
                             "threat": threat, "mode": "monitor"}, key=ctx.agent + ":monitor")

        blocked = wallet_check(ctx, "openai") or preflight(ctx, model + "|" + messages_text(view, system), "openai")
        if blocked:
            return blocked

        outbound = body
        cn = S.get("canary")
        if cn.get("enabled"):
            url = f"{str(request.base_url).rstrip('/')}/canary/{cn['url_id']}"
            outbound = dict(body, instructions=canary.inject_anthropic(body.get("instructions"), cn["token"], url))

        # Not every provider offers the Responses API, so there is no cross-provider failover here.
        client, resp, used = await send_with_failover(ctx, request, [route], "responses", outbound, "openai", is_stream)
        if client is None:
            return resp
        if is_stream:
            hold = has_tools and S.get("hitl", "enabled") and S.get("hitl", "buffer_streams")
            return await relay_stream(ctx, client, resp, "responses", bool(hold), {})

        try:
            data = resp.json()
        finally:
            await resp.aclose()
            await client.aclose()
        usage = data.get("usage") or {}
        p_tok = usage.get("input_tokens", max(len(ctx.preview) // 4, 1))
        c_tok = usage.get("output_tokens", 0)
        _, _, cost = calculate_cost(used.model, p_tok, c_tok, used.provider)
        output = data.get("output") or []
        text = " ".join(content_text(i.get("content")) for i in output if isinstance(i, dict) and i.get("type") == "message")
        ctx.reasoning = " ".join(content_text(i.get("summary")) for i in output if isinstance(i, dict) and i.get("type") == "reasoning")
        calls = responses_tool_calls(data)
        ctx.tool_calls = [c.to_dict() for c in calls]

        if cn.get("enabled") and canary.tripped(text + json.dumps(ctx.tool_calls), cn["token"], cn["url_id"]):
            ctx.flags.append("CANARY_LEAK")
            ctx.log("403 Canary Tripped", text, p_tok, c_tok, cost)
            gw.event("canary", "Canary secret leaked by the model", f"Response to {ctx.agent} withheld. IP {ctx.client_ip}",
                     {"agent": ctx.agent, "ip": ctx.client_ip, "where": "response"}, key=ctx.agent)
            return JSONResponse(content=rewrite_responses_rejected(data, canary.WITHHELD), headers={"X-Custos-Canary": "tripped"})

        status, verdict = await review_tools(ctx, calls)
        review_header = {"X-Custos-Tool-Review": status} if calls else {}
        if status in ("rejected", "expired"):
            reason = "blocked by policy" if verdict.action == "block" else ("rejected by a human reviewer" if status == "rejected" else "not approved in time")
            ctx.log(f"200 Tool {status.capitalize()}", text, p_tok, c_tok, cost)
            return JSONResponse(content=rewrite_responses_rejected(data, reject_message(verdict, reason)), headers=review_header)
        ctx.log("200 OK" if status == "allow" else "200 Tool Approved", text, p_tok, c_tok, cost)
        out = _relay_headers(resp.headers)
        out.update({"X-Custos-Cost-USD": str(cost), **review_header})
        return JSONResponse(content=data, headers=out)

    @app.api_route("/v1/responses/{rest:path}", methods=["GET", "DELETE", "POST"])
    async def responses_passthrough(rest: str, request: Request):
        """Retrieve, cancel or delete stored responses and list input items (no inspection needed)."""
        route = resolve_route("", cfg.upstream_url, request.headers.get("authorization", ""))
        if S.get("offline", "enabled") and not is_local_url(route.base_url):
            return error(503, "Custos offline mode: cloud traffic is blocked.", "custos_offline", "openai")
        async with gw.http_client() as client:
            r = await client.request(request.method, f"{route.base_url}/responses/{rest}", params=request.query_params,
                                     headers=openai_headers(request, route.authorization), content=(await request.body()) or None)
        return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))

    # ------------------------------------------------------------------ Anthropic Messages

    def anthropic_headers(request: Request) -> Dict[str, str]:
        h = {"Content-Type": "application/json", "anthropic-version": request.headers.get("anthropic-version", "2023-06-01")}
        key = request.headers.get("x-api-key") or os.getenv("ANTHROPIC_API_KEY", "")
        if key:
            h["x-api-key"] = key
        if request.headers.get("authorization"):
            h["Authorization"] = request.headers["authorization"]
        for k in ("anthropic-beta", "anthropic-dangerous-direct-browser-access"):
            if request.headers.get(k):
                h[k] = request.headers[k]
        return h

    @app.post("/v1/messages")
    async def anthropic_messages(request: Request):
        body = await read_json(request)
        model = str(body.get("model") or "claude-sonnet-4-5")
        messages = body.get("messages") or []
        if not isinstance(messages, list):
            raise HTTPException(status_code=400, detail="'messages' must be a list")
        is_stream = bool(body.get("stream", False))
        temperature = float(body.get("temperature", 1.0) or 0.0)
        if S.get("offline", "enabled") and not is_local_url(gw.anthropic_url):
            return error(503, "Custos offline mode: Anthropic cloud traffic is blocked. Point CUSTOS_ANTHROPIC_NATIVE_URL "
                              "at a local Anthropic-compatible server to keep Claude-style clients working offline.",
                         "custos_offline", "anthropic")
        ctx = Ctx(request, "messages", model, "anthropic")

        blocked = inspect(ctx, messages, body, "anthropic")
        if blocked:
            return blocked

        cache_key_msgs = ([{"role": "system", "content": body.get("system")}] if body.get("system") else []) + messages
        if cfg.enable_cache and not is_stream and not body.get("tools"):
            hit = cache.get("anthropic:" + model, cache_key_msgs, temperature)
            if hit:
                usage = hit.get("usage", {}) or {}
                ctx.log("200 Cached", "[CACHE HIT] " + content_text(hit.get("content")),
                        usage.get("input_tokens", 0), usage.get("output_tokens", 0), cached=True)
                return JSONResponse(content=hit, headers={"X-Custos-Cache": "HIT"})

        blocked = wallet_check(ctx, "anthropic") or preflight(ctx, model + "|" + messages_text(messages, body.get("system")), "anthropic")
        if blocked:
            return blocked

        outbound = body
        cn = S.get("canary")
        if cn.get("enabled"):
            url = f"{str(request.base_url).rstrip('/')}/canary/{cn['url_id']}"
            outbound = dict(body, system=canary.inject_anthropic(body.get("system"), cn["token"], url))

        params = request.url.query
        client = gw.http_client(stream=is_stream)
        try:
            req = client.build_request("POST", f"{gw.anthropic_url}/v1/messages" + (f"?{params}" if params else ""),
                                       headers=anthropic_headers(request), json=outbound)
            resp = await client.send(req, stream=is_stream)
        except Exception as e:
            await client.aclose()
            ctx.log("502 Gateway Error", f"Exception: {e}")
            return error(502, f"Custos upstream error: {e}", "custos_upstream_error", "anthropic")
        if resp.status_code >= 400:
            content = await resp.aread()
            await resp.aclose()
            await client.aclose()
            ctx.log(f"{resp.status_code} Upstream Error", content.decode("utf-8", "ignore"))
            return Response(content=content, status_code=resp.status_code,
                            media_type=resp.headers.get("content-type", "application/json"), headers=_relay_headers(resp.headers))
        if is_stream:
            hold = bool(body.get("tools")) and S.get("hitl", "enabled") and S.get("hitl", "buffer_streams")
            return await relay_stream(ctx, client, resp, "anthropic", bool(hold), {})

        try:
            data = resp.json()
        finally:
            await resp.aclose()
            await client.aclose()
        usage = data.get("usage") or {}
        p_tok = (usage.get("input_tokens") or 0) + (usage.get("cache_read_input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0)
        c_tok = usage.get("output_tokens") or 0
        _, _, cost = calculate_cost(model, p_tok, c_tok, "anthropic")
        text = content_text([b for b in data.get("content") or [] if isinstance(b, dict) and b.get("type") == "text"])
        ctx.reasoning = " ".join(b.get("thinking", "") for b in data.get("content") or [] if isinstance(b, dict) and b.get("type") == "thinking")
        calls = anthropic_tool_calls(data)
        ctx.tool_calls = [c.to_dict() for c in calls]

        if cn.get("enabled") and canary.tripped(text + json.dumps(ctx.tool_calls), cn["token"], cn["url_id"]):
            ctx.flags.append("CANARY_LEAK")
            ctx.log("403 Canary Tripped", text, p_tok, c_tok, cost)
            gw.event("canary", "Canary secret leaked by the model", f"Response to {ctx.agent} withheld. IP {ctx.client_ip}",
                     {"agent": ctx.agent, "ip": ctx.client_ip, "where": "response"}, key=ctx.agent)
            return JSONResponse(content=rewrite_anthropic_rejected(data, canary.WITHHELD), headers={"X-Custos-Canary": "tripped"})

        status, verdict = await review_tools(ctx, calls)
        review_header = {"X-Custos-Tool-Review": status} if calls else {}
        if status in ("rejected", "expired"):
            reason = "blocked by policy" if verdict.action == "block" else ("rejected by a human reviewer" if status == "rejected" else "not approved in time")
            ctx.log(f"200 Tool {status.capitalize()}", text, p_tok, c_tok, cost)
            return JSONResponse(content=rewrite_anthropic_rejected(data, reject_message(verdict, reason)), headers=review_header)

        if cfg.enable_cache and not body.get("tools"):
            cache.set(model="anthropic:" + model, messages=cache_key_msgs, response_data=data, prompt_tokens=p_tok,
                      completion_tokens=c_tok, cost_saved_usd=cost, temperature=temperature)
        ctx.log("200 OK" if status == "allow" else "200 Tool Approved", text, p_tok, c_tok, cost)
        out = _relay_headers(resp.headers)
        out.update({"X-Custos-Cost-USD": str(cost), "X-Custos-Cache": "MISS", **review_header})
        return JSONResponse(content=data, headers=out)

    @app.post("/v1/messages/count_tokens")
    async def anthropic_count_tokens(request: Request):
        body = await read_json(request)
        try:
            async with gw.http_client() as client:
                r = await client.post(f"{gw.anthropic_url}/v1/messages/count_tokens", headers=anthropic_headers(request), json=body)
            return Response(content=r.content, status_code=r.status_code, media_type="application/json")
        except Exception as e:
            return error(502, f"Custos upstream error: {e}", "custos_upstream_error", "anthropic")

    app.state.handlers = {"chat": chat_completions, "messages": anthropic_messages, "responses": responses_api}

    from custos.proxy.control import register_control
    register_control(app, gw, Path(__file__).parent.parent / "ui")
    return app
