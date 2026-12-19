"""Iteration 62 — créditos globales por usuario + ajuste manual admin + cupones + aviso saldo bajo.

Agrupa todo en una clase para que xdist (loadscope) lo ejecute en un solo worker: estado compartido entre tests.
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

import pytest
import requests
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
from bson import ObjectId  # noqa: E402
from security import hash_password  # noqa: E402

# Usamos pymongo síncrono para operaciones directas en DB (motor crea el loop bound a sí mismo)
_mongo = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
_dbname = os.environ.get("DB_NAME") or open("/app/backend/.env").read().split("DB_NAME=")[1].split("\n")[0].strip().strip('"')
sdb = _mongo[_dbname]

# Loop para notify_low_balance que usa motor: usamos uno solo persistente.
_motor_loop = asyncio.new_event_loop()


def run_async(coro):
    return _motor_loop.run_until_complete(coro)

def _load_backend_url():
    url = os.environ.get("REACT_APP_BACKEND_URL")
    if url:
        return url.rstrip("/")
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                return line.split("=", 1)[1].strip().rstrip("/")
    raise RuntimeError("REACT_APP_BACKEND_URL no configurado")


BASE_URL = _load_backend_url()
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PW = "OnBuy2026!"


def _login(session: requests.Session, email: str, password: str):
    r = session.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, r.text
    token = session.cookies.get("access_token")
    assert token
    session.headers["Authorization"] = f"Bearer {token}"


@pytest.fixture(scope="module")
def state():
    # Crear un cliente nuevo directo en Mongo (sync pymongo)
    email = f"test_wallet_{uuid.uuid4().hex[:8]}@ejemplo.com"
    pw = "Wallet2026!"
    res = sdb.users.insert_one({
        "email": email,
        "password_hash": hash_password(pw),
        "name": "TEST Wallet User",
        "role": "cliente",
        "email_verified": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    uid = str(res.inserted_id)

    admin = requests.Session(); _login(admin, ADMIN_EMAIL, ADMIN_PW)
    client = requests.Session(); _login(client, email, pw)

    st = {"email": email, "pw": pw, "uid": uid, "admin": admin, "client": client, "coupons": [], "cases": []}
    yield st

    # Teardown
    for cid in st["coupons"]:
        try: admin.delete(f"{API}/admin/coupons/{cid}", timeout=20)
        except Exception: pass
    try: admin.delete(f"{API}/admin/users/{uid}", timeout=30)
    except Exception: pass
    sdb.coupon_redemptions.delete_many({"user_id": uid})
    sdb.payments.delete_many({"user_id": uid})
    sdb.credit_adjustments.delete_many({"user_id": uid})
    sdb.users.delete_one({"_id": ObjectId(uid)})


class TestGlobalWallet:
    """Pagos con saldo global por usuario."""

    def test_01_two_cases_show_trial(self, state):
        c = state["client"]
        a = c.post(f"{API}/cases", json={"title": "TEST_Caso_A"}, timeout=30).json()
        b = c.post(f"{API}/cases", json={"title": "TEST_Caso_B"}, timeout=30).json()
        state["cases"] = [a, b]
        assert a["credits_left"] == 50 and a["payment_status"] == "prueba", a
        assert b["credits_left"] == 50 and b["payment_status"] == "prueba", b

    def test_02_first_offer_is_chat_1200(self, state):
        case_id = state["cases"][0]["id"]
        off = state["client"].get(f"{API}/payments/case-offer/{case_id}", timeout=30).json()
        assert off["plan"] == "chat" and off["credits"] == 1200, off

    def test_03_manual_payment_then_approve_grants_global(self, state):
        c, adm = state["client"], state["admin"]
        case_a = state["cases"][0]
        billing = {"full_name": "TEST", "dni": "12345678", "email": state["email"], "doc_type": "boleta", "ruc": "", "business_name": ""}
        r = c.post(f"{API}/payments/manual", json={"item_id": case_a["id"], "currency": "PEN", "billing": billing}, timeout=30)
        assert r.status_code == 200, r.text
        ref = r.json()["reference"]

        # Segunda solicitud desde el otro caso debe fallar
        r2 = c.post(f"{API}/payments/manual", json={"item_id": state["cases"][1]["id"], "currency": "PEN", "billing": billing}, timeout=30)
        assert r2.status_code == 400, r2.text

        # Buscar el pago en db y aprobar
        pay = sdb.payments.find_one({"order_id": ref})
        assert pay
        ar = adm.post(f"{API}/payments/manual/{pay['_id']}/approve", timeout=30)
        assert ar.status_code == 200, ar.text

        # Todos los casos deben pasar a autorizada y credits_left=1250
        cases = c.get(f"{API}/cases", timeout=30).json()
        for ca in cases:
            assert ca["credits_left"] == 1250 and ca["payment_status"] == "autorizada", ca

    def test_04_new_case_already_enabled(self, state):
        d = state["client"].post(f"{API}/cases", json={"title": "TEST_Caso_C"}, timeout=30).json()
        state["cases"].append(d)
        assert d["credits_left"] == 1250 and d["payment_status"] == "autorizada", d

    def test_05_offer_is_now_extra_600(self, state):
        off = state["client"].get(f"{API}/payments/case-offer/{state['cases'][-1]['id']}", timeout=30).json()
        assert off["plan"] == "extra" and off["credits"] == 600, off


class TestAdminWalletAdjust:
    def test_06_admin_users_includes_credits(self, state):
        rows = state["admin"].get(f"{API}/admin/users", timeout=30).json()
        me = next((u for u in rows if u["id"] == state["uid"]), None)
        assert me is not None
        assert me["credits_left"] == 1250 and me["paid"] is True, me
        adm_row = next((u for u in rows if u["role"] == "admin"), None)
        assert adm_row and adm_row["credits_left"] is None, adm_row

    def test_07_adjust_add_100(self, state):
        r = state["admin"].post(f"{API}/admin/users/{state['uid']}/credits",
                                json={"delta": 100, "reason": "bono por prueba"}, timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["credits_left"] == 1350, r.json()

        # cliente lo ve en sus casos
        cases = state["client"].get(f"{API}/cases", timeout=30).json()
        assert all(c["credits_left"] == 1350 for c in cases), [c["credits_left"] for c in cases]

    def test_08_adjust_subtract_excess_returns_400(self, state):
        r = state["admin"].post(f"{API}/admin/users/{state['uid']}/credits",
                                json={"delta": -99999, "reason": "intento"}, timeout=30)
        assert r.status_code == 400, r.text

    def test_09_adjust_delta_zero_returns_400(self, state):
        r = state["admin"].post(f"{API}/admin/users/{state['uid']}/credits",
                                json={"delta": 0, "reason": "nada"}, timeout=30)
        assert r.status_code == 400, r.text

    def test_10_adjust_short_reason_returns_422(self, state):
        r = state["admin"].post(f"{API}/admin/users/{state['uid']}/credits",
                                json={"delta": 10, "reason": "ab"}, timeout=30)
        assert r.status_code == 422, r.text

    def test_11_adjust_admin_user_returns_400(self, state):
        rows = state["admin"].get(f"{API}/admin/users", timeout=30).json()
        admin_id = next(u["id"] for u in rows if u["role"] == "admin")
        r = state["admin"].post(f"{API}/admin/users/{admin_id}/credits",
                                json={"delta": 10, "reason": "test admin"}, timeout=30)
        assert r.status_code == 400, r.text

    def test_12_adjust_nonexistent_user_returns_404(self, state):
        r = state["admin"].post(f"{API}/admin/users/{ObjectId()}/credits",
                                json={"delta": 10, "reason": "test fake"}, timeout=30)
        assert r.status_code == 404, r.text

    def test_13_non_admin_forbidden(self, state):
        r = state["client"].post(f"{API}/admin/users/{state['uid']}/credits",
                                 json={"delta": 10, "reason": "test non admin"}, timeout=30)
        assert r.status_code == 403, r.text

    def test_14_credit_history_lists_adjustment(self, state):
        r = state["admin"].get(f"{API}/admin/users/{state['uid']}/credits", timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["credits_left"] == 1350
        adj = data["adjustments"]
        assert len(adj) >= 1
        latest = adj[0]
        for k in ("delta", "reason", "balance_after", "admin_email", "created_at"):
            assert k in latest, latest
        assert latest["delta"] == 100 and latest["balance_after"] == 1350
        assert latest["admin_email"] == ADMIN_EMAIL

    def test_15_manual_credit_add_does_not_change_paid_flag(self, state):
        email2 = f"test_adj_{uuid.uuid4().hex[:6]}@ejemplo.com"
        res = sdb.users.insert_one({
            "email": email2, "password_hash": hash_password("x"), "name": "TEST adj",
            "role": "cliente", "email_verified": True, "created_at": "2026-12-16",
        })
        uid2 = str(res.inserted_id)
        try:
            r = state["admin"].post(f"{API}/admin/users/{uid2}/credits",
                                    json={"delta": 200, "reason": "regalo bienvenida"}, timeout=30)
            assert r.status_code == 200
            rows = state["admin"].get(f"{API}/admin/users", timeout=30).json()
            me = next(u for u in rows if u["id"] == uid2)
            assert me["credits_left"] == 200 and me["paid"] is False, me
        finally:
            state["admin"].delete(f"{API}/admin/users/{uid2}", timeout=30)
            sdb.credit_adjustments.delete_many({"user_id": uid2})


class TestCoupons:
    def _create(self, state, **kw):
        base = {"code": f"TESTC{uuid.uuid4().hex[:6].upper()}", "discount_type": "percent",
                "value": 20, "applies_to": "all", "max_uses_per_user": 1, "active": True}
        base.update(kw)
        r = state["admin"].post(f"{API}/admin/coupons", json=base, timeout=30)
        assert r.status_code == 200, r.text
        cid = r.json()["id"]
        state["coupons"].append(cid)
        return r.json()

    def test_16_percent_discount_on_offer(self, state):
        c = self._create(state, value=20)
        case_id = state["cases"][-1]["id"]
        r = state["client"].get(f"{API}/payments/case-offer/{case_id}", params={"coupon": c["code"]}, timeout=30)
        assert r.status_code == 200, r.text
        off = r.json()
        assert "coupon" in off and off["coupon"]["code"] == c["code"]
        # amount_usd rebajado
        base = state["client"].get(f"{API}/payments/case-offer/{case_id}", timeout=30).json()
        assert off["amount_usd"] < base["amount_usd"]

    def test_17_invalid_coupon_returns_400(self, state):
        case_id = state["cases"][-1]["id"]
        r = state["client"].get(f"{API}/payments/case-offer/{case_id}", params={"coupon": "NOEXISTE"}, timeout=30)
        assert r.status_code == 400, r.text

    def test_18_first_purchase_only_rejected_after_purchase(self, state):
        c = self._create(state, value=10, first_purchase_only=True, applies_to="chat")
        case_id = state["cases"][-1]["id"]
        r = state["client"].get(f"{API}/payments/case-offer/{case_id}", params={"coupon": c["code"]}, timeout=30)
        # Cliente ya compró, además applies_to="chat" pero el plan es "extra"
        assert r.status_code == 400, r.text

    def test_19_applies_to_extra_rejected_on_first_purchase(self, state):
        email3 = f"test_cp_{uuid.uuid4().hex[:6]}@ejemplo.com"
        pw = "x"
        res = sdb.users.insert_one({
            "email": email3, "password_hash": hash_password(pw), "name": "TEST cp",
            "role": "cliente", "email_verified": True, "created_at": "2026-12-16",
        })
        uid3 = str(res.inserted_id)
        s2 = requests.Session(); _login(s2, email3, pw)
        try:
            case = s2.post(f"{API}/cases", json={"title": "test_cp_case"}, timeout=30).json()
            c = self._create(state, value=15, applies_to="extra")
            r = s2.get(f"{API}/payments/case-offer/{case['id']}", params={"coupon": c["code"]}, timeout=30)
            assert r.status_code == 400, r.text
        finally:
            state["admin"].delete(f"{API}/admin/users/{uid3}", timeout=30)

    def test_20_100_percent_coupon_free_activation(self, state):
        email4 = f"test_cp100_{uuid.uuid4().hex[:6]}@ejemplo.com"
        pw = "x"
        res = sdb.users.insert_one({
            "email": email4, "password_hash": hash_password(pw), "name": "TEST cp100",
            "role": "cliente", "email_verified": True, "created_at": "2026-12-16",
        })
        uid4 = str(res.inserted_id)
        s3 = requests.Session(); _login(s3, email4, pw)
        try:
            case = s3.post(f"{API}/cases", json={"title": "test_cp100_case"}, timeout=30).json()
            c = self._create(state, value=100, applies_to="chat", bonus_credits=50)
            r = s3.post(f"{API}/payments/free", json={"item_id": case["id"], "coupon": c["code"]}, timeout=30)
            assert r.status_code == 200, r.text
            # Verifica que los créditos están en el saldo global
            cases = s3.get(f"{API}/cases", timeout=30).json()
            left = cases[0]["credits_left"]
            assert cases[0]["payment_status"] == "autorizada"
            # plan chat 1200 + bonus 50 = 1250 (50 iniciales ya existen pero "paid" ahora true → wallet_left=total-used)
            assert left >= 1250, f"saldo tras cupón 100%: {left}"

            # max_uses_per_user=1: segundo intento falla
            r2 = s3.get(f"{API}/payments/case-offer/{case['id']}", params={"coupon": c["code"]}, timeout=30)
            assert r2.status_code == 400, r2.text

            # Redemption listado
            red = state["admin"].get(f"{API}/admin/coupons/{c['id']}/redemptions", timeout=30).json()
            assert len(red) == 1 and red[0]["user_email"] == email4
            lst = state["admin"].get(f"{API}/admin/coupons", timeout=30).json()
            mine = next(x for x in lst if x["id"] == c["id"])
            assert mine["uses"] == 1
        finally:
            state["admin"].delete(f"{API}/admin/users/{uid4}", timeout=30)


class TestPayPal:
    def test_21_config_or_controlled_503(self, state):
        r = state["admin"].get(f"{API}/payments/config", timeout=30)
        assert r.status_code in (200, 503), r.text
        if r.status_code == 200:
            data = r.json()
            assert "client_id" in data and "mode" in data
        else:
            assert "no están configurados" in r.text.lower() or "paypal" in r.text.lower()

    def test_22_create_order_returns_200_or_controlled_error(self, state):
        # usamos un caso del cliente
        case_id = state["cases"][0]["id"]
        billing = {"full_name": "TEST", "dni": "12345678", "email": state["email"], "doc_type": "boleta", "ruc": "", "business_name": ""}
        r = state["client"].post(f"{API}/payments/create-order",
                                 json={"item_type": "case", "item_id": case_id, "billing": billing}, timeout=60)
        # Sin credenciales PayPal preview → 503 controlado; con credenciales → 200/201/502
        assert r.status_code in (200, 201, 502, 503), f"inesperado: {r.status_code} {r.text[:200]}"
        assert r.status_code != 500, f"500 no controlado: {r.text[:200]}"


class TestLowBalanceNotify:
    """Unit test de notify_low_balance con monkeypatch de send_email."""

    def test_23_low_balance_logic(self, state):
        # Importar motor y credits con el loop correcto
        asyncio.set_event_loop(_motor_loop)
        import credits as credits_mod
        from core import db as mdb
        sent = []

        async def fake_send(to, subject, body, *a, **kw):
            sent.append({"to": to, "subject": subject, "status": "sent"})
            return {"status": "sent", "email_id": "fake"}

        orig = credits_mod.send_email
        credits_mod.send_email = fake_send
        try:
            uid_obj = ObjectId(state["uid"])
            # Caso 1: paid=False → no envía
            sdb.users.update_one({"_id": uid_obj}, {"$set": {"paid": False, "credits_total": 100, "credits_used": 0, "low_balance_notified": False}})
            owner = run_async(mdb.users.find_one({"_id": uid_obj}))
            run_async(credits_mod.notify_low_balance(owner))
            assert len(sent) == 0, "No debería enviar si paid=False"

            # Caso 2: paid=True, saldo >= 150 → no envía
            sdb.users.update_one({"_id": uid_obj}, {"$set": {"paid": True, "credits_total": 200, "credits_used": 0, "low_balance_notified": False}})
            owner = run_async(mdb.users.find_one({"_id": uid_obj}))
            run_async(credits_mod.notify_low_balance(owner))
            assert len(sent) == 0, "No debería enviar si saldo>=150"

            # Caso 3: paid=True, saldo < 150 → envía una vez
            sdb.users.update_one({"_id": uid_obj}, {"$set": {"paid": True, "credits_total": 100, "credits_used": 10, "low_balance_notified": False}})
            owner = run_async(mdb.users.find_one({"_id": uid_obj}))
            run_async(credits_mod.notify_low_balance(owner))
            assert len(sent) == 1, f"Debería enviar una vez: {sent}"
            u = sdb.users.find_one({"_id": uid_obj})
            assert u.get("low_balance_notified") is True

            # Reintentar no reenvía
            run_async(credits_mod.notify_low_balance(u))
            assert len(sent) == 1, "No debería reenviar si ya marcado"

            # add_credits resetea low_balance_notified
            run_async(credits_mod.add_credits(state["uid"], 500))
            u2 = sdb.users.find_one({"_id": uid_obj})
            assert u2.get("low_balance_notified") is False
        finally:
            credits_mod.send_email = orig

    def test_24_low_balance_skipped_keeps_flag_false(self, state):
        asyncio.set_event_loop(_motor_loop)
        import credits as credits_mod
        from core import db as mdb
        attempts = []

        async def skip_send(to, subject, body, *a, **kw):
            attempts.append(to)
            return {"status": "skipped", "reason": "sin_api_key"}

        orig = credits_mod.send_email
        credits_mod.send_email = skip_send
        try:
            uid_obj = ObjectId(state["uid"])
            sdb.users.update_one({"_id": uid_obj}, {"$set": {"paid": True, "credits_total": 100, "credits_used": 10, "low_balance_notified": False}})
            owner = run_async(mdb.users.find_one({"_id": uid_obj}))
            run_async(credits_mod.notify_low_balance(owner))
            assert len(attempts) == 1
            u = sdb.users.find_one({"_id": uid_obj})
            assert u.get("low_balance_notified") is False, "skipped debe resetear la marca"
            # Segunda llamada vuelve a intentar
            owner2 = run_async(mdb.users.find_one({"_id": uid_obj}))
            run_async(credits_mod.notify_low_balance(owner2))
            assert len(attempts) == 2
        finally:
            credits_mod.send_email = orig


class TestOpenGraph:
    def test_25_og_image_meta(self, state):
        r = requests.get(BASE_URL + "/", timeout=30)
        assert r.status_code == 200
        html = r.text
        assert 'property="og:image"' in html and "onbuysolutions.com/og-image.jpg" in html, "falta og:image apuntando a onbuysolutions.com/og-image.jpg"
        assert '"og:image:width" content="1200"' in html or "og:image:width\" content=\"1200" in html
        assert "og:image:height" in html and "630" in html
        assert "summary_large_image" in html

    def test_26_og_image_served(self, state):
        r = requests.get(f"{BASE_URL}/og-image.jpg", timeout=30)
        assert r.status_code == 200, r.status_code
        assert "image/jpeg" in r.headers.get("content-type", ""), r.headers
        # Verificamos dimensiones 1200x630 leyendo JPEG SOFn
        data = r.content
        i = 2
        w = h = None
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1; continue
            marker = data[i+1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h = int.from_bytes(data[i+5:i+7], "big")
                w = int.from_bytes(data[i+7:i+9], "big")
                break
            seg_len = int.from_bytes(data[i+2:i+4], "big")
            i += 2 + seg_len
        assert (w, h) == (1200, 630), f"dimensiones: {w}x{h}"
