"""
Human-in-the-loop approval center.

A request that wants to run a risky tool is parked here; the HTTP response
to the agent is held open until a human approves or rejects it in the
dashboard (or the timeout passes, which counts as a rejection: fail closed).
Thread-safe so the stdio MCP firewall can use it through the HTTP API too.
"""
import asyncio
import threading
import time
import uuid
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional


class Approval:
    def __init__(self, info: Dict[str, Any]):
        self.id = uuid.uuid4().hex[:12]
        self.created = time.time()
        self.info = info
        self.status = "pending"   # pending | approved | rejected | expired
        self.decided_by = ""
        self.decided_at: Optional[float] = None
        self._event = threading.Event()

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "created": self.created, "status": self.status, "decided_by": self.decided_by,
                "decided_at": self.decided_at, **self.info}


class ApprovalCenter:
    def __init__(self, on_decision: Optional[Callable[[Approval], None]] = None):
        self._lock = threading.Lock()
        self.pending: Dict[str, Approval] = {}
        self.history: Deque[Approval] = deque(maxlen=200)
        self.on_decision = on_decision

    def create(self, info: Dict[str, Any]) -> Approval:
        a = Approval(info)
        with self._lock:
            self.pending[a.id] = a
        return a

    def decide(self, approval_id: str, decision: str, by: str = "dashboard") -> Optional[Approval]:
        with self._lock:
            a = self.pending.pop(approval_id, None)
        if not a:
            return None
        a.status = "approved" if decision == "approve" else ("expired" if decision == "expire" else "rejected")
        a.decided_by, a.decided_at = by, time.time()
        self.history.appendleft(a)
        a._event.set()
        if self.on_decision:
            try:
                self.on_decision(a)
            except Exception:
                pass
        return a

    def wait_blocking(self, a: Approval, timeout: float) -> str:
        if not a._event.wait(timeout):
            self.decide(a.id, "expire", by="timeout")
        return a.status

    async def wait(self, a: Approval, timeout: float) -> str:
        """Await a decision without parking a worker thread (cancel-safe on shutdown)."""
        deadline = time.time() + timeout
        while not a._event.is_set():
            if time.time() >= deadline:
                self.decide(a.id, "expire", by="timeout")
                break
            await asyncio.sleep(0.1)
        return a.status

    def snapshot(self) -> Dict[str, List[Dict[str, Any]]]:
        with self._lock:
            pending = [a.to_dict() for a in self.pending.values()]
        return {"pending": sorted(pending, key=lambda x: x["created"]), "recent": [a.to_dict() for a in list(self.history)[:30]]}
