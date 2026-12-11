"""Backend tests for case agent proposals (consultoría)."""
import os
import time
from datetime import datetime, timezone

import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}
CLIENT = {"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}
CASE_DESALOJO = "6b1c8057a9a624932c9aefb2"
CASE_ALIMENTOS = "6b1c80ef39ca9d6320be77ca"


def _login(creds):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json=creds, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text[:200]}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLIENT)


# ---------- LIST + ACCESS CONTROL ----------
class TestListAccess:
    def test_list_returns_working_and_items(self, admin):
        r = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals")
        assert r.status_code == 200
        body = r.json()
        assert "working" in body and isinstance(body["working"], bool)
        assert isinstance(body["items"], list) and len(body["items"]) > 0
        p = body["items"][0]
        for k in ("id", "message_id", "kind", "data", "reason", "status", "auto", "file_name", "created_at"):
            assert k in p, f"missing field {k}"

    def test_cross_tenant_404(self, client_sess):
        # Normal client trying to read admin's case
        r = client_sess.get(f"{API}/cases/{CASE_DESALOJO}/proposals")
        assert r.status_code == 404

    def test_anon_401(self):
        r = requests.get(f"{API}/cases/{CASE_DESALOJO}/proposals", timeout=20)
        assert r.status_code == 401

    def test_descartada_not_listed(self, admin):
        # Pick a pending aviso and dismiss it, confirm it disappears
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        aviso = next((x for x in items if x["kind"] == "aviso" and x["status"] == "pendiente"), None)
        if not aviso:
            pytest.skip("no aviso pending")
        pid = aviso["id"]
        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/dismiss")
        assert r.status_code == 200
        after = {x["id"] for x in r.json()["items"]}
        assert pid not in after
        # Re-create aviso for other tests (optional)


# ---------- APPLY / UNDO ----------
def _ledger(sess, case_id):
    body = sess.get(f"{API}/cases/{case_id}/ledger").json()
    if isinstance(body, dict):
        return body.get("entries") or body.get("items") or []
    return body


def _find(items, kind, status="pendiente", **filters):
    for it in items:
        if it["kind"] == kind and it["status"] == status:
            if all(it["data"].get(k) == v for k, v in filters.items()):
                return it
    return None


