import os
import time
import asyncio
from collections import deque
from datetime import datetime, timezone, timedelta
from pathlib import Path

import psutil
from pymongo.errors import DuplicateKeyError

from core import db, logger, UPLOAD_DIR, get_app_settings
from email_service import send_email

WARN, CRIT = 80, 90
SUSTAIN_MINUTES = 10
REMINDER_HOURS = 6
RETENTION_DAYS = 7
TICK_SECONDS = 5
DISK_CLEAR_MARGIN = 2
RESOURCE_LABELS = {"cpu": "CPU", "memory": "Memoria", "disk": "Disco"}
LEVEL_LABELS = {"warning": "Atención", "critical": "Crítico"}
LEVEL_LIMITS = {"warning": WARN, "critical": CRIT}
BACKUP_DIR = Path(os.environ.get("BACKUP_DIR", "/var/backups/auditoria"))
WEB_NAMES = ("nginx", "apache2", "httpd", "caddy", "traefik")
COMPONENTS = (("app", "Aplicación"), ("database", "Base de datos"), ("web", "Servidor web"))

_requests = deque(maxlen=50000)
_state = {"live": None, "cpu_ticks": [], "net_prev": None, "net_minute": None, "procs": {}, "procs_at": 0, "storage": None, "storage_at": 0}


class RequestStatsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].startswith("/api/admin/performance"):
            return await self.app(scope, receive, send)
        start = time.monotonic()
        recorded = False

        def record(is_error: bool):
            nonlocal recorded
            if not recorded:
                recorded = True
                _requests.append((time.time(), (time.monotonic() - start) * 1000, is_error))

        async def wrapped(message):
            if message["type"] == "http.response.start":
                record(message["status"] >= 500)
            await send(message)

        try:
            await self.app(scope, receive, wrapped)
        except Exception:
            record(True)
            raise


def activity(window: int = 60) -> dict:
    since = time.time() - window
    rows = [r for r in list(_requests) if r[0] >= since]
    times = sorted(r[1] for r in rows)
    errors = sum(1 for r in rows if r[2])
    n = len(rows)
    return {
        "rpm": round(n * 60 / window),
        "avg_ms": round(sum(times) / n, 1) if n else None,
        "p95_ms": round(times[min(n - 1, int(n * 0.95))], 1) if n else None,
        "max_ms": round(times[-1], 1) if n else None,
        "errors": errors,
        "error_rate": round(errors * 100 / n, 2) if n else 0,
    }


def _aware(dt):
    return dt.replace(tzinfo=timezone.utc) if dt and dt.tzinfo is None else dt


def level_for(value: float):
    return "critical" if value >= CRIT else "warning" if value >= WARN else None


def _net_totals():
    rx = tx = 0
    for name, c in psutil.net_io_counters(pernic=True).items():
        if name != "lo":
            rx += c.bytes_recv
            tx += c.bytes_sent
    return rx, tx


def _scan_components():
    me = psutil.Process()
    found = {"app": {me.pid: me}, "database": {}, "web": {}}
    family = me.children(recursive=True)
    parent = me.parent()
    try:
        if parent and any(k in " ".join(parent.cmdline()).lower() for k in ("uvicorn", "gunicorn")):
            family += [parent] + parent.children(recursive=True)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    for p in family:
        found["app"][p.pid] = p
    for p in psutil.process_iter(["name"]):
        name = (p.info["name"] or "").lower()
        if name.startswith("mongod"):
            found["database"][p.pid] = p
        elif name.startswith(WEB_NAMES):
            found["web"][p.pid] = p
    old = _state["procs"]
    for key, procs in found.items():
        for pid in procs:
            if pid in old.get(key, {}):
                procs[pid] = old[key][pid]
    _state["procs"] = found


def _component_usage(total_mem: int) -> list:
    cores = psutil.cpu_count() or 1
    out = []
    for key, label in COMPONENTS:
        procs = _state["procs"].get(key, {})
        cpu = mem = count = 0
        for p in list(procs.values()):
            try:
                with p.oneshot():
                    cpu += p.cpu_percent(None)
                    mem += p.memory_info().rss
                count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                procs.pop(p.pid, None)
        if count == 0:
            out.append({"key": key, "label": label, "available": False})
        else:
            out.append({
                "key": key, "label": label, "available": True, "processes": count,
                "cpu_percent": round(cpu / cores, 1),
                "memory_bytes": mem,
                "memory_percent": round(mem * 100 / total_mem, 1),
            })
    return out


