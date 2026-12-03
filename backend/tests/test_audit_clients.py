"""Backend tests for audit-clients (clients, links, intake, quotes, pdf, permissions)."""
import io
import os
import re
import time
import uuid
import pytest
import requests

def _read_frontend_env():
    try:
        with open("/app/frontend/.env") as f:
            for line in f:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return None

BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _read_frontend_env()).rstrip("/")
API = f"{BASE_URL}/api"

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT_USER = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}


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
def created_ids():
    return []


@pytest.fixture(scope="module", autouse=True)
def cleanup(admin, created_ids):
    yield
    for cid in created_ids:
        try:
            admin.delete(f"{API}/admin/audit-clients/{cid}", timeout=10)
        except Exception:
            pass


# ---------- Auth / permissions ----------
def test_list_requires_auth(anon):
    r = anon.get(f"{API}/admin/audit-clients")
    assert r.status_code == 401

def test_list_forbidden_for_client(client_user):
    r = client_user.get(f"{API}/admin/audit-clients")
    assert r.status_code == 403

def test_links_requires_auth(anon):
    assert anon.get(f"{API}/admin/audit-clients/links").status_code == 401
    assert anon.post(f"{API}/admin/audit-clients/links", json={}).status_code == 401

def test_links_forbidden_for_client(client_user):
    assert client_user.post(f"{API}/admin/audit-clients/links", json={}).status_code == 403


# ---------- CRUD + stage history ----------
def test_create_update_status_history(admin, created_ids):
    payload = {"full_name": f"TEST Cli {uuid.uuid4().hex[:6]}", "email": f"TEST_{uuid.uuid4().hex[:6]}@ex.com",
               "dni": "12345678", "phone": "999999999", "company_name": "TEST Condo", "status": "prospecto"}
    r = admin.post(f"{API}/admin/audit-clients", json=payload)
    assert r.status_code == 200, r.text
    data = r.json()
    cid = data["id"]
    created_ids.append(cid)
    assert data["already_existed"] is False

    # update with status change
    upd = {**payload, "status": "cotizado", "notes": "upd"}
    r2 = admin.put(f"{API}/admin/audit-clients/{cid}", json=upd)
    assert r2.status_code == 200
    assert r2.json()["status"] == "cotizado"

    r3 = admin.get(f"{API}/admin/audit-clients/{cid}")
    assert r3.status_code == 200
    body = r3.json()
    assert body["client"]["status"] == "cotizado"
    hist_text = " ".join(h["text"] for h in body["client"]["history"])
    assert "cotizado" in hist_text.lower()


def test_update_invalid_status(admin, created_ids):
    payload = {"full_name": "TEST Status", "status": "prospecto"}
    r = admin.post(f"{API}/admin/audit-clients", json=payload)
    cid = r.json()["id"]
    created_ids.append(cid)
    r2 = admin.put(f"{API}/admin/audit-clients/{cid}", json={**payload, "status": "invalid"})
    assert r2.status_code == 400


# ---------- Links ----------
def test_create_link_for_client_revokes_previous(admin, created_ids):
    r = admin.post(f"{API}/admin/audit-clients", json={"full_name": "TEST Link Cli", "status": "prospecto"})
    cid = r.json()["id"]
    created_ids.append(cid)
    l1 = admin.post(f"{API}/admin/audit-clients/links", json={"client_id": cid}).json()
    l2 = admin.post(f"{API}/admin/audit-clients/links", json={"client_id": cid}).json()
    assert l1["state"] == "pendiente" and l2["state"] == "pendiente"
    links = admin.get(f"{API}/admin/audit-clients/links").json()
    byid = {x["id"]: x for x in links}
    assert byid[l1["id"]]["state"] == "anulado"
    assert byid[l2["id"]]["state"] == "pendiente"


def test_revoke_link_and_public_404(admin, anon):
    link = admin.post(f"{API}/admin/audit-clients/links", json={}).json()
    rv = admin.post(f"{API}/admin/audit-clients/links/{link['id']}/revoke")
    assert rv.status_code == 200
    # Public GET on revoked -> 404
    r = anon.get(f"{API}/public/audit-intake/{link['token']}")
    assert r.status_code == 404


