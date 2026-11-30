"""
Measure the latency Custos adds to a request.

    python scripts/benchmark.py [--n 300]

The upstream model is replaced by an instant in-memory mock, so the numbers
are Custos's own processing time (all guards, telemetry, flight recorder)
plus the in-process ASGI round trip. Real network latency to a provider —
usually hundreds of milliseconds — comes on top and dwarfs it.
"""
import argparse
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from custos.config import ShieldConfig  # noqa: E402
from custos.proxy.server import create_app  # noqa: E402

REPLY = {"id": "x", "choices": [{"message": {"role": "assistant", "content": "ok"}}], "usage": {"prompt_tokens": 50, "completion_tokens": 20}}


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * p / 100))]


def run(client, n, body_fn, headers=None):
    times = []
    for i in range(n):
        t = time.perf_counter()
        r = client.post("/v1/chat/completions", json=body_fn(i), headers=headers or {})
        times.append((time.perf_counter() - t) * 1000)
        assert r.status_code == 200, r.text
    return times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    n = ap.parse_args().n
    tmp = tempfile.mkdtemp()
    cfg = ShieldConfig(cache_db_path=f"{tmp}/c.db", telemetry_db_path=f"{tmp}/t.db", settings_path=f"{tmp}/s.json",
                       recorder_db_path=f"{tmp}/r.db", semantic_db_path=f"{tmp}/sem.db", max_requests_per_minute=10 ** 6,
                       max_identical_prompts=10 ** 6, max_budget_usd=10 ** 6)
    app = create_app(cfg, transport=httpx.MockTransport(lambda r: httpx.Response(200, json=REPLY)))
    msg = "Summarize the quarterly report for the board. Contact: jane@example.com. " * 4

    with TestClient(app, base_url="http://localhost") as client:
        run(client, 20, lambda i: {"model": "gpt-4o", "messages": [{"role": "user", "content": f"warmup {i}"}]})
        miss = run(client, n, lambda i: {"model": "gpt-4o", "messages": [{"role": "user", "content": f"{msg} #{i}"}]})
        hit = run(client, n, lambda i: {"model": "gpt-4o", "messages": [{"role": "user", "content": f"{msg} #{i % 10}"}]})

    print(f"Custos overhead, {n} requests each (mock upstream, in-process):")
    for name, t in (("full pipeline, cache miss", miss), ("exact cache hit", hit)):
        print(f"  {name:28s} p50 {statistics.median(t):6.2f} ms   p95 {pct(t, 95):6.2f} ms   max {max(t):6.2f} ms")


if __name__ == "__main__":
    main()
