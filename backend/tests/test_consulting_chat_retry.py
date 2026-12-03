"""
Tests for the consulting chat streaming: keepalive signals, retry classification
and in-flight de-duplication (iteration 44 request).

Run serial (xdist conflicts with asyncio event loops here):
    pytest backend/tests/test_consulting_chat_retry.py -n 0 -v
"""
import os
import asyncio
import pytest
import requests

def _load_backend_url():
    url = (os.environ.get("REACT_APP_BACKEND_URL") or "").strip()
    if not url:
        env_path = "/app/frontend/.env"
        if os.path.exists(env_path):
            for line in open(env_path):
                if line.startswith("REACT_APP_BACKEND_URL="):
                    url = line.split("=", 1)[1].strip()
                    break
    return url.rstrip("/")


BASE_URL = _load_backend_url()
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"}


# ---------- Unit tests: _ai_failure classification ----------

class TestAiFailureClassification:
    def test_quota_admin(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("429 RESOURCE_EXHAUSTED quota exceeded"), is_admin=True)
        assert out.startswith("\n\n[ERROR!]")
        assert "cuota" in out.lower() or "429" in out

    def test_quota_client_is_generic(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("429 RESOURCE_EXHAUSTED quota exceeded"), is_admin=False)
        assert out.startswith("\n\n[ERROR!]")
        low = out.lower()
        assert "cuota" not in low and "429" not in low and "clave" not in low

    def test_api_key(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("API key not valid, 401"), is_admin=True)
        assert out.startswith("\n\n[ERROR!]")
        assert "clave" in out.lower()

    def test_model_not_found(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("404 model not_found"), is_admin=True)
        assert out.startswith("\n\n[ERROR!]")
        assert "modelo" in out.lower()

    def test_generic_is_retryable(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("Connection reset by peer"), is_admin=True)
        # single [ERROR] (no !) means retryable
        assert out.startswith("\n\n[ERROR] ")
        assert "Detalle" in out  # admin sees detail

    def test_generic_client_has_no_detail(self):
        from consulting import _ai_failure
        out = _ai_failure(Exception("Connection reset by peer details xxx"), is_admin=False)
        assert out.startswith("\n\n[ERROR] ")
        assert "Detalle" not in out
        assert "Connection" not in out


# ---------- ASGI-level tests with faked build_chat ----------

@pytest.fixture(scope="module")
def admin_sess():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json=ADMIN, timeout=20)
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def admin_case(admin_sess):
    r = admin_sess.post(f"{API}/cases", json={"title": "TEST_consulting_retry"}, timeout=20)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    yield cid
    admin_sess.delete(f"{API}/cases/{cid}", timeout=20)


class FakeChat:
    """Minimal fake replacing build_chat(...)-returned object.

    Counts stream_message invocations so dedup test can assert single call.
    """
    calls = 0

    def __init__(self, delay_s=0.2, text="Hola mundo", raise_exc=None):
        self.delay_s = delay_s
        self.text = text
        self.raise_exc = raise_exc

    def with_tools(self, _tools):
        return self

    def with_params(self, **_k):
        return self

    async def stream_message(self, _msg):
        FakeChat.calls += 1
        from gemini_chat import TextDelta, StreamDone, Usage
        await asyncio.sleep(self.delay_s)
        if self.raise_exc:
            raise self.raise_exc
        yield TextDelta(self.text)
        yield StreamDone(Usage(input_tokens=1, output_tokens=1, searches=0), self.text)


async def _consume_stream(response_iter):
    out = b""
    async for chunk in response_iter:
        out += chunk
    return out


def _make_asgi_client(monkeypatch, fake_chat, keepalive=1):
    import consulting
    monkeypatch.setattr(consulting, "KEEPALIVE_SECONDS", keepalive)
    monkeypatch.setattr(consulting, "build_chat", lambda *a, **kw: fake_chat)


@pytest.mark.asyncio(loop_scope="module")
async def test_keepalive_before_text(monkeypatch, admin_sess, admin_case):
    """Delay 2.5s with KEEPALIVE_SECONDS=1 -> expect >=2 U+200B signals before text, final text intact."""
    import httpx
    from httpx import ASGITransport
    from server import app

    FakeChat.calls = 0
    _make_asgi_client(monkeypatch, FakeChat(delay_s=2.5, text="Respuesta OK"), keepalive=1)

    cookies = {c.name: c.value for c in admin_sess.cookies}
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test", cookies=cookies) as client:
        async with client.stream(
            "POST",
            f"/api/cases/{admin_case}/chat",
            data={"text": "ping-keepalive", "client_msg_id": "ka-1"},
        ) as r:
            assert r.status_code == 200
            assert r.headers.get("x-accel-buffering") == "no"
            assert "no-cache" in r.headers.get("cache-control", "")
            pieces = []
            first_text_seen_after = None
            ka_before_text = 0
            idx = 0
            async for raw in r.aiter_bytes():
                s = raw.decode("utf-8")
                for ch in s:
                    if ch == "\u200b":
                        pieces.append("KA")
                        if first_text_seen_after is None:
                            ka_before_text += 1
                    else:
                        if first_text_seen_after is None:
                            first_text_seen_after = idx
                        pieces.append(ch)
                    idx += 1

    full_text = "".join(p for p in pieces if p != "KA")
    assert "Respuesta OK" in full_text, f"body={pieces[:50]}"
    assert ka_before_text >= 2, f"Expected >=2 keepalives before text, got {ka_before_text}"


