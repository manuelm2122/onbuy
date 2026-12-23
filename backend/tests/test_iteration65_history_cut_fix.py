"""Iteration 65 — History no longer truncates last 12 messages to 12k chars.

Covers:
  - UNIT _fit_history: <=limit unchanged; >limit ends with HISTORY_CUT_NOTE and cut respects word.
  - UNIT LlmChat.__init__: 30k-char initial messages are preserved in self.history.
  - E2E (real AI): user sends ~15k message with sentinel code, second turn asks for it.
  - E2E deterministic: insert 20k assistant message directly in DB, ask for sentinel.
  - REGRESSION: short chat still works + final-report returns 200.
"""
import os
import sys
import time
import uuid
from datetime import datetime, timezone

import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "onbuy_database")

ADMIN_EMAIL = "admin@onbuysolutions.com"
ADMIN_PASSWORD = "OnBuy2026!"

KEEPALIVE = "\u200b"


# ---------- fixtures ----------

def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login failed {email}: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="module")
def mongo():
    cli = MongoClient(MONGO_URL)
    yield cli[DB_NAME]
    cli.close()


@pytest.fixture
def admin_case(admin):
    r = admin.post(
        f"{BASE_URL}/api/cases",
        json={"title": f"TEST_iter65_{uuid.uuid4().hex[:6]}", "description": "history cut fix"},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    case_id = r.json()["id"]
    yield case_id
    admin.delete(f"{BASE_URL}/api/cases/{case_id}", timeout=30)


def _chat(session, case_id, text, timeout=240):
    """Send a chat message and collect the full streamed response (stripping keepalive)."""
    client_msg_id = f"cmid-{uuid.uuid4().hex[:12]}"
    data = {"text": text, "client_msg_id": client_msg_id}
    with session.post(
        f"{BASE_URL}/api/cases/{case_id}/chat",
        data=data,
        timeout=timeout,
        stream=True,
    ) as r:
        assert r.status_code == 200, f"chat failed: {r.status_code} {r.text[:400]}"
        chunks = []
        for chunk in r.iter_content(chunk_size=1024, decode_unicode=True):
            if chunk:
                chunks.append(chunk)
        full = "".join(chunks).replace(KEEPALIVE, "")
    return full, client_msg_id


# ---------- UNIT: _fit_history ----------
class TestFitHistory:
    def test_short_text_unchanged(self):
        from consulting import _fit_history, HISTORY_CUT_NOTE
        txt = "hola mundo"
        assert _fit_history(txt, 1000) == txt
        assert HISTORY_CUT_NOTE not in _fit_history(txt, 1000)

    def test_exactly_at_limit_unchanged(self):
        from consulting import _fit_history, HISTORY_CUT_NOTE
        txt = "a" * 500
        out = _fit_history(txt, 500)
        assert out == txt
        assert HISTORY_CUT_NOTE not in out

    def test_long_text_truncated_with_note_and_word_boundary(self):
        from consulting import _fit_history, HISTORY_CUT_NOTE
        # Build text where there is a space near the limit.
        prefix = ("palabra " * 2000).strip()  # ~15,999 chars with spaces
        limit = 12000
        out = _fit_history(prefix, limit)
        assert out.endswith(HISTORY_CUT_NOTE)
        body = out[: -len(HISTORY_CUT_NOTE)]
        # Word boundary respected: should not end mid-word; last char must be a full "palabra" boundary or shorter.
        assert not body.endswith("palabr"), "cut mid-word (no space respected)"
        # body length not greater than limit
        assert len(body) <= limit


# ---------- UNIT: LlmChat preserves 30k messages ----------
class TestLlmChatNoTruncate:
    def test_30k_chars_preserved(self):
        from gemini_chat import LlmChat
        big_user = "a" * 30000
        big_ast = "b" * 30000
        chat = LlmChat(
            api_key="x",
            initial_messages=[
                {"role": "user", "content": big_user},
                {"role": "assistant", "content": big_ast},
            ],
        )
        # History collapsed to parts text; first should be user with 30k 'a', second model with 30k 'b'.
        assert len(chat.history) == 2
        assert chat.history[0]["role"] == "user"
        assert chat.history[1]["role"] == "model"
        assert chat.history[0]["parts"][0]["text"] == big_user
        assert chat.history[1]["parts"][0]["text"] == big_ast
        # Make sure no 12000 silent cap sneaks in.
        assert len(chat.history[0]["parts"][0]["text"]) == 30000
        assert len(chat.history[1]["parts"][0]["text"]) == 30000


# ---------- REGRESSION: short chat + final-report (real AI, slow) ----------
@pytest.mark.slow
class TestRegression:
    def test_short_chat_responds_and_persists(self, admin, mongo, admin_case):
        case_id = admin_case
        reply, cmid = _chat(admin, case_id, "Hola, en una sola línea di: 'LISTO-REG-65'.")
        assert reply.strip(), "empty streamed reply"
        # The message was persisted
        doc = mongo.case_messages.find_one({"case_id": case_id, "role": "assistant", "reply_to": cmid})
        assert doc is not None
        assert doc.get("content")

    def test_final_report_returns_200(self, admin, mongo, admin_case):
        case_id = admin_case
        # seed a short exchange
        now = datetime.now(timezone.utc).isoformat()
        mongo.case_messages.insert_many([
            {"case_id": case_id, "role": "user", "content": "Consulta breve regresión 65.",
             "attachments": [], "created_at": now},
            {"case_id": case_id, "role": "assistant", "content": "Entendido, continuamos.",
             "attachments": [], "created_at": now},
        ])
        r = admin.post(f"{BASE_URL}/api/cases/{case_id}/final-report", timeout=300)
        assert r.status_code == 200, f"{r.status_code} {r.text[:400]}"
        body = r.json()
        for k in ("stored_name", "filename", "generated_at", "continued", "incomplete"):
            assert k in body


# ---------- E2E deterministic: 20k assistant in DB, ask for sentinel ----------
@pytest.mark.slow
class TestDeterministicLongAssistant:
    def test_ai_sees_full_20k_assistant_message(self, admin, mongo, admin_case):
        case_id = admin_case
        sentinel = "SIGMA-9988-DELTA"
        # 20k chars with sentinel at the very end
        body = "Texto de prueba. " * 1200  # ~20,400 chars
        body = body[:19950] + f"\nFIRMA FINAL: {sentinel}."
        assert len(body) >= 19000

        now = datetime.now(timezone.utc).isoformat()
        # Insert prior user message + long assistant message
        mongo.case_messages.insert_many([
            {"case_id": case_id, "role": "user", "content": "Explica el contexto del expediente.",
             "attachments": [], "created_at": now},
            {"case_id": case_id, "role": "assistant", "content": body,
             "attachments": [], "created_at": now},
        ])

        reply, _ = _chat(
            admin, case_id,
            "Sin que yo lo repita: ¿cuál es exactamente el código que aparece en la línea "
            "'FIRMA FINAL:' de TU respuesta anterior? Responde solo con ese código en una línea.",
        )
        assert sentinel in reply, f"AI did not quote sentinel. Reply: {reply[:800]}"


# ---------- E2E real AI: reproduce user's bug ----------
@pytest.mark.slow
class TestE2EUserBug:
    def test_user_15k_message_sentinel_preserved(self, admin, mongo, admin_case):
        case_id = admin_case
        closing = "ZETA-7741-OMEGA"
        middle = "KAPPA-3319"
        # Build ~15,000 chars of numbered paragraphs with middle + closing sentinels.
        parts = []
        i = 1
        while sum(len(p) for p in parts) < 15000:
            parts.append(f"Párrafo {i:03d}: Este es un fragmento de texto largo para rellenar el expediente con contenido consistente y numerado. ")
            i += 1
        text = "".join(parts)
        # inject middle sentinel around char 13000
        insert_at = 13000
        text = text[:insert_at] + f" clave intermedia {middle} " + text[insert_at:]
        text = text[:15000] + f"\nFIRMA FINAL: Código de cierre {closing}."
        assert len(text) >= 15000

        # Turn N: send the long message
        prompt_n = text + "\n\nConfirma recibido en una línea."
        reply_n, cmid_n = _chat(admin, case_id, prompt_n, timeout=300)
        assert reply_n.strip(), "no reply on turn N"

        # Small pause so the assistant message is persisted.
        time.sleep(1)

        # Turn N+1: ask for the sentinels without repeating them.
        question = (
            "Sin que yo lo repita: ¿cuál es el código de cierre que aparece en la última línea de "
            "mi mensaje anterior y cuál es el número del último párrafo? ¿Mi mensaje anterior te "
            "llegó completo o cortado? Si ves una 'clave intermedia', cítala también."
        )
        reply_next, _ = _chat(admin, case_id, question, timeout=300)
        low = reply_next.lower()
        assert closing in reply_next, f"closing sentinel missing. Reply: {reply_next[:1000]}"
        # The AI should state the message arrived complete (not truncated).
        assert ("completo" in low) or ("completa" in low) or ("íntegro" in low) or ("integro" in low), \
            f"AI did not confirm completeness. Reply: {reply_next[:1000]}"
        # Middle sentinel is strong evidence the >12k portion was visible, but tolerate if AI omits it
        # — the closing sentinel after ~15k chars already proves the fix.
        if middle not in reply_next:
            print(f"[info] middle sentinel not quoted; closing sentinel confirms fix. Reply head: {reply_next[:400]}")
