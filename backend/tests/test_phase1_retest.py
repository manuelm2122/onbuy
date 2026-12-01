"""FASE 1 RETEST (iter 31): sessions via token_version + library regression (fastapi 0.165, starlette 1.10, pypdf 7.2).
Covers:
- Session invalidation (change-password / reset-password) in the SAME SECOND (no sleeps).
- Backward-compat: existing users without token_version still login.
- Case records (multipart): facts, ledger, evidence, file download.
- Case bundle (pypdf 7): valid PDF, Folio 1 de N text.
- download-zip contents.
- Calculations (alquileres) + export-pdf.
- Complaints receipt (code, token, auth rules).
- Public /contact 200 and 422.
- Admin backup export ZIP.
- Admin endpoint ACL (admin 200, cliente 403, anon 401).
- Invalid IDs return 404 (not 500).
"""
import io
import os
import re
import uuid
import zipfile
from datetime import datetime, timezone

import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient
import bcrypt
from pypdf import PdfReader

# Read backend URL
BASE = None
if "REACT_APP_BACKEND_URL" in os.environ:
    BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
else:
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
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text[:200]}"
    return s


@pytest.fixture(scope="module")
def admin_sess():
    return _login(ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLI_EMAIL, CLI_PW)


def _create_test_user():
    email = f"test_retest_{uuid.uuid4().hex[:8]}@ejemplo.com"
    pw = "Prueba2026!"
    h = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
    res = DB.users.insert_one({
        "email": email, "name": "TEST retest", "password_hash": h,
        "role": "cliente", "email_verified": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        # No token_version → defaults to 0, same as JWT default ver=0
    })
    return email, pw, str(res.inserted_id)


# ------------------- Session invalidation (token_version) -------------------

class TestSessionInvalidationSameSecond:
    def test_change_password_invalidates_other_session_same_second(self):
        email, pw, uid = _create_test_user()
        try:
            sA = _login(email, pw)
            sB = _login(email, pw)
            # IMMEDIATELY (no sleep) change password from A
            r = sA.post(f"{API}/auth/change-password",
                        json={"current_password": pw, "new_password": "NuevaPw2026!"})
            assert r.status_code == 200, r.text
            # A still authenticated (new cookies issued)
            rA = sA.get(f"{API}/auth/me")
            assert rA.status_code == 200, f"A should remain authenticated, got {rA.status_code}"
            # B must be 401 immediately (no gap)
            rB = sB.get(f"{API}/auth/me")
            assert rB.status_code == 401, f"B should be invalidated immediately, got {rB.status_code} {rB.text[:200]}"
            # Verify token_version incremented in DB
            u = DB.users.find_one({"_id": ObjectId(uid)})
            assert u.get("token_version", 0) == 1
        finally:
            DB.users.delete_one({"_id": ObjectId(uid)})

    def test_reset_password_invalidates_all_sessions_same_second(self):
        email, pw, uid = _create_test_user()
        try:
            sA = _login(email, pw)
            sB = _login(email, pw)
            # Inject a reset code
            from datetime import timedelta
            code = "123456"
            DB.users.update_one({"_id": ObjectId(uid)}, {"$set": {
                "reset_code": code,
                "reset_expires": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
                "reset_attempts": 0,
            }})
            r = requests.post(f"{API}/auth/reset-password",
                              json={"email": email, "code": code, "new_password": "ResetPw2026!"})
            assert r.status_code == 200, r.text
            # Both previous sessions must be 401 immediately
            rA = sA.get(f"{API}/auth/me")
            rB = sB.get(f"{API}/auth/me")
            assert rA.status_code == 401, f"A should be 401, got {rA.status_code}"
            assert rB.status_code == 401, f"B should be 401, got {rB.status_code}"
            # Login with new password succeeds
            sC = _login(email, "ResetPw2026!")
            assert sC.get(f"{API}/auth/me").status_code == 200
        finally:
            DB.users.delete_one({"_id": ObjectId(uid)})

    def test_backward_compat_user_without_token_version_logs_in(self):
        # Admin + client seed accounts do not have token_version → should still work
        sA = _login(ADMIN_EMAIL, ADMIN_PW)
        assert sA.get(f"{API}/auth/me").status_code == 200
        sC = _login(CLI_EMAIL, CLI_PW)
        rc = sC.get(f"{API}/auth/me")
        assert rc.status_code == 200
        # And admin panel access
        r = sA.get(f"{API}/admin/users")
        assert r.status_code == 200


