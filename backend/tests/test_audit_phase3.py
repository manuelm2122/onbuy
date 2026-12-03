"""Backend tests for Auditorias CRM Phase 3: rates, charges, file import, report delivery, followups."""
import io
import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient


def _read_env(path, key):
    try:
        with open(path) as f:
            for line in f:
                if line.startswith(f"{key}="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        return None


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _read_env("/app/frontend/.env", "REACT_APP_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
MONGO_URL = _read_env("/app/backend/.env", "MONGO_URL")
DB_NAME = _read_env("/app/backend/.env", "DB_NAME")

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT_USER = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}

DEFAULT_TIERS = [{"up_to": 49, "price": 1100}, {"up_to": 150, "price": 2100}]


def _login(creds):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json=creds, timeout=15)
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def client_user():
    return _login(CLIENT_USER)


@pytest.fixture(scope="module")
def anon():
    return requests.Session()


@pytest.fixture(scope="module")
def mongo():
    return MongoClient(MONGO_URL)[DB_NAME]


@pytest.fixture(scope="module")
def created_client_ids():
    return []


@pytest.fixture(scope="module")
def created_audit_ids():
    return []


@pytest.fixture(scope="module", autouse=True)
def cleanup(admin, created_client_ids, created_audit_ids):
    yield
    # Restore default rates
    try:
        admin.put(f"{API}/admin/audit-tools/rates", json={"tiers": DEFAULT_TIERS}, timeout=10)
    except Exception:
        pass
    for aid in created_audit_ids:
        try:
            admin.delete(f"{API}/audits/{aid}", timeout=10)
        except Exception:
            pass
    for cid in created_client_ids:
        try:
            admin.delete(f"{API}/admin/audit-clients/{cid}", timeout=10)
        except Exception:
            pass


# ---------- helpers ----------
def _mk_client(admin, created_client_ids, **over):
    base = {
        "full_name": f"TEST_P3 {uuid.uuid4().hex[:5]}",
        "dni": "12345678",
        "phone": "999888777",
        "email": f"TEST_{uuid.uuid4().hex[:6]}@ex.com",
        "company_name": "TEST_P3 Condo",
        "company_ruc": "20123456789",
        "company_address": "Av 1",
        "district": "Lima",
        "units": "30",
        "period": "2024",
        "status": "prospecto",
    }
    base.update(over)
    r = admin.post(f"{API}/admin/audit-clients", json=base, timeout=15)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    created_client_ids.append(cid)
    return cid


def _mk_link(admin, cid):
    r = admin.post(f"{API}/admin/audit-clients/links", json={"client_id": cid}, timeout=15)
    assert r.status_code == 200, r.text
    return r.json()


def _mk_audit(admin, created_audit_ids, cid, name="TEST_P3 Audit"):
    r = admin.post(f"{API}/audits", json={"condominium_name": name, "period": "2024", "client_id": cid}, timeout=15)
    assert r.status_code == 200, r.text
    aid = r.json()["id"]
    created_audit_ids.append(aid)
    return aid


# =================== RATES ===================
class TestRates:
    def test_get_default(self, admin):
        # Ensure defaults first (cleanup from any previous run)
        admin.put(f"{API}/admin/audit-tools/rates", json={"tiers": DEFAULT_TIERS})
        r = admin.get(f"{API}/admin/audit-tools/rates")
        assert r.status_code == 200
        tiers = r.json()["tiers"]
        assert len(tiers) == 2
        assert tiers[0]["up_to"] == 49 and tiers[0]["price"] == 1100
        assert tiers[1]["up_to"] == 150 and tiers[1]["price"] == 2100

    def test_put_sorts_by_up_to(self, admin):
        r = admin.put(f"{API}/admin/audit-tools/rates",
                      json={"tiers": [{"up_to": 200, "price": 3000}, {"up_to": 49, "price": 1100}, {"up_to": 100, "price": 1700}]})
        assert r.status_code == 200
        tiers = r.json()["tiers"]
        assert [t["up_to"] for t in tiers] == [49, 100, 200]

    def test_put_empty_list_422(self, admin):
        r = admin.put(f"{API}/admin/audit-tools/rates", json={"tiers": []})
        assert r.status_code == 422

    def test_put_zero_price_422(self, admin):
        r = admin.put(f"{API}/admin/audit-tools/rates", json={"tiers": [{"up_to": 50, "price": 0}]})
        assert r.status_code == 422

    def test_unauth_401(self, anon):
        assert anon.get(f"{API}/admin/audit-tools/rates").status_code == 401
        assert anon.put(f"{API}/admin/audit-tools/rates", json={"tiers": DEFAULT_TIERS}).status_code == 401

    def test_non_admin_403(self, client_user):
        assert client_user.get(f"{API}/admin/audit-tools/rates").status_code == 403


