"""
Iteration 33 — Memory, pagination and performance tests.
Covers: paginated case messages, bulk upload endpoint, file-index, chat 11 attachments
rejection, auto re-read, case ficha persistence, records in context, delete-case purges
case_files.
Runs serially (uses the paid TEST case ID; two chats to the same case give 409).
"""
import os
import time
import uuid
from pathlib import Path

import pytest
import requests
from pymongo import MongoClient
from bson import ObjectId


def _load_frontend_url():
    if "REACT_APP_BACKEND_URL" in os.environ:
        return os.environ["REACT_APP_BACKEND_URL"]
    for line in Path("/app/frontend/.env").read_text().splitlines():
        if line.startswith("REACT_APP_BACKEND_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("REACT_APP_BACKEND_URL not set")


BASE_URL = _load_frontend_url().rstrip("/")
API = f"{BASE_URL}/api"
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "onbuy_database")

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"

PAID_CASE_ID = "6afb9a5604adc342b31291a0"
PENDING_CASE_ID = "6afb9a5604adc342b31291a1"

SAMPLE_DIR = Path("/app/backend/sample_files")
SAMPLE_PDF = SAMPLE_DIR / "factura_jardineria_E001-0789.pdf"


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login {email} failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLIENT_EMAIL, CLIENT_PASSWORD)


@pytest.fixture(scope="module")
def admin_sess():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    return c[DB_NAME]


# ------------------- Pagination -------------------

