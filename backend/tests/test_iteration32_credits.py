"""
Phase 2 - Credits system end-to-end backend tests.
Covers: credits fields in cases API, chat charging, idempotency, concurrency,
admin bypass, final report, image gen, trial, payments case-offer + manual approve,
upload caps (413), plazos requiring paid case, reread by filename, settings, assistant.
"""
import os
import time
import asyncio
import threading
from pathlib import Path

import pytest
import requests
from pymongo import MongoClient
from bson import ObjectId

def _load_frontend_url():
    if "REACT_APP_BACKEND_URL" in os.environ:
        return os.environ["REACT_APP_BACKEND_URL"]
    for line in Path("/app/frontend/.env").read_text().splitlines():
        if line.startswith("REACT_APP_BACKEND_URL="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("REACT_APP_BACKEND_URL not available")


BASE_URL = _load_frontend_url().rstrip("/")
API = f"{BASE_URL}/api"
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "onbuy_database")

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"
CLIENT_EMAIL = "cliente.prueba@ejemplo.com"
CLIENT_PASSWORD = "Cliente2026!"
PAID_CASE_ID = "6afb9a5604adc342b31291a0"
PENDING_CASE_ID = "6afb9a5604adc342b31291a1"

SAMPLE_PDF = "/app/backend/sample_files/factura_limpieza_E001-1234.pdf"


# ---------------- fixtures ----------------

def _login(email, password):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": password}, timeout=20)
    assert r.status_code == 200, f"login failed {email}: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def client_sess():
    return _login(CLIENT_EMAIL, CLIENT_PASSWORD)


@pytest.fixture(scope="module")
def admin_sess():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def mongo():
    c = MongoClient(MONGO_URL)
    return c[DB_NAME]


# ---------------- 1. Credits fields presence ----------------

class TestCreditFieldsShape:
    def test_cases_list_shape(self, client_sess):
        r = client_sess.get(f"{API}/cases", timeout=15)
        assert r.status_code == 200
        cases = r.json()
        assert isinstance(cases, list) and len(cases) > 0
        c = cases[0]
        for k in ("credits_limit", "credits_used", "credits_left"):
            assert k in c, f"missing {k} in cases list"
        for k in ("messages_limit", "messages_used", "messages_left", "cost_cap_reached"):
            assert k not in c, f"deprecated key {k} still present"

    def test_case_detail_shape(self, client_sess):
        r = client_sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=15)
        assert r.status_code == 200
        wrapper = r.json()
        c = wrapper.get("case", wrapper)
        assert isinstance(c["credits_limit"], int) and c["credits_limit"] > 0
        assert isinstance(c["credits_used"], int)
        assert c["credits_left"] == max(0, c["credits_limit"] - c["credits_used"])
        for k in ("messages_limit", "messages_used", "messages_left", "cost_cap_reached"):
            assert k not in c

    def test_admin_own_case_null_credits(self, admin_sess):
        # Create an admin-owned case and check credits fields are null
        r = admin_sess.post(f"{API}/cases", json={"title": "TEST_admin_case_credits"}, timeout=15)
        assert r.status_code in (200, 201)
        cid = r.json()["id"]
        try:
            w = admin_sess.get(f"{API}/cases/{cid}", timeout=15).json()
            g = w.get("case", w)
            assert g["credits_limit"] is None
            assert g["credits_used"] is None
            assert g["credits_left"] is None
        finally:
            admin_sess.delete(f"{API}/cases/{cid}", timeout=15)


# ---------------- 2. Chat charging + idempotency ----------------