@pytest.mark.asyncio(loop_scope="module")
async def test_dedup_same_client_msg_id(monkeypatch, admin_sess):
    """Second POST with same client_msg_id while first inflight does NOT call AI again."""
    import httpx
    from httpx import ASGITransport
    from server import app

    # Use a fresh case to avoid any state leaking from previous test
    r = admin_sess.post(f"{API}/cases", json={"title": "TEST_dedup"}, timeout=20)
    assert r.status_code == 200
    case_id = r.json()["id"]
    try:
        FakeChat.calls = 0
        fake = FakeChat(delay_s=3.0, text="Unique-answer-42")
        _make_asgi_client(monkeypatch, fake, keepalive=1)

        cookies = {c.name: c.value for c in admin_sess.cookies}
        transport = ASGITransport(app=app)
        cmid = f"dup-{os.urandom(4).hex()}"

        started = asyncio.Event()

        async def do_call(tag):
            async with httpx.AsyncClient(transport=transport, base_url="http://test", cookies=cookies, timeout=60) as client:
                async with client.stream(
                    "POST", f"/api/cases/{case_id}/chat",
                    data={"text": "dup-text", "client_msg_id": cmid},
                ) as resp:
                    body = b""
                    async for chunk in resp.aiter_bytes():
                        body += chunk
                        if tag == "A" and len(body) >= 1:
                            # A has started receiving (server has done insert_one). Signal B to go.
                            started.set()
                    return body.decode("utf-8")

        t1 = asyncio.create_task(do_call("A"))
        await started.wait()
        # small extra margin
        await asyncio.sleep(0.2)
        t2 = asyncio.create_task(do_call("B"))
        a, b = await asyncio.gather(t1, t2)

        assert "Unique-answer-42" in a
        assert "Unique-answer-42" in b
        assert FakeChat.calls == 1, f"AI called {FakeChat.calls} times (expected 1)"

        r = admin_sess.get(f"{API}/cases/{case_id}?limit=200", timeout=20)
        msgs = r.json()["messages"]
        dup_user = [m for m in msgs if m["role"] == "user" and m.get("content") == "dup-text"]
        dup_assistant = [m for m in msgs if m["role"] == "assistant" and "Unique-answer-42" in (m.get("content") or "")]
        assert len(dup_user) == 1, f"user msgs={len(dup_user)}"
        assert len(dup_assistant) == 1, f"assistant msgs={len(dup_assistant)}"
    finally:
        admin_sess.delete(f"{API}/cases/{case_id}", timeout=20)


# ---------- Real AI failure test (max 1 AI call) ----------

class TestRealAiOne:
    """Sends ONE real message as admin. In this env Gemini returns 429 -> expect [ERROR!] quota."""

    def test_real_single_message(self, admin_sess):
        r = admin_sess.post(f"{API}/cases", json={"title": "TEST_real_single"}, timeout=20)
        assert r.status_code == 200
        cid = r.json()["id"]
        try:
            r = admin_sess.post(
                f"{API}/cases/{cid}/chat",
                data={"text": "Hola, ¿puedes responder solo con la palabra PONG?"},
                stream=True, timeout=180,
            )
            assert r.status_code == 200
            body = b""
            for chunk in r.iter_content(chunk_size=None):
                if chunk:
                    body += chunk
            text = body.decode("utf-8", errors="replace")
            cleaned = text.replace("\u200b", "")
            print(f"REAL AI body (first 500 chars): {cleaned[:500]!r}")
            if "[ERROR!]" in cleaned:
                assert "429" in cleaned or "cuota" in cleaned.lower() or "clave" in cleaned.lower() \
                    or "modelo" in cleaned.lower()
            else:
                # AI succeeded. Make sure no raw keepalive characters leaked through the stream
                # (keepalive chars are allowed in the raw body; just make sure there is actual content)
                assert cleaned.strip(), "Empty AI response"
        finally:
            admin_sess.delete(f"{API}/cases/{cid}", timeout=20)
