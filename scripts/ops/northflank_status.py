"""Builds northflank-status.json from the backend's public health answers (read-only).

Usage: northflank_status.py previous.json HEALTH_CODE health.json GATEWAY_CODE gateway.json
Keeps the last 48 probes (24 h at two per hour) to count restarts (uptime went down) and failures.
"""
import json
import sys
from datetime import datetime, timezone


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def summarize(prev, h_code, health, g_code, gateway, now=None):
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    engine = health.get("engine") or {}
    probe = {
        "at": now,
        "health": int(h_code) if str(h_code).isdigit() else 0,
        "ok": bool(health.get("ok")) and str(h_code) == "200",
        "db": bool((health.get("db") or {}).get("ok")),
        "engine": bool(engine.get("running")),
        "marketFresh": bool(engine.get("marketFresh")),
        "gateway": int(g_code) if str(g_code).isdigit() else 0,
        "uptimeSec": gateway.get("uptimeSec") if isinstance(gateway.get("uptimeSec"), int) else None,
        "deploymentSha": gateway.get("deploymentSha") if isinstance(gateway.get("deploymentSha"), str) else None,
    }
    history = [p for p in prev.get("history", []) if isinstance(p, dict)][-47:] + [probe]
    restarts = sum(1 for a, b in zip(history, history[1:])
                   if isinstance(a.get("uptimeSec"), int) and isinstance(b.get("uptimeSec"), int)
                   and b["uptimeSec"] < a["uptimeSec"])
    failures = sum(1 for p in history if not p.get("ok"))
    return {"id": "MERIDIAN-NORTHFLANK-HEALTH", "asOf": now, "ok": probe["ok"], "last": probe,
            "restarts24h": restarts, "failedProbes24h": failures, "probes24h": len(history), "history": history}


if __name__ == "__main__":
    prev, h_code, health, g_code, gateway = sys.argv[1:6]
    print(json.dumps(summarize(load(prev), h_code, load(health), g_code, load(gateway)), indent=1))
