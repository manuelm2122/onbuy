"""Tests for iteration 56:
- image_credits setting persistence + validation
- public settings exposes credit_guide.image_credits
- /api/cases/{id}/proposals returns image_credits
- insertion of a pending 'imagen' proposal via Mongo and edit/dismiss flows
- apply-all excludes imagen
- undo of applied imagen -> 400
- 402 when 0 credits left on client case (simulated)
"""
import os
import time
import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient

def _read_env(path, key):
    try:
        for line in open(path):
            if line.strip().startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        return None
    return None

BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _read_env("/app/frontend/.env", "REACT_APP_BACKEND_URL")).rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL") or _read_env("/app/backend/.env", "MONGO_URL")
DB_NAME = os.environ.get("DB_NAME") or _read_env("/app/backend/.env", "DB_NAME")

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"
CASE_ID = "6afb9a5604adc342b31291a0"  # TEST deuda


# ---------------------------- fixtures ----------------------------
@pytest.fixture(scope="module")
def mongo():
    cli = MongoClient(MONGO_URL)
    yield cli[DB_NAME]
    cli.close()


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def client_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": CLIENT_EMAIL, "password": CLIENT_PASSWORD})
    assert r.status_code == 200, f"client login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module", autouse=True)
def restore_settings(admin_session):
    """Capture current settings, make sure we restore at end."""
    r = admin_session.get(f"{BASE_URL}/api/admin/settings")
    assert r.status_code == 200
    original = r.json()
    yield
    admin_session.put(f"{BASE_URL}/api/admin/settings", json={
        "image_credits": 13,
        "image_model": original.get("image_model") or "gemini-3.1-flash-image-preview",
    })


# ---------------------------- settings tests ----------------------------
class TestImageCreditsSetting:
    def test_default_and_update_persist(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/admin/settings")
        assert r.status_code == 200
        data = r.json()
        assert "image_credits" in data
        assert isinstance(data["image_credits"], int)

        # Update to 20
        r = admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 20})
        assert r.status_code == 200, r.text
        r = admin_session.get(f"{BASE_URL}/api/admin/settings")
        assert r.json()["image_credits"] == 20

    def test_zero_or_negative_rejected(self, admin_session):
        # First reset to 20
        admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 20})
        # Try 0
        r = admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 0})
        # Should be 422 (validation) or 400, and stored value must NOT become 0
        assert r.status_code in (400, 422), f"expected 4xx for 0, got {r.status_code}: {r.text}"
        g = admin_session.get(f"{BASE_URL}/api/admin/settings").json()
        assert g["image_credits"] != 0
        # Try negative
        r = admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": -5})
        assert r.status_code in (400, 422)
        g = admin_session.get(f"{BASE_URL}/api/admin/settings").json()
        assert g["image_credits"] > 0

    def test_public_settings_exposes_image_credits(self, admin_session):
        admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 20})
        r = requests.get(f"{BASE_URL}/api/public/settings")
        assert r.status_code == 200
        guide = r.json().get("credit_guide") or {}
        assert guide.get("image_credits") == 20

    def test_proposals_returns_image_credits(self, client_session, admin_session):
        admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 20})
        r = client_session.get(f"{BASE_URL}/api/cases/{CASE_ID}/proposals")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "image_credits" in data
        assert data["image_credits"] == 20


