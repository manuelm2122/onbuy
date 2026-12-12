"""Iteration 52 backend tests: expanded tasas calculator, rename, chunked upload, dictation."""
import io
import math
import os
import uuid
from pathlib import Path

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    BASE_URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split("\n")[0].strip()
API = f"{BASE_URL}/api"

ADMIN_EMAIL, ADMIN_PASSWORD = "admin@onbuysolutions.com", "OnBuy2026!"
CLIENT_EMAIL, CLIENT_PASSWORD = "cliente.prueba@ejemplo.com", "Cliente2026!"
EXISTING_CASE_ID = "6b1c97cd7883994dce2ef441"
CHUNK = 5 * 1024 * 1024


# ---------- fixtures ----------
@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def client_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": CLIENT_EMAIL, "password": CLIENT_PASSWORD})
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def created_case_ids():
    return []


@pytest.fixture(scope="module", autouse=True)
def cleanup(admin_session, created_case_ids):
    yield
    for cid in created_case_ids:
        if cid == EXISTING_CASE_ID:
            continue
        try:
            admin_session.delete(f"{API}/cases/{cid}")
        except Exception:
            pass


@pytest.fixture(scope="module")
def admin_case(admin_session, created_case_ids):
    r = admin_session.post(f"{API}/cases", json={
        "title": "TEST_iter52_backend",
        "description": "Pruebas de backend iteración 52",
        "case_type": "desalojo",
    })
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    created_case_ids.append(cid)
    return cid


# ---------- calculadora de tasas ----------
def _calc(session, case_id, inputs):
    r = session.post(f"{API}/cases/{case_id}/calculations", json={"type": "tasas", "inputs": inputs})
    return r


def _fetch_last_calc_content(session, case_id):
    r = session.get(f"{API}/cases/{case_id}")
    assert r.status_code == 200
    msgs = [m for m in r.json()["messages"] if m.get("kind") == "calculation"]
    assert msgs, "No calculation messages"
    return msgs[-1]["content"]


class TestTasas:
    def test_tramo_hasta_250_urp(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {"cuantia": 60000, "ofrecimiento_pruebas": True, "queja": True, "cedulas": 4})
        assert r.status_code == 200, r.text
        content = _fetch_last_calc_content(admin_session, admin_case)
        assert "S/ 82.50" in content
        assert "S/ 206.20" in content
        assert "S/ 22.80" in content
        assert "S/ 311.50" in content
        assert "Hasta 250 URP" in content

    def test_tramo_mas_de_4500_urp(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {
            "cuantia": 3000000, "casacion": True, "apelacion_sentencia": True,
            "medida_cautelar": True, "monto_cautelar": 500000,
        })
        assert r.status_code == 200, r.text
        content = _fetch_last_calc_content(admin_session, admin_case)
        assert "S/ 19,250.00" in content
        assert "S/ 4,950.00" in content
        assert "S/ 2,750.00" in content
        assert "S/ 26,950.00" in content
        assert "Más de 4,500 URP" in content

    def test_beneficio_laboral_50pct(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {"cuantia": 60000, "beneficio": "laboral", "apelacion_sentencia": True})
        assert r.status_code == 200, r.text
        content = _fetch_last_calc_content(admin_session, admin_case)
        assert "S/ 165.00" in content

    def test_beneficio_alimentos_exonerado(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {"cuantia": 9000, "beneficio": "alimentos", "ofrecimiento_pruebas": True, "cedulas": 2})
        assert r.status_code == 200, r.text
        content = _fetch_last_calc_content(admin_session, admin_case)
        assert "S/ 11.40" in content
        assert "Exonerado" in content

    def test_indeterminable_cautelar(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {"indeterminable": True, "medida_cautelar": True})
        assert r.status_code == 200, r.text
        content = _fetch_last_calc_content(admin_session, admin_case)
        assert "S/ 550.00" in content

    def test_sin_actos_ni_cedulas_400(self, admin_session, admin_case):
        r = _calc(admin_session, admin_case, {"cuantia": 60000})
        assert r.status_code == 400, r.text
        assert "acto procesal" in r.json().get("detail", "").lower() or "cédula" in r.json().get("detail", "").lower()


