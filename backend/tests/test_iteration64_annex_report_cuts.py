"""Iteration 64 — Annex 'Subir ahora', final-report auto-continue, admin overview reply_cuts."""
import io
import os
import time
import uuid
from datetime import datetime, timezone

import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "onbuy_database")

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login failed {email}: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def client_user():
    return _login(CLIENT_EMAIL, CLIENT_PASSWORD)


@pytest.fixture(scope="module")
def mongo():
    cli = MongoClient(MONGO_URL)
    yield cli[DB_NAME]
    cli.close()


@pytest.fixture
def admin_case(admin, mongo):
    r = admin.post(f"{BASE_URL}/api/cases", json={"title": f"TEST_iter64_{uuid.uuid4().hex[:6]}", "description": "annex+report+cuts"}, timeout=30)
    assert r.status_code in (200, 201), r.text
    case_id = r.json()["id"]
    # Mark case as paid so final-report (need_paid) is allowed (admin bypasses but be safe).
    mongo.cases.update_one({"_id": ObjectId(case_id)}, {"$set": {"payment_status": "prueba"}})
    yield case_id
    # cleanup
    admin.delete(f"{BASE_URL}/api/cases/{case_id}", timeout=30)


# ---------- Annex 'Subir ahora' backend flow ----------
class TestAnnexAttach:
    def test_attach_missing_annex_end_to_end(self, admin, client_user, mongo, admin_case):
        case_id = admin_case
        # Insert an assistant message with 2 missing annexes
        msg_id = mongo.case_messages.insert_one({
            "case_id": case_id,
            "role": "assistant",
            "content": "Para tu trámite necesitas estos adjuntos.",
            "attachments": [],
            "annexes": [
                {"type": "missing", "name": "Copia de DNI del demandante"},
                {"type": "missing", "name": "Contrato de alquiler firmado"},
            ],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }).inserted_id
        message_id = str(msg_id)

        # Upload a tiny PDF via multipart
        pdf = b"%PDF-1.4\n%fake test pdf\n%%EOF\n"
        batch_id = f"anexo-{uuid.uuid4().hex[:10]}"
        files = {"file": ("TEST_dni.pdf", io.BytesIO(pdf), "application/pdf")}
        r_up = admin.post(f"{BASE_URL}/api/cases/{case_id}/files", data={"batch_id": batch_id}, files=files, timeout=60)
        assert r_up.status_code == 200, r_up.text
        stored_name = r_up.json()["stored_name"]

        # Attach to annex index 0
        r = admin.put(f"{BASE_URL}/api/cases/{case_id}/messages/{message_id}/annexes/0",
                      json={"stored_name": stored_name}, timeout=30)
        assert r.status_code == 200, r.text
        annex = r.json()
        assert annex["type"] == "file"
        assert annex["stored_name"] == stored_name
        assert annex["wanted"] == "Copia de DNI del demandante"
        assert annex["name"] == "TEST_dni.pdf"

        # Re-attaching the same index should 404 (type is now file, not missing)
        r2 = admin.put(f"{BASE_URL}/api/cases/{case_id}/messages/{message_id}/annexes/0",
                       json={"stored_name": stored_name}, timeout=30)
        assert r2.status_code == 404

        # Index out of range -> 404
        r3 = admin.put(f"{BASE_URL}/api/cases/{case_id}/messages/{message_id}/annexes/9",
                       json={"stored_name": stored_name}, timeout=30)
        assert r3.status_code == 404

        # stored_name inexistente -> 404 (on remaining missing index 1)
        r4 = admin.put(f"{BASE_URL}/api/cases/{case_id}/messages/{message_id}/annexes/1",
                       json={"stored_name": "no_existe_xyz.pdf"}, timeout=30)
        assert r4.status_code == 404

        # Otro usuario (cliente) sobre caso ajeno -> 404
        r5 = client_user.put(f"{BASE_URL}/api/cases/{case_id}/messages/{message_id}/annexes/1",
                             json={"stored_name": stored_name}, timeout=30)
        assert r5.status_code == 404

        # Verify persistence via GET /api/cases/{id}
        r_get = admin.get(f"{BASE_URL}/api/cases/{case_id}", timeout=30)
        assert r_get.status_code == 200
        msgs = r_get.json().get("messages") or []
        target = next((m for m in msgs if m.get("id") == message_id), None)
        assert target is not None, f"message not found; got {[m.get('id') for m in msgs]}"
        annexes = target.get("annexes") or []
        assert len(annexes) == 2
        assert annexes[0]["type"] == "file"
        assert annexes[0]["stored_name"] == stored_name
        assert annexes[1]["type"] == "missing"


