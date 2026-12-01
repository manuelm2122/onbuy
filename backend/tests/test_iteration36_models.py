"""Iteration 36: three-model selector (ai/memory/audit), credit guide recomputation.

Tests:
- Admin settings GET returns ai_model, memory_model, audit_model, ai_price_in_usd=3, out=15.
- PUT /admin/settings persists arbitrary memory_model and audit_model values; restoration works.
- Empty-string model falls back to default (via get_app_settings merge).
- Public /public/settings credit_guide numbers match expected formula for defaults 3/15 and alt 2/12.
"""
import os
import math
import pytest
import requests

def _load_frontend_url():
    if os.environ.get('REACT_APP_BACKEND_URL'):
        return os.environ['REACT_APP_BACKEND_URL']
    env_path = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', '.env')
    with open(env_path) as f:
        for line in f:
            if line.startswith('REACT_APP_BACKEND_URL='):
                return line.split('=', 1)[1].strip()
    raise RuntimeError('REACT_APP_BACKEND_URL not configured')


BASE_URL = _load_frontend_url().rstrip('/')
ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"


@pytest.fixture(scope="module")
def admin_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    # Cookie-based auth; session already carries cookies
    return s


def _get_admin_settings(admin_client):
    r = admin_client.get(f"{BASE_URL}/api/admin/settings", timeout=20)
    assert r.status_code == 200, r.text
    return r.json()


def _put_admin_settings(admin_client, payload):
    r = admin_client.put(f"{BASE_URL}/api/admin/settings", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module", autouse=True)
def _ensure_restore_after(admin_client):
    """Snapshot before; restore critical fields after module tests."""
    before = _get_admin_settings(admin_client)
    yield
    # Restore defaults requested by the review
    _put_admin_settings(admin_client, {
        "ai_model": before.get("ai_model") or "gemini-4-neon",
        "memory_model": before.get("memory_model") or "gemini-3.1-flash-lite",
        "audit_model": before.get("audit_model") or "gemini-4-carbon",
        "ai_price_in_usd": float(before.get("ai_price_in_usd") or 3),
        "ai_price_out_usd": float(before.get("ai_price_out_usd") or 15),
    })


# ---------- settings endpoint ----------

class TestAdminSettingsModels:
    def test_defaults_present(self, admin_client):
        s = _get_admin_settings(admin_client)
        assert s["ai_model"] == "gemini-4-neon"
        assert s["memory_model"] == "gemini-3.1-flash-lite"
        assert s["audit_model"] == "gemini-4-carbon"
        assert float(s["ai_price_in_usd"]) == 3.0
        assert float(s["ai_price_out_usd"]) == 15.0
        assert int(s["chat_credits"]) == 1200
        assert float(s["credit_usd"]) == 0.004

    def test_persist_custom_models(self, admin_client):
        _put_admin_settings(admin_client, {
            "memory_model": "gemini-2.5-flash",
            "audit_model": "gemini-3.1-pro-preview",
        })
        s = _get_admin_settings(admin_client)
        assert s["memory_model"] == "gemini-2.5-flash"
        assert s["audit_model"] == "gemini-3.1-pro-preview"

    def test_restore_defaults(self, admin_client):
        _put_admin_settings(admin_client, {
            "memory_model": "gemini-3.1-flash-lite",
            "audit_model": "gemini-4-carbon",
        })
        s = _get_admin_settings(admin_client)
        assert s["memory_model"] == "gemini-3.1-flash-lite"
        assert s["audit_model"] == "gemini-4-carbon"

    def test_empty_model_falls_back_to_default(self, admin_client):
        _put_admin_settings(admin_client, {"memory_model": ""})
        s = _get_admin_settings(admin_client)
        # Empty string is filtered by get_app_settings merge -> default
        assert s["memory_model"] == "gemini-3.1-flash-lite"


# ---------- public credit_guide ----------

def _public_guide():
    r = requests.get(f"{BASE_URL}/api/public/settings", timeout=20)
    assert r.status_code == 200, r.text
    return r.json()


class TestPublicCreditGuide:
    def test_guide_with_default_rates(self, admin_client):
        # ensure defaults
        _put_admin_settings(admin_client, {
            "ai_price_in_usd": 3.0, "ai_price_out_usd": 15.0,
        })
        data = _public_guide()
        assert data["chat_credits"] == 1200
        g = data["credit_guide"]
        assert g["read_tokens_per_credit"] == 1300
        assert g["credits_per_1k_written"] == 3.8
        assert g["examples"] == {"short": 4, "document": 12, "final_report": 19}

    def test_guide_with_alt_rates(self, admin_client):
        _put_admin_settings(admin_client, {
            "ai_price_in_usd": 2.0, "ai_price_out_usd": 12.0,
        })
        data = _public_guide()
        g = data["credit_guide"]
        assert g["read_tokens_per_credit"] == 2000
        assert g["examples"] == {"short": 3, "document": 9, "final_report": 14}
        # restore
        _put_admin_settings(admin_client, {
            "ai_price_in_usd": 3.0, "ai_price_out_usd": 15.0,
        })