# ---------- renombrar archivos ----------
@pytest.fixture(scope="module")
def uploaded_small_file(admin_session, admin_case):
    """Upload a small file to admin_case via the regular upload endpoint; returns stored_name."""
    data = b"%PDF-1.4\n%fake pdf for rename test\n" + b"0" * 500
    r = admin_session.post(
        f"{API}/cases/{admin_case}/files",
        files={"file": ("renametest.pdf", data, "application/pdf")},
        data={"batch_id": f"rn-{uuid.uuid4().hex[:8]}"},
    )
    assert r.status_code in (200, 201), f"upload status={r.status_code} body={r.text[:200]}"
    # Fetch file-index
    idx = admin_session.get(f"{API}/cases/{admin_case}/file-index").json()
    pdfs = [f for f in idx if f["filename"].endswith(".pdf")]
    assert pdfs, "no pdf in index"
    return pdfs[-1]["stored_name"]


class TestRename:
    def test_rename_success(self, admin_session, admin_case, uploaded_small_file):
        r = admin_session.put(
            f"{API}/cases/{admin_case}/files/{uploaded_small_file}/name",
            json={"name": "Contrato arrendamiento renombrado"},
        )
        assert r.status_code == 200, r.text
        new_name = r.json()["filename"]
        assert new_name.endswith(".pdf")
        assert "renombrado" in new_name.lower()
        idx = admin_session.get(f"{API}/cases/{admin_case}/file-index").json()
        found = next((f for f in idx if f["stored_name"] == uploaded_small_file), None)
        assert found and found["filename"] == new_name

    def test_rename_too_short(self, admin_session, admin_case, uploaded_small_file):
        r = admin_session.put(
            f"{API}/cases/{admin_case}/files/{uploaded_small_file}/name",
            json={"name": "ab"},
        )
        assert r.status_code == 400

    def test_rename_nonexistent_404(self, admin_session, admin_case):
        r = admin_session.put(
            f"{API}/cases/{admin_case}/files/" + "0" * 32 + ".pdf/name",
            json={"name": "nombre valido"},
        )
        assert r.status_code == 404

    def test_rename_no_auth_401(self, admin_case, uploaded_small_file):
        r = requests.put(
            f"{API}/cases/{admin_case}/files/{uploaded_small_file}/name",
            json={"name": "nombre valido"},
        )
        assert r.status_code == 401

    def test_rename_cross_tenant(self, client_session, admin_case, uploaded_small_file):
        r = client_session.put(
            f"{API}/cases/{admin_case}/files/{uploaded_small_file}/name",
            json={"name": "nombre valido"},
        )
        assert r.status_code in (403, 404)


# ---------- subida por partes ----------
def _chunked_upload(session, case_id, name, content):
    size = len(content)
    upload_id = uuid.uuid4().hex
    total = math.ceil(size / CHUNK) or 1
    for i in range(total):
        piece = content[i * CHUNK:(i + 1) * CHUNK]
        r = session.post(
            f"{API}/cases/{case_id}/uploads/chunk",
            data={"upload_id": upload_id, "chunk_index": i, "total_size": size, "filename": name},
            files={"file": ("part", piece)},
        )
        assert r.status_code == 200, f"chunk {i}: {r.status_code} {r.text[:200]}"
    r = session.post(
        f"{API}/cases/{case_id}/uploads/complete",
        json={"upload_id": upload_id, "total_chunks": total, "filename": name, "batch_id": f"lote-{uuid.uuid4().hex[:8]}"},
    )
    return upload_id, r