# ------------------- Case helpers -------------------

@pytest.fixture
def admin_case(admin_sess):
    """Create a case as admin and enable it."""
    r = admin_sess.post(f"{API}/cases",
                        json={"title": f"TEST_retest_{uuid.uuid4().hex[:6]}", "description": "Caso de regresión"})
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    DB.cases.update_one(
        {"_id": ObjectId(cid)},
        {"$set": {"payment_status": "autorizada", "budget_usd": 1.0, "spent_usd": 0.0,
                  "messages_limit": 5, "messages_used": 0}},
    )
    yield cid
    try:
        admin_sess.delete(f"{API}/cases/{cid}")
    except Exception:
        pass


def _tiny_pdf_bytes(pages=1):
    """Build a minimal real PDF via reportlab."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for i in range(pages):
        c.setFont("Helvetica", 12)
        c.drawString(100, 700, f"TEST PDF page {i+1}")
        c.showPage()
    c.save()
    return buf.getvalue()


def _tiny_png_bytes():
    # 1x1 red PNG
    return bytes.fromhex(
        "89504E470D0A1A0A0000000D49484452000000010000000108060000001F15C4"
        "890000000D4944415478DA63F8CFC0F09F0100060001FF58B8F3140000000049"
        "454E44AE426082"
    )


# ------------------- Multipart facts + ledger + evidence + download -------------------

class TestCaseRecordsMultipart:
    def test_facts_ledger_evidence_and_download(self, admin_sess, admin_case):
        cid = admin_case
        pdf = _tiny_pdf_bytes(pages=1)
        png = _tiny_png_bytes()

        # POST facts (multipart with date, text, PDF file)
        r = admin_sess.post(
            f"{API}/cases/{cid}/facts",
            data={"date": "2024-01-10", "text": "Primer hecho de prueba con PDF anexo."},
            files={"file": ("hecho.pdf", pdf, "application/pdf")},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        facts = r.json()
        assert len(facts) == 1
        assert facts[0]["file"]["filename"] == "hecho.pdf"
        pdf_stored = facts[0]["file"]["stored_name"]

        # POST ledger (multipart cargo + PNG image)
        r = admin_sess.post(
            f"{API}/cases/{cid}/ledger",
            data={"type": "cargo", "date": "2024-01-15", "amount": "500.00",
                  "concept": "Cargo de prueba"},
            files={"file": ("comprobante.png", png, "image/png")},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        ledger = r.json()
        assert ledger["total_cargos"] == 500.00
        png_stored = next((e["file"]["stored_name"] for e in ledger["entries"] if e["file"]), None)
        assert png_stored is not None

        # GET evidence lists both
        r = admin_sess.get(f"{API}/cases/{cid}/evidence")
        assert r.status_code == 200
        ev = r.json()
        stored_names = [e["stored_name"] for e in ev]
        assert pdf_stored in stored_names
        assert png_stored in stored_names

        # Download file
        r = admin_sess.get(f"{API}/cases/{cid}/files/{pdf_stored}")
        assert r.status_code == 200
        assert r.content.startswith(b"%PDF"), "file download should return PDF bytes"

        return pdf_stored, png_stored


# ------------------- Bundle (pypdf 7 regression) + download-zip + calculations -------------------

class TestBundlePypdfAndZipAndCalc:
    def test_bundle_and_zip_and_calc(self, admin_sess, admin_case):
        cid = admin_case

        # Seed facts, ledger, multi-page PDF
        pdf_multi = _tiny_pdf_bytes(pages=3)
        png = _tiny_png_bytes()

        r = admin_sess.post(
            f"{API}/cases/{cid}/facts",
            data={"date": "2024-02-01", "text": "Hecho uno."},
            files={"file": ("anexo_multipage.pdf", pdf_multi, "application/pdf")},
        )
        assert r.status_code == 200, r.text
        pdf_stored = r.json()[0]["file"]["stored_name"]

        r = admin_sess.post(
            f"{API}/cases/{cid}/ledger",
            data={"type": "cargo", "date": "2024-02-02", "amount": "1000", "concept": "Cargo"},
            files={"file": ("foto.png", png, "image/png")},
        )
        assert r.status_code == 200, r.text
        png_stored = next((e["file"]["stored_name"] for e in r.json()["entries"] if e["file"]), None)

        # POST bundle including facts, ledger, both files
        r = admin_sess.post(
            f"{API}/cases/{cid}/bundle",
            json={
                "include_facts": True,
                "include_ledger": True,
                "files": [pdf_stored, png_stored],
            },
            timeout=60,
        )
        assert r.status_code == 200, r.text
        pdf_bytes = r.content
        assert pdf_bytes.startswith(b"%PDF"), "bundle must be a valid PDF"
        reader = PdfReader(io.BytesIO(pdf_bytes))
        assert len(reader.pages) >= 3, f"bundle should have multiple pages, got {len(reader.pages)}"
        # Folio text on first page
        first_text = reader.pages[0].extract_text() or ""
        assert re.search(r"Folio\s+1\s+de\s+\d+", first_text), f"first page should have 'Folio 1 de N', got: {first_text[:200]!r}"

        # download-zip
        r = admin_sess.get(f"{API}/cases/{cid}/download-zip", timeout=60)
        assert r.status_code == 200
        assert r.headers.get("content-type", "").startswith("application/zip") or r.content[:2] == b"PK"
        z = zipfile.ZipFile(io.BytesIO(r.content))
        names = z.namelist()
        assert "conversacion.md" in names
        assert "hechos.csv" in names
        assert "pagos_y_deudas.csv" in names
        assert any(n.startswith("archivos/") for n in names), f"expected archivos/ folder, got {names}"

        # Calculation: alquileres
        r = admin_sess.post(
            f"{API}/cases/{cid}/calculations",
            json={
                "type": "alquileres",
                "inputs": {
                    "renta_mensual": 1000,
                    "mes_inicio": "2024-01",
                    "mes_fin": "2024-03",
                }
            },
        )
        assert r.status_code == 200, r.text
        mid = r.json()["message_id"]

        # export-pdf for that message
        r = admin_sess.post(f"{API}/cases/{cid}/export-pdf", json={"message_id": mid}, timeout=30)
        assert r.status_code == 200, r.text
        assert r.content.startswith(b"%PDF")
        PdfReader(io.BytesIO(r.content))  # opens OK


# ------------------- Complaints -------------------

class TestComplaints:
    def test_complaint_create_receipt_and_acl(self, client_sess, admin_sess):
        payload = {
            "consumer_name": "TEST Juan Prueba",
            "doc_type": "DNI",
            "doc_number": "12345678",
            "address": "Calle Falsa 123",
            "phone": "999111222",
            "email": f"test_complaint_{uuid.uuid4().hex[:6]}@ejemplo.com",
            "item_type": "Servicio",
            "amount": 100.0,
            "service_description": "Consultoría legal",
            "request_type": "Reclamo",
            "detail": "Detalle largo del reclamo de prueba automatizado.",
            "consumer_request": "Solicito respuesta.",
            "accepted_declaration": True,
        }
        r = requests.post(f"{API}/complaints", json=payload, timeout=20)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("code", "").startswith("LRV-")
        token = body["receipt_token"]
        cid = body["id"]

        try:
            # With token → PDF
            r = requests.get(f"{API}/complaints/{cid}/receipt", params={"token": token}, timeout=20)
            assert r.status_code == 200
            assert r.content.startswith(b"%PDF")

            # Without token and no admin session → 401
            r = requests.get(f"{API}/complaints/{cid}/receipt", timeout=20)
            assert r.status_code == 401, f"expected 401, got {r.status_code}"

            # Cliente (non-admin) without token → 403 (require_admin)
            r = client_sess.get(f"{API}/complaints/{cid}/receipt")
            assert r.status_code == 403, f"expected 403 for non-admin without token, got {r.status_code}"

            # Admin without token → 200
            r = admin_sess.get(f"{API}/complaints/{cid}/receipt")
            assert r.status_code == 200
            assert r.content.startswith(b"%PDF")
        finally:
            DB.complaints.delete_one({"_id": ObjectId(cid)})


# ------------------- Contact -------------------

class TestContact:
    def test_contact_valid_200(self):
        r = requests.post(f"{API}/contact", json={
            "name": "TEST Contacto",
            "email": f"test_contact_{uuid.uuid4().hex[:6]}@ejemplo.com",
            "message": "Mensaje de prueba automatizado.",
        }, timeout=20)
        assert r.status_code == 200, r.text
        # cleanup
        DB.contacts.delete_many({"name": "TEST Contacto"})

    def test_contact_invalid_email_422(self):
        r = requests.post(f"{API}/contact", json={
            "name": "TEST Contacto",
            "email": "not-an-email",
            "message": "Mensaje de prueba.",
        }, timeout=20)
        assert r.status_code == 422


# ------------------- Admin backup export -------------------

class TestAdminBackupExport:
    def test_export_returns_zip_with_database_and_meta(self, admin_sess):
        r = admin_sess.get(f"{API}/admin/backup/export", timeout=60)
        assert r.status_code == 200, r.text
        z = zipfile.ZipFile(io.BytesIO(r.content))
        names = z.namelist()
        assert "database.json" in names
        assert "meta.json" in names


# ------------------- Admin ACL -------------------

ADMIN_ENDPOINTS = [
    "/admin/users",
    "/admin/payments",
    "/admin/contacts",
    "/admin/settings",
    "/admin/mail/meta",
    "/admin/blog",
]


class TestAdminACL:
    @pytest.mark.parametrize("path", ADMIN_ENDPOINTS)
    def test_admin_200(self, admin_sess, path):
        r = admin_sess.get(f"{API}{path}", timeout=20)
        assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"

    @pytest.mark.parametrize("path", ADMIN_ENDPOINTS)
    def test_cliente_403(self, client_sess, path):
        r = client_sess.get(f"{API}{path}", timeout=20)
        assert r.status_code == 403, f"{path}: expected 403 for cliente, got {r.status_code}"

    @pytest.mark.parametrize("path", ADMIN_ENDPOINTS)
    def test_anon_401(self, path):
        r = requests.get(f"{API}{path}", timeout=20)
        assert r.status_code == 401, f"{path}: expected 401 for anon, got {r.status_code}"


# ------------------- Invalid IDs → 404 (not 500) -------------------

class TestInvalidIds404:
    def test_get_case_invalid_id(self, client_sess):
        r = client_sess.get(f"{API}/cases/abc")
        assert r.status_code == 404, f"expected 404, got {r.status_code} {r.text[:200]}"

    def test_delete_event_invalid_id(self, admin_sess, admin_case):
        r = admin_sess.delete(f"{API}/cases/{admin_case}/events/abc")
        assert r.status_code == 404, f"expected 404, got {r.status_code}"

    def test_get_audit_invalid_id(self, client_sess):
        r = client_sess.get(f"{API}/audits/abc")
        assert r.status_code == 404, f"expected 404, got {r.status_code}"
