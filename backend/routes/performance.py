from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException

import perf_monitor as pm
from core import db
from security import get_current_user, require_admin

router = APIRouter(prefix="/admin/performance")

RANGES = {"1h": (3600, 60), "24h": (86400, 600), "7d": (7 * 86400, 3600)}
AVG_FIELDS = ("cpu", "memory", "swap", "disk", "load1", "net_in", "net_out", "rpm", "avg_ms")
STAT_FIELDS = ("cpu", "memory", "disk", "net_in", "net_out", "rpm", "avg_ms")
ORDER = {None: 0, "warning": 1, "critical": 2}


def _iso(dt):
    return pm._aware(dt).isoformat() if dt else None


def _alert_out(a: dict, now: datetime) -> dict:
    end = pm._aware(a["ended_at"]) or now
    return {
        "id": str(a["_id"]), "resource": a["resource"], "resource_label": pm.RESOURCE_LABELS[a["resource"]],
        "level": a["level"], "max_level": a["max_level"], "limit": pm.LEVEL_LIMITS[a["level"]],
        "value": a["value"], "peak": a["peak"],
        "started_at": _iso(a["started_at"]), "ended_at": _iso(a["ended_at"]), "active": a["ended_at"] is None,
        "duration_seconds": int((end - pm._aware(a["started_at"])).total_seconds()),
        "email_status": a.get("email_status"),
    }


async def _status() -> dict:
    now = datetime.now(timezone.utc)
    active = [_alert_out(a, now) for a in await db.perf_alerts.find({"ended_at": None}).to_list(10)]
    level = max((a["level"] for a in active), key=ORDER.get, default=None)
    return {"level": level or "normal", "active": active}


@router.get("/status")
async def performance_status(user: dict = Depends(get_current_user)):
    require_admin(user)
    return await _status()


@router.get("/live")
async def performance_live(user: dict = Depends(get_current_user)):
    require_admin(user)
    live = pm._state["live"] or await pm.tick()
    return {
        **live,
        "activity": pm.activity(60),
        "status": await _status(),
        "thresholds": {"warning": pm.WARN, "critical": pm.CRIT, "sustain_minutes": pm.SUSTAIN_MINUTES},
        "email_configured": await pm.email_configured(),
    }


@router.get("/history")
async def performance_history(range: str = "1h", user: dict = Depends(get_current_user)):
    require_admin(user)
    if range not in RANGES:
        raise HTTPException(status_code=400, detail="Periodo no válido")
    span, step = RANGES[range]
    now = int(datetime.now(timezone.utc).timestamp())
    start = (now - span) // step * step + step
    rows = await db.perf_samples.find({"ts": {"$gte": datetime.fromtimestamp(start, timezone.utc)}}).sort("ts", 1).to_list(11000)
    buckets = {}
    for r in rows:
        ts = int(pm._aware(r["ts"]).timestamp())
        buckets.setdefault(ts // step * step, []).append(r)
    points = []
    for t in range_steps(start, now, step):
        group = buckets.get(t)
        point = {"t": t * 1000}
        for f in AVG_FIELDS:
            vals = [r[f] for r in group or [] if r.get(f) is not None]
            point[f] = round(sum(vals) / len(vals), 1) if vals else None
        p95 = [r["p95_ms"] for r in group or [] if r.get("p95_ms") is not None]
        point["p95_ms"] = max(p95) if p95 else None
        point["errors"] = sum(r.get("errors", 0) for r in group) if group else None
        points.append(point)
    stats = {}
    for f in STAT_FIELDS:
        vals = [r[f] for r in rows if r.get(f) is not None]
        stats[f] = {"max": round(max(vals), 1), "avg": round(sum(vals) / len(vals), 1)} if vals else None
    return {"range": range, "step_seconds": step, "samples": len(rows), "points": points, "stats": stats}


def range_steps(start: int, end: int, step: int):
    t = start
    while t <= end:
        yield t
        t += step


@router.get("/alerts")
async def performance_alerts(user: dict = Depends(get_current_user)):
    require_admin(user)
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=pm.RETENTION_DAYS)
    docs = await db.perf_alerts.find({"$or": [{"ended_at": None}, {"started_at": {"$gte": since}}]}).sort("started_at", -1).to_list(200)
    return [_alert_out(a, now) for a in docs]
