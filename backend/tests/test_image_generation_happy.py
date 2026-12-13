"""Happy-path image generation (uses REAL AI credits - limit 2 images).

- admin generates an image on an admin-visible case: 200, attachment with mime image/*.
- client generates an image on TEST deuda: 200, credits decremented in response usage.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"
TEST_CASE_ID = "6afb9a5604adc342b31291a0"  # TEST deuda (client owns it per brief)


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLIENT_EMAIL, CLIENT_PASSWORD)


def test_admin_generate_image_happy_path(admin):
    r = admin.post(
        f"{BASE_URL}/api/cases/{TEST_CASE_ID}/generate-image",
        json={"prompt": "esquema simple de flujo de pagos empresa proveedores importacion"},
        timeout=120,
    )
    assert r.status_code == 200, f"{r.status_code}: {r.text[:300]}"
    data = r.json()
    assert data.get("role") == "assistant"
    atts = data.get("attachments") or []
    assert atts, "no attachment returned"
    a = atts[0]
    assert (a.get("mime_type") or "").startswith("image/"), a
    assert a.get("kind") == "generated"


def test_client_generate_image_charges_credits(client_sess):
    r = client_sess.post(
        f"{BASE_URL}/api/cases/{TEST_CASE_ID}/generate-image",
        json={"prompt": "diagrama simple en blanco de prueba (TEST)"},
        timeout=120,
    )
    assert r.status_code == 200, f"{r.status_code}: {r.text[:300]}"
    data = r.json()
    assert data.get("role") == "assistant"
    usage = data.get("usage") or {}
    # usage.credits should be a positive number (credits consumed)
    credits = usage.get("credits")
    assert credits is not None, f"no credits in usage: {usage}"
    assert isinstance(credits, (int, float)) and credits > 0, f"credits not positive: {credits}"
    atts = data.get("attachments") or []
    assert atts and (atts[0].get("mime_type") or "").startswith("image/")
