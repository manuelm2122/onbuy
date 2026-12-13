"""Backend tests for the new image_model setting + generate-image endpoint.

Focus:
- admin GET/PUT /api/admin/settings for image_model persistence (string + empty -> default).
- unrelated model fields (ai_model/memory_model/audit_model) unchanged on partial save.
- /api/cases/{id}/generate-image with an invalid model returns 503 JSON with readable detail.
- client cannot access admin settings (401/403).
- cleanup: leave image_model = gemini-3.1-flash-image-preview, do not touch llm_provider/keys.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"
DEFAULT_IMAGE_MODEL = "gemini-3.1-flash-image-preview"
TEST_CASE_ID = "6afb9a5604adc342b31291a0"  # TEST deuda


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login {email} -> {r.status_code}: {r.text[:200]}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLIENT_EMAIL, CLIENT_PASSWORD)


@pytest.fixture(scope="module", autouse=True)
def restore_image_model(admin):
    """Always restore image_model to the default after this module runs."""
    yield
    r = admin.put(
        f"{BASE_URL}/api/admin/settings",
        json={"image_model": DEFAULT_IMAGE_MODEL},
        timeout=30,
    )
    assert r.status_code == 200, f"restore failed: {r.status_code} {r.text[:200]}"
    g = admin.get(f"{BASE_URL}/api/admin/settings", timeout=30)
    assert g.json().get("image_model") == DEFAULT_IMAGE_MODEL


def test_get_settings_returns_image_model(admin):
    r = admin.get(f"{BASE_URL}/api/admin/settings", timeout=30)
    assert r.status_code == 200
    data = r.json()
    assert "image_model" in data
    assert isinstance(data["image_model"], str) and data["image_model"]


def test_put_image_model_persists_and_other_models_unchanged(admin):
    g0 = admin.get(f"{BASE_URL}/api/admin/settings", timeout=30).json()
    before = {k: g0.get(k) for k in ("ai_model", "memory_model", "audit_model")}

    new_val = "gemini-3-pro-image-preview"
    r = admin.put(f"{BASE_URL}/api/admin/settings", json={"image_model": new_val}, timeout=30)
    assert r.status_code == 200

    g1 = admin.get(f"{BASE_URL}/api/admin/settings", timeout=30).json()
    assert g1["image_model"] == new_val
    for k, v in before.items():
        assert g1.get(k) == v, f"{k} changed: {v!r} -> {g1.get(k)!r}"


def test_empty_image_model_falls_back_to_default(admin):
    r = admin.put(f"{BASE_URL}/api/admin/settings", json={"image_model": ""}, timeout=30)
    assert r.status_code == 200
    g = admin.get(f"{BASE_URL}/api/admin/settings", timeout=30).json()
    assert g["image_model"] == DEFAULT_IMAGE_MODEL


def test_invalid_image_model_returns_503_json(admin):
    # Set a model that definitely does not exist
    r = admin.put(
        f"{BASE_URL}/api/admin/settings",
        json={"image_model": "modelo-que-no-existe"},
        timeout=30,
    )
    assert r.status_code == 200
    try:
        r2 = admin.post(
            f"{BASE_URL}/api/cases/{TEST_CASE_ID}/generate-image",
            json={"prompt": "diagrama TEST (modelo invalido) - no cobrar"},
            timeout=120,
        )
        assert r2.status_code == 503, f"expected 503, got {r2.status_code}: {r2.text[:300]}"
        assert "application/json" in r2.headers.get("content-type", ""), r2.headers
        body = r2.json()
        assert "detail" in body
        detail = body["detail"]
        assert isinstance(detail, str) and len(detail) > 0
        # Admin detail should include the offending model name
        assert "modelo-que-no-existe" in detail, detail
        # Must not be a cloudflare HTML page
        assert "<html" not in detail.lower()
        assert "bad gateway" not in detail.lower()
    finally:
        admin.put(
            f"{BASE_URL}/api/admin/settings",
            json={"image_model": DEFAULT_IMAGE_MODEL},
            timeout=30,
        )


def test_client_cannot_read_or_write_admin_settings(client_sess):
    r = client_sess.get(f"{BASE_URL}/api/admin/settings", timeout=30)
    assert r.status_code in (401, 403), r.status_code
    r2 = client_sess.put(
        f"{BASE_URL}/api/admin/settings",
        json={"image_model": "gemini-3.1-flash-image-preview"},
        timeout=30,
    )
    assert r2.status_code in (401, 403), r2.status_code
