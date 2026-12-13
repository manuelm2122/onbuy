"""ONE real image generation via proposal apply flow (critical new path).
Budget: 1 image out of the 3 allowed by the brief.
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
CASE_ID = "6afb9a5604adc342b31291a0"


@pytest.fixture(scope="module")
def mongo():
    cli = MongoClient(MONGO_URL)
    yield cli[DB_NAME]
    cli.close()


@pytest.fixture(scope="module")
def client_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"})
    assert r.status_code == 200
    return s


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"})
    assert r.status_code == 200
    return s


def test_apply_image_proposal_generates_and_charges(client_session, admin_session, mongo):
    from datetime import datetime, timezone
    # Ensure image_credits = 20 for exact-charge assertion
    admin_session.put(f"{BASE_URL}/api/admin/settings", json={"image_credits": 20})

    case = mongo.cases.find_one({"_id": ObjectId(CASE_ID)})
    orig_used = case.get("credits_used", 0)
    orig_limit = case.get("credits_limit", 0)
    assert orig_limit - orig_used >= 20, "case needs at least 20 credits free"
    orig_msg_count = mongo.case_messages.count_documents({"case_id": CASE_ID})

    doc = {
        "case_id": CASE_ID,
        "message_id": None,
        "kind": "imagen",
        "data": {"title": "TEST Línea de tiempo apply", "prompt": "Línea de tiempo horizontal simple con tres hitos: 05/01/2025 pago duplicado de S/ 950, 15/01/2025 retiro en cajero de S/ 3,000, 31/01/2025 cierre del estado de cuenta. Estilo profesional, español, letra legible."},
        "reason": "test",
        "status": "pendiente",
        "auto": False,
        "source": "chat",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    res = mongo.case_proposals.insert_one(doc)
    pid = str(res.inserted_id)
    try:
        r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/apply", timeout=120)
        assert r.status_code == 200, f"{r.status_code}: {r.text}"
        payload = r.json()
        # Find our proposal in the returned list
        match = next((i for i in payload["items"] if i["id"] == pid), None)
        assert match, "proposal missing after apply"
        assert match["status"] == "aplicada", f"status={match['status']}"

        # Credits charged exactly 20
        case2 = mongo.cases.find_one({"_id": ObjectId(CASE_ID)})
        charged = case2["credits_used"] - orig_used
        assert charged == 20, f"expected 20 charged, got {charged}"

        # New assistant message with image attachment
        new_msg_count = mongo.case_messages.count_documents({"case_id": CASE_ID})
        assert new_msg_count == orig_msg_count + 1, f"expected +1 msg, got {new_msg_count - orig_msg_count}"
        newest = list(mongo.case_messages.find({"case_id": CASE_ID}).sort("created_at", -1).limit(1))[0]
        assert newest["role"] == "assistant"
        att = (newest.get("attachments") or [])
        assert att and att[0]["mime_type"].startswith("image/")
        assert att[0]["kind"] == "generated"

        # undo on applied image => 400
        r = client_session.post(f"{BASE_URL}/api/cases/{CASE_ID}/proposals/{pid}/undo")
        assert r.status_code == 400
    finally:
        # Do NOT delete the applied record (it points to a real generated image).
        # Just make sure nothing pending remains.
        pass