def test_public_invalid_token(anon):
    assert anon.get(f"{API}/public/audit-intake/doesnotexist").status_code == 404


# ---------- Public intake ----------
def _valid_intake(**over):
    base = {
        "full_name": "TEST Intake User", "dni": "11223344", "phone": "999888777",
        "email": f"TEST_{uuid.uuid4().hex[:6]}@ex.com", "position": "Presidente",
        "company_name": "TEST Condo Luz", "company_ruc": "20123456789", "company_address": "Av 1",
        "district": "Lima", "units": 50, "period": "2024", "purpose": "Auditar", "docs_available": "sí",
        "billing_doc": "factura", "client_message": "hola TEST",
    }
    base.update(over)
    return base


def test_intake_prospect_submit_creates_client(admin, anon, created_ids):
    link = admin.post(f"{API}/admin/audit-clients/links", json={}).json()
    # GET prefill empty
    g = anon.get(f"{API}/public/audit-intake/{link['token']}").json()
    assert g["submitted"] is False and g["prefill"] == {}
    # POST valid
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake())
    assert r.status_code == 200, r.text
    # Second POST -> 409
    r2 = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake())
    assert r2.status_code == 409
    # GET after submit -> no prefill
    g2 = anon.get(f"{API}/public/audit-intake/{link['token']}").json()
    assert g2["submitted"] is True and g2["prefill"] == {}

    # Admin: the new client should appear with status datos_recibidos
    clients = admin.get(f"{API}/admin/audit-clients").json()
    match = [c for c in clients if c.get("full_name") == "TEST Intake User" and c.get("status") == "datos_recibidos"]
    assert match, "new client not found"
    created_ids.append(match[0]["id"])
    detail = admin.get(f"{API}/admin/audit-clients/{match[0]['id']}").json()
    assert detail["client"]["client_message"] == "hola TEST"
    assert any("enlace" in h["text"].lower() for h in detail["client"]["history"])


def test_intake_validation_errors(admin, anon):
    link = admin.post(f"{API}/admin/audit-clients/links", json={}).json()
    # DNI != 8
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake(dni="123"))
    assert r.status_code == 422
    # email bad
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake(email="not-email"))
    assert r.status_code == 422
    # units < 1
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake(units=0))
    assert r.status_code == 422
    # billing_doc invalid
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake(billing_doc="otra"))
    assert r.status_code == 422
    # RUC wrong length
    r = anon.post(f"{API}/public/audit-intake/{link['token']}", json=_valid_intake(company_ruc="123"))
    assert r.status_code == 422


def test_intake_prefill_existing_client_updates_not_creates(admin, anon, created_ids):
    r = admin.post(f"{API}/admin/audit-clients", json={
        "full_name": "TEST Existing", "dni": "22334455", "phone": "988", "email": f"TEST_{uuid.uuid4().hex[:6]}@ex.com",
        "company_name": "TEST C", "status": "cotizado"
    })
    cid = r.json()["id"]
    created_ids.append(cid)
    link = admin.post(f"{API}/admin/audit-clients/links", json={"client_id": cid}).json()
    g = anon.get(f"{API}/public/audit-intake/{link['token']}").json()
    assert g["prefill"]["full_name"] == "TEST Existing"
    # Post valid with updated data
    new = _valid_intake(full_name="TEST Existing Updated", dni="22334455")
    r2 = anon.post(f"{API}/public/audit-intake/{link['token']}", json=new)
    assert r2.status_code == 200
    detail = admin.get(f"{API}/admin/audit-clients/{cid}").json()
    assert detail["client"]["full_name"] == "TEST Existing Updated"
    # status does NOT regress from cotizado
    assert detail["client"]["status"] == "cotizado"


# ---------- Quotes ----------
@pytest.fixture(scope="module")
def quote_client(admin, created_ids):
    r = admin.post(f"{API}/admin/audit-clients", json={
        "full_name": "TEST Quote Cli", "dni": "33445566", "company_name": "TEST Q Co",
        "company_ruc": "20987654321", "company_address": "Av 2", "district": "Lima",
        "units": "20", "period": "2024", "status": "prospecto"
    })
    cid = r.json()["id"]
    created_ids.append(cid)
    return cid