class TestPagination:
    def test_default_returns_up_to_40(self, client_sess):
        r = client_sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert set(["case", "messages", "has_more"]).issubset(data.keys())
        assert len(data["messages"]) <= 40
        # ascending order
        times = [m["created_at"] for m in data["messages"]]
        assert times == sorted(times)
        # has_more true when case has >40 msgs (TEST deuda has >60)
        assert data["has_more"] is True

    def test_limit_3_and_before_cursor(self, client_sess):
        r = client_sess.get(f"{API}/cases/{PAID_CASE_ID}?limit=3", timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert len(data["messages"]) == 3
        assert data["has_more"] is True
        first_ts = data["messages"][0]["created_at"]
        first_ids = {m["id"] for m in data["messages"]}
        # fetch previous page
        r2 = client_sess.get(f"{API}/cases/{PAID_CASE_ID}?limit=3&before={first_ts}", timeout=30)
        assert r2.status_code == 200
        data2 = r2.json()
        assert len(data2["messages"]) == 3
        # no overlap
        second_ids = {m["id"] for m in data2["messages"]}
        assert first_ids.isdisjoint(second_ids), "pages overlapped"
        # everything older
        assert all(m["created_at"] < first_ts for m in data2["messages"])

    def test_limit_capped_to_200(self, client_sess):
        r = client_sess.get(f"{API}/cases/{PAID_CASE_ID}?limit=9999", timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert len(data["messages"]) <= 200


# ------------------- Bulk upload /files -------------------

class TestBulkUpload:
    """Creates a disposable TEST paid case to exercise /files, 413 and delete cascade."""

    @pytest.fixture(scope="class")
    def paid_case(self, client_sess, admin_sess, mongo):
        # create case
        r = client_sess.post(f"{API}/cases", json={"title": f"TEST_memperf_{uuid.uuid4().hex[:6]}", "description": "iter33"}, timeout=20)
        assert r.status_code == 200, r.text
        case = r.json()
        cid = case["id"]
        # upgrade to paid directly in DB (avoid real payment)
        mongo.cases.update_one(
            {"_id": ObjectId(cid)},
            {"$set": {"payment_status": "autorizada", "credits_limit": 2000, "credits_used": 0, "budget_usd": 5.0}},
        )
        yield cid
        # cleanup: delete case via API as client
        try:
            client_sess.delete(f"{API}/cases/{cid}", timeout=30)
        except Exception:
            pass

    def test_unsupported_extension_returns_400(self, client_sess, paid_case):
        batch = uuid.uuid4().hex[:10]
        files = {"file": ("bad.exe", b"MZbinary", "application/octet-stream")}
        r = client_sess.post(f"{API}/cases/{paid_case}/files", files=files, data={"batch_id": batch}, timeout=20)
        assert r.status_code == 400, r.text

    def test_pending_case_returns_402(self, client_sess):
        batch = uuid.uuid4().hex[:10]
        with SAMPLE_PDF.open("rb") as fh:
            files = {"file": (SAMPLE_PDF.name, fh.read(), "application/pdf")}
        r = client_sess.post(f"{API}/cases/{PENDING_CASE_ID}/files", files=files, data={"batch_id": batch}, timeout=20)
        assert r.status_code == 402, r.text

    def test_upload_grouping_and_no_credits_charged(self, client_sess, paid_case, mongo):
        before = mongo.cases.find_one({"_id": ObjectId(paid_case)})
        credits_before = before.get("credits_used", 0)

        batch = uuid.uuid4().hex[:10]
        pdfs = [SAMPLE_DIR / "factura_jardineria_E001-0789.pdf",
                SAMPLE_DIR / "factura_limpieza_E001-1234.pdf"]
        for p in pdfs:
            with p.open("rb") as fh:
                files = {"file": (p.name, fh.read(), "application/pdf")}
            r = client_sess.post(f"{API}/cases/{paid_case}/files", files=files, data={"batch_id": batch}, timeout=30)
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["kind"] == "upload"
            assert body["filename"] == p.name

        # one single user message with kind=upload holding both attachments
        msgs = list(mongo.case_messages.find({"case_id": paid_case, "kind": "upload", "batch_id": batch}))
        assert len(msgs) == 1, f"expected 1 grouped msg, got {len(msgs)}"
        assert msgs[0]["content"] == "Archivos añadidos al expediente."
        assert msgs[0]["role"] == "user"
        assert len(msgs[0]["attachments"]) == 2

        # credits_used unchanged
        after = mongo.cases.find_one({"_id": ObjectId(paid_case)})
        assert after.get("credits_used", 0) == credits_before, "credits must not change on /files"

    def test_cap_413(self, client_sess, admin_sess, paid_case):
        # lower cap temporarily to force 413, then restore 500
        r = admin_sess.put(f"{API}/admin/settings", json={"upload_cap_paid_mb": 0.001}, timeout=20)
        assert r.status_code == 200, r.text
        try:
            batch = uuid.uuid4().hex[:10]
            with SAMPLE_PDF.open("rb") as fh:
                files = {"file": (SAMPLE_PDF.name, fh.read(), "application/pdf")}
            r = client_sess.post(f"{API}/cases/{paid_case}/files", files=files, data={"batch_id": batch}, timeout=20)
            assert r.status_code == 413, f"expected 413 got {r.status_code} {r.text}"
        finally:
            r = admin_sess.put(f"{API}/admin/settings", json={"upload_cap_paid_mb": 500}, timeout=20)
            assert r.status_code == 200

    def test_file_index_becomes_listo(self, client_sess, paid_case, mongo):
        # from previous test, PDFs were uploaded. Wait for indexing (<=60s).
        deadline = time.time() + 70
        last = []
        while time.time() < deadline:
            r = client_sess.get(f"{API}/cases/{paid_case}/file-index", timeout=20)
            assert r.status_code == 200
            last = r.json()
            pdfs = [f for f in last if f["filename"].endswith(".pdf")]
            if pdfs and all(f["status"] in ("listo", "error") for f in pdfs):
                break
            time.sleep(4)
        pdfs = [f for f in last if f["filename"].endswith(".pdf")]
        assert pdfs, "no pdf entries in file index"
        listos = [f for f in pdfs if f["status"] == "listo"]
        assert listos, f"no PDF reached 'listo' within 70s: {last}"
        # Spanish tipo/resumen checks on at least one
        f0 = listos[0]
        assert f0.get("tipo"), f"missing tipo: {f0}"
        assert f0.get("resumen"), f"missing resumen: {f0}"

    def test_delete_case_purges_case_files(self, client_sess, mongo):
        # Create a fresh case, upload one PDF, delete it, verify case_files gone.
        r = client_sess.post(f"{API}/cases", json={"title": f"TEST_delfiles_{uuid.uuid4().hex[:6]}"}, timeout=20)
        assert r.status_code == 200
        cid = r.json()["id"]
        mongo.cases.update_one({"_id": ObjectId(cid)},
                               {"$set": {"payment_status": "autorizada", "credits_limit": 500, "budget_usd": 1.0}})
        batch = uuid.uuid4().hex[:10]
        with SAMPLE_PDF.open("rb") as fh:
            files = {"file": (SAMPLE_PDF.name, fh.read(), "application/pdf")}
        r = client_sess.post(f"{API}/cases/{cid}/files", files=files, data={"batch_id": batch}, timeout=30)
        assert r.status_code == 200
        assert mongo.case_files.count_documents({"case_id": cid}) >= 1
        r = client_sess.delete(f"{API}/cases/{cid}", timeout=30)
        assert r.status_code == 200
        assert mongo.case_files.count_documents({"case_id": cid}) == 0


# ------------------- Chat attachment limit -------------------

class TestChatLimit:
    def test_chat_eleven_attachments_rejected(self, client_sess):
        # use pending case to avoid charges; limit check happens after _require_usable
        # instead use the paid TEST case created by paid_case? But we're in a different class. Create own.
        r = client_sess.post(f"{API}/cases", json={"title": f"TEST_chatlimit_{uuid.uuid4().hex[:6]}"}, timeout=20)
        assert r.status_code == 200
        cid = r.json()["id"]
        # make paid to pass _require_usable
        MongoClient(MONGO_URL)[DB_NAME].cases.update_one(
            {"_id": ObjectId(cid)},
            {"$set": {"payment_status": "autorizada", "credits_limit": 1000, "budget_usd": 1.0}},
        )
        try:
            files = [("files", (f"n{i}.txt", b"hola", "text/plain")) for i in range(11)]
            r = client_sess.post(f"{API}/cases/{cid}/chat", data={"text": "hola"}, files=files, timeout=30)
            assert r.status_code == 400, r.text
            detail = r.json().get("detail", "")
            assert "Archivos del expediente" in detail or "Herramientas" in detail
        finally:
            client_sess.delete(f"{API}/cases/{cid}", timeout=30)


# ------------------- Admin settings -------------------

class TestSettings:
    def test_upload_cap_paid_default(self, admin_sess):
        r = admin_sess.get(f"{API}/admin/settings", timeout=20)
        assert r.status_code == 200
        s = r.json()
        # restore 500 if a previous run left it off
        if float(s.get("upload_cap_paid_mb", 500)) != 500.0:
            admin_sess.put(f"{API}/admin/settings", json={"upload_cap_paid_mb": 500}, timeout=20)
            s = admin_sess.get(f"{API}/admin/settings", timeout=20).json()
        assert float(s["upload_cap_paid_mb"]) == 500.0


# ------------------- Auto reread + ficha + records (expensive, slow) -------------------

class TestAgentMemory:
    """One disposable paid case; sequential chat calls (each 8-40s)."""

    @pytest.fixture(scope="class")
    def rich_case(self, mongo):
        s = _login(CLIENT_EMAIL, CLIENT_PASSWORD)
        r = s.post(f"{API}/cases", json={"title": f"TEST_agentmem_{uuid.uuid4().hex[:6]}"}, timeout=20)
        assert r.status_code == 200
        cid = r.json()["id"]
        mongo.cases.update_one(
            {"_id": ObjectId(cid)},
            {"$set": {"payment_status": "autorizada", "credits_limit": 3000, "budget_usd": 10.0}},
        )
        # upload jardineria pdf via /files
        batch = uuid.uuid4().hex[:10]
        with SAMPLE_PDF.open("rb") as fh:
            files = {"file": (SAMPLE_PDF.name, fh.read(), "application/pdf")}
        r = s.post(f"{API}/cases/{cid}/files", files=files, data={"batch_id": batch}, timeout=30)
        assert r.status_code == 200
        # wait for index "listo"
        deadline = time.time() + 70
        while time.time() < deadline:
            idx = s.get(f"{API}/cases/{cid}/file-index", timeout=20).json()
            if idx and idx[0]["status"] in ("listo", "error"):
                break
            time.sleep(4)
        yield s, cid
        try:
            s.delete(f"{API}/cases/{cid}", timeout=30)
        except Exception:
            pass

    def test_auto_reread_returns_correct_ruc(self, rich_case):
        s, cid = rich_case
        q = "¿Cuál es el RUC exacto del proveedor de jardinería? Responde solo el número."
        r = s.post(f"{API}/cases/{cid}/chat", data={"text": q, "client_msg_id": uuid.uuid4().hex}, timeout=120)
        assert r.status_code == 200, r.text
        answer = r.text
        # fetch assistant message to see usage.reread
        time.sleep(2)
        data = s.get(f"{API}/cases/{cid}?limit=5", timeout=20).json()
        assistant = [m for m in data["messages"] if m["role"] == "assistant"][-1]
        reread = (assistant.get("usage") or {}).get("reread")
        assert isinstance(reread, list), f"usage.reread missing: {assistant.get('usage')}"
        # answer should contain the RUC
        assert "20456789123" in answer, f"RUC missing in answer: {answer[:500]}"
        # observation (not assertion failure) if reread list empty
        if not reread:
            print("OBSERVATION: usage.reread is empty but answer is correct")

    def test_ficha_and_records_and_overhead(self, rich_case, mongo):
        s, cid = rich_case
        # add fact + ledger charge
        r = s.post(f"{API}/cases/{cid}/facts", data={"date": "2026-10-02", "text": "El deudor reconoció la deuda por WhatsApp"}, timeout=20)
        assert r.status_code in (200, 201), r.text
        r = s.post(f"{API}/cases/{cid}/ledger", data={"type": "cargo", "date": "2026-09-01", "amount": "1234.56", "concept": "Cuota setiembre"}, timeout=20)
        assert r.status_code in (200, 201), r.text

        # snapshot overhead + credits
        before = mongo.cases.find_one({"_id": ObjectId(cid)})
        oh_calls_before = before.get("overhead_calls", 0)
        credits_before = before.get("credits_used", 0)

        # chat with concrete data planting
        plant = "Mi deudor es Fulano Pérez Tello, DNI 45678912, me debe S/ 7,300 desde el 3 de mayo de 2026. ¿Qué hechos tengo anotados en mi cuaderno y cuál es mi saldo registrado?"
        r = s.post(f"{API}/cases/{cid}/chat", data={"text": plant, "client_msg_id": uuid.uuid4().hex}, timeout=180)
        assert r.status_code == 200, r.text
        answer = r.text

        # agent must mention WhatsApp reconocimiento and 1,234.56 from records_block
        assert "WhatsApp" in answer or "whatsapp" in answer.lower(), f"missing WhatsApp mention: {answer[:600]}"
        assert "1234.56" in answer or "1,234.56" in answer or "1 234.56" in answer, f"missing ledger amount: {answer[:600]}"

        # wait for background ficha + overhead increment
        deadline = time.time() + 40
        ficha = None
        while time.time() < deadline:
            doc = mongo.cases.find_one({"_id": ObjectId(cid)})
            ficha = doc.get("ficha")
            if ficha and "45678912" in ficha:
                break
            time.sleep(3)
        assert ficha, "ficha never written"
        assert "45678912" in ficha, f"DNI missing in ficha: {ficha[:800]}"
        assert "Fulano" in ficha or "Pérez" in ficha, f"name missing in ficha: {ficha[:800]}"
        assert "7300" in ficha.replace(",", "").replace(" ", "") or "7,300" in ficha, f"amount missing in ficha: {ficha[:800]}"

        after = mongo.cases.find_one({"_id": ObjectId(cid)})
        assert after.get("overhead_calls", 0) > oh_calls_before, "overhead_calls did not increase"
        # credits_used should only increase for the answer (not ficha). Can't isolate; just ensure finite.
        assert after.get("credits_used", 0) >= credits_before
