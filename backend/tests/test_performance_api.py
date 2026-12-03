"""Tests de API para /api/admin/performance/* (acceso, estructura y consistencia)."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
assert BASE_URL, "REACT_APP_BACKEND_URL requerido"

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}


def login(creds):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, f"login {creds['email']}: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin():
    return login(ADMIN)


@pytest.fixture(scope="module")
def client():
    return login(CLIENT)


# --- Acceso ---
def test_live_requires_auth():
    r = requests.get(f"{BASE_URL}/api/admin/performance/live", timeout=20)
    assert r.status_code == 401


def test_live_forbidden_for_client(client):
    r = client.get(f"{BASE_URL}/api/admin/performance/live", timeout=20)
    assert r.status_code == 403


def test_history_invalid_range(admin):
    r = admin.get(f"{BASE_URL}/api/admin/performance/history?range=bad", timeout=20)
    assert r.status_code == 400


# --- Status & alerts ---
def test_status_ok(admin):
    r = admin.get(f"{BASE_URL}/api/admin/performance/status", timeout=20)
    assert r.status_code == 200
    data = r.json()
    assert data["level"] in ("normal", "warning", "critical")
    assert isinstance(data["active"], list)


def test_alerts_ok(admin):
    r = admin.get(f"{BASE_URL}/api/admin/performance/alerts", timeout=20)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# --- /live structure ---
def test_live_structure(admin):
    r = admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=30)
    assert r.status_code == 200
    d = r.json()
    for k in ("cpu", "memory", "disk", "network", "uptime_seconds", "components",
              "storage", "activity", "status", "thresholds", "email_configured"):
        assert k in d, f"falta {k}"
    cpu = d["cpu"]
    assert 0 <= cpu["percent"] <= 100
    assert cpu["cores"] >= 1
    assert isinstance(cpu["load"], list) and len(cpu["load"]) == 3
    mem = d["memory"]
    assert 0 <= mem["percent"] <= 100
    assert abs((mem["used"] + mem["available"]) - mem["total"]) <= mem["total"] * 0.02
    for k in ("swap_used", "swap_total", "swap_percent"):
        assert k in mem
    disk = d["disk"]
    assert 0 <= disk["percent"] <= 100
    assert abs((disk["used"] + disk["free"]) - disk["total"]) <= disk["total"] * 0.05
    net = d["network"]
    for k in ("in_bps", "out_bps", "total_in", "total_out"):
        assert k in net
    comps = d["components"]
    keys = {c["key"] for c in comps}
    assert keys == {"app", "database", "web"}
    for c in comps:
        assert "available" in c
        if c["available"]:
            for k in ("cpu_percent", "memory_bytes", "memory_percent"):
                assert k in c
    storage = d["storage"]
    keys = {s["key"] for s in storage}
    assert keys == {"database", "uploads", "backups"}
    # backups: no debe traer número en este entorno
    backups = next(s for s in storage if s["key"] == "backups")
    assert backups["available"] is False
    assert backups.get("bytes") in (None,)
    # thresholds
    th = d["thresholds"]
    assert th["warning"] == 80 and th["critical"] == 90 and th["sustain_minutes"] == 10
    # email_configured bool
    assert isinstance(d["email_configured"], bool)


def test_live_updated_at_changes(admin):
    r1 = admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=20).json()
    time.sleep(6.5)
    r2 = admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=20).json()
    assert r1["updated_at"] != r2["updated_at"]


# --- Activity counting ---
def test_activity_rpm_increases_and_excludes_perf(admin):
    before = admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=20).json()["activity"]["rpm"]
    # 20 llamadas a endpoints normales
    for _ in range(20):
        requests.get(f"{BASE_URL}/api/", timeout=10)
    # 4xx (no debe contar como error)
    r_err = requests.get(f"{BASE_URL}/api/blog/does-not-exist-xyz", timeout=10)
    assert r_err.status_code in (400, 401, 403, 404, 422)
    # varias llamadas a /live (NO deben contarse)
    for _ in range(5):
        admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=10)
    after = admin.get(f"{BASE_URL}/api/admin/performance/live", timeout=20).json()
    assert after["activity"]["rpm"] >= before + 15, f"rpm antes={before} después={after['activity']['rpm']}"
    # error_rate debería ser 0 por el 4xx (sólo cuentan 5xx como error)
    assert after["activity"]["errors"] == 0 or after["activity"]["error_rate"] == 0


# --- History ---
@pytest.mark.parametrize("rng,step,approx_points", [("1h", 60, 60), ("24h", 600, 144), ("7d", 3600, 168)])
def test_history_ranges(admin, rng, step, approx_points):
    r = admin.get(f"{BASE_URL}/api/admin/performance/history?range={rng}", timeout=30)
    assert r.status_code == 200
    d = r.json()
    assert d["range"] == rng and d["step_seconds"] == step
    pts = d["points"]
    assert approx_points - 2 <= len(pts) <= approx_points + 2, f"{rng}: {len(pts)} puntos"
    # t en ms y paso correcto
    if len(pts) >= 2:
        delta_ms = pts[1]["t"] - pts[0]["t"]
        assert delta_ms == step * 1000
    # stats presenta campos esperados
    for f in ("cpu", "memory", "disk", "net_in", "net_out", "rpm"):
        assert f in d["stats"]


# --- MongoDB indices ---
def test_mongo_ttl_indices():
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        import asyncio
    except ImportError:
        pytest.skip("motor no disponible")
    mongo = os.environ.get("MONGO_URL")
    dbname = os.environ.get("DB_NAME")
    if not mongo or not dbname:
        pytest.skip("MONGO_URL/DB_NAME no configurados")

    async def check():
        c = AsyncIOMotorClient(mongo)
        db = c[dbname]
        s_idx = await db.perf_samples.index_information()
        a_idx = await db.perf_alerts.index_information()
        c.close()
        return s_idx, a_idx

    s_idx, a_idx = asyncio.run(check())
    # perf_samples TTL sobre 'ts' con 604800
    ttl_samples = [v for v in s_idx.values() if v.get("expireAfterSeconds") == 604800
                   and any(k == "ts" for k, _ in v.get("key", []))]
    assert ttl_samples, f"Falta índice TTL en perf_samples.ts (604800): {s_idx}"
    # perf_alerts TTL sobre 'ended_at'
    ttl_alerts = [v for v in a_idx.values() if v.get("expireAfterSeconds") == 604800
                  and any(k == "ended_at" for k, _ in v.get("key", []))]
    assert ttl_alerts, f"Falta índice TTL en perf_alerts.ended_at: {a_idx}"
