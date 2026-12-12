import os
import sys
import time
import uuid
import math
import requests

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split("\n")[0].strip() + "/api"
CHUNK = 5 * 1024 * 1024
s = requests.Session()
r = s.post(f"{API}/auth/login", json={"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"})
print("login", r.status_code)

case_id = sys.argv[1] if len(sys.argv) > 1 else None
if not case_id:
    r = s.post(f"{API}/cases", json={"title": "TEST_iter52 archivos pesados", "description": "Prueba de subida por partes", "case_type": "desalojo"})
    print("case", r.status_code)
    case_id = r.json()["id"]
print("case_id", case_id)


def big_upload(path, name):
    size = os.path.getsize(path)
    upload_id, total = uuid.uuid4().hex, math.ceil(size / CHUNK)
    with open(path, "rb") as fh:
        for i in range(total):
            r = s.post(f"{API}/cases/{case_id}/uploads/chunk", data={"upload_id": upload_id, "chunk_index": i, "total_size": size, "filename": name},
                       files={"file": ("parte", fh.read(CHUNK))})
            assert r.status_code == 200, r.text
    r = s.post(f"{API}/cases/{case_id}/uploads/complete", json={"upload_id": upload_id, "total_chunks": total, "filename": name, "batch_id": "lote-test52"})
    print("complete", name, r.status_code, r.text[:200])
    return r.json()


def index():
    return {f["stored_name"]: f for f in s.get(f"{API}/cases/{case_id}/file-index").json()}


r = s.post(f"{API}/cases/{case_id}/uploads/chunk", data={"upload_id": uuid.uuid4().hex, "chunk_index": 0, "total_size": 10, "filename": "malo.exe"}, files={"file": ("p", b"x")})
print("bad ext ->", r.status_code, r.text[:120])
r = s.post(f"{API}/cases/{case_id}/uploads/complete", json={"upload_id": uuid.uuid4().hex, "total_chunks": 2, "filename": "x.pdf", "batch_id": "lote-test52"})
print("missing parts ->", r.status_code, r.text[:120])

with open("/tmp/dict.webm", "rb") as fh:
    r = s.post(f"{API}/cases/{case_id}/dictation", files={"file": ("dictado", fh.read(), "audio/webm")})
print("dictation ->", r.status_code, r.text[:400])

audio = big_upload("/tmp/long.wav", "grabacion larga.wav")
pdf = big_upload("/tmp/big.pdf", "scan0001.pdf")

r = s.put(f"{API}/cases/{case_id}/files/{audio['stored_name']}/name", json={"name": "2025-03-10 Audio reunión con arrendador"})
print("rename ->", r.status_code, r.text)
r = s.put(f"{API}/cases/{case_id}/files/{audio['stored_name']}/name", json={"name": "ab"})
print("rename short ->", r.status_code, r.text)

r = s.post(f"{API}/cases/{case_id}/transcribe", json={"stored_name": audio["stored_name"]})
print("transcribe ->", r.status_code, r.text)

for _ in range(60):
    files = index()
    a, p = files[audio["stored_name"]], files[pdf["stored_name"]]
    print(time.strftime("%X"), "audio:", a["status"], a.get("transcript"), "| pdf:", p["status"])
    if a.get("transcript") in ("listo", "error") and p["status"] != "pendiente":
        break
    time.sleep(10)
print("AUDIO", a)
print("PDF", p)
msgs = s.get(f"{API}/cases/{case_id}").json()["messages"]
t = [m for m in msgs if m["content"].startswith("## Transcripción")]
if t:
    c = t[-1]["content"]
    print(len(c), c[:700], "\n....\n", c[len(c) // 2: len(c) // 2 + 500], "\n....\n", c[-900:])
