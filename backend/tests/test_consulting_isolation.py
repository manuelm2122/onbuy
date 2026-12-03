"""
Iteration 46 — Isolation between clients + Admin ClientPicker backend.

Verifies:
- User B cannot access any case endpoint of User A's case (404/403, never 200).
- Cross-resource ids (event/ledger/fact/message/stored_name of A) accessed through
  B's own case don't leak or mutate A's data.
- GET /api/cases listing is scoped per-user (owner_id ignored for clients).
- /api/cases/clients: admin-only, regex-safe, excludes admins, case-insensitive.
- Admin /api/cases returns only admin cases; owner_id=<A> returns only A's cases.

Pre-existing test fixtures: Admin + Cliente Prueba (A). We insert TEST user B
directly in DB because registration requires email verification.
"""
import os
import re
import uuid
import bcrypt
import pytest
import requests
from datetime import datetime, timezone
from pymongo import MongoClient
from bson import ObjectId

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASS = "OnBuy2026!"
A_EMAIL = "cliente.prueba@ejemplo.com"
A_PASS = "Cliente2026!"
B_EMAIL = f"test_isolation_b_{uuid.uuid4().hex[:8]}@ejemplo.com"
B_PASS = "TestB2026!"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "onbuy_database")

_cli = MongoClient(MONGO_URL)
_db = _cli[DB_NAME]


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=15)
    assert r.status_code == 200, f"login {email} -> {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def user_b_id():
    # Create TEST user B directly in DB (already verified)
    pw = bcrypt.hashpw(B_PASS.encode(), bcrypt.gensalt()).decode()
    now = datetime.now(timezone.utc).isoformat()
    res = _db.users.insert_one({
        "email": B_EMAIL, "name": "TEST_ClienteB", "password_hash": pw,
        "role": "cliente", "email_verified": True,
        "created_at": now, "accepted_terms_at": now,
    })
    uid = str(res.inserted_id)
    yield uid
    # cleanup: delete user and their cases
    _db.cases.delete_many({"user_id": uid})
    _db.users.delete_one({"_id": ObjectId(uid)})


@pytest.fixture(scope="module")
def session_a():
    return _login(A_EMAIL, A_PASS)


@pytest.fixture(scope="module")
def session_b(user_b_id):
    return _login(B_EMAIL, B_PASS)


@pytest.fixture(scope="module")
def session_admin():
    return _login(ADMIN_EMAIL, ADMIN_PASS)