def _dir_size(path: Path) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


async def _storage() -> dict:
    database = None
    try:
        stats = await db.command("dbStats")
        database = int(stats.get("storageSize", 0) + stats.get("indexSize", 0))
    except Exception as e:
        logger.warning(f"No se pudo leer el tamaño de la base de datos: {e}")
    uploads = await asyncio.to_thread(_dir_size, UPLOAD_DIR)
    backups = await asyncio.to_thread(_dir_size, BACKUP_DIR) if BACKUP_DIR.is_dir() else None
    return {"database": database, "uploads": uploads, "backups": backups}


async def tick() -> dict:
    now = time.time()
    cpu = psutil.cpu_percent(None)
    vm = psutil.virtual_memory()
    sw = psutil.swap_memory()
    du = psutil.disk_usage(str(UPLOAD_DIR))
    rx, tx = _net_totals()
    prev = _state["net_prev"]
    elapsed = now - prev[0] if prev else 0
    net_in = max(0, (rx - prev[1]) / elapsed) if elapsed > 0 else 0
    net_out = max(0, (tx - prev[2]) / elapsed) if elapsed > 0 else 0
    _state["net_prev"] = (now, rx, tx)
    if _state["net_minute"] is None:
        _state["net_minute"] = (now, rx, tx)
    if now - _state["procs_at"] > 60:
        _state["procs_at"] = now
        await asyncio.to_thread(_scan_components)
    if now - _state["storage_at"] > 300:
        _state["storage_at"] = now
        _state["storage"] = await _storage()
    _state["cpu_ticks"].append(cpu)
    storage = _state["storage"] or {}
    local_db = bool(_state["procs"].get("database"))
    live = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "cpu": {"percent": round(cpu, 1), "cores": psutil.cpu_count() or 1, "load": [round(x, 2) for x in psutil.getloadavg()]},
        "memory": {
            "percent": round(vm.percent, 1), "used": vm.total - vm.available, "available": vm.available, "total": vm.total,
            "swap_used": sw.used, "swap_total": sw.total, "swap_percent": round(sw.percent, 1),
        },
        "disk": {"percent": round(du.percent, 1), "used": du.used, "free": du.free, "total": du.total},
        "network": {"in_bps": round(net_in), "out_bps": round(net_out), "total_in": rx, "total_out": tx},
        "uptime_seconds": int(now - psutil.boot_time()),
        "components": _component_usage(vm.total),
        "storage": [
            {"key": k, "label": label, "available": storage.get(k) is not None, "bytes": storage.get(k),
             "disk_percent": round(storage[k] * 100 / du.total, 2) if storage.get(k) is not None and on_disk else None}
            for k, label, on_disk in (("database", "Base de datos", local_db), ("uploads", "Archivos subidos por clientes", True), ("backups", "Respaldos", True))
        ],
    }
    _state["live"] = live
    return live


async def _notify(alert: dict, kind: str, value: float, now: datetime):
    resource, level = RESOURCE_LABELS[alert["resource"]], LEVEL_LABELS[alert["level"]]
    limit = LEVEL_LIMITS[alert["level"]]
    prefix = "Recordatorio: " if kind == "reminder" else ""
    subject = f"[OnBuySolutions] {prefix}{level}: {resource} al {value:.0f} % (límite {limit} %)"
    sustained = "" if alert["resource"] == "disk" else f" de forma sostenida durante {SUSTAIN_MINUTES} minutos"
    html = (
        f"<h2>{prefix}{level}: {resource} del servidor</h2>"
        f"<p>El uso de <b>{resource}</b> está en <b>{value:.1f} %</b>{sustained}. "
        f"El límite del nivel «{level}» es <b>{limit} %</b>.</p>"
        f"<p>Inicio del aviso: {_aware(alert['started_at']).strftime('%d/%m/%Y %H:%M')} UTC.</p>"
        "<p>Revisa la pestaña «Rendimiento» del panel de administración para ver el detalle y decidir si hace falta ampliar el servidor.</p>"
    )
    to = os.environ.get("ADMIN_EMAIL", "admin@onbuysolutions.com")
    result = await send_email(to, subject, html)
    await db.perf_alerts.update_one(
        {"_id": alert["_id"]},
        {"$set": {"last_email_at": now, "email_status": result["status"]}, "$addToSet": {"emailed_levels": alert["level"]}},
    )