class TestChunkedUpload:
    def test_upload_12mb_and_verify_bytes(self, admin_session, admin_case):
        content = os.urandom(12 * 1024 * 1024)
        _, r = _chunked_upload(admin_session, admin_case, "grabacion_test.mp3", content)
        assert r.status_code == 200, r.text
        att = r.json()
        assert att["size"] == len(content)
        idx = admin_session.get(f"{API}/cases/{admin_case}/file-index").json()
        found = next((f for f in idx if f["stored_name"] == att["stored_name"]), None)
        assert found and found["size"] == len(content)
        # Verify file bytes
        fr = admin_session.get(f"{API}/cases/{admin_case}/files/{att['stored_name']}")
        assert fr.status_code == 200
        assert fr.content == content

    def test_extension_not_allowed(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": 10, "filename": "malo.exe"},
            files={"file": ("p", b"xxxxxxxxxx")},
        )
        assert r.status_code == 400

    def test_invalid_upload_id(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": "not-hex", "chunk_index": 0, "total_size": 10, "filename": "x.pdf"},
            files={"file": ("p", b"xxxxxxxxxx")},
        )
        assert r.status_code == 400

    def test_complete_missing_parts(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/uploads/complete",
            json={"upload_id": uuid.uuid4().hex, "total_chunks": 2, "filename": "x.pdf", "batch_id": "lote-missing"},
        )
        assert r.status_code == 400

    def test_chunk_too_big(self, admin_session, admin_case):
        big = b"0" * (8 * 1024 * 1024 + 1024)
        r = admin_session.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": len(big), "filename": "x.pdf"},
            files={"file": ("p", big)},
        )
        assert r.status_code == 400

    def test_no_auth_401(self, admin_case):
        r = requests.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": 100, "filename": "x.pdf"},
            files={"file": ("p", b"xxxxxxxxxx")},
        )
        assert r.status_code == 401

    def test_cross_tenant_403_or_404(self, client_session, admin_case):
        r = client_session.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": 100, "filename": "x.pdf"},
            files={"file": ("p", b"xxxxxxxxxx")},
        )
        assert r.status_code in (403, 404)

    def test_total_size_exceeds_500mb(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/uploads/chunk",
            data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": 501 * 1024 * 1024, "filename": "x.pdf"},
            files={"file": ("p", b"xxxxxxxxxx")},
        )
        assert r.status_code == 400


# ---------- dictado ----------
class TestDictation:
    def test_dictation_webm_ok(self, admin_session, admin_case):
        if not Path("/tmp/dict.webm").exists():
            pytest.skip("/tmp/dict.webm no existe")
        with open("/tmp/dict.webm", "rb") as fh:
            r = admin_session.post(
                f"{API}/cases/{admin_case}/dictation",
                files={"file": ("dictado.webm", fh.read(), "audio/webm")},
            )
        assert r.status_code == 200, r.text
        txt = r.json().get("text", "")
        assert txt and len(txt) > 3

    def test_dictation_empty_400(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/dictation",
            files={"file": ("empty.webm", b"", "audio/webm")},
        )
        assert r.status_code == 400

    def test_dictation_garbage_400(self, admin_session, admin_case):
        r = admin_session.post(
            f"{API}/cases/{admin_case}/dictation",
            files={"file": ("junk.webm", b"this is not audio at all " * 50, "audio/webm")},
        )
        assert r.status_code == 400


# ---------- humo transcripción archivo pesado ----------
class TestTranscribeSmoke:
    def test_existing_case_has_heavy_files(self, admin_session):
        r = admin_session.get(f"{API}/cases/{EXISTING_CASE_ID}/file-index")
        if r.status_code == 404:
            pytest.skip("Caso de prueba no existe")
        assert r.status_code == 200
        idx = r.json()
        has_wav = any((f.get("size") or 0) > 20 * 1024 * 1024 and f["filename"].lower().endswith(".wav") for f in idx)
        has_pdf = any((f.get("size") or 0) > 20 * 1024 * 1024 and f["filename"].lower().endswith(".pdf") for f in idx)
        assert has_wav or has_pdf, f"No heavy files found in case: {[(f['filename'], f.get('size')) for f in idx]}"