class TestApplyUndo:
    def test_apply_pago_single_creates_ledger(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        pago = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente" and not x["data"].get("repeat_until")), None)
        assert pago, "need a pending non-repeating pago"
        pid = pago["id"]
        # ledger before
        before_items = _ledger(admin, CASE_DESALOJO)
        before_count = len(before_items)

        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/apply")
        assert r.status_code == 200, r.text
        new_status = _find(r.json()["items"], "pago", "aplicada", date=pago["data"]["date"])
        assert new_status, "pago no quedó aplicada"

        after_items = _ledger(admin, CASE_DESALOJO)
        assert len(after_items) == before_count + 1

        # Double apply 409
        r2 = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/apply")
        assert r2.status_code == 409

        # Undo
        r3 = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/undo")
        assert r3.status_code == 200
        undone = next(x for x in r3.json()["items"] if x["id"] == pid)
        assert undone["status"] == "deshecha"
        after2_items = _ledger(admin, CASE_DESALOJO)
        assert len(after2_items) == before_count

        # Undo pending-only check: apply fresh pago then try undo on pending → 409
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        another = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente"), None)
        if another:
            r4 = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{another['id']}/undo")
            assert r4.status_code == 409

    def test_apply_pago_repeat_creates_multiple(self, admin):
        items = admin.get(f"{API}/cases/{CASE_ALIMENTOS}/proposals").json()["items"]
        rep = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente" and x["data"].get("repeat_until")), None)
        assert rep, "need pending repeating pago in alimentos case"
        start = rep["data"]["date"][:7]
        until = rep["data"]["repeat_until"]
        months = (int(until[:4]) - int(start[:4])) * 12 + int(until[5:7]) - int(start[5:7]) + 1
        pid = rep["id"]

        before_items = _ledger(admin, CASE_ALIMENTOS)

        r = admin.post(f"{API}/cases/{CASE_ALIMENTOS}/proposals/{pid}/apply")
        assert r.status_code == 200, r.text

        after_items = _ledger(admin, CASE_ALIMENTOS)
        delta = len(after_items) - len(before_items)
        assert delta == months, f"esperaba {months} movimientos, agregó {delta}"

        # Undo removes all
        r2 = admin.post(f"{API}/cases/{CASE_ALIMENTOS}/proposals/{pid}/undo")
        assert r2.status_code == 200
        after2_items = _ledger(admin, CASE_ALIMENTOS)
        assert len(after2_items) == len(before_items)

    def test_apply_calculo_inserts_message(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        calc = next((x for x in items if x["kind"] == "calculo" and x["status"] == "pendiente"), None)
        assert calc
        pid = calc["id"]

        before = admin.get(f"{API}/cases/{CASE_DESALOJO}").json()
        before_msgs = before.get("messages", [])
        before_calc = sum(1 for m in before_msgs if m.get("kind") == "calculation")

        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/apply")
        assert r.status_code == 200, r.text

        after = admin.get(f"{API}/cases/{CASE_DESALOJO}").json()
        after_calc = sum(1 for m in after.get("messages", []) if m.get("kind") == "calculation")
        assert after_calc == before_calc + 1

        # Undo
        r2 = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/undo")
        assert r2.status_code == 200
        after2 = admin.get(f"{API}/cases/{CASE_DESALOJO}").json()
        after2_calc = sum(1 for m in after2.get("messages", []) if m.get("kind") == "calculation")
        assert after2_calc == before_calc

    def test_apply_checklist(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        chk = next((x for x in items if x["kind"] == "checklist" and x["status"] == "pendiente"), None)
        assert chk
        pid = chk["id"]
        tramite = chk["data"]["tramite"]
        done = chk["data"]["done"]

        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/apply")
        assert r.status_code == 200

        got = admin.get(f"{API}/cases/{CASE_DESALOJO}/checklist").json()
        assert got.get("tramite") == tramite
        done_texts = {i["text"] for i in got.get("items", []) if i["done"]}
        for d in done:
            assert d in done_texts

        # Undo
        r2 = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}/undo")
        assert r2.status_code == 200

    def test_apply_aviso_400(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        aviso = next((x for x in items if x["kind"] == "aviso" and x["status"] == "pendiente"), None)
        if not aviso:
            pytest.skip("no aviso pending (possibly dismissed earlier)")
        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/{aviso['id']}/apply")
        assert r.status_code == 400


# ---------- EDIT ----------
class TestEdit:
    def test_edit_pago_valid(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        pago = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente"), None)
        assert pago
        pid = pago["id"]
        orig_concept = pago["data"]["concept"]
        new_concept = orig_concept + " (editado)"
        r = admin.put(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}", json={"data": {"concept": new_concept}})
        assert r.status_code == 200
        updated = next(x for x in r.json()["items"] if x["id"] == pid)
        assert updated["data"]["concept"] == new_concept
        # revert
        admin.put(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}", json={"data": {"concept": orig_concept}})

    def test_edit_pago_invalid_amount(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        pago = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente"), None)
        assert pago
        pid = pago["id"]
        orig_amount = pago["data"]["amount"]
        r = admin.put(f"{API}/cases/{CASE_DESALOJO}/proposals/{pid}", json={"data": {"amount": 0}})
        assert r.status_code == 400
        # unchanged
        got = next(x for x in admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"] if x["id"] == pid)
        assert got["data"]["amount"] == orig_amount

    def test_edit_pago_invalid_date(self, admin):
        items = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()["items"]
        pago = next((x for x in items if x["kind"] == "pago" and x["status"] == "pendiente"), None)
        assert pago
        r = admin.put(f"{API}/cases/{CASE_DESALOJO}/proposals/{pago['id']}", json={"data": {"date": "not-a-date"}})
        assert r.status_code == 400

    def test_edit_calculo_incomplete_inputs(self, admin):
        items = admin.get(f"{API}/cases/{CASE_ALIMENTOS}/proposals").json()["items"]
        calc = next((x for x in items if x["kind"] == "calculo" and x["status"] == "pendiente"), None)
        if not calc:
            pytest.skip("no pending calculo")
        r = admin.put(f"{API}/cases/{CASE_ALIMENTOS}/proposals/{calc['id']}", json={"data": {"inputs": {"capital": 100}}})
        assert r.status_code == 400


# ---------- APPLY-ALL + ORGANIZE ----------
class TestBatch:
    def test_organize_returns_200(self, admin):
        r = admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/organize")
        assert r.status_code == 200
        body = r.json()
        assert "working" in body and "items" in body
        # wait a few seconds for working to flip back to False
        for _ in range(20):
            time.sleep(1)
            cur = admin.get(f"{API}/cases/{CASE_DESALOJO}/proposals").json()
            if not cur["working"]:
                break
        assert not cur["working"], "working no volvió a false"

    def test_organize_rate_limit(self, admin):
        # already 1 call used above; fire 6 more → one of them should 429
        statuses = []
        for _ in range(7):
            statuses.append(admin.post(f"{API}/cases/{CASE_DESALOJO}/proposals/organize").status_code)
        assert 429 in statuses, f"no se aplicó rate limit: {statuses}"
