"""
Iteration 51 — case_type/route, dias_habiles, tasas, docx export, share links,
WhatsApp import, transcribe errors, and suggestions on chat.

Keeps tests independent; deletes TEST_ cases it creates (by id).
"""
import io
import os
import re
import time
import uuid
import zipfile
import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient
from datetime import datetime, timezone

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASS = "OnBuy2026!"
CLI_EMAIL = "cliente.prueba@ejemplo.com"
CLI_PASS = "Cliente2026!"

from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
_db = MongoClient(MONGO_URL)[DB_NAME]


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PASS)


@pytest.fixture(scope="module")
def client():
    return _login(CLI_EMAIL, CLI_PASS)


_created_case_ids = []


@pytest.fixture(scope="module", autouse=True)
def _cleanup():
    yield
    for cid in _created_case_ids:
        try:
            _db.cases.delete_one({"_id": ObjectId(cid)})
            _db.case_messages.delete_many({"case_id": cid})
            _db.case_files.delete_many({"case_id": cid})
            _db.case_facts.delete_many({"case_id": cid})
            _db.case_shares.delete_many({"case_id": cid})
            _db.case_checklists.delete_many({"case_id": cid})
            _db.case_proposals.delete_many({"case_id": cid})
        except Exception:
            pass


def _create_case(session, case_type=None, title=None):
    payload = {"title": title or f"TEST_iter51_{case_type or 'none'}_{uuid.uuid4().hex[:6]}", "description": "test"}
    if case_type:
        payload["case_type"] = case_type
    r = session.post(f"{API}/cases", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    data = r.json()
    _created_case_ids.append(data["id"])
    # authorize to allow tools
    _db.cases.update_one(
        {"_id": ObjectId(data["id"])},
        {"$set": {"payment_status": "autorizada", "credits_limit": 1200, "credits_used": 0}},
    )
    return data


# --------- 1) POST /cases with case_type ---------

class TestCaseTypeCreation:
    def test_create_laboral_has_route_welcome_checklist(self, admin):
        c = _create_case(admin, "laboral")
        assert c.get("case_type") == "laboral"
        r = c.get("route")
        assert r and r["type"] == "laboral" and r["current"] == 0
        assert isinstance(r["stages"], list) and len(r["stages"]) >= 5
        # welcome message
        msgs = list(_db.case_messages.find({"case_id": c["id"]}).sort("created_at", 1))
        assert msgs and msgs[0]["role"] == "assistant"
        assert msgs[0].get("kind") == "welcome"
        # checklist precargada
        chk = admin.get(f"{API}/cases/{c['id']}/checklist", timeout=15)
        assert chk.status_code == 200
        items = chk.json().get("items") or chk.json()
        assert items, f"checklist empty: {chk.json()}"

    def test_create_otro_has_empty_stages(self, admin):
        c = _create_case(admin, "otro")
        assert c["case_type"] == "otro"
        assert c["route"]["stages"] == []

    def test_create_without_case_type_null_route(self, admin):
        c = _create_case(admin, None)
        assert c.get("route") in (None, {"type": None, "label": None, "stages": [], "current": 0})
        # strictly, None expected per code
        assert c.get("route") is None


# --------- 2) PUT /cases/{id}/stage ---------

class TestStage:
    def test_stage_advance_and_bounds(self, admin):
        c = _create_case(admin, "laboral")
        n_stages = len(c["route"]["stages"])
        r = admin.put(f"{API}/cases/{c['id']}/stage", json={"stage": 2}, timeout=10)
        assert r.status_code == 200, r.text
        assert r.json()["current"] == 2
        # out of range
        r = admin.put(f"{API}/cases/{c['id']}/stage", json={"stage": n_stages + 5}, timeout=10)
        assert r.status_code == 400

    def test_stage_no_route(self, admin):
        c = _create_case(admin, "otro")
        r = admin.put(f"{API}/cases/{c['id']}/stage", json={"stage": 0}, timeout=10)
        assert r.status_code == 400

    def test_stage_cross_tenant_404(self, admin, client):
        c = _create_case(admin, "laboral")
        r = client.put(f"{API}/cases/{c['id']}/stage", json={"stage": 1}, timeout=10)
        assert r.status_code == 404


# --------- 3) Calculators: dias_habiles ---------

class TestDiasHabiles:
    @pytest.fixture(scope="class")
    def case(self, admin):
        return _create_case(admin, "laboral")

    def _post(self, session, case_id, inputs, type_="dias_habiles"):
        r = session.post(
            f"{API}/cases/{case_id}/calculations",
            json={"type": type_, "inputs": inputs},
            timeout=20,
        )
        if r.status_code == 200:
            mid = r.json()["message_id"]
            doc = _db.case_messages.find_one({"_id": ObjectId(mid)})
            r._content_body = doc["content"] if doc else ""
        return r

    def _body(self, r):
        return getattr(r, "_content_body", "")

    def test_10_habiles_from_18dec2026(self, admin, case):
        r = self._post(admin, case["id"],
                       {"fecha_inicio": "2026-12-18", "dias": 10, "tipo": "habiles"})
        assert r.status_code == 200, r.text
        body = self._body(r)
        assert "05/01/2027" in body, body[:500]
        assert "martes" in body.lower()

    def test_calendario_sunday_rollover(self, admin, case):
        r = self._post(admin, case["id"],
                       {"fecha_inicio": "2026-12-15", "dias": 5, "tipo": "calendario"})
        assert r.status_code == 200, r.text
        body = self._body(r)
        assert "21/12/2026" in body, body[:500]

    def test_easter_2026_excluded(self, admin, case):
        r = self._post(admin, case["id"],
                       {"fecha_inicio": "2026-03-30", "dias": 5, "tipo": "habiles"})
        assert r.status_code == 200
        body = self._body(r)
        assert "08/04/2026" in body, body[:500]
        assert "Jueves Santo" in body or "Viernes Santo" in body

    def test_feriados_extra_respected(self, admin, case):
        r = self._post(admin, case["id"],
                       {"fecha_inicio": "2026-01-05", "dias": 3, "tipo": "habiles",
                        "feriados_extra": "2026-01-07"})
        assert r.status_code == 200
        body = self._body(r)
        assert "09/01/2026" in body, body[:500]

    def test_invalid_400(self, admin, case):
        r = self._post(admin, case["id"],
                       {"fecha_inicio": "no-date", "dias": 1, "tipo": "habiles"})
        assert r.status_code == 400


# --------- 4) Calculators: tasas ---------

class TestTasas:
    @pytest.fixture(scope="class")
    def case(self, admin):
        return _create_case(admin, "deuda")

    def _post(self, session, case_id, inputs):
        r = session.post(
            f"{API}/cases/{case_id}/calculations",
            json={"type": "tasas", "inputs": inputs},
            timeout=20,
        )
        if r.status_code == 200:
            mid = r.json()["message_id"]
            doc = _db.case_messages.find_one({"_id": ObjectId(mid)})
            r._content_body = doc["content"] if doc else ""
        return r

    def test_cuantia_80000_ofrecimiento_apelacion_6_cedulas(self, admin, case):
        r = self._post(admin, case["id"], {
            "cuantia": 80000, "indeterminable": False,
            "ofrecimiento_pruebas": True, "apelacion_auto": False, "apelacion_sentencia": True,
            "cedulas": 6, "urp": 550, "costo_cedula": 5.70,
        })
        assert r.status_code == 200, r.text
        body = getattr(r, "_content_body", "")
        # 80000/550 = 145.45 URP → tramo <=250 (15%,15%,60%)
        # ofrecimiento 15% + apelacion sentencia 60% = 75% de 550 = 412.50 + 6*5.70 = 34.20 → 446.70
        assert "446.70" in body, body[:800]

    def test_over_750_urp_400(self, admin, case):
        r = self._post(admin, case["id"], {
            "cuantia": 1000000, "indeterminable": False,
            "ofrecimiento_pruebas": True, "cedulas": 0, "urp": 550,
        })
        assert r.status_code == 400

    def test_no_actos_no_cedulas_400(self, admin, case):
        r = self._post(admin, case["id"], {
            "cuantia": 1000, "indeterminable": False,
            "cedulas": 0, "urp": 550,
        })
        assert r.status_code == 400


# --------- 5) export-pdf with format=docx ---------

class TestExportDocx:
    def test_docx_and_pdf(self, admin):
        c = _create_case(admin, "laboral")
        # The welcome message doesn't have a doc block; insert a message with a document block.
        msg_doc = {
            "case_id": c["id"], "role": "assistant",
            "content": "<<<DOCUMENTO: Carta notarial>>>\n\nSeñor...\n\n<<<FIN_DOCUMENTO>>>",
            "attachments": [], "kind": "answer",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        res = _db.case_messages.insert_one(msg_doc)
        mid = str(res.inserted_id)

        # docx
        r = admin.post(f"{API}/cases/{c['id']}/export-pdf",
                       json={"message_id": mid, "only_document": True, "doc_index": 0, "format": "docx"},
                       timeout=30)
        assert r.status_code == 200, r.text
        cd = r.headers.get("content-disposition", "")
        assert ".docx" in cd, cd
        # Validate as zip (docx is zip)
        buf = io.BytesIO(r.content)
        try:
            from docx import Document
            Document(buf)
        except ImportError:
            # minimal: zip contains word/document.xml
            z = zipfile.ZipFile(buf)
            assert "word/document.xml" in z.namelist()

        # pdf still works
        r = admin.post(f"{API}/cases/{c['id']}/export-pdf",
                       json={"message_id": mid, "only_document": True, "doc_index": 0, "format": "pdf"},
                       timeout=30)
        assert r.status_code == 200
        assert r.content[:4] == b"%PDF", r.content[:20]

        # invalid format
        r = admin.post(f"{API}/cases/{c['id']}/export-pdf",
                       json={"message_id": mid, "only_document": True, "doc_index": 0, "format": "weird"},
                       timeout=15)
        assert r.status_code in (400, 422)


# --------- 6) Share link ---------

class TestShare:
    def test_share_lifecycle_and_public_endpoints(self, admin, client):
        c = _create_case(admin, "laboral")

        # Anonymous requests (without auth)
        anon = requests.Session()

        # Create share
        r = admin.post(f"{API}/cases/{c['id']}/share", timeout=10)
        assert r.status_code == 200, r.text
        token1 = r.json()["token"]
        assert token1 and len(token1) >= 20

        # GET /share returns active
        r = admin.get(f"{API}/cases/{c['id']}/share", timeout=10)
        assert r.json()["token"] == token1

        # Other client -> 404
        r = client.get(f"{API}/cases/{c['id']}/share", timeout=10)
        assert r.status_code == 404

        # Public GET - returns data, no chat messages
        r = anon.get(f"{API}/public/case-share/{token1}", timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        for key in ("title", "route", "summary", "facts", "events", "ledger", "documents", "files"):
            assert key in body
        assert "messages" not in body and "chat" not in body

        # Short token -> 404
        r = anon.get(f"{API}/public/case-share/shorttok", timeout=10)
        assert r.status_code == 404

        # Nonexistent token (long enough) -> 404
        r = anon.get(f"{API}/public/case-share/{'x' * 40}", timeout=10)
        assert r.status_code == 404

        # Create new share invalidates previous
        r = admin.post(f"{API}/cases/{c['id']}/share", timeout=10)
        token2 = r.json()["token"]
        assert token2 != token1
        r = anon.get(f"{API}/public/case-share/{token1}", timeout=10)
        assert r.status_code == 404

        # Revoke
        r = admin.delete(f"{API}/cases/{c['id']}/share", timeout=10)
        assert r.status_code == 200
        r = anon.get(f"{API}/public/case-share/{token2}", timeout=10)
        assert r.status_code == 404

    def test_public_file_path_traversal_and_cross_case(self, admin):
        c1 = _create_case(admin, "laboral")
        c2 = _create_case(admin, "deuda")

        # Create share for c1
        r = admin.post(f"{API}/cases/{c1['id']}/share", timeout=10)
        token = r.json()["token"]

        # Seed a file on c2 only
        _db.case_files.insert_one({
            "case_id": c2["id"], "stored_name": "secret_file.txt",
            "filename": "secret.txt", "mime_type": "text/plain", "size": 5,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        anon = requests.Session()
        # Cross-case
        r = anon.get(f"{API}/public/case-share/{token}/files/secret_file.txt", timeout=10)
        assert r.status_code == 404

        # Traversal
        r = anon.get(f"{API}/public/case-share/{token}/files/..%2Fsecret", timeout=10)
        assert r.status_code in (404, 400)


# --------- 7) WhatsApp import ---------

class TestWhatsAppImport:
    def _sample_chat(self):
        return (
            "12/03/2026, 10:15 - Juan: Hola, te paso lo pactado\n"
            "12/03/2026, 10:16 - Juan: El pago de S/ 500 lo deposito mañana\n"
            "13/03/2026, 09:00 - Maria: Recibido, te envío comprobante\n"
            "13/03/2026, 09:05 - Juan: <Multimedia omitido>\n"
            "14/03/2026, 11:00 - Maria: Confirmado el pago\n"
        ).encode("utf-8")

    def test_import_txt_ok(self, admin):
        c = _create_case(admin, "deuda")
        files = {"file": ("WhatsApp Chat.txt", self._sample_chat(), "text/plain")}
        r = admin.post(f"{API}/cases/{c['id']}/import-whatsapp", files=files, timeout=20)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["messages"] >= 3
        assert "truncated" in body

    def test_import_not_chat_400(self, admin):
        c = _create_case(admin, "deuda")
        files = {"file": ("not_chat.txt", b"solo texto sin formato de whatsapp", "text/plain")}
        r = admin.post(f"{API}/cases/{c['id']}/import-whatsapp", files=files, timeout=15)
        assert r.status_code == 400

    def test_import_wrong_extension_400(self, admin):
        c = _create_case(admin, "deuda")
        files = {"file": ("bad.pdf", b"not a chat", "application/pdf")}
        r = admin.post(f"{API}/cases/{c['id']}/import-whatsapp", files=files, timeout=15)
        assert r.status_code == 400

    def test_import_zip_without_txt_400(self, admin):
        c = _create_case(admin, "deuda")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("foto.jpg", b"not a chat but media")
        files = {"file": ("export.zip", buf.getvalue(), "application/zip")}
        r = admin.post(f"{API}/cases/{c['id']}/import-whatsapp", files=files, timeout=15)
        assert r.status_code == 400

    def test_import_unauthorized_case_402(self, client):
        # Create case for client without authorizing
        r = client.post(f"{API}/cases", json={"title": f"TEST_iter51_unauth_{uuid.uuid4().hex[:6]}",
                                              "description": "x", "case_type": "deuda"}, timeout=15)
        assert r.status_code == 200, r.text
        case_id = r.json()["id"]
        _created_case_ids.append(case_id)
        # Ensure NOT authorized
        _db.cases.update_one({"_id": ObjectId(case_id)}, {"$set": {"payment_status": "prueba_vencida"}})
        files = {"file": ("WhatsApp Chat.txt", self._sample_chat(), "text/plain")}
        r = client.post(f"{API}/cases/{case_id}/import-whatsapp", files=files, timeout=15)
        assert r.status_code == 402, f"expected 402, got {r.status_code} {r.text[:200]}"


# --------- 8) Transcribe errors ---------

class TestTranscribeErrors:
    def test_404_when_file_missing(self, admin):
        c = _create_case(admin, "laboral")
        r = admin.post(f"{API}/cases/{c['id']}/transcribe", json={"stored_name": "deadbeef1234.mp3"}, timeout=10)
        assert r.status_code == 404

    def test_400_when_not_audio(self, admin):
        c = _create_case(admin, "laboral")
        # Seed a text file record + file on disk
        from pathlib import Path
        uploads = Path("/app/backend/uploads/cases") / c["id"]
        uploads.mkdir(parents=True, exist_ok=True)
        stored = f"doc_{uuid.uuid4().hex[:6]}.txt"
        (uploads / stored).write_bytes(b"hello")
        _db.case_files.insert_one({
            "case_id": c["id"], "stored_name": stored, "filename": "doc.txt",
            "mime_type": "text/plain", "size": 5,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        r = admin.post(f"{API}/cases/{c['id']}/transcribe", json={"stored_name": stored}, timeout=10)
        assert r.status_code == 400
