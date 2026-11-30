"""Assemble audit-report data from telemetry, caches and the security event log."""
import time
from collections import Counter, defaultdict
from typing import Any, Dict

from agentshield import __version__


def report_data(circuit, cache, semantic, events, days: int = 30) -> Dict[str, Any]:
    now = time.time()
    since = now - days * 86400
    logs = circuit.logs_since(since)
    ev = events.counts_since(since)

    injections = pii_requests = pii_redactions = loops = cache_hits = semantic_hits = 0
    spent = 0.0
    threat_types: Counter = Counter()
    agents: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"requests": 0, "flagged": 0, "cost_usd": 0.0})
    daily: Dict[str, list] = {}

    for r in logs:
        flags, status = r["flags"], r["status"] or ""
        spent += r["cost_usd"] or 0.0
        a = agents[r["agent"]]
        a["requests"] += 1
        a["cost_usd"] += r["cost_usd"] or 0.0
        if flags:
            a["flagged"] += 1
        for f in flags:
            kind = f.split(":")[0]
            threat_types[f if kind == "INJECTION" else kind] += 1
            if kind == "INJECTION":
                injections += 1
            elif kind == "PII_DETECTED":
                pii_requests += 1
                try:
                    pii_redactions += int(f.split(":")[1])
                except (IndexError, ValueError):
                    pii_redactions += 1
        if status.startswith("429 Circuit") or "LOOP_KILLED" in flags:
            loops += 1
        if status == "200 Cached":
            cache_hits += 1
        if status == "200 Semantic Cache":
            semantic_hits += 1
        day = time.strftime("%Y-%m-%d", time.localtime(r["timestamp"]))
        d = daily.setdefault(day, [0, 0])
        d[0] += 1
        if status.startswith("4"):
            d[1] += 1

    approved = ev.get("approval:approved", 0)
    rejected = ev.get("approval:rejected", 0) + ev.get("approval:expired", 0) + ev.get("tool:blocked", 0)
    canary, mcp = ev.get("canary", 0), ev.get("mcp", 0)
    saved = (cache.get_stats().get("total_money_saved_usd", 0.0) or 0.0) + (semantic.stats().get("saved_usd", 0.0) if semantic else 0.0)

    days_axis = [time.strftime("%Y-%m-%d", time.localtime(now - i * 86400)) for i in range(min(days, 30) - 1, -1, -1)]
    return {
        "version": __version__,
        "generated": now,
        "period_label": f"Last {days} day{'s' if days != 1 else ''}",
        "totals": {
            "requests": len(logs), "spent_usd": round(spent, 6), "saved_usd": round(saved, 6),
            "injections": injections, "loops": loops, "pii_requests": pii_requests, "pii_redactions": pii_redactions,
            "approvals_total": approved + rejected, "approved": approved, "rejected": rejected,
            "canary": canary, "mcp": mcp, "wallet": ev.get("wallet", 0), "failover": ev.get("failover", 0),
            "cache_hits": cache_hits, "semantic_hits": semantic_hits,
            "threats_blocked": injections + loops + rejected + canary + mcp,
        },
        "agents": sorted([{"agent": k, **v} for k, v in agents.items()], key=lambda x: -x["requests"]),
        "threat_types": dict(threat_types),
        "daily": [(d, daily.get(d, [0, 0])[0], daily.get(d, [0, 0])[1]) for d in days_axis],
        "events": events.recent(15),
    }
