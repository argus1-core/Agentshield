"""
Local semantic cache (v4).

Serves a stored answer when a new question *means* the same as an earlier one
in the same conversation context, without calling the provider.

Safety rules, because a wrong cache hit is worse than a miss:
  * only the last user message is compared; everything before it (system
    prompt, history, model) must be identical (context hash)
  * requests with tools are never served from the semantic cache
  * an "entity guard" refuses hits whose numbers, names or identifiers differ
    ("capital of France" vs "capital of Spain")

Embedders: FastEmbed (true multilingual semantic model, ``pip install
custos[semantic]``) when installed, otherwise a dependency-free hashed
character n-gram embedder that catches rephrasings and typos but not deep
paraphrases.
"""
import array
import hashlib
import json
import math
import os
import re
import sqlite3
import time
import zlib

from custos.compat import env
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_WORD = re.compile(r"[\w'-]+", re.UNICODE)
_STOP = set("""a an the of to in on for and or is are was were be been do does did how what why when where which who
can could should would will i you we they it my your our me us this that these those with from by at as about please""".split())


class HashingEmbedder:
    name = "hashing-ngram"
    default_threshold = 0.80

    def __init__(self, dim: int = 1024):
        self.dim = dim

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        words = [w.lower() for w in _WORD.findall(text)]
        feats = [("w:" + w, 2.0) for w in words if w not in _STOP]
        for w in words:
            padded = f"<{w}>"
            feats += [("c:" + padded[i:i + 4], 1.0) for i in range(max(len(padded) - 3, 1))]
        for f, weight in feats:
            h = zlib.crc32(f.encode("utf-8"))
            vec[h % self.dim] += weight if (h >> 16) & 1 else -weight
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class FastEmbedEmbedder:
    name = "fastembed:paraphrase-multilingual-MiniLM-L12-v2"
    default_threshold = 0.90

    def __init__(self):
        from fastembed import TextEmbedding  # optional dependency
        self.model = TextEmbedding("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

    def embed(self, text: str) -> List[float]:
        v = list(next(iter(self.model.embed([text]))))
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [float(x) / norm for x in v]


def best_embedder():
    if env("SEMANTIC_EMBEDDER", "auto") != "hashing":
        try:
            return FastEmbedEmbedder()
        except Exception:
            pass
    return HashingEmbedder()


def entities(text: str) -> set:
    """Numbers, identifiers and capitalized words that aren't sentence-initial."""
    out = set()
    for sent in re.split(r"[.!?\n]+", text):
        toks = _WORD.findall(sent)
        for i, t in enumerate(toks):
            if any(c.isdigit() for c in t) or "_" in t or ("." in t and len(t) > 3):
                out.add(t.lower())
            elif i > 0 and t[:1].isupper() and t.lower() not in _STOP:
                out.add(t.lower())
    for q in re.findall(r"[\"'`]([^\"'`]{2,60})[\"'`]", text):
        out.add(q.strip().lower())
    return out


def _cos(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def context_hash(model: str, messages: List[Dict[str, Any]], system: Any = None) -> str:
    head = messages[:-1]
    payload = json.dumps({"m": model, "s": system, "h": head}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class SemanticCache:
    def __init__(self, db_path: str = "~/.custos/semantic.db", ttl_seconds: int = 86400, embedder=None):
        self.db_path = os.path.expanduser(db_path)
        self.ttl = ttl_seconds
        self._embedder = embedder
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS semantic_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ctx TEXT, model TEXT, query TEXT, entities TEXT,
                vec BLOB, response TEXT, cost REAL, created REAL, hits INTEGER DEFAULT 0, saved REAL DEFAULT 0)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_sem_ctx ON semantic_cache(ctx)")

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = best_embedder()
        return self._embedder

    def lookup(self, ctx: str, query: str, threshold: float = 0.0) -> Optional[Tuple[Dict[str, Any], float, str]]:
        """Return (response, similarity, original_query) for the best safe match, or None."""
        if not query.strip():
            return None
        thr = threshold or self.embedder.default_threshold
        qv = self.embedder.embed(query)
        qe = entities(query)
        best = None
        with sqlite3.connect(self.db_path) as c:
            rows = c.execute("SELECT id, query, entities, vec, response, cost, created FROM semantic_cache "
                             "WHERE ctx=? ORDER BY id DESC LIMIT 500", (ctx,)).fetchall()
            for rid, q, ents, blob, resp, cost, created in rows:
                if time.time() - created > self.ttl:
                    continue
                if set(json.loads(ents)) != qe:
                    continue
                vec = array.array("f")
                vec.frombytes(blob)
                if len(vec) != len(qv):
                    continue
                sim = _cos(qv, vec)
                if sim >= thr and (best is None or sim > best[0]):
                    best = (sim, rid, q, resp, cost)
            if best:
                c.execute("UPDATE semantic_cache SET hits = hits + 1, saved = saved + ? WHERE id=?", (best[4], best[1]))
        if not best:
            return None
        return json.loads(best[3]), round(best[0], 4), best[2]

    def store(self, ctx: str, model: str, query: str, response: Dict[str, Any], cost: float) -> None:
        if not query.strip():
            return
        vec = array.array("f", self.embedder.embed(query))
        with sqlite3.connect(self.db_path) as c:
            c.execute("INSERT INTO semantic_cache (ctx, model, query, entities, vec, response, cost, created) VALUES (?,?,?,?,?,?,?,?)",
                      (ctx, model, query[:2000], json.dumps(sorted(entities(query))), vec.tobytes(), json.dumps(response), cost, time.time()))

    def stats(self) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as c:
            n, hits, saved = c.execute("SELECT COUNT(*), COALESCE(SUM(hits),0), COALESCE(SUM(saved),0) FROM semantic_cache").fetchone()
        return {"entries": n, "hits": hits, "saved_usd": round(saved, 5),
                "embedder": self._embedder.name if self._embedder else "not loaded"}

    def clear(self) -> int:
        with sqlite3.connect(self.db_path) as c:
            return c.execute("DELETE FROM semantic_cache").rowcount
