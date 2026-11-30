"""Persistent security event log (approvals, canary trips, MCP blocks, wallet stops, failovers...)."""
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class EventLog:
    def __init__(self, db_path: str = "~/.agentshield/telemetry.db"):
        self.db_path = os.path.expanduser(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS security_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, title TEXT, detail TEXT)""")

    def record(self, kind: str, title: str, detail: Optional[Dict[str, Any]] = None) -> None:
        with sqlite3.connect(self.db_path) as c:
            c.execute("INSERT INTO security_events (ts, kind, title, detail) VALUES (?,?,?,?)",
                      (time.time(), kind, title[:300], json.dumps(detail or {}, default=str)[:20000]))

    def recent(self, limit: int = 50, kind: str = "") -> List[Dict[str, Any]]:
        q = "SELECT ts, kind, title, detail FROM security_events"
        args: List[Any] = []
        if kind:
            q += " WHERE kind=?"
            args.append(kind)
        q += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        with sqlite3.connect(self.db_path) as c:
            rows = c.execute(q, args).fetchall()
        return [{"time": t, "kind": k, "title": ti, "detail": json.loads(d or "{}")} for t, k, ti, d in rows]

    def counts_since(self, since: float) -> Dict[str, int]:
        with sqlite3.connect(self.db_path) as c:
            rows = c.execute("SELECT kind, COUNT(*) FROM security_events WHERE ts >= ? GROUP BY kind", (since,)).fetchall()
        return {k: n for k, n in rows}
