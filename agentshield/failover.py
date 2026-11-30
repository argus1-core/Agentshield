"""
Smart failover (v4).

When the primary provider answers 429 / 5xx / 529 or the connection fails,
the request is retried on the next healthy provider in the fallback chain
(e.g. OpenAI -> Groq -> Gemini). A provider that just failed is skipped for a
cool-down period so later requests don't wait on it.
"""
import time
import threading
from typing import Dict, List

from agentshield.providers import PROVIDERS, Route, resolve_route

RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504, 529}
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]", "0.0.0.0", "host.docker.internal")


class HealthTracker:
    def __init__(self):
        self._lock = threading.Lock()
        self._down_until: Dict[str, float] = {}
        self.failures: Dict[str, int] = {}

    def mark_failed(self, provider: str, cooldown_s: float) -> None:
        with self._lock:
            self._down_until[provider] = time.time() + cooldown_s
            self.failures[provider] = self.failures.get(provider, 0) + 1

    def mark_ok(self, provider: str) -> None:
        with self._lock:
            self._down_until.pop(provider, None)

    def healthy(self, provider: str) -> bool:
        with self._lock:
            return self._down_until.get(provider, 0) <= time.time()

    def snapshot(self) -> Dict[str, Dict[str, object]]:
        now = time.time()
        with self._lock:
            return {p: {"down_for_s": max(0, round(t - now)), "failures": self.failures.get(p, 0)}
                    for p, t in self._down_until.items() if t > now}


def is_local_url(url: str) -> bool:
    host = url.split("://", 1)[-1].split("/", 1)[0].rsplit(":", 1)[0].lower()
    return host in LOCAL_HOSTS or host.startswith("192.168.") or host.startswith("10.") or host.endswith(".local")


def fallback_routes(primary: Route, chain: List[str], health: HealthTracker, default_upstream: str) -> List[Route]:
    """Fallback routes after ``primary``: configured providers only, unhealthy and duplicate providers skipped."""
    out, seen = [], {primary.provider}
    for model in chain:
        r = resolve_route(model, default_upstream, "")
        prov = PROVIDERS.get(r.provider)
        if r.provider in seen or not prov or not prov.configured or not health.healthy(r.provider):
            continue
        seen.add(r.provider)
        out.append(r)
    return out
