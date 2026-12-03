"""Billing + comprobante flow (manual + PayPal validation + admin invoice-issued)."""
import os
import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}

VALID_BILLING_BOLETA = {
    "full_name": "Ana Perez",
    "dni": "12345678",
    "email": "ana@example.com",
    "doc_type": "boleta",
}
VALID_BILLING_FACTURA = {
    "full_name": "Ana Perez",
    "dni": "12345678",
    "email": "ana@example.com",
    "doc_type": "factura",
    "ruc": "20123456789",
    "business_name": "Empresa Prueba SAC",
}


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, f"login failed {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin_session():
    return _login(**ADMIN)


@pytest.fixture(scope="module")
def client_session():
    return _login(**CLIENT)


@pytest.fixture
def test_case(client_session):
    """Create a case; teardown deletes it."""
    r = client_session.post(f"{API}/cases", json={"title": "TEST_Billing Case"})
    assert r.status_code in (200, 201), r.text
    case_id = r.json()["id"]
    yield case_id
    try:
        client_session.delete(f"{API}/cases/{case_id}")
    except Exception:
        pass


# ---------- Manual payment: billing validation ----------

class TestManualPaymentBillingValidation:
    def test_missing_billing_422(self, client_session, test_case):
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN"})
        assert r.status_code == 422

    def test_dni_not_8_digits(self, client_session, test_case):
        b = {**VALID_BILLING_BOLETA, "dni": "12345"}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 422

    def test_invalid_email(self, client_session, test_case):
        b = {**VALID_BILLING_BOLETA, "email": "not-an-email"}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 422

    def test_bad_doc_type(self, client_session, test_case):
        b = {**VALID_BILLING_BOLETA, "doc_type": "nota"}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 422

    def test_factura_requires_ruc(self, client_session, test_case):
        b = {**VALID_BILLING_FACTURA, "ruc": "123"}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 422

    def test_factura_requires_business_name(self, client_session, test_case):
        b = {**VALID_BILLING_FACTURA, "business_name": ""}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 422

    def test_boleta_nulls_ruc_business(self, client_session, test_case):
        """With boleta, even if sent, ruc and business_name saved as None."""
        b = {**VALID_BILLING_BOLETA, "ruc": "20123456789", "business_name": "Should be null"}
        r = client_session.post(f"{API}/payments/manual", json={"item_id": test_case, "currency": "PEN", "billing": b})
        assert r.status_code == 200, r.text
        # Verify via case-offer that pending_manual.billing has ruc/business_name null
        off = client_session.get(f"{API}/payments/case-offer/{test_case}")
        assert off.status_code == 200
        pm = off.json()["pending_manual"]
        assert pm is not None
        assert pm["billing"]["ruc"] is None
        assert pm["billing"]["business_name"] is None

    def test_valid_manual_creates_pending_with_billing(self, client_session, test_case):
        r = client_session.post(f"{API}/payments/manual",
                                json={"item_id": test_case, "currency": "PEN", "billing": VALID_BILLING_FACTURA})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["reference"].startswith("MAN-")
        off = client_session.get(f"{API}/payments/case-offer/{test_case}").json()
        assert off["pending_manual"]["billing"]["doc_type"] == "factura"
        assert off["pending_manual"]["billing"]["ruc"] == "20123456789"
        # Prefill returns last saved billing
        assert off["billing"]["doc_type"] == "factura"
        assert off["billing"]["ruc"] == "20123456789"


# ---------- Create order (PayPal) validation ----------

class TestCreateOrderBilling:
    def test_create_order_missing_billing_422(self, client_session, test_case):
        r = client_session.post(f"{API}/payments/create-order",
                                json={"item_type": "case", "item_id": test_case})
        assert r.status_code == 422

    def test_create_order_invalid_billing_422(self, client_session, test_case):
        b = {**VALID_BILLING_BOLETA, "dni": "abc"}
        r = client_session.post(f"{API}/payments/create-order",
                                json={"item_type": "case", "item_id": test_case, "billing": b})
        assert r.status_code == 422


# ---------- Admin endpoints ----------

class TestAdminInvoiceEndpoints:
    def test_pending_count_unauthenticated(self):
        r = requests.get(f"{API}/admin/invoices/pending-count")
        assert r.status_code == 401

    def test_pending_count_client_forbidden(self, client_session):
        r = client_session.get(f"{API}/admin/invoices/pending-count")
        assert r.status_code == 403

    def test_pending_count_admin_ok(self, admin_session):
        r = admin_session.get(f"{API}/admin/invoices/pending-count")
        assert r.status_code == 200
        assert "count" in r.json()
        assert isinstance(r.json()["count"], int)

    def test_invoice_issued_unauth(self):
        r = requests.post(f"{API}/admin/payments/507f1f77bcf86cd799439011/invoice-issued")
        assert r.status_code == 401

    def test_invoice_issued_client_forbidden(self, client_session):
        r = client_session.post(f"{API}/admin/payments/507f1f77bcf86cd799439011/invoice-issued")
        assert r.status_code == 403

    def test_full_flow_approve_and_mark_issued(self, client_session, admin_session, test_case):
        # Client creates manual payment
        r = client_session.post(f"{API}/payments/manual",
                                json={"item_id": test_case, "currency": "PEN", "billing": VALID_BILLING_BOLETA})
        assert r.status_code == 200, r.text

        # Admin lists payments to find the id
        pays = admin_session.get(f"{API}/admin/payments").json()
        # Find by order_id MAN-* and item_id
        target = next((p for p in pays if p.get("item_id") == test_case and p.get("status") == "pending_manual"), None)
        assert target, "pending manual payment not found in admin list"
        pay_id = target["id"]
        assert target.get("billing", {}).get("full_name") == VALID_BILLING_BOLETA["full_name"]

        # Approve
        r = admin_session.post(f"{API}/payments/manual/{pay_id}/approve")
        assert r.status_code == 200, r.text

        # Pending count >=1
        count_before = admin_session.get(f"{API}/admin/invoices/pending-count").json()["count"]
        assert count_before >= 1

        # Admin users list shows pending invoice
        users = admin_session.get(f"{API}/admin/users").json()
        u = next((u for u in users if u["email"] == CLIENT["email"]), None)
        assert u is not None
        assert u.get("billing", {}).get("full_name") == VALID_BILLING_BOLETA["full_name"]
        inv_ids = [inv["id"] for inv in u.get("pending_invoices", [])]
        assert pay_id in inv_ids, f"payment {pay_id} not in user's pending invoices"

        # Mark issued
        r = admin_session.post(f"{API}/admin/payments/{pay_id}/invoice-issued")
        assert r.status_code == 200
        # Second time returns 404
        r = admin_session.post(f"{API}/admin/payments/{pay_id}/invoice-issued")
        assert r.status_code == 404

        # Count dropped by 1
        count_after = admin_session.get(f"{API}/admin/invoices/pending-count").json()["count"]
        assert count_after == count_before - 1
