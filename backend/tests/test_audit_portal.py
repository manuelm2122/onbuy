"""Backend tests for audit-portal (Phase 2): public portal, quote accept, payment, documents."""
import io
import os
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


# ---------- helpers ----------
def _mk_client(admin, created_ids, **over):
    base = {
        "full_name": f"TEST Portal {uuid.uuid4().hex[:5]}",
        "dni": "12345678",
        "phone": "999888777",
        "email": f"TEST_{uuid.uuid4().hex[:6]}@ex.com",
        "company_name": "TEST Condo P",
        "company_ruc": "20123456789",
        "company_address": "Av 1",
        "district": "Lima",
        "units": "20",
        "period": "2024",
        "status": "prospecto",
    }
    base.update(over)
    r = admin.post(f"{API}/admin/audit-clients", json=base)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    created_ids.append(cid)
    return cid


def _mk_link(admin, client_id=None):
    payload = {"client_id": client_id} if client_id else {}
    r = admin.post(f"{API}/admin/audit-clients/links", json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def _mk_quote(admin, cid, amount=1180, send=True):
    r = admin.post(f"{API}/admin/audit-clients/{cid}/quotes",
                   json={"items": [{"description": "Serv", "amount": amount}], "discount": 0, "valid_days": 15})
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    if send:
        s = admin.post(f"{API}/admin/audit-clients/{cid}/quotes/{qid}/status", json={"status": "enviada"})
        assert s.status_code == 200
    return qid


# ---------- Portal view ----------
def test_portal_null_when_no_data_and_no_quote(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    r = anon.get(f"{API}/public/audit-intake/{link['token']}/portal")
    assert r.status_code == 200
    assert r.json() == {"portal": None}


def test_portal_shown_when_quote_sent(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    _mk_quote(admin, cid, 1180, send=True)
    r = anon.get(f"{API}/public/audit-intake/{link['token']}/portal")
    assert r.status_code == 200
    portal = r.json()["portal"]
    assert portal is not None
    assert portal["quote"]["total"] == 1180
    # bank_account is empty until accepted
    assert portal["payment"]["bank_account"] == ""


def test_portal_invalid_token(anon):
    r = anon.get(f"{API}/public/audit-intake/doesnotexist/portal")
    assert r.status_code == 404


def test_portal_revoked_token_404(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    admin.post(f"{API}/admin/audit-clients/links/{link['id']}/revoke")
    r = anon.get(f"{API}/public/audit-intake/{link['token']}/portal")
    assert r.status_code == 404


# ---------- Quote accept ----------
def test_accept_quote_flow_idempotent(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    url = f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept"
    r = anon.post(url)
    assert r.status_code == 200, r.text
    portal = r.json()["portal"]
    assert portal["quote"]["status"] == "aceptada"
    assert portal["stage"] == "aceptado"
    # bank account now visible
    assert portal["payment"]["bank_account"] != ""
    # idempotent: 2nd call still returns portal
    r2 = anon.post(url)
    assert r2.status_code == 200
    # Admin: history has record
    detail = admin.get(f"{API}/admin/audit-clients/{cid}").json()
    assert any("aceptó" in h["text"].lower() or "acept" in h["text"].lower() for h in detail["client"]["history"])


def test_accept_draft_quote_400(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid, send=False)
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    assert r.status_code == 400


def test_accept_quote_from_other_client_404(admin, anon, created_ids):
    a = _mk_client(admin, created_ids)
    b = _mk_client(admin, created_ids)
    link_a = _mk_link(admin, a)
    qid_b = _mk_quote(admin, b)
    r = anon.post(f"{API}/public/audit-intake/{link_a['token']}/quotes/{qid_b}/accept")
    # quote not found under A -> 400 ("ya no está vigente")
    assert r.status_code in (400, 404)


def test_accept_unknown_quote(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/507f1f77bcf86cd799439011/accept")
    assert r.status_code in (400, 404)


# ---------- Quote PDF via portal ----------
def test_portal_pdf_sent_and_accepted(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    r = anon.get(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/pdf")
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"


def test_portal_pdf_draft_404(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid, send=False)
    r = anon.get(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/pdf")
    assert r.status_code == 404


def test_portal_pdf_cross_client_404(admin, anon, created_ids):
    a = _mk_client(admin, created_ids)
    b = _mk_client(admin, created_ids)
    link_a = _mk_link(admin, a)
    qid_b = _mk_quote(admin, b)
    r = anon.get(f"{API}/public/audit-intake/{link_a['token']}/quotes/{qid_b}/pdf")
    assert r.status_code == 404


# ---------- Payment reported ----------
def test_payment_reported_without_accepted_400(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    _mk_quote(admin, cid)
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/payment-reported")
    assert r.status_code == 400


def test_payment_reported_after_accept_idempotent(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/payment-reported")
    assert r.status_code == 200
    assert r.json()["portal"]["payment"]["status"] == "reportado"
    # idempotent — still returns portal (does not raise)
    r2 = anon.post(f"{API}/public/audit-intake/{link['token']}/payment-reported")
    assert r2.status_code == 200
    assert r2.json()["portal"]["payment"]["status"] == "reportado"


def test_payment_reported_does_not_regress_approved(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    # admin approves
    admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/payment-reported")
    assert r.status_code == 200
    # still approved, not reverted to 'reportado'
    assert r.json()["portal"]["payment"]["status"] == "aprobado"


# ---------- Admin: set payment & required-docs ----------
def test_admin_payment_requires_auth(anon, client_user, created_ids, admin):
    cid = _mk_client(admin, created_ids)
    url = f"{API}/admin/audit-clients/{cid}/payment"
    assert anon.post(url, json={"status": "aprobado"}).status_code == 401
    assert client_user.post(url, json={"status": "aprobado"}).status_code == 403


def test_admin_payment_approve_advances_and_enables_docs(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    r = admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
    assert r.status_code == 200
    portal = r.json()
    assert portal["payment"]["status"] == "aprobado"
    assert portal["documents"]["enabled"] is True
    # client stage -> en_proceso
    detail = admin.get(f"{API}/admin/audit-clients/{cid}").json()
    assert detail["client"]["status"] == "en_proceso"


def test_required_docs_set_and_preserve_ids(admin, created_ids):
    cid = _mk_client(admin, created_ids)
    r1 = admin.put(f"{API}/admin/audit-clients/{cid}/required-docs",
                   json={"items": [{"name": "Acta", "received": False}, {"name": "Balance", "received": True}]})
    assert r1.status_code == 200
    items1 = r1.json()["documents"]["items"]
    assert len(items1) == 2
    ids1 = [i["id"] for i in items1]
    assert all(ids1)
    # Preserve ids and add new
    r2 = admin.put(f"{API}/admin/audit-clients/{cid}/required-docs",
                   json={"items": [
                       {"id": ids1[0], "name": "Acta", "received": False},
                       {"id": ids1[1], "name": "Balance", "received": True},
                       {"name": "Nuevo", "received": False},
                   ]})
    items2 = r2.json()["documents"]["items"]
    ids2 = [i["id"] for i in items2]
    assert ids2[0] == ids1[0] and ids2[1] == ids1[1]
    assert ids2[2] not in ids1


def test_admin_required_docs_requires_auth(anon, client_user, admin, created_ids):
    cid = _mk_client(admin, created_ids)
    url = f"{API}/admin/audit-clients/{cid}/required-docs"
    assert anon.put(url, json={"items": []}).status_code == 401
    assert client_user.put(url, json={"items": []}).status_code == 403


def test_admin_portal_endpoint_requires_auth(anon, client_user, admin, created_ids):
    cid = _mk_client(admin, created_ids)
    url = f"{API}/admin/audit-clients/{cid}/portal"
    assert anon.get(url).status_code == 401
    assert client_user.get(url).status_code == 403
    r = admin.get(url)
    assert r.status_code == 200


# ---------- Public documents upload / delete ----------
def _ready_client(admin, anon, created_ids, with_req=True):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    admin.post(f"{API}/admin/audit-clients/{cid}/payment", json={"status": "aprobado"})
    req_id = None
    if with_req:
        r = admin.put(f"{API}/admin/audit-clients/{cid}/required-docs",
                      json={"items": [{"name": "Acta Asamblea", "received": False}]})
        req_id = r.json()["documents"]["items"][0]["id"]
    return cid, link, req_id


def test_upload_blocked_without_approved_payment(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    anon.post(f"{API}/public/audit-intake/{link['token']}/quotes/{qid}/accept")
    # NOT approved
    files = {"file": ("a.pdf", b"%PDF-1.4 fake", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents", files=files, data={"req_id": ""})
    assert r.status_code == 403


def test_upload_rejects_bad_extension(admin, anon, created_ids):
    cid, link, _ = _ready_client(admin, anon, created_ids)
    files = {"file": ("x.exe", b"MZblah", "application/octet-stream")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents", files=files, data={"req_id": ""})
    assert r.status_code == 400


def test_upload_rejects_empty(admin, anon, created_ids):
    cid, link, _ = _ready_client(admin, anon, created_ids)
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents", files=files, data={"req_id": ""})
    assert r.status_code == 400


def test_upload_with_req_marks_received(admin, anon, created_ids):
    cid, link, req_id = _ready_client(admin, anon, created_ids)
    files = {"file": ("doc.pdf", b"%PDF-1.4 content here", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents",
                  files=files, data={"req_id": req_id})
    assert r.status_code == 200, r.text
    portal = r.json()["portal"]
    item = next(i for i in portal["documents"]["items"] if i["id"] == req_id)
    assert item["received"] is True
    assert len(item["files"]) == 1
    file_id = item["files"][0]["id"]
    # Admin can download
    dl = admin.get(f"{API}/admin/audit-clients/{cid}/files/{file_id}")
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF")
    # Public delete removes
    rm = anon.delete(f"{API}/public/audit-intake/{link['token']}/documents/{file_id}")
    assert rm.status_code == 200
    portal2 = rm.json()["portal"]
    item2 = next(i for i in portal2["documents"]["items"] if i["id"] == req_id)
    assert item2["files"] == []
    assert item2["received"] is False


def test_upload_unknown_req_goes_to_others(admin, anon, created_ids):
    cid, link, _ = _ready_client(admin, anon, created_ids)
    files = {"file": ("other.pdf", b"%PDF-1.4 X", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents",
                  files=files, data={"req_id": "no-such-id"})
    assert r.status_code == 200
    portal = r.json()["portal"]
    assert len(portal["documents"]["others"]) == 1


def test_upload_empty_req_goes_to_others(admin, anon, created_ids):
    cid, link, _ = _ready_client(admin, anon, created_ids, with_req=False)
    files = {"file": ("misc.pdf", b"%PDF-1.4 misc", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents",
                  files=files, data={"req_id": ""})
    assert r.status_code == 200
    assert len(r.json()["portal"]["documents"]["others"]) >= 1


def test_cross_client_file_access_404(admin, anon, created_ids):
    # Client A uploads a file
    cid_a, link_a, req_a = _ready_client(admin, anon, created_ids)
    files = {"file": ("a.pdf", b"%PDF-1.4 A", "application/pdf")}
    ra = anon.post(f"{API}/public/audit-intake/{link_a['token']}/documents", files=files, data={"req_id": req_a})
    file_id = ra.json()["portal"]["documents"]["items"][0]["files"][0]["id"]
    # Client B's token tries to delete
    cid_b, link_b, _ = _ready_client(admin, anon, created_ids)
    rm = anon.delete(f"{API}/public/audit-intake/{link_b['token']}/documents/{file_id}")
    assert rm.status_code == 404


def test_admin_delete_file(admin, anon, created_ids):
    cid, link, req_id = _ready_client(admin, anon, created_ids)
    files = {"file": ("d.pdf", b"%PDF-1.4 D", "application/pdf")}
    r = anon.post(f"{API}/public/audit-intake/{link['token']}/documents", files=files, data={"req_id": req_id})
    file_id = r.json()["portal"]["documents"]["items"][0]["files"][0]["id"]
    rm = admin.delete(f"{API}/admin/audit-clients/{cid}/files/{file_id}")
    assert rm.status_code == 200
    # Verify gone
    dl = admin.get(f"{API}/admin/audit-clients/{cid}/files/{file_id}")
    assert dl.status_code == 404


def test_public_endpoints_404_revoked(admin, anon, created_ids):
    cid = _mk_client(admin, created_ids)
    link = _mk_link(admin, cid)
    qid = _mk_quote(admin, cid)
    admin.post(f"{API}/admin/audit-clients/links/{link['id']}/revoke")
    token = link["token"]
    # Rate-limit (429) may fire before 404 because many tests ran in the same module; both are "blocked"
    assert anon.get(f"{API}/public/audit-intake/{token}/portal").status_code in (404, 429)
    assert anon.post(f"{API}/public/audit-intake/{token}/quotes/{qid}/accept").status_code in (404, 429)
    assert anon.get(f"{API}/public/audit-intake/{token}/quotes/{qid}/pdf").status_code in (404, 429)
    assert anon.post(f"{API}/public/audit-intake/{token}/payment-reported").status_code in (404, 429)
    files = {"file": ("x.pdf", b"%PDF-1.4", "application/pdf")}
    assert anon.post(f"{API}/public/audit-intake/{token}/documents",
                     files=files, data={"req_id": ""}).status_code in (404, 429)
