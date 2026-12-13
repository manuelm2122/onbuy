"""Backend tests for /api/admin/overview (iteration 59)"""
import os
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split("\n")[0].strip()
BASE_URL = BASE_URL.rstrip("/")

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}


def _login(creds):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, f"login failed {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin_session():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def client_session():
    return _login(CLIENT)


def test_overview_401_without_session():
    r = requests.get(f"{BASE_URL}/api/admin/overview", timeout=20)
    assert r.status_code == 401, f"expected 401, got {r.status_code}"


def test_overview_403_for_client(client_session):
    r = client_session.get(f"{BASE_URL}/api/admin/overview", timeout=20)
    assert r.status_code == 403, f"expected 403, got {r.status_code}"


def test_overview_structure(admin_session):
    r = admin_session.get(f"{BASE_URL}/api/admin/overview", timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    # sales
    assert "sales" in data and "month" in data["sales"] and "previous" in data["sales"]
    for k in ("month", "previous"):
        assert "total_usd" in data["sales"][k]
        assert "count" in data["sales"][k]
        assert isinstance(data["sales"][k]["total_usd"], (int, float))
        assert isinstance(data["sales"][k]["count"], int)
    # cases
    assert "cases" in data
    assert "active" in data["cases"] and "clients" in data["cases"]
    # audits
    assert "audits" in data
    assert "in_progress" in data["audits"] and "total" in data["audits"]
    # attention
    att = data["attention"]
    for k in ("payments_pending", "invoices_pending", "contacts_unread",
             "mail_unread", "complaints_overdue", "complaints_due_soon"):
        assert k in att and isinstance(att[k], int)
    # activity
    assert isinstance(data["activity"], list)
    assert len(data["activity"]) <= 10
    for item in data["activity"]:
        for k in ("type", "section", "at", "title", "detail"):
            assert k in item, f"missing {k} in activity item {item}"
    # descending by at
    ats = [i["at"] for i in data["activity"]]
    assert ats == sorted(ats, reverse=True)


def test_overview_sales_matches_payments(admin_session):
    ov = admin_session.get(f"{BASE_URL}/api/admin/overview", timeout=30).json()
    payments = admin_session.get(f"{BASE_URL}/api/admin/payments", timeout=30).json()
    # payments can be a list or dict
    items = payments if isinstance(payments, list) else payments.get("items") or payments.get("payments") or []
    from datetime import datetime, timezone, timedelta
    lima = timezone(timedelta(hours=-5))
    now = datetime.now(timezone.utc).astimezone(lima)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).isoformat()
    total = 0.0
    for p in items:
        if p.get("status") != "completed":
            continue
        when = p.get("captured_at") or p.get("created_at") or ""
        if when >= month_start:
            total += float(p.get("amount_usd") or 0)
    assert abs(total - ov["sales"]["month"]["total_usd"]) < 0.02, \
        f"sales mismatch: overview={ov['sales']['month']['total_usd']} payments={total}"


def test_overview_contacts_unread_matches(admin_session):
    ov = admin_session.get(f"{BASE_URL}/api/admin/overview", timeout=30).json()
    contacts = admin_session.get(f"{BASE_URL}/api/admin/contacts", timeout=30).json()
    items = contacts if isinstance(contacts, list) else contacts.get("items") or []
    unread = sum(1 for c in items if not c.get("read"))
    assert unread == ov["attention"]["contacts_unread"], \
        f"unread mismatch: overview={ov['attention']['contacts_unread']} contacts={unread}"
