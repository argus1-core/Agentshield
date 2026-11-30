"""
Access control middleware (pure ASGI).

1. Control plane (/api/*): same-origin browser requests and local non-browser
   clients only. Blocks cross-site requests (a malicious page approving a tool
   call or reading recorded prompts through your browser) and DNS rebinding
   when the gateway is bound to loopback.

2. Access token (optional, required when the gateway listens on a
   non-loopback address): set ``CUSTOS_TOKEN`` / ``--token``.
     * dashboard + /api: cookie (after login), ``X-Custos-Token`` header
       or ``?token=`` on the dashboard URL
     * AI proxy (/v1/*) when exposed: ``X-Custos-Token`` or the token used
       as the API key (``Authorization: Bearer <token>`` / ``x-api-key``).

   Virtual keys: when a client authenticates with the Custos token as its
   API key, the token is removed before forwarding, so the gateway's own
   provider keys (OPENAI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY...) are used.
   Agents never hold a real provider key.
"""
import hmac
from http.cookies import SimpleCookie
from typing import Dict, Optional
from urllib.parse import parse_qs

from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse

LOOPBACK = {"localhost", "127.0.0.1", "[::1]", "::1"}
COOKIE = "custos_token"
PUBLIC_PREFIXES = ("/assets/", "/canary/", "/health", "/manifest.webmanifest", "/sw.js", "/favicon.ico", "/login")

LOGIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Custos · Sign in</title><link rel="icon" href="/assets/logo.svg">
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#05060a;color:#eef1f8;font-family:system-ui,sans-serif}
form{width:min(380px,90vw);padding:32px;border-radius:20px;background:#0d101b;border:1px solid rgba(255,255,255,.1);text-align:center}
img{width:64px;height:64px}h1{font-size:22px;margin:14px 0 4px}p{color:#8a93a8;font-size:14px;margin:0 0 20px}
input{width:100%;box-sizing:border-box;height:44px;padding:0 14px;border-radius:12px;border:1px solid rgba(255,255,255,.15);background:#05060a;color:#eef1f8;font-size:14px}
button{margin-top:12px;width:100%;height:44px;border:0;border-radius:12px;font-weight:700;background:linear-gradient(100deg,#4de2ff,#8b7bff);color:#041018;cursor:pointer}
.err{color:#ff4d6d;font-size:13px;margin-top:10px}</style></head><body>
<form method="post" action="/login"><img src="/assets/logo.svg" alt=""><h1>Custos</h1><p>Enter the access token shown when the gateway started.</p>
<input name="token" type="password" placeholder="Access token" autofocus required><button type="submit">Open dashboard</button>{error}</form></body></html>"""


def _hostname(netloc: str) -> str:
    netloc = (netloc or "").strip().lower()
    if netloc.startswith("["):
        return netloc.split("]")[0] + "]"
    return netloc.rsplit(":", 1)[0] if ":" in netloc else netloc


def _same(a: Optional[str], b: str) -> bool:
    return bool(a) and hmac.compare_digest(a.encode(), b.encode())


class AccessGuard:
    def __init__(self, app, bind_host: str, token: str = ""):
        self.app = app
        self.loopback_only = bind_host in LOOPBACK
        self.token = token or ""

    def _authorized(self, headers: Dict[str, str], query: Dict[str, list]) -> bool:
        if not self.token:
            return True
        if _same((headers.get("x-custos-token") or headers.get("x-agentshield-token")), self.token):
            return True
        cookie = SimpleCookie()
        try:
            cookie.load(headers.get("cookie", ""))
        except Exception:
            pass
        if COOKIE in cookie and _same(cookie[COOKIE].value, self.token):
            return True
        return _same((query.get("token") or [None])[0], self.token)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        raw = scope.get("headers", [])
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in raw}
        query = parse_qs(scope.get("query_string", b"").decode("latin-1"))
        host, origin = headers.get("host", ""), headers.get("origin")

        # --- AI proxy
        if path.startswith("/v1/"):
            bearer = headers.get("authorization", "")
            virtual = self.token and (_same(bearer, f"Bearer {self.token}") or _same(headers.get("x-api-key"), self.token))
            if virtual:   # strip the Custos token; the gateway's provider keys will be used
                scope = dict(scope, headers=[(k, v) for k, v in raw
                                             if not ((k.lower() == b"authorization" and _same(v.decode("latin-1"), f"Bearer {self.token}"))
                                                     or (k.lower() == b"x-api-key" and _same(v.decode("latin-1"), self.token)))])
            if self.token and not self.loopback_only and not virtual and not _same((headers.get("x-custos-token") or headers.get("x-agentshield-token")), self.token):
                return await JSONResponse(status_code=401, content={"error": {"message": "Custos access token required "
                                          "(X-Custos-Token header, or use the token as your API key).", "type": "custos_unauthorized"}})(scope, receive, send)
            return await self.app(scope, receive, send)

        # --- login
        if path == "/login" and scope.get("method") == "POST":
            body = b""
            while True:
                msg = await receive()
                body += msg.get("body", b"")
                if not msg.get("more_body"):
                    break
            supplied = (parse_qs(body.decode("utf-8", "ignore")).get("token") or [""])[0]
            if self.token and _same(supplied, self.token):
                return await self._grant(scope, receive, send)
            return await HTMLResponse(LOGIN_PAGE.replace("{error}", '<div class="err">Wrong token.</div>'), status_code=401)(scope, receive, send)

        if path.startswith(PUBLIC_PREFIXES):
            return await self.app(scope, receive, send)

        # --- control plane origin / host checks
        if path.startswith("/api/"):
            reason = None
            if self.loopback_only and host and _hostname(host) not in LOOPBACK:
                reason = "Custos control plane only answers on localhost."
            elif origin is not None and (origin == "null" or origin.split("://", 1)[-1].lower() != host.lower()):
                reason = "Cross-origin access to the Custos control plane is not allowed."
            if reason:
                return await JSONResponse(status_code=403, content={"error": reason})(scope, receive, send)

        # --- token for dashboard + API
        if self.token and not self._authorized(headers, query):
            if path.startswith("/api/"):
                return await JSONResponse(status_code=401, content={"error": "Custos access token required."})(scope, receive, send)
            return await HTMLResponse(LOGIN_PAGE.replace("{error}", ""), status_code=401)(scope, receive, send)
        if self.token and (query.get("token") or [None])[0] and path in ("/", "/dashboard"):
            return await self._grant(scope, receive, send)
        return await self.app(scope, receive, send)

    async def _grant(self, scope, receive, send):
        resp = RedirectResponse("/dashboard", status_code=303)
        resp.set_cookie(COOKIE, self.token, httponly=True, samesite="strict", max_age=30 * 86400)
        await resp(scope, receive, send)