def test_quote_totals_breakdown(admin, quote_client):
    payload = {"items": [{"description": "Serv A", "amount": 1180}, {"description": "Serv B", "amount": 118}],
               "discount": 118, "valid_days": 15}
    r = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes", json=payload)
    assert r.status_code == 200, r.text
    q = r.json()
    assert q["total"] == 1180.00 and q["base"] == 1000.00 and q["igv"] == 180.00
    assert re.match(r"COT-\d{4}-\d{3}", q["number"])
    assert q["status"] == "borrador"


def test_quote_non_exact_rounding(admin, quote_client):
    r = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes",
                   json={"items": [{"description": "Serv", "amount": 1500}], "discount": 0, "valid_days": 15})
    q = r.json()
    assert q["total"] == 1500 and q["base"] == 1271.19 and q["igv"] == 228.81
    assert round(q["base"] + q["igv"], 2) == q["total"]


def test_quote_discount_gte_total_rejected(admin, quote_client):
    r = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes",
                   json={"items": [{"description": "xx", "amount": 100}], "discount": 100})
    assert r.status_code == 400


def test_quote_status_flow(admin, quote_client):
    r = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes",
                   json={"items": [{"description": "Flow", "amount": 1000}]})
    qid = r.json()["id"]
    # borrador -> aceptada = invalid
    bad = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes/{qid}/status", json={"status": "aceptada"})
    assert bad.status_code == 400
    # borrador -> enviada
    s1 = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes/{qid}/status", json={"status": "enviada"})
    assert s1.status_code == 200 and s1.json()["status"] == "enviada"
    # cannot edit sent
    edit = admin.put(f"{API}/admin/audit-clients/{quote_client}/quotes/{qid}",
                     json={"items": [{"description": "xx", "amount": 10}]})
    assert edit.status_code == 400
    # enviada -> aceptada
    s2 = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes/{qid}/status", json={"status": "aceptada"})
    assert s2.status_code == 200
    # client advanced
    detail = admin.get(f"{API}/admin/audit-clients/{quote_client}").json()
    assert detail["client"]["status"] == "aceptado"


def test_quote_pdf_download(admin, quote_client):
    r = admin.post(f"{API}/admin/audit-clients/{quote_client}/quotes",
                   json={"items": [{"description": "PDF Serv", "amount": 2360}], "discount": 0})
    qid = r.json()["id"]
    pdf = admin.get(f"{API}/admin/audit-clients/{quote_client}/quotes/{qid}/pdf")
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"
    # try extracting text
    try:
        from pypdf import PdfReader
        text = "".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf.content)).pages)
    except Exception:
        text = ""
    if text:
        assert "COT-" in text
        assert "TEST Quote Cli" in text or "TEST Q Co" in text
        assert "IGV" in text
        assert "TOTAL" in text.upper()


# ---------- Isolation between clients ----------
def test_quote_isolation_cross_client(admin, created_ids):
    a = admin.post(f"{API}/admin/audit-clients", json={"full_name": "TEST Iso A"}).json()["id"]
    b = admin.post(f"{API}/admin/audit-clients", json={"full_name": "TEST Iso B"}).json()["id"]
    created_ids.extend([a, b])
    q = admin.post(f"{API}/admin/audit-clients/{a}/quotes",
                   json={"items": [{"description": "xx", "amount": 100}]}).json()
    qid = q["id"]
    assert admin.put(f"{API}/admin/audit-clients/{b}/quotes/{qid}",
                     json={"items": [{"description": "yy", "amount": 50}]}).status_code == 404
    assert admin.post(f"{API}/admin/audit-clients/{b}/quotes/{qid}/status",
                      json={"status": "enviada"}).status_code == 404
    assert admin.get(f"{API}/admin/audit-clients/{b}/quotes/{qid}/pdf").status_code == 404


def test_pdf_requires_admin(client_user, anon):
    # arbitrary ids; access control before NotFound
    assert anon.get(f"{API}/admin/audit-clients/x/quotes/y/pdf").status_code == 401
    assert client_user.get(f"{API}/admin/audit-clients/x/quotes/y/pdf").status_code == 403
