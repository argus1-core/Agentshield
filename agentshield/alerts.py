"""
Real-time alerts to Telegram, Slack, Discord or any webhook (v4).

Events are de-duplicated per key for a short window so a runaway agent
can't flood your phone. In offline (air-gap) mode nothing is sent out.
"""
import asyncio
import threading
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, Optional

import httpx

ICONS = {"injection": "🚨", "loop": "🛑", "budget": "⚠️", "approval": "✋", "canary": "🪤",
         "wallet": "💳", "failover": "⚡", "mcp": "🛡️", "test": "✅"}


class Alerter:
    def __init__(self, get_settings: Callable[[], Dict[str, Any]], transport: Optional[httpx.AsyncBaseTransport] = None,
                 dedupe_s: float = 60.0):
        self.get_settings = get_settings
        self.transport = transport
        self.dedupe_s = dedupe_s
        self._last: Dict[str, float] = {}
        self._lock = threading.Lock()
        self.recent: Deque[Dict[str, Any]] = deque(maxlen=100)

    def channels(self, a: Dict[str, Any]) -> Dict[str, bool]:
        return {"telegram": bool(a.get("telegram_bot_token") and a.get("telegram_chat_id")),
                "slack": bool(a.get("slack_webhook")), "discord": bool(a.get("discord_webhook")),
                "webhook": bool(a.get("webhook_url"))}

    def emit(self, kind: str, title: str, message: str, key: str = "", data: Optional[Dict[str, Any]] = None,
             force: bool = False) -> Optional[Dict[str, Any]]:
        s = self.get_settings()
        alerts = s.get("alerts", {})
        if not force and not alerts.get("events", {}).get(kind, True):
            return None
        dedupe_key = f"{kind}:{key or title}"
        now = time.time()
        with self._lock:
            if not force and now - self._last.get(dedupe_key, 0) < self.dedupe_s:
                return None
            self._last[dedupe_key] = now
        event = {"kind": kind, "title": title, "message": message, "time": now, "data": data or {},
                 "icon": ICONS.get(kind, "🛡️"), "delivered": []}
        self.recent.appendleft(event)
        if s.get("offline", {}).get("enabled"):
            event["delivered"] = ["suppressed: offline mode"]
            return event
        if not any(self.channels(alerts).values()):
            return event
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._deliver(event, alerts))
        except RuntimeError:
            threading.Thread(target=lambda: asyncio.run(self._deliver(event, alerts)), daemon=True).start()
        return event

    async def _deliver(self, event: Dict[str, Any], a: Dict[str, Any]) -> Dict[str, str]:
        text = f"{event['icon']} AgentShield · {event['title']}\n{event['message']}"
        results: Dict[str, str] = {}
        async with httpx.AsyncClient(timeout=8.0, transport=self.transport) as client:
            jobs = []
            if a.get("telegram_bot_token") and a.get("telegram_chat_id"):
                jobs.append(("telegram", client.post(f"https://api.telegram.org/bot{a['telegram_bot_token']}/sendMessage",
                                                     json={"chat_id": a["telegram_chat_id"], "text": text, "disable_web_page_preview": True})))
            if a.get("slack_webhook"):
                jobs.append(("slack", client.post(a["slack_webhook"], json={"text": text})))
            if a.get("discord_webhook"):
                jobs.append(("discord", client.post(a["discord_webhook"], json={"content": text[:1990]})))
            if a.get("webhook_url"):
                jobs.append(("webhook", client.post(a["webhook_url"], json={k: v for k, v in event.items() if k != "delivered"})))
            for name, job in jobs:
                try:
                    r = await job
                    results[name] = "ok" if r.status_code < 300 else f"HTTP {r.status_code}"
                except Exception as e:
                    results[name] = f"error: {type(e).__name__}"
        event["delivered"] = [f"{k}: {v}" for k, v in results.items()]
        return results

    async def test(self) -> Dict[str, Any]:
        alerts = self.get_settings().get("alerts", {})
        event = {"kind": "test", "title": "Test alert", "message": "Alerts are connected. You'll be notified about attacks, loops and budgets.",
                 "time": time.time(), "data": {}, "icon": ICONS["test"], "delivered": []}
        self.recent.appendleft(event)
        if not any(self.channels(alerts).values()):
            return {"ok": False, "results": {}, "message": "No alert channel is configured yet."}
        results = await self._deliver(event, alerts)
        return {"ok": all(v == "ok" for v in results.values()), "results": results}