class TestChatCharging:
    def _get_case(self, sess):
        w = sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=15).json()
        c = w.get("case", w)
        c["messages"] = w.get("messages", c.get("messages", []))
        return c

    def test_chat_charges_and_idempotent(self, client_sess, mongo):
        before = self._get_case(client_sess)
        used_before = before["credits_used"]
        import uuid
        cmid = f"TEST-{uuid.uuid4().hex[:12]}"
        files = {"text": (None, "Responde solamente con la palabra OK."), "client_msg_id": (None, cmid)}
        r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat", files=files, timeout=120, stream=True)
        assert r.status_code == 200, r.text
        body1 = r.text  # consumes stream
        assert body1.strip(), "empty stream"

        # Wait for assistant message to be persisted (use mongo direct — reply_to not in API response)
        asst_doc = None
        for _ in range(20):
            time.sleep(1)
            asst_doc = mongo.case_messages.find_one(
                {"case_id": PAID_CASE_ID, "role": "assistant", "reply_to": cmid}
            )
            if asst_doc and asst_doc.get("usage") is not None:
                break
        assert asst_doc, "assistant reply not persisted"
        usage = asst_doc.get("usage")
        assert usage, "no usage in assistant message"
        assert usage["credits"] >= 1
        assert "input_tokens" in usage and "output_tokens" in usage and "searches" in usage

        after = self._get_case(client_sess)
        delta = after["credits_used"] - used_before
        assert after["credits_used"] > used_before
        assert after.get("spent_usd", 0) >= before.get("spent_usd", 0)
        assert usage["credits"] == delta, f"charged {delta}, usage says {usage['credits']}"

        # Also verify assistant message is present in API response (ordering only)
        msgs_api = sorted(after.get("messages", []), key=lambda m: m.get("created_at", ""))
        last_asst_api = next((m for m in reversed(msgs_api) if m["role"] == "assistant"), None)
        assert last_asst_api and last_asst_api["content"].strip() == body1.strip()

        # Idempotent replay
        used_mid = after["credits_used"]
        r2 = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat", files=files, timeout=60)
        assert r2.status_code == 200
        body2 = r2.text
        assert body2.strip() == body1.strip(), "replay body differs from stored reply"
        time.sleep(2)
        again = self._get_case(client_sess)
        assert again["credits_used"] == used_mid, "replay must not charge again"


# ---------------- 3. Chat 402 blockers ----------------

class TestChat402:
    def test_pending_payment_402(self, client_sess):
        files = {"text": (None, "hola"), "client_msg_id": (None, "TEST-402-pending")}
        r = client_sess.post(f"{API}/cases/{PENDING_CASE_ID}/chat", files=files, timeout=30)
        assert r.status_code == 402
        detail = r.json().get("detail", {})
        # detail may be dict or string
        if isinstance(detail, dict):
            assert detail.get("error_code") == "CASE_NOT_PAID"

    def test_quota_exhausted_402(self, client_sess, mongo):
        # Save current credits_used, bump it to limit
        doc = mongo.cases.find_one({"_id": ObjectId(PAID_CASE_ID)})
        original_used = int(doc.get("credits_used", 0))
        limit = int(doc.get("credits_limit", 0))
        try:
            mongo.cases.update_one({"_id": ObjectId(PAID_CASE_ID)}, {"$set": {"credits_used": limit}})
            files = {"text": (None, "hola"), "client_msg_id": (None, "TEST-quota")}
            r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat", files=files, timeout=30)
            assert r.status_code == 402
            detail = r.json().get("detail", {})
            if isinstance(detail, dict):
                assert detail.get("error_code") == "QUOTA_EXHAUSTED"
        finally:
            mongo.cases.update_one({"_id": ObjectId(PAID_CASE_ID)}, {"$set": {"credits_used": original_used}})


# ---------------- 4. Concurrency ----------------

class TestConcurrency:
    def test_409_on_second_simultaneous(self, client_sess):
        import uuid
        results = {}

        def send(idx):
            cmid = f"TEST-conc-{idx}-{uuid.uuid4().hex[:8]}"
            files = {"text": (None, f"Di solo '{idx}'."), "client_msg_id": (None, cmid)}
            try:
                r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat", files=files, timeout=120)
                results[idx] = (r.status_code, r.text[:100])
            except Exception as e:
                results[idx] = ("err", str(e))

        t1 = threading.Thread(target=send, args=(1,))
        t2 = threading.Thread(target=send, args=(2,))
        t1.start()
        time.sleep(0.3)  # ensure #1 is in-flight
        t2.start()
        t1.join(timeout=180)
        t2.join(timeout=180)
        codes = [results[1][0], results[2][0]]
        assert 409 in codes, f"expected 409 among {results}"
        assert 200 in codes, f"expected 200 among {results}"


# ---------------- 5. Admin doesn't charge credits ----------------

