"""Tests for 'Corregir imagen' endpoint, bundle PDF with images, and final report with images section."""
import os
import io
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") or "https://legal-audit-hub-4--1ip3uro9.preview.emergentagent.com"
CASE_ID = "6afb9a5604adc342b31291a0"  # TEST deuda (cliente.prueba)
ADMIN_CASE_ID = "6b119b6f121f9379809dd22d"  # admin owned (TEST Condominio Sol)


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login failed {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def client_sess():
    return _login("cliente.prueba@ejemplo.com", "Cliente2026!")


@pytest.fixture(scope="module")
def admin_sess():
    return _login("admin@onbuysolutions.com", "OnBuy2026!")


def _case_state(sess):
    r = sess.get(f"{BASE_URL}/api/cases/{CASE_ID}", timeout=30)
    assert r.status_code == 200, r.text
    payload = r.json()
    return payload.get("case", payload)


# --- CORREGIR IMAGEN API ---

def test_fix_image_base_not_found(client_sess):
    before = _case_state(client_sess)
    used_before = before.get("credits_used")
    r = client_sess.post(
        f"{BASE_URL}/api/cases/{CASE_ID}/generate-image",
        json={"prompt": "cambia color", "base": "noexiste.png"},
        timeout=30,
    )
    assert r.status_code == 503, r.text
    assert "ya no está" in r.json().get("detail", "") or "no está" in r.json().get("detail", "")
    after = _case_state(client_sess)
    assert after.get("credits_used") == used_before, "credits should not be charged on 503"


def test_fix_image_base_is_upload_rejected(client_sess):
    # pick an upload stored_name from case evidence
    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}/evidence", timeout=30)
    assert r.status_code == 200
    uploads = [f for f in r.json() if f.get("origin") != "Imagen generada por IA"]
    assert uploads, "need at least one non-generated file for test"
    upload_name = uploads[0]["stored_name"]

    before = _case_state(client_sess)
    used_before = before.get("credits_used")
    r = client_sess.post(
        f"{BASE_URL}/api/cases/{CASE_ID}/generate-image",
        json={"prompt": "cambia color", "base": upload_name},
        timeout=30,
    )
    assert r.status_code == 503, f"expected 503 for upload base, got {r.status_code}: {r.text}"
    after = _case_state(client_sess)
    assert after.get("credits_used") == used_before


def test_fix_image_other_client_case_returns_404(client_sess):
    # cliente tries to touch an admin-owned case
    r = client_sess.post(
        f"{BASE_URL}/api/cases/{ADMIN_CASE_ID}/generate-image",
        json={"prompt": "cambia color", "base": "whatever.png"},
        timeout=30,
    )
    assert r.status_code == 404, f"expected 404, got {r.status_code}: {r.text}"


# --- EVIDENCE lists generated images with the right origin ---

def test_evidence_lists_generated_images(client_sess):
    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}/evidence", timeout=30)
    assert r.status_code == 200
    gen = [f for f in r.json() if f.get("origin") == "Imagen generada por IA"]
    assert len(gen) >= 1, "case should have at least one generated image"


# --- BUNDLE PDF includes generated images ---

def test_bundle_pdf_with_images(client_sess):
    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}/evidence", timeout=30)
    assert r.status_code == 200
    gen = [f for f in r.json() if f.get("origin") == "Imagen generada por IA"]
    stored = [f["stored_name"] for f in gen]
    assert stored, "need generated images"

    r = client_sess.post(
        f"{BASE_URL}/api/cases/{CASE_ID}/bundle",
        json={"message_id": None, "doc_index": None, "include_facts": True, "include_ledger": False, "files": stored},
        timeout=120,
    )
    assert r.status_code == 200, r.text
    assert r.headers.get("content-type", "").startswith("application/pdf")
    assert len(r.content) > 5000
    # size should be reasonable (< 10MB for ~6 images)
    assert len(r.content) < 10 * 1024 * 1024


# --- FINAL REPORT with image section ---

def test_final_report_includes_images_section(client_sess):
    # Check if final report already exists on the case
    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}", timeout=30)
    assert r.status_code == 200
    case = r.json().get("case", {})
    fr = case.get("final_report") or {}
    stored = fr.get("stored_name")
    if not stored:
        # Generate once (budget-limited, takes 30-90s)
        r = client_sess.post(f"{BASE_URL}/api/cases/{CASE_ID}/final-report", timeout=180)
        assert r.status_code == 200, r.text
        fr = r.json()
        stored = fr.get("stored_name")
        assert stored

    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}/files/{stored}", timeout=60)
    assert r.status_code == 200
    pdf_bytes = r.content
    assert len(pdf_bytes) < 6 * 1024 * 1024, f"PDF too large: {len(pdf_bytes)} bytes"

    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(pdf_bytes))
    all_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    assert "IMÁGENES Y ESQUEMAS" in all_text.upper() or "IMAGENES Y ESQUEMAS" in all_text.upper(), \
        f"final report should include image section header; got text preview: {all_text[:500]}"

    # Count embedded images across pages
    embedded = 0
    for page in reader.pages:
        try:
            for _ in (page.images or []):
                embedded += 1
        except Exception:
            pass

    # evidence count of generated images
    r = client_sess.get(f"{BASE_URL}/api/cases/{CASE_ID}/evidence", timeout=30)
    assert r.status_code == 200
    gen_count = sum(1 for f in r.json() if f.get("origin") == "Imagen generada por IA")
    assert embedded >= gen_count, f"PDF should embed >= {gen_count} images; found {embedded}"