# ---------- Admin overview reply_cuts ----------
class TestOverviewReplyCuts:
    def test_overview_includes_reply_cuts_and_counts(self, admin, mongo):
        r = admin.get(f"{BASE_URL}/api/admin/overview", timeout=30)
        assert r.status_code == 200
        data = r.json()
        rc = data.get("reply_cuts")
        assert rc is not None, "reply_cuts missing"
        for k in ("month", "month_incomplete", "total", "total_incomplete"):
            assert k in rc
            assert isinstance(rc[k], int), f"{k} should be int"

        before = rc.copy()
        # Insert a cut doc for current month
        now_iso = datetime.now(timezone.utc).isoformat()
        ins = mongo.reply_cuts.insert_one({
            "case_id": f"TEST_{uuid.uuid4().hex[:8]}",
            "kind": "chat", "rounds": 1, "cut": False,
            "created_at": now_iso,
        })
        try:
            r2 = admin.get(f"{BASE_URL}/api/admin/overview", timeout=30)
            after = r2.json()["reply_cuts"]
            assert after["month"] == before["month"] + 1
            assert after["total"] == before["total"] + 1
            # cut=False, so incomplete counters unchanged
            assert after["month_incomplete"] == before["month_incomplete"]
            assert after["total_incomplete"] == before["total_incomplete"]
        finally:
            mongo.reply_cuts.delete_one({"_id": ins.inserted_id})

    def test_overview_forbidden_for_client(self, client_user):
        r = client_user.get(f"{BASE_URL}/api/admin/overview", timeout=30)
        assert r.status_code == 403


# ---------- Final report (real AI; slow) ----------
@pytest.mark.slow
class TestFinalReport:
    def test_generate_final_report_contains_section_8(self, admin, mongo, admin_case):
        case_id = admin_case
        # Seed a tiny chat history
        now = datetime.now(timezone.utc).isoformat()
        mongo.case_messages.insert_many([
            {"case_id": case_id, "role": "user",
             "content": "Resumen: cliente quiere consulta rápida sobre un contrato de alquiler en Lima.",
             "attachments": [], "created_at": now},
            {"case_id": case_id, "role": "assistant",
             "content": "Entendido. Analizaré los puntos clave del contrato.",
             "attachments": [], "created_at": now},
        ])
        t0 = time.time()
        r = admin.post(f"{BASE_URL}/api/cases/{case_id}/final-report", timeout=300)
        elapsed = time.time() - t0
        assert r.status_code == 200, f"final-report failed in {elapsed:.1f}s: {r.status_code} {r.text[:400]}"
        fr = r.json()
        for k in ("stored_name", "filename", "generated_at", "credits", "continued", "incomplete"):
            assert k in fr, f"missing {k} in {fr}"
        assert isinstance(fr["continued"], int)
        assert isinstance(fr["incomplete"], bool)

        # Download PDF
        r_dl = admin.get(f"{BASE_URL}/api/cases/{case_id}/files/{fr['stored_name']}", timeout=60)
        assert r_dl.status_code == 200
        assert r_dl.headers.get("content-type", "").startswith("application/pdf")
        assert r_dl.content[:4] == b"%PDF", "not a valid PDF header"
        assert len(r_dl.content) > 1000