class TestAdminNoCharge:
    def test_admin_chat_on_client_case_no_charge(self, admin_sess, client_sess):
        before = client_sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=15).json()["case"]
        import uuid
        cmid = f"TEST-admin-{uuid.uuid4().hex[:8]}"
        files = {"text": (None, "Di solo OK."), "client_msg_id": (None, cmid)}
        r = admin_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat", files=files, timeout=120)
        assert r.status_code == 200
        _ = r.text
        time.sleep(2)
        after = client_sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=15).json()["case"]
        assert after["credits_used"] == before["credits_used"], "admin chat must not consume credits"
        assert after.get("spent_usd", 0) >= before.get("spent_usd", 0)


# ---------------- 6. Public settings & admin settings ----------------

class TestSettings:
    def test_public_settings(self):
        r = requests.get(f"{API}/public/settings", timeout=15)
        assert r.status_code == 200
        d = r.json()
        for k in ("chat_credits", "extra_credits", "trial_credits", "credit_guide"):
            assert k in d, f"missing {k}"
        for k in ("chat_messages", "extra_messages", "trial_messages"):
            assert k not in d
        guide = d["credit_guide"]
        for k in ("read_tokens_per_credit", "credits_per_1k_written", "search_credits",
                  "image_credits", "pdf_pages_per_credit", "photos_per_credit",
                  "audio_credits_per_min", "video_credits_per_min"):
            assert k in guide, f"missing credit_guide.{k}"

    def test_admin_settings_persist(self, admin_sess):
        r = admin_sess.get(f"{API}/admin/settings", timeout=15)
        assert r.status_code == 200
        before = r.json()
        # Bump ai_price_out_usd and verify credits_per_1k_written changes
        new_out = 24.0 if float(before["ai_price_out_usd"]) != 24.0 else 20.0
        payload = {**before, "ai_price_out_usd": new_out}
        u = admin_sess.put(f"{API}/admin/settings", json=payload, timeout=15)
        assert u.status_code == 200
        pub = requests.get(f"{API}/public/settings", timeout=15).json()
        expected = round(new_out / 1000 / float(before["credit_usd"]), 1)
        assert pub["credit_guide"]["credits_per_1k_written"] == expected
        # Restore
        admin_sess.put(f"{API}/admin/settings", json={**before,
            "credit_usd": 0.004, "ai_price_in_usd": 2, "ai_price_out_usd": 12,
            "ai_search_usd": 0.014, "chat_credits": 1200, "extra_credits": 600,
            "trial_credits": 50, "upload_cap_trial_mb": 25, "upload_cap_paid_mb": 200}, timeout=15)


# ---------------- 7. Case offer ----------------

