"""
Agent Circuit Breaker & Runaway Loop Detector.
Protects developers from runaway recursive agent loops, infinite retry storms,
and unexpected multi-hundred dollar API invoices.
"""
import time
import sqlite3
import os
from collections import deque
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

class CircuitBreakerOpenException(Exception):
    """Raised when safety budget or circuit limit has tripped."""
    pass

class AgentLoopDetectedException(Exception):
    """Raised when an autonomous agent is detected caught in an infinite cycle."""
    pass

class CircuitBreaker:
    def __init__(
        self,
        max_budget_usd: float = 10.0,
        max_identical_prompts: int = 4,
        max_requests_per_minute: int = 60,
        telemetry_db: str = "~/.agentshield/telemetry.db"
    ):
        self.max_budget = max_budget_usd
        self.max_identical = max_identical_prompts
        self.max_rpm = max_requests_per_minute
        self.db_path = os.path.expanduser(telemetry_db)
        
        # In-memory sliding windows
        self.recent_prompt_hashes = deque(maxlen=20)
        self.request_timestamps = deque(maxlen=100)
        self.current_session_spend = 0.0
        self.is_tripped = False
        self.trip_reason = ""
        
        self._init_db()

    def _init_db(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS request_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    model TEXT,
                    prompt_preview TEXT,
                    response_preview TEXT,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    cost_usd REAL,
                    latency_ms REAL,
                    is_cached INTEGER,
                    security_flags TEXT,
                    status TEXT
                )
            """)
            # v3 migration: agent attribution & provider routing columns
            cols = {r[1] for r in conn.execute("PRAGMA table_info(request_logs)")}
            if "agent" not in cols:
                conn.execute("ALTER TABLE request_logs ADD COLUMN agent TEXT DEFAULT ''")
            if "provider" not in cols:
                conn.execute("ALTER TABLE request_logs ADD COLUMN provider TEXT DEFAULT ''")
            if "endpoint" not in cols:
                conn.execute("ALTER TABLE request_logs ADD COLUMN endpoint TEXT DEFAULT ''")

    def check_pre_flight(self, prompt_hash: str) -> Tuple[bool, Optional[str]]:
        """
        Validates safety invariants before forwarding to upstream API.
        Returns: (is_safe, error_message_if_blocked)
        """
        now = time.time()
        
        # 1. Check if manually or previously tripped
        if self.is_tripped:
            return False, f"AgentShield Circuit Breaker is ACTIVE: {self.trip_reason}. Reset with 'agentshield reset'."

        # 2. Check Budget
        if self.current_session_spend >= self.max_budget:
            self.trip(f"Session budget limit (${self.max_budget:.2f}) exceeded! Total spent: ${self.current_session_spend:.4f}")
            return False, f"Budget limit (${self.max_budget:.2f}) exceeded. Outgoing requests blocked to prevent overspend."

        # 3. Check Rate Limit (RPM)
        minute_ago = now - 60.0
        while self.request_timestamps and self.request_timestamps[0] < minute_ago:
            self.request_timestamps.popleft()
            
        if len(self.request_timestamps) >= self.max_rpm:
            return False, f"Rate limit exceeded ({self.max_rpm} req/min). Slowing down agent requests."

        # 4. Check for Runaway Infinite Loops
        identical_count = sum(1 for h in self.recent_prompt_hashes if h == prompt_hash)
        if identical_count >= self.max_identical:
            self.trip(f"Runaway agent loop detected! Prompt repeated {identical_count + 1} times.")
            return False, f"CRITICAL: Autonomous agent infinite loop detected ({identical_count + 1} identical iterations). Terminated."

        return True, None

    def record_request_start(self, prompt_hash: str):
        self.request_timestamps.append(time.time())
        self.recent_prompt_hashes.append(prompt_hash)

    def record_request_end(
        self,
        model: str,
        prompt_preview: str,
        response_preview: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost_usd: float,
        latency_ms: float,
        is_cached: bool,
        security_flags: List[str],
        status: str = "200 OK",
        agent: str = "",
        provider: str = "",
        endpoint: str = ""
    ):
        if not is_cached:
            self.current_session_spend += cost_usd
            
        now = time.time()
        flags_str = ",".join(security_flags) if security_flags else ""
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO request_logs 
                (timestamp, model, prompt_preview, response_preview, prompt_tokens, completion_tokens, cost_usd, latency_ms, is_cached, security_flags, status, agent, provider, endpoint)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                now, model, prompt_preview[:200], response_preview[:200],
                prompt_tokens, completion_tokens, cost_usd, latency_ms,
                1 if is_cached else 0, flags_str, status, agent or "", provider or "", endpoint or ""
            ))

    @staticmethod
    def _midnight() -> float:
        lt = time.localtime()
        return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))

    def agent_spend_today(self, agent: str) -> float:
        with sqlite3.connect(self.db_path) as conn:
            (v,) = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM request_logs WHERE agent = ? AND timestamp >= ?",
                                (agent or "", self._midnight())).fetchone()
        return float(v)

    def spend_today_by_agent(self) -> Dict[str, Dict[str, float]]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("""SELECT COALESCE(NULLIF(agent, ''), 'Unknown client'), COALESCE(SUM(cost_usd), 0), COUNT(*)
                                   FROM request_logs WHERE timestamp >= ? GROUP BY 1""", (self._midnight(),)).fetchall()
        return {a: {"spent": round(c, 6), "requests": n} for a, c, n in rows}

    def logs_since(self, since: float) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("""SELECT timestamp, model, cost_usd, is_cached, security_flags, status, agent, provider
                                   FROM request_logs WHERE timestamp >= ? ORDER BY id""", (since,)).fetchall()
        return [{"timestamp": r[0], "model": r[1], "cost_usd": r[2], "is_cached": bool(r[3]),
                 "flags": r[4].split(",") if r[4] else [], "status": r[5], "agent": r[6] or "Unknown client",
                 "provider": r[7] or "openai"} for r in rows]

    def trip(self, reason: str):
        self.is_tripped = True
        self.trip_reason = reason

    def reset(self):
        self.is_tripped = False
        self.trip_reason = ""
        self.current_session_spend = 0.0
        self.recent_prompt_hashes.clear()

    def get_summary_metrics(self) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*),
                    COALESCE(SUM(cost_usd), 0.0),
                    COALESCE(SUM(prompt_tokens + completion_tokens), 0),
                    COALESCE(AVG(latency_ms), 0.0),
                    COALESCE(SUM(CASE WHEN is_cached = 1 THEN 1 ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN security_flags != '' THEN 1 ELSE 0 END), 0)
                FROM request_logs
            """)
            total_reqs, total_cost, total_tokens, avg_lat, cached_count, sec_threats = cursor.fetchone()
            
            cursor.execute("""
                SELECT id, timestamp, model, prompt_preview, cost_usd, latency_ms, is_cached, security_flags, status,
                       agent, provider, endpoint, prompt_tokens, completion_tokens, response_preview
                FROM request_logs ORDER BY id DESC LIMIT 25
            """)
            recent = []
            for r in cursor.fetchall():
                recent.append({
                    "id": r[0],
                    "timestamp": r[1],
                    "model": r[2],
                    "prompt": r[3],
                    "cost_usd": round(r[4], 5),
                    "latency_ms": round(r[5], 1),
                    "is_cached": bool(r[6]),
                    "security_flags": r[7].split(",") if r[7] else [],
                    "status": r[8],
                    "agent": r[9] or "",
                    "provider": r[10] or "",
                    "endpoint": r[11] or "",
                    "prompt_tokens": r[12] or 0,
                    "completion_tokens": r[13] or 0,
                    "response": r[14] or "",
                })

            cursor.execute("""
                SELECT COALESCE(NULLIF(agent, ''), 'Unknown client'), COUNT(*), COALESCE(SUM(cost_usd), 0.0),
                       COALESCE(SUM(CASE WHEN security_flags != '' THEN 1 ELSE 0 END), 0)
                FROM request_logs GROUP BY 1 ORDER BY 2 DESC LIMIT 12
            """)
            agents = [{"agent": a, "requests": n, "cost_usd": round(c, 5), "flagged": f} for a, n, c, f in cursor.fetchall()]

            cursor.execute("""
                SELECT COALESCE(NULLIF(provider, ''), 'openai'), COUNT(*), COALESCE(SUM(cost_usd), 0.0)
                FROM request_logs GROUP BY 1 ORDER BY 2 DESC
            """)
            providers = [{"provider": p, "requests": n, "cost_usd": round(c, 5)} for p, n, c in cursor.fetchall()]

            return {
                "total_requests": total_reqs,
                "total_spent_usd": round(total_cost, 4),
                "current_session_spend": round(self.current_session_spend, 4),
                "budget_max_usd": self.max_budget,
                "total_tokens": total_tokens,
                "avg_latency_ms": round(avg_lat, 1),
                "cached_requests": cached_count,
                "security_threats_blocked": sec_threats,
                "is_circuit_breaker_tripped": self.is_tripped,
                "trip_reason": self.trip_reason,
                "recent_requests": recent,
                "agents": agents,
                "providers": providers,
            }
