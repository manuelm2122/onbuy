"""Backend tests for the per-case document library (iter 63).

Covers: listing (docs+files), manual rename, trash/restore/purge,
isolation between agent view (/file-index, /documents, /evidence),
auto-purge after 30 days, annex resolution, and cross-user isolation.
"""
import asyncio
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests


def _read_frontend_env():
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("REACT_APP_BACKEND_URL missing")


BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", _read_frontend_env()).rstrip("/")
API = f"{BASE_URL}/api"
SAMPLE_DIR = Path("/app/backend/sample_files")

sys.path.insert(0, "/app/backend")

# One event loop shared by all async helpers so motor stays attached to it
_LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(_LOOP)


def run_async(coro):
    return _LOOP.run_until_complete(coro)


def _session(email: str, password: str):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text}"
    tok = s.cookies.get("access_token")
    assert tok
    s.headers.update({"Authorization": f"Bearer {tok}"})
    return s


@pytest.fixture(scope="module")
def admin():
    return _session("admin@onbuysolutions.com", "OnBuy2026!")


@pytest.fixture(scope="module")
def client_user():
    return _session("cliente.prueba@ejemplo.com", "Cliente2026!")


def _wait_files_ready(admin_s, cid, expected_files):
    for _ in range(30):
        lib = admin_s.get(f"{API}/cases/{cid}/library").json()
        files = [i for i in lib["items"] if i["type"] == "file"]
        if len(files) >= expected_files and all(i.get("status") != "pendiente" for i in files):
            return lib
        time.sleep(2)
    return admin_s.get(f"{API}/cases/{cid}/library").json()