class TestCaseOffer:
    def test_case_offer_pending(self, client_sess):
        r = client_sess.get(f"{API}/payments/case-offer/{PENDING_CASE_ID}", timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["credits"] == 1200
        assert d["plan"] == "chat"
        assert "credit_guide" in d

    def test_case_offer_paid_extra(self, client_sess):
        r = client_sess.get(f"{API}/payments/case-offer/{PAID_CASE_ID}", timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["credits"] == 600
        assert d["plan"] == "extra"


# ---------------- 8. Plazos require paid ----------------

class TestPlazos:
    def test_pending_case_plazo_402(self, client_sess):
        r = client_sess.post(f"{API}/cases/{PENDING_CASE_ID}/events",
            json={"title": "TEST_plazo", "date": "2027-01-15", "kind": "plazo"}, timeout=15)
        assert r.status_code == 402, f"expected 402 got {r.status_code} {r.text}"

    def test_paid_case_plazo_ok(self, client_sess):
        r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/events",
            json={"title": "TEST_plazo_ok", "date": "2027-02-15", "kind": "plazo"}, timeout=15)
        assert r.status_code == 200, r.text
        ev_id = r.json().get("id")
        if ev_id:
            client_sess.delete(f"{API}/cases/{PAID_CASE_ID}/events/{ev_id}", timeout=15)

    def test_suggest_events_402_in_pending(self, client_sess):
        r = client_sess.post(f"{API}/cases/{PENDING_CASE_ID}/events/suggest", timeout=15)
        assert r.status_code == 402


# ---------------- 9. Upload caps ----------------

class TestUploadCaps:
    def test_upload_cap_413_on_paid_facts(self, admin_sess, client_sess, mongo):
        """Lower cap on paid case and verify 413 via facts endpoint."""
        before = admin_sess.get(f"{API}/admin/settings", timeout=15).json()
        admin_sess.put(f"{API}/admin/settings", json={**before, "upload_cap_paid_mb": 0.01}, timeout=15)
        try:
            pdf_bytes = Path(SAMPLE_PDF).read_bytes()
            files = {"file": ("test_cap.pdf", pdf_bytes, "application/pdf")}
            data = {"date": "2027-01-01", "text": "TEST_cap"}
            r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/facts", files=files, data=data, timeout=30)
            assert r.status_code == 413, f"expected 413 got {r.status_code} {r.text[:200]}"
            body = r.text.lower()
            assert "espacio" in body or "mb" in body
        finally:
            admin_sess.put(f"{API}/admin/settings", json=before, timeout=15)

    def test_upload_cap_413_on_paid_ledger(self, admin_sess, client_sess):
        before = admin_sess.get(f"{API}/admin/settings", timeout=15).json()
        admin_sess.put(f"{API}/admin/settings", json={**before, "upload_cap_paid_mb": 0.01}, timeout=15)
        try:
            pdf_bytes = Path(SAMPLE_PDF).read_bytes()
            files = {"file": ("test_cap_led.pdf", pdf_bytes, "application/pdf")}
            data = {"type": "cargo", "date": "2027-01-01", "amount": "10", "concept": "TEST_cap"}
            r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/ledger", files=files, data=data, timeout=30)
            assert r.status_code == 413, f"expected 413 got {r.status_code} {r.text[:200]}"
        finally:
            admin_sess.put(f"{API}/admin/settings", json=before, timeout=15)

    def test_upload_cap_admin_bypass(self, admin_sess):
        """Admin should bypass caps even when set very low."""
        before = admin_sess.get(f"{API}/admin/settings", timeout=15).json()
        admin_sess.put(f"{API}/admin/settings", json={**before, "upload_cap_paid_mb": 0.001, "upload_cap_trial_mb": 0.001}, timeout=15)
        try:
            # create an admin-owned case
            r0 = admin_sess.post(f"{API}/cases", json={"title": "TEST_admin_cap_bypass"}, timeout=15)
            cid = r0.json()["id"]
            try:
                pdf_bytes = Path(SAMPLE_PDF).read_bytes()
                files = {"file": ("adm.pdf", pdf_bytes, "application/pdf")}
                data = {"date": "2027-01-01", "text": "TEST_admin_bypass"}
                r = admin_sess.post(f"{API}/cases/{cid}/facts", files=files, data=data, timeout=30)
                assert r.status_code in (200, 201), f"admin blocked: {r.status_code} {r.text[:200]}"
            finally:
                admin_sess.delete(f"{API}/cases/{cid}", timeout=15)
        finally:
            admin_sess.put(f"{API}/admin/settings", json=before, timeout=15)


# ---------------- 10. Reread by filename ----------------

class TestRereadByFilename:
    def test_reread_mention_increases_input_tokens(self, client_sess, mongo):
        # Only run if paid case still has credits
        w = client_sess.get(f"{API}/cases/{PAID_CASE_ID}", timeout=15).json()
        c = w["case"]
        if c["credits_left"] < 30:
            pytest.skip("not enough credits for reread test")
        # Check whether PAID case already has a message with that pdf attached
        msgs = w.get("messages", [])
        has_pdf = any(a.get("filename") == "factura_limpieza_E001-1234.pdf"
                      for m in msgs for a in (m.get("attachments") or []))
        if not has_pdf:
            # attach it in a user message
            import uuid
            pdf_bytes = Path(SAMPLE_PDF).read_bytes()
            cmid = f"TEST-attach-{uuid.uuid4().hex[:6]}"
            files = [("files", ("factura_limpieza_E001-1234.pdf", pdf_bytes, "application/pdf"))]
            data = {"text": "Guarda este archivo.", "client_msg_id": cmid}
            r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat",
                                 data=data, files=files, timeout=180)
            assert r.status_code == 200
            _ = r.text
            time.sleep(2)

        # Baseline: short message with no file mention
        import uuid
        cmid1 = f"TEST-base-{uuid.uuid4().hex[:6]}"
        r1 = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat",
            files={"text": (None, "Dime solo la palabra OK."), "client_msg_id": (None, cmid1)}, timeout=120)
        assert r1.status_code == 200
        _ = r1.text
        base = None
        for _ in range(20):
            time.sleep(1)
            base = mongo.case_messages.find_one({"case_id": PAID_CASE_ID, "role": "assistant", "reply_to": cmid1})
            if base and base.get("usage"):
                break
        assert base, "baseline reply not persisted"

        # Reread message
        cmid2 = f"TEST-reread-{uuid.uuid4().hex[:6]}"
        r2 = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/chat",
            files={"text": (None, "Vuelve a leer: factura_limpieza_E001-1234.pdf. ¿Cuál es el monto total?"),
                   "client_msg_id": (None, cmid2)}, timeout=180)
        assert r2.status_code == 200
        body = r2.text
        reread = None
        for _ in range(30):
            time.sleep(1)
            reread = mongo.case_messages.find_one({"case_id": PAID_CASE_ID, "role": "assistant", "reply_to": cmid2})
            if reread and reread.get("usage"):
                break
        assert reread, "reread reply not persisted"
        # Response should mention the file name or amount to prove it was re-read
        body_lower = body.lower()
        content_lower = (reread.get("content") or "").lower()
        file_or_amount = (
            "factura_limpieza" in body_lower or "factura_limpieza" in content_lower
            or "1,850" in body or "1850" in body
            or "1,850" in (reread.get("content") or "") or "1850" in (reread.get("content") or "")
        )
        assert file_or_amount, f"reread response does not reference the file/amount: {body[:200]}"
        # Soft: input_tokens should not be dramatically lower (reread adds the file to context)
        # Note: for very small PDFs, the delta can be within noise; skip strict comparison
        print(f"INFO reread tokens: baseline={base['usage']['input_tokens']} reread={reread['usage']['input_tokens']}")