@pytest.fixture(scope="module")
def case_a_and_b(session_a, session_b):
    # Create case for A with seeded event/fact/ledger/msg for cross-id tests
    ra = session_a.post(f"{API}/cases", json={"title": "TEST_Case_A_Isolation", "description": "A"}, timeout=15)
    assert ra.status_code == 200, ra.text
    case_a = ra.json()

    rb = session_b.post(f"{API}/cases", json={"title": "TEST_Case_B_Isolation", "description": "B"}, timeout=15)
    assert rb.status_code == 200, rb.text
    case_b = rb.json()

    # Mark both cases as authorized so sub-resource endpoints are enabled.
    _db.cases.update_many(
        {"_id": {"$in": [ObjectId(case_a["id"]), ObjectId(case_b["id"])]}},
        {"$set": {"payment_status": "autorizada", "credits_limit": 1000}},
    )

    # Seed sub-records in A directly via DB (we only care about isolation enforcement)
    event_oid = ObjectId()
    _db.case_events.insert_one({
        "_id": event_oid, "case_id": case_a["id"], "title": "Evento A",
        "date": "2026-01-15", "kind": "plazo", "note": "", "source": "cliente", "done": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    event_id_a = str(event_oid)

    fact_oid = ObjectId()
    _db.case_facts.insert_one({
        "_id": fact_oid, "case_id": case_a["id"], "date": "2026-01-10",
        "text": "Hecho A relevante", "file": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    fact_id_a = str(fact_oid)

    ledger_oid = ObjectId()
    _db.case_ledger.insert_one({
        "_id": ledger_oid, "case_id": case_a["id"], "type": "cargo",
        "date": "2026-01-01", "amount": 100.0, "concept": "Deuda A", "file": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    ledger_id_a = str(ledger_oid)

    # Insert a fake message id for A directly (avoid spending AI credits)
    msg_oid = ObjectId()
    _db.case_messages.insert_one({
        "_id": msg_oid, "case_id": case_a["id"], "role": "assistant",
        "content": "respuesta A",
        "attachments": [{"filename": "secret_a.pdf", "stored_name": "secret_a_stored.pdf",
                         "mime_type": "application/pdf", "size": 10, "kind": "upload"}],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    message_id_a = str(msg_oid)

    yield {
        "case_a": case_a, "case_b": case_b,
        "event_id_a": event_id_a, "fact_id_a": fact_id_a,
        "ledger_id_a": ledger_id_a, "message_id_a": message_id_a,
        "stored_name_a": "secret_a_stored.pdf",
    }

    # cleanup
    try:
        session_a.delete(f"{API}/cases/{case_a['id']}", timeout=15)
    except Exception:
        pass
    try:
        session_b.delete(f"{API}/cases/{case_b['id']}", timeout=15)
    except Exception:
        pass
    _db.case_events.delete_many({"case_id": case_a["id"]})
    _db.case_facts.delete_many({"case_id": case_a["id"]})
    _db.case_ledger.delete_many({"case_id": case_a["id"]})
    _db.case_messages.delete_many({"case_id": case_a["id"]})


# -----------------------------
# Cross-access: B against A's case_id (should be 404)
# -----------------------------
CROSS_ENDPOINTS_GET = [
    "/cases/{cid}",
    "/cases/{cid}/file-index",
    "/cases/{cid}/documents",
    "/cases/{cid}/evidence",
    "/cases/{cid}/ledger",
    "/cases/{cid}/facts",
    "/cases/{cid}/checklist",
    "/cases/{cid}/events",
    "/payments/case-offer/{cid}",
]


@pytest.mark.parametrize("path", CROSS_ENDPOINTS_GET)
def test_b_cannot_get_a_case_endpoints(session_b, case_a_and_b, path):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.get(f"{API}{path.format(cid=cid)}", timeout=15)
    assert r.status_code in (403, 404), f"{path} -> {r.status_code} {r.text[:200]}"
    # No 'owner_email' leak
    try:
        body = r.json()
    except Exception:
        body = {}
    assert "owner_email" not in (body if isinstance(body, dict) else {})


def test_b_cannot_put_a_case(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.put(f"{API}/cases/{cid}", json={"title": "HACKED"}, timeout=15)
    assert r.status_code in (403, 404)
    # ensure title unchanged
    doc = _db.cases.find_one({"_id": ObjectId(cid)})
    assert doc["title"] == "TEST_Case_A_Isolation"


def test_b_cannot_delete_a_case(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.delete(f"{API}/cases/{cid}", timeout=15)
    assert r.status_code in (403, 404)
    assert _db.cases.find_one({"_id": ObjectId(cid)}) is not None


def test_b_cannot_chat_in_a_case(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/cases/{cid}/chat", data={"text": "hola"}, timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_upload_to_a_case(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(
        f"{API}/cases/{cid}/files",
        files={"file": ("x.txt", b"hello", "text/plain")},
        data={"batch_id": "testbatch"},
        timeout=15,
    )
    assert r.status_code in (403, 404)


def test_b_cannot_download_a_file(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.get(f"{API}/cases/{cid}/files/{case_a_and_b['stored_name_a']}", timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_export_pdf_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/cases/{cid}/export-pdf",
                       json={"message_id": case_a_and_b["message_id_a"]}, timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_generate_image_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/cases/{cid}/generate-image", json={"prompt": "logo"}, timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_final_report_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/cases/{cid}/final-report", timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_payment_manual_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/payments/manual", json={
        "item_type": "case", "item_id": cid, "amount": 10, "currency": "PEN",
        "method": "yape", "reference": "123",
        "billing": {"doc_type": "boleta", "full_name": "x y", "dni": "12345678", "email": "x@y.com"},
    }, timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_create_order_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/payments/create-order", json={
        "item_type": "case", "item_id": cid,
        "billing": {"doc_type": "boleta", "full_name": "x y", "dni": "12345678", "email": "x@y.com"},
    }, timeout=15)
    assert r.status_code in (403, 404)


def test_b_cannot_free_a(session_b, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_b.post(f"{API}/payments/free", json={"item_type": "case", "item_id": cid, "coupon": "X"}, timeout=15)
    assert r.status_code in (400, 403, 404)


# -----------------------------
# Cross-RESOURCE ids: B uses its own case_id but resource id of A
# -----------------------------
def test_b_cannot_delete_a_event_via_own_case(session_b, case_a_and_b):
    cid_b = case_a_and_b["case_b"]["id"]
    eid = case_a_and_b["event_id_a"]
    r = session_b.delete(f"{API}/cases/{cid_b}/events/{eid}", timeout=15)
    assert r.status_code in (403, 404)
    assert _db.case_events.find_one({"_id": ObjectId(eid)}) is not None


def test_b_cannot_delete_a_fact_via_own_case(session_b, case_a_and_b):
    cid_b = case_a_and_b["case_b"]["id"]
    fid = case_a_and_b["fact_id_a"]
    r = session_b.delete(f"{API}/cases/{cid_b}/facts/{fid}", timeout=15)
    assert r.status_code in (200, 403, 404)
    # the critical assertion: A's fact must still exist
    assert _db.case_facts.find_one({"_id": ObjectId(fid)}) is not None


def test_b_cannot_delete_a_ledger_via_own_case(session_b, case_a_and_b):
    cid_b = case_a_and_b["case_b"]["id"]
    lid = case_a_and_b["ledger_id_a"]
    r = session_b.delete(f"{API}/cases/{cid_b}/ledger/{lid}", timeout=15)
    assert r.status_code in (200, 403, 404)
    assert _db.case_ledger.find_one({"_id": ObjectId(lid)}) is not None


def test_b_cannot_verify_a_message_via_own_case(session_b, case_a_and_b):
    cid_b = case_a_and_b["case_b"]["id"]
    mid = case_a_and_b["message_id_a"]
    r = session_b.post(f"{API}/cases/{cid_b}/messages/{mid}/verify-citations", timeout=15)
    assert r.status_code in (400, 403, 404)


def test_b_cannot_download_a_stored_file_via_own_case(session_b, case_a_and_b):
    cid_b = case_a_and_b["case_b"]["id"]
    r = session_b.get(f"{API}/cases/{cid_b}/files/{case_a_and_b['stored_name_a']}", timeout=15)
    assert r.status_code in (400, 403, 404)


# -----------------------------
# Unauthenticated → 401
# -----------------------------
def test_unauth_case_endpoints(case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = requests.get(f"{API}/cases/{cid}", timeout=15)
    assert r.status_code == 401
    r2 = requests.get(f"{API}/cases", timeout=15)
    assert r2.status_code == 401
    r3 = requests.get(f"{API}/cases/clients", timeout=15)
    assert r3.status_code == 401


# -----------------------------
# Listing isolation
# -----------------------------
def test_list_cases_scoped_to_own_user(session_a, session_b, case_a_and_b):
    ra = session_a.get(f"{API}/cases", timeout=15).json()
    rb = session_b.get(f"{API}/cases", timeout=15).json()
    a_ids = {c["id"] for c in ra}
    b_ids = {c["id"] for c in rb}
    assert case_a_and_b["case_a"]["id"] in a_ids
    assert case_a_and_b["case_a"]["id"] not in b_ids
    assert case_a_and_b["case_b"]["id"] in b_ids
    assert case_a_and_b["case_b"]["id"] not in a_ids


def test_client_cannot_use_owner_id_param(session_b, case_a_and_b, user_b_id):
    # B tries to pass A's user_id as owner_id — must still receive only B's cases
    owner_id_a = _db.users.find_one({"email": A_EMAIL})["_id"]
    r = session_b.get(f"{API}/cases", params={"owner_id": str(owner_id_a)}, timeout=15).json()
    for c in r:
        assert c["id"] != case_a_and_b["case_a"]["id"]
        assert c.get("owner_email") in (None, B_EMAIL)


def test_search_clients_forbidden_for_client(session_b):
    r = session_b.get(f"{API}/cases/clients", timeout=15)
    assert r.status_code == 403


# -----------------------------
# Admin behaviour
# -----------------------------
def test_admin_list_only_own_cases(session_admin, case_a_and_b):
    r = session_admin.get(f"{API}/cases", timeout=15).json()
    for c in r:
        assert c["is_admin_case"] is True, f"Client case leaked: {c}"


def test_admin_list_with_owner_id_returns_only_that_user(session_admin, case_a_and_b):
    owner_id_a = str(_db.users.find_one({"email": A_EMAIL})["_id"])
    r = session_admin.get(f"{API}/cases", params={"owner_id": owner_id_a}, timeout=15).json()
    assert len(r) >= 1
    for c in r:
        # Every case returned should belong to A
        doc = _db.cases.find_one({"_id": ObjectId(c["id"])})
        assert doc["user_id"] == owner_id_a


def test_admin_can_open_client_case(session_admin, case_a_and_b):
    cid = case_a_and_b["case_a"]["id"]
    r = session_admin.get(f"{API}/cases/{cid}", timeout=15)
    assert r.status_code == 200
    assert r.json()["case"]["id"] == cid


def test_search_clients_basic(session_admin):
    r = session_admin.get(f"{API}/cases/clients", params={"q": "cliente.prueba"}, timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert any(c["email"] == A_EMAIL for c in data)
    for c in data:
        u = _db.users.find_one({"_id": ObjectId(c["id"])})
        assert u.get("role") != "admin"
        assert {"id", "name", "email", "case_count"}.issubset(c.keys())


def test_search_clients_empty_returns_recent(session_admin):
    r = session_admin.get(f"{API}/cases/clients", params={"q": ""}, timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) <= 20
    # All must be non-admin
    for c in data:
        u = _db.users.find_one({"_id": ObjectId(c["id"])})
        assert u.get("role") != "admin"


def test_search_clients_case_insensitive(session_admin):
    r1 = session_admin.get(f"{API}/cases/clients", params={"q": "CLIENTE.PRUEBA"}, timeout=15).json()
    assert any(c["email"] == A_EMAIL for c in r1)


def test_search_clients_regex_safe(session_admin):
    # Special regex chars must not throw or match everything
    for q in [".*", "(", "[a-z]"]:
        r = session_admin.get(f"{API}/cases/clients", params={"q": q}, timeout=15)
        assert r.status_code == 200, f"q={q} -> {r.status_code}"
        data = r.json()
        # ".*" should NOT return cliente.prueba (literal match on '.*' fails)
        assert not any(c["email"] == A_EMAIL for c in data), f"q={q} leaked all users"
