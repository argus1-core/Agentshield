"""Shared, tuned SQLite connections for a local gateway.

Opening a connection and fsync-ing on every write cost ~10 ms per request on
Windows. Custos keeps one connection per database file instead, in WAL mode
with ``synchronous=NORMAL`` (a crash can lose the last moments of telemetry,
never corrupt the database), guarded by a lock so threads take turns.

Usage stays the same as ``sqlite3``:

    with connect(path) as conn:      # commits on success, rolls back on error
        conn.execute(...)
"""
import os
import sqlite3
import threading
from typing import Dict

_lock = threading.Lock()
_shared: Dict[str, "_Shared"] = {}


class _Shared:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, timeout=10, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.lock = threading.RLock()

    def __enter__(self) -> sqlite3.Connection:
        self.lock.acquire()
        return self.conn.__enter__()

    def __exit__(self, *exc) -> bool:
        try:
            return self.conn.__exit__(*exc)
        finally:
            self.lock.release()


def connect(path: str) -> _Shared:
    key = os.path.abspath(path)
    with _lock:
        shared = _shared.get(key)
        if shared is None:
            shared = _shared[key] = _Shared(path)
        return shared
