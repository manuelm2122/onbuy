import asyncio, os, requests, time, uuid
from pathlib import Path
from datetime import datetime, timezone
from bson import ObjectId
from core import db, UPLOAD_DIR
from security import hash_password
API = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0] + '/api'

def login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}); assert r.status_code == 200, r.text
    return s

async def main():
    email = f"borrar.{uuid.uuid4().hex[:6]}@ejemplo.com"
    now = datetime.now(timezone.utc).isoformat()
    u = await db.users.insert_one({"email": email, "password_hash": hash_password("Borrar2026!"), "name": "TEST Borrar", "role": "cliente", "email_verified": True, "created_at": now})
    uid = str(u.inserted_id)
    c = login(email, "Borrar2026!")
    case = c.post(f"{API}/cases", json={"title": "TEST cascada"}).json(); cid = case["id"]; print("case", case["payment_status"], case["credits_limit"])
    await db.cases.update_one({"_id": ObjectId(cid)}, {"$set": {"payment_status": "autorizada", "credits_limit": 500}})
    from reportlab.pdfgen import canvas
    canvas_path = "/tmp/contrato_alquiler_test.pdf"
    cv = canvas.Canvas(canvas_path); cv.drawString(72, 750, "CONTRATO DE ALQUILER N 7781-2026"); cv.drawString(72, 730, "Arrendador: Rosa Quispe Mamani DNI 40112233. Renta mensual S/ 1,875.40. Clausula octava: penalidad de S/ 312.55 por dia de retraso."); cv.save()
    r = c.post(f"{API}/cases/{cid}/files", files={"file": open(canvas_path, "rb")}, data={"batch_id": "batch-xyz1"}); print("upload", r.status_code)
    for _ in range(30):
        idx = c.get(f"{API}/cases/{cid}/file-index").json()
        if idx and idx[0]["status"] == "listo": break
        time.sleep(3)
    f = await db.case_files.find_one({"case_id": cid}); print("index", f["status"], "tokens", f.get("tokens"))
    r = c.post(f"{API}/cases/{cid}/chat", data={"text": "¿Cuál es exactamente la penalidad diaria de la cláusula octava? Responde en una línea.", "client_msg_id": uuid.uuid4().hex}); print("chat", r.status_code, r.text[:200])
    m = await db.case_messages.find_one({"case_id": cid, "role": "assistant"}); print("usage", m["usage"])
    cd = await db.cases.find_one({"_id": ObjectId(cid)}); print("credits_used", cd["credits_used"], "spent", cd["spent_usd"], "reread_usd", cd.get("reread_usd"))
    c.post(f"{API}/cases/{cid}/facts", json={"date": "2026-01-01", "text": "hecho test"})
    r = c.post(f"{API}/payments/manual", json={"item_id": cid, "currency": "PEN"}); print("manual", r.status_code)
    a = login("admin@onbuysolutions.com", "OnBuy2026!")
    row = [x for x in a.get(f"{API}/admin/users").json() if x["id"] == uid][0]; print("row", row)
    await asyncio.sleep(8)
    r = a.delete(f"{API}/admin/users/{uid}"); print("delete", r.status_code, r.json())
    for col in ("cases", "case_messages", "case_files", "case_facts", "case_events", "case_ledger"):
        q = {"_id": ObjectId(cid)} if col == "cases" else {"case_id": cid}
        print(col, await db[col].count_documents(q))
    print("dir exists", (UPLOAD_DIR / "cases" / cid).exists(), "user", await db.users.count_documents({"_id": ObjectId(uid)}))
    print("payments", [(p["status"], p.get("resolved_by")) for p in await db.payments.find({"item_id": cid}).to_list(10)])
    print("old session", c.get(f"{API}/cases").status_code)
    print("audits", a.get(f"{API}/admin/audits").status_code, "cases", a.get(f"{API}/cases").status_code, len(a.get(f"{API}/cases").json()))
    print("idx", sorted((await db.cases.index_information()).keys()), sorted((await db.payments.index_information()).keys()))
asyncio.run(main())