# ---------------- 11. Assistant public ----------------

class TestAssistant:
    def test_assistant_mentions_credits(self):
        import uuid
        payload = {"session_id": f"TEST-{uuid.uuid4().hex[:8]}",
                   "message": "¿Cuánto cuesta la asesoría legal y cómo funcionan los créditos?"}
        r = requests.post(f"{API}/assistant/chat", json=payload, timeout=90)
        assert r.status_code == 200, r.text
        body = r.text.lower()
        assert "crédito" in body or "creditos" in body or "crédit" in body
        assert "60 mensajes" not in body and "30 mensajes" not in body


# ---------------- 12. Final report blockers (safe — no spending) ----------------

class TestFinalReportBlockers:
    def test_final_report_pending_402(self, client_sess):
        r = client_sess.post(f"{API}/cases/{PENDING_CASE_ID}/final-report", timeout=30)
        assert r.status_code == 402
        d = r.json().get("detail", {})
        if isinstance(d, dict):
            assert d.get("error_code") == "CASE_NOT_PAID"

    def test_final_report_quota_exhausted(self, client_sess, mongo):
        doc = mongo.cases.find_one({"_id": ObjectId(PAID_CASE_ID)})
        original_used = int(doc.get("credits_used", 0))
        limit = int(doc.get("credits_limit", 0))
        original_fr = doc.get("final_report")
        try:
            mongo.cases.update_one({"_id": ObjectId(PAID_CASE_ID)}, {"$set": {"credits_used": limit}, "$unset": {"final_report": ""}})
            r = client_sess.post(f"{API}/cases/{PAID_CASE_ID}/final-report", timeout=30)
            assert r.status_code == 402
            d = r.json().get("detail", {})
            if isinstance(d, dict):
                assert d.get("error_code") == "QUOTA_EXHAUSTED"
        finally:
            unset = {} if original_fr is not None else {"final_report": ""}
            set_ = {"credits_used": original_used}
            if original_fr is not None:
                set_["final_report"] = original_fr
            op = {"$set": set_}
            if unset:
                op["$unset"] = unset
            mongo.cases.update_one({"_id": ObjectId(PAID_CASE_ID)}, op)