async def _apply_alert(resource: str, level, clear: bool, value: float, now: datetime):
    current = await db.perf_alerts.find_one({"resource": resource, "ended_at": None})
    if not current:
        if not level:
            return
        alert = {
            "resource": resource, "level": level, "max_level": level, "started_at": now, "ended_at": None,
            "value": value, "peak": value, "emailed_levels": [], "last_email_at": None, "email_status": None,
        }
        alert["_id"] = (await db.perf_alerts.insert_one(alert)).inserted_id
        await _notify(alert, "new", value, now)
        return
    if clear:
        await db.perf_alerts.update_one({"_id": current["_id"]}, {"$set": {"ended_at": now, "value": value}})
        return
    changes = {"value": value, "peak": max(current["peak"], value)}
    if level:
        changes["level"] = current["level"] = level
    escalated = level == "critical" and "critical" not in current["emailed_levels"]
    if escalated:
        changes["max_level"] = "critical"
    await db.perf_alerts.update_one({"_id": current["_id"]}, {"$set": changes})
    last = _aware(current.get("last_email_at"))
    if escalated:
        await _notify(current, "new", value, now)
    elif last and now - last >= timedelta(hours=REMINDER_HOURS):
        await _notify(current, "reminder", value, now)


async def evaluate_alerts(sample: dict):
    now = sample["ts"]
    rows = await db.perf_samples.find({"ts": {"$gt": now - timedelta(minutes=SUSTAIN_MINUTES)}}).to_list(SUSTAIN_MINUTES + 5)
    sustained = len(rows) >= SUSTAIN_MINUTES
    for resource in ("cpu", "memory"):
        values = [r[resource] for r in rows]
        level = level_for(min(values)) if sustained else None
        await _apply_alert(resource, level, sustained and max(values) < WARN, sample[resource], now)
    disk = sample["disk"]
    await _apply_alert("disk", level_for(disk), disk < WARN - DISK_CLEAR_MARGIN, disk, now)


async def record_minute(minute: datetime):
    live = _state["live"]
    ticks, _state["cpu_ticks"] = _state["cpu_ticks"], []
    start = _state["net_minute"]
    now, rx, tx = _state["net_prev"]
    _state["net_minute"] = (now, rx, tx)
    span = now - start[0]
    act = activity(60)
    sample = {
        "_id": minute, "ts": minute,
        "cpu": round(sum(ticks) / len(ticks), 1) if ticks else live["cpu"]["percent"],
        "memory": live["memory"]["percent"], "swap": live["memory"]["swap_percent"], "disk": live["disk"]["percent"],
        "load1": live["cpu"]["load"][0],
        "net_in": round(max(0, rx - start[1]) / span) if span > 0 else 0,
        "net_out": round(max(0, tx - start[2]) / span) if span > 0 else 0,
        "rpm": act["rpm"], "avg_ms": act["avg_ms"], "p95_ms": act["p95_ms"], "errors": act["errors"],
    }
    try:
        await db.perf_samples.insert_one(sample)
    except DuplicateKeyError:
        return
    await evaluate_alerts(sample)


async def monitor_loop():
    await db.perf_samples.create_index("ts", expireAfterSeconds=RETENTION_DAYS * 86400)
    await db.perf_alerts.create_index("ended_at", expireAfterSeconds=RETENTION_DAYS * 86400)
    await db.perf_alerts.create_index([("resource", 1), ("ended_at", 1)])
    psutil.cpu_percent(None)
    last_minute = None
    while True:
        await asyncio.sleep(TICK_SECONDS)
        try:
            await tick()
            minute = datetime.now(timezone.utc).replace(second=0, microsecond=0)
            if last_minute is not None and minute != last_minute:
                await record_minute(minute)
            last_minute = minute
        except Exception as e:
            logger.error(f"Error en el monitor de rendimiento: {e}")


async def email_configured() -> bool:
    return bool((await get_app_settings()).get("resend_api_key"))