@pytest.fixture(scope="module")
def case_id(admin):
    r = admin.post(f"{API}/cases", json={"title": "TEST_Biblioteca_backend"}, timeout=30)
    assert r.status_code in (200, 201), r.text
    cid = r.json()["id"]

    pdf_path = SAMPLE_DIR / "factura_jardineria_E001-0789.pdf"
    data = pdf_path.read_bytes()
    batch = uuid.uuid4().hex[:10]
    for fn in ("IMG_0001.pdf", "scan(2).pdf"):
        r = admin.post(
            f"{API}/cases/{cid}/files",
            data={"batch_id": batch},
            files={"file": (fn, data, "application/pdf")},
            timeout=60,
        )
        assert r.status_code == 200, f"upload {fn}: {r.text}"

    from core import db

    async def _insert():
        await db.case_messages.insert_one({
            "case_id": cid,
            "role": "assistant",
            "content": (
                "Aquí va.\n"
                "<<<DOCUMENTO: Doc 1>>>\nCarta notarial dirigida a Juan Pérez por deuda de S/ 5,000 de alquiler.\n<<<FIN_DOCUMENTO>>>\n"
                "y\n"
                "<<<DOCUMENTO: Recurso de apelación>>>\nApelo la resolución 5.\n<<<FIN_DOCUMENTO>>>"
            ),
            "attachments": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    run_async(_insert())
    _wait_files_ready(admin, cid, 2)

    yield cid

    admin.delete(f"{API}/cases/{cid}")


# ---------- Listing (independent) ----------
class TestListing:
    def test_library_lists_docs_and_files(self, admin, case_id):
        r = admin.get(f"{API}/cases/{case_id}/library")
        assert r.status_code == 200
        body = r.json()
        kinds = sorted([i["type"] for i in body["items"]])
        assert kinds.count("doc") == 2
        assert kinds.count("file") == 2
        assert body["trash_days"] == 30
        assert body["trash_count"] == 0
        for i in body["items"]:
            assert "key" in i and "name" in i and "created_at" in i
            assert i["key"].startswith(("d:", "f:"))


# ---------- Rename + Trash + Restore + Purge (ordered, same class) ----------
class TestLifecycle:
    renamed_title = "Carta notarial a Juan Pérez"

    def test_01_rename_doc_and_file(self, admin, case_id):
        items = admin.get(f"{API}/cases/{case_id}/library").json()["items"]
        doc = next(i for i in items if i["type"] == "doc" and i["name"] == "Doc 1")
        r = admin.put(f"{API}/cases/{case_id}/library/name",
                      json={"key": doc["key"], "name": self.renamed_title})
        assert r.status_code == 200
        assert r.json()["name"] == self.renamed_title
        docs = admin.get(f"{API}/cases/{case_id}/documents").json()
        assert any(d["title"] == self.renamed_title for d in docs)

        f = next(i for i in items if i["type"] == "file")
        r = admin.put(f"{API}/cases/{case_id}/library/name",
                      json={"key": f["key"], "name": "Factura Jardinería 789"})
        assert r.status_code == 200
        assert r.json()["name"].endswith(".pdf")

    def test_02_rename_too_short_rejected(self, admin, case_id):
        items = admin.get(f"{API}/cases/{case_id}/library").json()["items"]
        doc = next(i for i in items if i["type"] == "doc")
        r = admin.put(f"{API}/cases/{case_id}/library/name",
                      json={"key": doc["key"], "name": "ab"})
        assert r.status_code == 400

    def test_03_trash_and_agent_ignores(self, admin, case_id):
        items = admin.get(f"{API}/cases/{case_id}/library").json()["items"]
        doc = next(i for i in items if i["type"] == "doc" and i["name"] == self.renamed_title)
        f = next(i for i in items if i["type"] == "file")
        r = admin.post(f"{API}/cases/{case_id}/library/trash",
                       json={"keys": [doc["key"], f["key"]]})
        assert r.status_code == 200
        assert r.json()["count"] == 2

        lib = admin.get(f"{API}/cases/{case_id}/library").json()
        trash = admin.get(f"{API}/cases/{case_id}/library?trash=true").json()
        assert lib["trash_count"] == 2
        assert len(trash["items"]) == 2
        for t in trash["items"]:
            assert t["days_left"] == 30

        # Agent indexes exclude trashed items
        idx = admin.get(f"{API}/cases/{case_id}/file-index").json()
        assert all(it.get("stored_name") != f["stored_name"] for it in idx)
        docs = admin.get(f"{API}/cases/{case_id}/documents").json()
        assert all(d["title"] != self.renamed_title for d in docs)

    def test_04_purge_live_item_returns_404(self, admin, case_id):
        live = admin.get(f"{API}/cases/{case_id}/library").json()["items"]
        assert live
        r = admin.post(f"{API}/cases/{case_id}/library/purge",
                       json={"keys": [live[0]["key"]]})
        assert r.status_code == 404

    def test_05_restore_doc(self, admin, case_id):
        trash = admin.get(f"{API}/cases/{case_id}/library?trash=true").json()["items"]
        doc = next(i for i in trash if i["type"] == "doc")
        r = admin.post(f"{API}/cases/{case_id}/library/restore",
                       json={"keys": [doc["key"]]})
        assert r.status_code == 200
        assert r.json()["count"] == 1
        docs = admin.get(f"{API}/cases/{case_id}/documents").json()
        assert any(d["title"] == self.renamed_title for d in docs)

    def test_06_purge_file_hard_delete(self, admin, case_id):
        trash = admin.get(f"{API}/cases/{case_id}/library?trash=true").json()["items"]
        f = next(i for i in trash if i["type"] == "file")
        stored = f["stored_name"]
        r = admin.post(f"{API}/cases/{case_id}/library/purge", json={"keys": [f["key"]]})
        assert r.status_code == 200
        rr = admin.get(f"{API}/cases/{case_id}/files/{stored}")
        assert rr.status_code == 404
        # Also: attachment pulled from message history
        from core import db
        n = run_async(db.case_messages.count_documents(
            {"case_id": case_id, "attachments.stored_name": stored}))
        assert n == 0

    def test_07_auto_purge_after_30_days(self, admin, case_id):
        pdf_path = SAMPLE_DIR / "factura_jardineria_E001-0789.pdf"
        data = pdf_path.read_bytes()
        batch = uuid.uuid4().hex[:10]
        r = admin.post(
            f"{API}/cases/{case_id}/files",
            data={"batch_id": batch},
            files={"file": ("to_expire.pdf", data, "application/pdf")},
            timeout=60,
        )
        assert r.status_code == 200
        # Wait until the uploaded file appears in the library (ignore analysis status)
        stored = None
        for _ in range(45):
            lib = admin.get(f"{API}/cases/{case_id}/library").json()
            match = next((i for i in lib["items"]
                          if i["type"] == "file" and i["name"] == "to_expire.pdf"), None)
            if match:
                stored = match["stored_name"]
                break
            time.sleep(2)
        assert stored, f"uploaded file not visible: {[i['name'] for i in lib['items']]}"
        admin.post(f"{API}/cases/{case_id}/library/trash", json={"keys": [f"f:{stored}"]})

        import case_library
        from core import db

        async def _run():
            await db.case_files.update_one(
                {"case_id": case_id, "stored_name": stored},
                {"$set": {"deleted_at": (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()}},
            )
            return await case_library.purge_expired()

        n = run_async(_run())
        assert n >= 1
        rr = admin.get(f"{API}/cases/{case_id}/files/{stored}")
        assert rr.status_code == 404

    def test_08_resolve_annexes_marker_stripped(self, admin, case_id):
        import case_library
        import case_memory

        async def _run():
            index = await case_memory.files_index(case_id)
            lib = await case_library.listing(case_id)
            fname = next((i["name"] for i in lib if i["type"] == "file"), None)
            raw = (f"{fname or 'Comprobante'} | {self.renamed_title.lower()} | "
                   "FALTA: Copia de DNI | Algo raro | Nuevo escrito")
            answer = "<<<DOCUMENTO: Nuevo escrito>>>\nx\n<<<FIN_DOCUMENTO>>>"
            return await case_library.resolve_annexes(case_id, raw, index, answer)

        out = run_async(_run())
        types = [a["type"] for a in out]
        assert "missing" in types
        assert all("Nuevo escrito" not in a["name"] for a in out if a["type"] == "doc")
        # At least one of file / doc resolved from library
        assert any(a["type"] in ("file", "doc") for a in out)


# ---------- Cross-user isolation ----------
class TestIsolation:
    def test_client_cannot_access_admin_case_library(self, client_user, case_id):
        r = client_user.get(f"{API}/cases/{case_id}/library")
        assert r.status_code == 404

    def test_client_own_case_library_works(self, client_user):
        cases = client_user.get(f"{API}/cases").json()
        if not cases:
            pytest.skip("Cliente has no cases")
        own = cases[0]["id"]
        r = client_user.get(f"{API}/cases/{own}/library")
        assert r.status_code == 200
        assert "items" in r.json()
