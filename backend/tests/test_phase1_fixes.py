"""FASE 1 fixes: double-charge, sessions, password min 8, rate-limit by real IP, name escape."""
import os
import time
import uuid
import asyncio
import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if "REACT_APP_BACKEND_URL" in os.environ else None
if not BASE:
    # read from frontend/.env
    with open("/app/frontend/.env") as f:
        for ln in f:
            if ln.startswith("REACT_APP_BACKEND_URL"):
                BASE = ln.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE}/api"

MONGO = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
DB = MONGO[os.environ.get("DB_NAME", "onbuy_database")]

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PW = "OnBuy2026!"
CLI_EMAIL = "cliente.prueba@ejemplo.com"
CLI_PW = "Cliente2026!"


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=20)
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLI_EMAIL, CLI_PW)


@pytest.fixture(scope="module")
def admin_sess():
    return _login(ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture
def case_id(client_sess):
    r = client_sess.post(f"{API}/cases", json={"title": "TEST_phase1 " + uuid.uuid4().hex[:6], "description": "Test"})
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    # Enable in DB: autorizada, budget 1 USD, limit 5 msgs
    DB.cases.update_one(
        {"_id": ObjectId(cid)},
        {"$set": {"payment_status": "autorizada", "budget_usd": 1.0, "spent_usd": 0.0,
                  "messages_limit": 5, "messages_used": 0}},
    )
    yield cid
    # cleanup
    try:
        client_sess.delete(f"{API}/cases/{cid}")
    except Exception:
        pass


# ---------------- Double-charge bug ----------------

class TestDoubleChargeFix:
    def test_disconnect_then_retry_same_client_msg_id(self, client_sess, case_id):
        """Corta la conexión a los 4s, espera, verifica que messages_used==1 y reintento devuelve respuesta."""
        cmid = uuid.uuid4().hex
        # send chat with max-time 4s via requests (timeout)
        try:
            client_sess.post(
                f"{API}/cases/{case_id}/chat",
                data={"text": "Explica brevemente qué es la Ley 27157.", "client_msg_id": cmid},
                timeout=4,
                stream=True,
            )
        except requests.exceptions.ReadTimeout:
            pass
        except requests.exceptions.ChunkedEncodingError:
            pass
        # wait for background task to finish (gemini can take 20-60s)
        time.sleep(70)
        r = client_sess.get(f"{API}/cases/{case_id}")
        assert r.status_code == 200
        data = r.json()
        used = data["case"]["messages_used"]
        assert used == 1, f"messages_used should be 1 after disconnect+background completion, got {used}"
        # assistant reply persisted
        assistant_msgs = [m for m in data["messages"] if m["role"] == "assistant"]
        assert len(assistant_msgs) == 1, f"expected 1 assistant reply, got {len(assistant_msgs)}"
        # retry with same client_msg_id
        r2 = client_sess.post(
            f"{API}/cases/{case_id}/chat",
            data={"text": "Explica brevemente qué es la Ley 27157.", "client_msg_id": cmid},
            timeout=30,
        )
        assert r2.status_code == 200
        body = r2.text
        assert len(body) > 20, f"replay should return saved content, got: {body[:100]}"
        # messages_used still 1
        r3 = client_sess.get(f"{API}/cases/{case_id}")
        assert r3.json()["case"]["messages_used"] == 1

    def test_last_message_quota_no_402_on_retry(self, client_sess):
        """messages_limit=1, cortar y reintentar: no 402 QUOTA_EXHAUSTED."""
        r = client_sess.post(f"{API}/cases", json={"title": "TEST_phase1_q " + uuid.uuid4().hex[:6]})
        cid = r.json()["id"]
        DB.cases.update_one(
            {"_id": ObjectId(cid)},
            {"$set": {"payment_status": "autorizada", "budget_usd": 1.0, "spent_usd": 0.0,
                      "messages_limit": 1, "messages_used": 0}},
        )
        try:
            cmid = uuid.uuid4().hex
            try:
                client_sess.post(f"{API}/cases/{cid}/chat",
                                 data={"text": "¿Qué es un condominio?", "client_msg_id": cmid},
                                 timeout=4, stream=True)
            except (requests.exceptions.ReadTimeout, requests.exceptions.ChunkedEncodingError):
                pass
            time.sleep(70)
            # retry with same client_msg_id - must NOT be 402
            r2 = client_sess.post(f"{API}/cases/{cid}/chat",
                                  data={"text": "¿Qué es un condominio?", "client_msg_id": cmid},
                                  timeout=30)
            assert r2.status_code == 200, f"retry on last quota slot should succeed, got {r2.status_code} {r2.text[:200]}"
            cur = client_sess.get(f"{API}/cases/{cid}").json()
            assert cur["case"]["messages_used"] == 1
            # new client_msg_id now should 402
            r3 = client_sess.post(f"{API}/cases/{cid}/chat",
                                  data={"text": "Otra pregunta", "client_msg_id": uuid.uuid4().hex},
                                  timeout=30)
            assert r3.status_code == 402
        finally:
            client_sess.delete(f"{API}/cases/{cid}")


# ---------------- Sessions: password change/reset invalidates older sessions ----------------

class TestSessionInvalidation:
    def _create_user(self):
        email = f"test_sess_{uuid.uuid4().hex[:8]}@ejemplo.com"
        pw = "Prueba2026!"
        # create directly in DB, verified
        from datetime import datetime, timezone
        import bcrypt
        h = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
        res = DB.users.insert_one({
            "email": email, "name": "TEST session", "password_hash": h,
            "role": "cliente", "email_verified": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        return email, pw, str(res.inserted_id)

    def test_change_password_invalidates_other_sessions(self):
        email, pw, uid = self._create_user()
        try:
            sA = _login(email, pw)
            sB = _login(email, pw)
            # change pw from A
            r = sA.post(f"{API}/auth/change-password",
                        json={"current_password": pw, "new_password": "NuevaPw2026!"})
            assert r.status_code == 200, r.text
            # A should still be authenticated (new cookies)
            rA = sA.get(f"{API}/auth/me")
            assert rA.status_code == 200
            # B should be 401
            # Session B's JWT iat may equal password_changed_at second → allow a small sleep
            time.sleep(1.5)
            rB = sB.get(f"{API}/auth/me")
            assert rB.status_code == 401, f"B should be invalidated, got {rB.status_code}"
        finally:
            DB.users.delete_one({"_id": ObjectId(uid)})

    def test_reset_password_invalidates_sessions(self):
        email, pw, uid = self._create_user()
        try:
            sA = _login(email, pw)
            # force a reset code into DB
            from datetime import datetime, timezone, timedelta
            code = "123456"
            DB.users.update_one({"_id": ObjectId(uid)}, {"$set": {
                "reset_code": code,
                "reset_expires": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
                "reset_attempts": 0,
            }})
            r = requests.post(f"{API}/auth/reset-password",
                              json={"email": email, "code": code, "new_password": "ResetPw2026!"})
            assert r.status_code == 200, r.text
            time.sleep(1.5)
            rA = sA.get(f"{API}/auth/me")
            assert rA.status_code == 401
            # login with new pw works
            sC = _login(email, "ResetPw2026!")
            assert sC.get(f"{API}/auth/me").status_code == 200
        finally:
            DB.users.delete_one({"_id": ObjectId(uid)})


# ---------------- Password min 8 ----------------

class TestPasswordMinLength:
    def test_register_7char_rejected(self):
        r = requests.post(f"{API}/auth/register", json={
            "name": "TEST_short",
            "email": f"TEST_short_{uuid.uuid4().hex[:6]}@ejemplo.com",
            "password": "Short7!", "accepted_terms": True,
        })
        assert r.status_code == 422

    def test_change_password_7char_rejected(self, client_sess):
        r = client_sess.post(f"{API}/auth/change-password",
                             json={"current_password": CLI_PW, "new_password": "Short7!"})
        assert r.status_code == 422

    def test_reset_password_7char_rejected(self):
        r = requests.post(f"{API}/auth/reset-password",
                          json={"email": CLI_EMAIL, "code": "000000", "new_password": "Short7!"})
        assert r.status_code == 422

    def test_login_existing_still_works(self):
        s = _login(CLI_EMAIL, CLI_PW)
        assert s.get(f"{API}/auth/me").status_code == 200


# ---------------- Name HTML escape on register ----------------

class TestRegisterNameEscape:
    def test_register_with_html_name_ok(self):
        email = f"TEST_html_{uuid.uuid4().hex[:6]}@ejemplo.com"
        r = requests.post(f"{API}/auth/register", json={
            "name": "<b>x</b><a href=http://evil>click</a>",
            "email": email, "password": "Prueba2026!", "accepted_terms": True,
        })
        assert r.status_code == 200, r.text
        # cleanup
        DB.users.delete_one({"email": email})

    def test_register_name_too_long_422(self):
        r = requests.post(f"{API}/auth/register", json={
            "name": "x" * 81,
            "email": f"TEST_long_{uuid.uuid4().hex[:6]}@ejemplo.com",
            "password": "Prueba2026!", "accepted_terms": True,
        })
        assert r.status_code == 422


# ---------------- Real IP rate-limiting (TRUSTED_PROXY_HOPS=3) ----------------

class TestRealIPRateLimit:
    def test_reset_password_rate_limit_cannot_be_bypassed(self):
        """Different X-Forwarded-For per call should NOT bypass limit because backend uses hop-3 from the right."""
        email = f"TEST_rl_{uuid.uuid4().hex[:6]}@ejemplo.com"
        # Not registered → forgot/reset returns 400 "Código inválido o expirado" but still rate-limited
        got_429 = False
        for i in range(12):
            # Only control hop-3 (fake first), rely on infra to append its own hops
            r = requests.post(
                f"{API}/auth/reset-password",
                json={"email": email, "code": "000000", "new_password": "RateLim2026!"},
                headers={"X-Forwarded-For": f"9.9.9.{i}, 2.2.2.2"},
                timeout=15,
            )
            if r.status_code == 429:
                got_429 = True
                break
        assert got_429, "reset-password should 429 after 10 attempts from same real-IP even with varying X-Forwarded-For"