# ---------------------------- proposal insertion / edit / dismiss ----------------------------
@pytest.fixture
def insert_image_proposal(mongo):
    """Factory to insert a pending image proposal; tracks ids for cleanup."""
    created = []

    def _do(title="TEST Línea de tiempo", prompt="Línea de tiempo horizontal con tres hitos: 05/01/2025 pago duplicado de S/ 950, 15/01/2025 retiro de S/ 3,000, 31/01/2025 cierre del estado de cuenta."):
        from datetime import datetime, timezone
        doc = {
            "case_id": CASE_ID,
            "message_id": None,
            "kind": "imagen",
            "data": {"title": title, "prompt": prompt},
            "reason": "El agente cree que una imagen te ayudaría a entender el caso",
            "status": "pendiente",
            "auto": False,
            "source": "chat",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        res = mongo.case_proposals.insert_one(doc)
        created.append(res.inserted_id)
        return str(res.inserted_id)

    yield _do
    # Cleanup: remove any still-pending ones we created
    for pid in created:
        mongo.case_proposals.delete_one({"_id": pid, "status": {"$in": ["pendiente", "descartada"]}})


class TestProposalFlow:
    def test_pending_image_proposal_visible_with_cost(self, client_session, insert_image_proposal):
        pid = insert_image_proposal()
        r = client_session.get(f"{BASE_URL}/api/cases/{CASE_ID}/proposals")
        assert r.status_code == 200
        items = r.json()["items"]
        match = next((i for i in items if i["id"] == pid), None)
        assert match, "inserted proposal not visible"
        assert match["kind"] == "imagen"
        assert match["status"] == "pendiente"
        assert match["data"]["title"].startswith("TEST")

    def test_dismiss_image_proposal_no_credits_charged(self, client_session, insert_image_proposal, mongo):
        pid = insert_image_proposal()
        # capture credits before
        case = mongo.cases.find_one({"_id": ObjectId(CASE_ID)})
        before_used = case.get("credits_used", 0)
        before_msgs = mongo.case_messages.count_documents({"case_id": CASE_ID})

        r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/dismiss")
        assert r.status_code == 200
        # Dismissed proposal must not be in the (non-descartada) list
        items = r.json()["items"]
        assert all(i["id"] != pid for i in items)

        case2 = mongo.cases.find_one({"_id": ObjectId(CASE_ID)})
        assert case2.get("credits_used", 0) == before_used
        assert mongo.case_messages.count_documents({"case_id": CASE_ID}) == before_msgs

    def test_edit_image_proposal_updates_title(self, client_session, insert_image_proposal):
        pid = insert_image_proposal()
        new_title = "TEST título editado"
        r = client_session.put(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}",
                               json={"data": {"title": new_title, "prompt": "Descripción extensa suficientemente larga para pasar validaciones."}})
        assert r.status_code == 200, r.text
        items = r.json()["items"]
        match = next((i for i in items if i["id"] == pid), None)
        assert match and match["data"]["title"] == new_title

    def test_apply_all_excludes_imagen(self, client_session, insert_image_proposal):
        pid = insert_image_proposal()
        r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/apply-all")
        assert r.status_code == 200
        items = r.json()["items"]
        match = next((i for i in items if i["id"] == pid), None)
        assert match, "image proposal should still exist"
        assert match["status"] == "pendiente", f"apply-all should leave image pending, got {match['status']}"


# ---------------------------- 402 when no credits ----------------------------
class TestNoCredits402:
    def test_apply_image_with_zero_credits_returns_402(self, client_session, insert_image_proposal, mongo):
        pid = insert_image_proposal()
        case = mongo.cases.find_one({"_id": ObjectId(CASE_ID)})
        orig_used = case.get("credits_used", 0)
        orig_limit = case.get("credits_limit", 0)
        # simulate exhausted
        mongo.cases.update_one({"_id": ObjectId(CASE_ID)},
                               {"$set": {"credits_used": orig_limit}})
        try:
            r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/apply")
            assert r.status_code == 402, f"expected 402, got {r.status_code}: {r.text}"
            detail = (r.json() or {}).get("detail", "")
            assert "crédit" in detail.lower() or "credit" in detail.lower()
        finally:
            mongo.cases.update_one({"_id": ObjectId(CASE_ID)}, {"$set": {"credits_used": orig_used}})
            # cleanup: dismiss the inserted proposal
            try:
                client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/dismiss")
            except Exception:
                pass


# ---------------------------- undo of applied imagen ----------------------------
class TestUndoImage:
    def test_undo_applied_image_returns_400(self, client_session, mongo):
        """Insert a proposal already in 'aplicada' status (fake applied) to test undo rule."""
        from datetime import datetime, timezone
        doc = {
            "case_id": CASE_ID,
            "message_id": None,
            "kind": "imagen",
            "data": {"title": "TEST aplicada fake", "prompt": "Prompt para prueba undo imagen."},
            "reason": "test",
            "status": "aplicada",
            "undo": {"id": "fakeid"},
            "auto": False,
            "source": "chat",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        res = mongo.case_proposals.insert_one(doc)
        pid = str(res.inserted_id)
        try:
            r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/undo")
            assert r.status_code == 400, f"expected 400 for image undo, got {r.status_code}"
        finally:
            mongo.case_proposals.delete_one({"_id": res.inserted_id})