# =================== CHARGES ===================
class TestCharges:
    def test_add_and_list(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        # Create quote + accept to get a total > 0
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Auditoria", "amount": 2000}]}).json()
        qid = q["id"]
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{qid}/status", json={"status": "enviada"})
        link = _mk_link(admin, cid)
        requests.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept", timeout=10)

        r = admin.post(f"{API}/admin/audit-clients/{cid}/charges",
                       json={"amount": 500, "date": "2026-11-01", "concept": "adelanto", "note": "primer adelanto"})
        assert r.status_code == 200, r.text
        portal = r.json()
        assert "billing" in portal
        bill = portal["billing"]
        assert bill["total"] == 2000.0  # 2000 + IGV 18%
        assert bill["paid"] == 500
        assert bill["balance"] == 1500.0
        assert len(bill["charges"]) == 1
        charge_id = bill["charges"][0]["id"]
        assert bill["charges"][0]["concept"] == "adelanto"
        assert bill["charges"][0]["note"] == "primer adelanto"
        # Remove
        r2 = admin.delete(f"{API}/admin/audit-clients/{cid}/charges/{charge_id}")
        assert r2.status_code == 200
        assert r2.json()["billing"]["paid"] == 0
        assert r2.json()["billing"]["charges"] == []

    def test_remove_nonexistent_404(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        r = admin.delete(f"{API}/admin/audit-clients/{cid}/charges/deadbeef")
        assert r.status_code == 404

    def test_invalid_amount_422(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/charges",
                       json={"amount": 0, "date": "2026-11-01", "concept": "adelanto"})
        assert r.status_code == 422
        r2 = admin.post(f"{API}/admin/audit-clients/{cid}/charges",
                        json={"amount": -5, "date": "2026-11-01", "concept": "adelanto"})
        assert r2.status_code == 422

    def test_invalid_date_422(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/charges",
                       json={"amount": 100, "date": "01/11/2026", "concept": "adelanto"})
        assert r.status_code == 422

    def test_portal_includes_billing(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        link = _mk_link(admin, cid)
        # Submit intake so public portal becomes visible (or create a quote). Use quote path.
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 1000}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        r = requests.get(f"{API}/public/audit-intake/{link['token']}/portal", timeout=10)
        assert r.status_code == 200
        portal = r.json().get("portal")
        assert portal is not None
        assert "billing" in portal
        assert portal["billing"]["total"] == 0  # not accepted yet
        assert portal["billing"]["paid"] == 0
        assert portal["billing"]["balance"] == 0


# =================== FILES IMPORT ===================
class TestFilesImport:
    def _setup_client_with_file(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        # Accept quote, approve payment to allow uploads
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 1000}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        link = _mk_link(admin, cid)
        requests.post(f"{API}/public/audit-intake/{link['token']}/quotes/{q['id']}/accept", timeout=10)
        admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
        # Upload a file via public
        pdf = b"%PDF-1.4\n%fake\n"
        up = requests.post(f"{API}/public/audit-intake/{link['token']}/documents",
                           files={"file": ("test.pdf", pdf, "application/pdf")},
                           data={"req_id": ""}, timeout=15)
        assert up.status_code == 200, up.text
        return cid, link

    def test_import_copies_and_dedup(self, admin, created_client_ids, created_audit_ids):
        cid, link = self._setup_client_with_file(admin, created_client_ids)
        aid = _mk_audit(admin, created_audit_ids, cid)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/files/import", json={"audit_id": aid})
        assert r.status_code == 200, r.text
        assert r.json()["imported"] == 1
        # file shows imported_to
        portal = r.json()["portal"]
        others = portal["documents"]["others"]
        assert any(aid in f.get("imported_to", []) for f in others)
        # audit documents endpoint shows it
        docs = admin.get(f"{API}/audits/{aid}/documents").json()
        assert len(docs) >= 1
        # Repeat: imported 0
        r2 = admin.post(f"{API}/admin/audit-clients/{cid}/files/import", json={"audit_id": aid})
        assert r2.status_code == 200
        assert r2.json()["imported"] == 0

    def test_import_404_other_client(self, admin, created_client_ids, created_audit_ids):
        cid1, _ = self._setup_client_with_file(admin, created_client_ids)
        cid2 = _mk_client(admin, created_client_ids)
        aid2 = _mk_audit(admin, created_audit_ids, cid2)
        r = admin.post(f"{API}/admin/audit-clients/{cid1}/files/import", json={"audit_id": aid2})
        assert r.status_code == 404

    def test_import_404_unknown_audit(self, admin, created_client_ids):
        cid, _ = self._setup_client_with_file(admin, created_client_ids)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/files/import", json={"audit_id": str(ObjectId())})
        assert r.status_code == 404


# =================== REPORT DELIVERY ===================
class TestReport:
    def _make_approved_client(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        link = _mk_link(admin, cid)
        return cid, link

    def test_upload_pdf_and_download(self, admin, created_client_ids):
        cid, link = self._make_approved_client(admin, created_client_ids)
        pdf_bytes = b"%PDF-1.4\n%hello report\n"
        r = admin.post(f"{API}/admin/audit-clients/{cid}/report",
                       files={"file": ("informe.pdf", pdf_bytes, "application/pdf")})
        assert r.status_code == 200, r.text
        portal = r.json()
        assert portal["stage"] == "entregado"
        assert len(portal["reports"]) == 1
        fid = portal["reports"][0]["id"]
        # Not in documents.items/others
        assert all(f["id"] != fid for f in portal["documents"]["others"])
        # Public download
        r2 = requests.get(f"{API}/public/audit-intake/{link['token']}/reports/{fid}", timeout=10)
        assert r2.status_code == 200
        assert r2.headers["content-type"].startswith("application/pdf")
        assert r2.content.startswith(b"%PDF")
        # Client public DELETE forbidden (403)
        r3 = requests.delete(f"{API}/public/audit-intake/{link['token']}/documents/{fid}", timeout=10)
        assert r3.status_code == 403
        # Admin DELETE removes
        r4 = admin.delete(f"{API}/admin/audit-clients/{cid}/files/{fid}")
        assert r4.status_code == 200
        portal2 = admin.get(f"{API}/admin/audit-clients/{cid}/portal").json()
        assert portal2["reports"] == []

    def test_non_pdf_400(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/report",
                       files={"file": ("img.png", b"\x89PNG\r\n", "image/png")})
        assert r.status_code == 400

    def test_no_file_no_audit_400(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/report", data={})
        assert r.status_code == 400

    def test_audit_without_analysis_400(self, admin, created_client_ids, created_audit_ids):
        cid = _mk_client(admin, created_client_ids)
        aid = _mk_audit(admin, created_audit_ids, cid)
        r = admin.post(f"{API}/admin/audit-clients/{cid}/report", data={"audit_id": aid})
        assert r.status_code == 400

    def test_download_wrong_file_404(self, admin, created_client_ids):
        cid1, link1 = self._make_approved_client(admin, created_client_ids)
        # Use random objectid
        r = requests.get(f"{API}/public/audit-intake/{link1['token']}/reports/{ObjectId()}", timeout=10)
        assert r.status_code == 404

    def test_download_normal_doc_as_report_404(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 500}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        link = _mk_link(admin, cid)
        requests.post(f"{API}/public/audit-intake/{link['token']}/quotes/{q['id']}/accept", timeout=10)
        admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
        up = requests.post(f"{API}/public/audit-intake/{link['token']}/documents",
                           files={"file": ("x.pdf", b"%PDF-1.4\n", "application/pdf")}, data={"req_id": ""}, timeout=15)
        fid = up.json()["portal"]["documents"]["others"][0]["id"]
        r = requests.get(f"{API}/public/audit-intake/{link['token']}/reports/{fid}", timeout=10)
        assert r.status_code == 404


# =================== FOLLOWUPS ===================
class TestFollowups:
    def test_structure(self, admin):
        r = admin.get(f"{API}/admin/audit-tools/followups")
        assert r.status_code == 200
        data = r.json()
        assert data["days"] == 3
        assert isinstance(data["items"], list)

    def test_payment_reportado_always(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 500}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        link = _mk_link(admin, cid)
        requests.post(f"{API}/public/audit-intake/{link['token']}/quotes/{q['id']}/accept", timeout=10)
        requests.post(f"{API}/public/audit-intake/{link['token']}/payment-reported", timeout=10)
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        kinds = {i["kind"] for i in items if i["client_id"] == cid}
        assert "pago_por_verificar" in kinds

    def test_datos_recibidos_preparar_cotizacion(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids, status="datos_recibidos")
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        kinds = {i["kind"] for i in items if i["client_id"] == cid}
        assert "preparar_cotizacion" in kinds

    def test_approved_without_docs_definir_documentos(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids)
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 500}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        link = _mk_link(admin, cid)
        requests.post(f"{API}/public/audit-intake/{link['token']}/quotes/{q['id']}/accept", timeout=10)
        admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        kinds = {i["kind"] for i in items if i["client_id"] == cid}
        assert "definir_documentos" in kinds

    def test_cotizacion_sin_respuesta_after_3d(self, admin, created_client_ids, mongo):
        cid = _mk_client(admin, created_client_ids)
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 500}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        # Rewind sent_at by 4 days (also keep valid_until in future; default is quote valid for N days)
        past = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
        mongo.audit_quotes.update_one({"_id": ObjectId(q["id"])}, {"$set": {"sent_at": past, "created_at": past}})
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        row = next((i for i in items if i["client_id"] == cid), None)
        assert row is not None
        assert row["kind"] in ("cotizacion_sin_respuesta", "cotizacion_vencida")
        if row["kind"] == "cotizacion_sin_respuesta":
            assert row["template"] == "recordar_cotizacion"

    def test_contacted_hides_3d_reminder(self, admin, created_client_ids, mongo):
        cid = _mk_client(admin, created_client_ids)
        q = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                       json={"items": [{"description": "Servicio", "amount": 500}]}).json()
        admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{q['id']}/status", json={"status": "enviada"})
        past = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
        mongo.audit_quotes.update_one({"_id": ObjectId(q["id"])}, {"$set": {"sent_at": past, "created_at": past}})
        # Confirm it appears
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        assert any(i["client_id"] == cid for i in items)
        # Mark contacted
        r = admin.post(f"{API}/admin/audit-clients/{cid}/contacted", json={"template": "recordar_cotizacion"})
        assert r.status_code == 200
        items2 = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        # After contacted, 3-day reminder should disappear (unless it became vencida which is 'always')
        row = next((i for i in items2 if i["client_id"] == cid), None)
        assert row is None or row["kind"] == "cotizacion_vencida"

    def test_entregado_not_listed(self, admin, created_client_ids):
        cid = _mk_client(admin, created_client_ids, status="entregado")
        items = admin.get(f"{API}/admin/audit-tools/followups").json()["items"]
        assert not any(i["client_id"] == cid for i in items)

    def test_unauth(self, anon):
        assert anon.get(f"{API}/admin/audit-tools/followups").status_code == 401
