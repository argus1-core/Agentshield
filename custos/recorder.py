"""
Agent Flight Recorder (v4) — the black box for AI agents.

Every model call is stored as a step: what the agent was told (redacted
messages), what the model thought (reasoning, if the provider exposes it),
what it said, which tools it tried to call, the guard verdicts, cost and
latency. Steps are grouped into sessions so a whole agent run can be
rewound and replayed step by step in the dashboard.

Session id: the ``X-Custos-Session`` header if the client sends one,
otherwise a fingerprint of agent + system prompt + first user message
(agents resend the conversation every turn, so this stays stable for a run).
"""
import hashlib
import json
import os
import sqlite3

from custos.db import connect
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

MAX_FIELD = 120_000


def _clip(obj: Any) -> str:
    s = json.dumps(obj, default=str)
    return s if len(s) <= MAX_FIELD else json.dumps({"_truncated": True, "preview": s[:MAX_FIELD]})


def session_id(explicit: str, agent: str, endpoint: str, messages: List[Dict[str, Any]], system: Any = None) -> str:
    if explicit:
        return explicit[:64]
    first_user = next((m.get("content") for m in messages if isinstance(m, dict) and m.get("role") == "user"), "")
    first_sys = system or next((m.get("content") for m in messages if isinstance(m, dict) and m.get("role") in ("system", "developer")), "")
    raw = json.dumps([agent, endpoint, first_sys, first_user], default=str)
    return "s_" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


class FlightRecorder:
    def __init__(self, db_path: str = "~/.custos/recorder.db"):
        self.db_path = os.path.expanduser(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with connect(self.db_path) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS traces (
                id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, ts REAL, agent TEXT, endpoint TEXT, model TEXT,
                provider TEXT, request TEXT, response_text TEXT, reasoning TEXT, tool_calls TEXT, verdict TEXT,
                flags TEXT, status TEXT, cost REAL, latency_ms REAL, prompt_tokens INTEGER, completion_tokens INTEGER)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_traces_session ON traces(session, id)")

    def record(self, *, session: str, agent: str, endpoint: str, model: str, provider: str, request: Dict[str, Any],
               response_text: str = "", reasoning: str = "", tool_calls: Optional[List[Dict[str, Any]]] = None,
               verdict: Optional[Dict[str, Any]] = None, flags: Optional[List[str]] = None, status: str = "",
               cost: float = 0.0, latency_ms: float = 0.0, prompt_tokens: int = 0, completion_tokens: int = 0) -> int:
        with connect(self.db_path) as c:
            cur = c.execute("""INSERT INTO traces (session, ts, agent, endpoint, model, provider, request, response_text, reasoning,
                               tool_calls, verdict, flags, status, cost, latency_ms, prompt_tokens, completion_tokens)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (session, time.time(), agent, endpoint, model, provider, _clip(request), response_text[:MAX_FIELD],
                             reasoning[:MAX_FIELD], json.dumps(tool_calls or [], default=str), json.dumps(verdict or {}),
                             json.dumps(flags or []), status, cost, latency_ms, prompt_tokens, completion_tokens))
            return int(cur.lastrowid)

    def sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        with connect(self.db_path) as c:
            rows = c.execute("""
                SELECT session, MIN(ts), MAX(ts), COUNT(*), COALESCE(SUM(cost),0), GROUP_CONCAT(DISTINCT agent),
                       GROUP_CONCAT(DISTINCT model),
                       SUM(CASE WHEN flags != '[]' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN status LIKE '4%' OR status LIKE '5%' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN tool_calls != '[]' THEN 1 ELSE 0 END)
                FROM traces GROUP BY session ORDER BY MAX(ts) DESC LIMIT ?""", (limit,)).fetchall()
        return [{"session": r[0], "started": r[1], "last": r[2], "steps": r[3], "cost_usd": round(r[4], 6),
                 "agent": (r[5] or "").split(",")[0], "models": (r[6] or "").split(","), "flagged": r[7], "errors": r[8],
                 "tool_steps": r[9]} for r in rows]

    def steps(self, session: str) -> List[Dict[str, Any]]:
        with connect(self.db_path) as c:
            cur = c.cursor()
            cur.row_factory = sqlite3.Row          # per cursor: the connection is shared
            rows = cur.execute("SELECT * FROM traces WHERE session=? ORDER BY id", (session,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            for k in ("request", "tool_calls", "verdict", "flags"):
                try:
                    d[k] = json.loads(d[k]) if d[k] else None
                except ValueError:
                    pass
            out.append(d)
        return out

    def get(self, trace_id: int) -> Optional[Dict[str, Any]]:
        with connect(self.db_path) as c:
            cur = c.cursor()
            cur.row_factory = sqlite3.Row
            r = cur.execute("SELECT * FROM traces WHERE id=?", (trace_id,)).fetchone()
        if not r:
            return None
        d = dict(r)
        d["request"] = json.loads(d["request"])
        return d

    def clear(self) -> int:
        with connect(self.db_path) as c:
            return c.execute("DELETE FROM traces").rowcount
