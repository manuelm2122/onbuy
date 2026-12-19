import asyncio, os, sys, uuid
import httpx
sys.path.insert(0, "/app/backend")
from core import db
from bson import ObjectId
from security import hash_password
from credits import migrate_wallets

API = "http://localhost:8001/api"
ok = lambda c, m: print(("PASS" if c else "FAIL"), m)

async def login(c, email, pw):
    r = await c.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    c.headers["Authorization"] = "Bearer " + r.cookies["access_token"]

async def main():
    email, pw = f"wallet.{uuid.uuid4().hex[:6]}@ejemplo.com", "Wallet2026!"
    res = await db.users.insert_one({"email": email, "password_hash": hash_password(pw), "name": "Wallet Test", "role": "cliente", "email_verified": True, "created_at": "2026-12-16T00:00:00+00:00"})
    uid = str(res.inserted_id)
    async with httpx.AsyncClient(timeout=120) as c, httpx.AsyncClient(timeout=60) as adm:
        await login(c, email, pw)
        await login(adm, "admin@onbuysolutions.com", "OnBuy2026!")
        a = (await c.post(f"{API}/cases", json={"title": "Caso A"})).json()
        b = (await c.post(f"{API}/cases", json={"title": "Caso B"})).json()
        ok(a["credits_left"] == 50 and a["payment_status"] == "prueba", f"prueba en caso A: {a['credits_left']} {a['payment_status']}")
        ok(b["credits_left"] == 50 and b["payment_status"] == "prueba", f"prueba compartida en caso B: {b['credits_left']} {b['payment_status']}")
        off = (await c.get(f"{API}/payments/case-offer/{b['id']}")).json()
        ok(off["plan"] == "chat" and off["credits"] == 1200, f"primera oferta: {off['plan']} {off['credits']}")
        r = await c.post(f"{API}/cases/{b['id']}/final-report")
        ok(r.status_code == 402, f"informe final sin compra -> {r.status_code}")
        billing = {"full_name": "Wallet Test", "dni": "12345678", "email": email, "doc_type": "boleta", "ruc": "", "business_name": ""}
        r = await c.post(f"{API}/payments/manual", json={"item_id": a["id"], "currency": "PEN", "billing": billing})
        ok(r.status_code == 200, f"pago manual desde caso A -> {r.status_code} {r.text[:120]}")
        r2 = await c.post(f"{API}/payments/manual", json={"item_id": b["id"], "currency": "PEN", "billing": billing})
        ok(r2.status_code == 400, f"segunda solicitud pendiente (otro caso) -> {r2.status_code}")
        lst = (await c.get(f"{API}/cases")).json()
        ok(all(x["pending_manual"] for x in lst), "pendiente visible en todos los casos")
        pay = await db.payments.find_one({"order_id": r.json()["reference"]})
        r = await adm.post(f"{API}/payments/manual/{pay['_id']}/approve")
        ok(r.status_code == 200, f"aprobación -> {r.status_code} {r.text[:100]}")
        lst = {x["title"]: x for x in (await c.get(f"{API}/cases")).json()}
        ok(all(x["credits_left"] == 1250 and x["payment_status"] == "autorizada" for x in lst.values()), f"saldo global tras pagar: {[ (k, v['credits_left'], v['payment_status']) for k, v in lst.items()]}")
        d = (await c.post(f"{API}/cases", json={"title": "Caso C"})).json()
        ok(d["credits_left"] == 1250 and d["payment_status"] == "autorizada", f"caso nuevo ya habilitado: {d['credits_left']} {d['payment_status']}")
        off = (await c.get(f"{API}/payments/case-offer/{d['id']}")).json()
        ok(off["plan"] == "extra" and off["credits"] == 600, f"recarga: {off['plan']} {off['credits']}")
        r = await c.post(f"{API}/cases/{b['id']}/chat", data={"text": "Responde solo: OK", "client_msg_id": uuid.uuid4().hex})
        ok(r.status_code == 200, f"chat en caso B -> {r.status_code}")
        await asyncio.sleep(2)
        lst = {x["title"]: x for x in (await c.get(f"{API}/cases")).json()}
        left = lst["Caso A"]["credits_left"]
        ok(left < 1250 and lst["Caso B"]["credits_left"] == left == lst["Caso C"]["credits_left"], f"gasto en B baja el saldo de todos: {left}")
        ok(lst["Caso B"]["case_credits_used"] == 1250 - left and lst["Caso A"]["case_credits_used"] == 0, f"uso por caso: B={lst['Caso B']['case_credits_used']} A={lst['Caso A']['case_credits_used']}")
        ac = (await adm.get(f"{API}/cases/{b['id']}")).json()["case"]
        ok(ac["credits_left"] == left, f"admin ve el saldo del cliente: {ac['credits_left']}")
        await c.delete(f"{API}/cases/{b['id']}")
        lst = (await c.get(f"{API}/cases")).json()
        ok(all(x["credits_left"] == left for x in lst), f"borrar un caso no quita saldo: {lst[0]['credits_left']}")
        await db.users.update_one({"_id": ObjectId(uid)}, {"$set": {"credits_used": 1250}})
        r = await c.post(f"{API}/cases/{a['id']}/chat", data={"text": "hola", "client_msg_id": uuid.uuid4().hex})
        ok(r.status_code == 402 and "QUOTA_EXHAUSTED" in r.text, f"sin saldo -> {r.status_code}")

        # migración
        res2 = await db.users.insert_one({"email": f"mig.{uuid.uuid4().hex[:6]}@ejemplo.com", "role": "cliente", "trial_used": True})
        mid = str(res2.inserted_id)
        base = {"user_id": mid, "owner_role": "cliente", "title": "m", "created_at": "x"}
        await db.cases.insert_many([
            {**base, "payment_status": "autorizada", "credits_limit": 1200, "credits_used": 300},
            {**base, "payment_status": "prueba", "credits_limit": 50, "credits_used": 60},
            {**base, "payment_status": "pendiente_pago", "credits_limit": 0, "credits_used": 0},
        ])
        await migrate_wallets()
        u = await db.users.find_one({"_id": res2.inserted_id})
        ok(u["credits_total"] - u["credits_used"] == 900 and u["paid"] is True, f"migración: total {u['credits_total']} usado {u['credits_used']} paid {u['paid']}")
        await migrate_wallets()
        u2 = await db.users.find_one({"_id": res2.inserted_id})
        ok(u2["credits_total"] == u["credits_total"], "migración idempotente")
        await db.cases.delete_many({"user_id": mid}); await db.users.delete_one({"_id": res2.inserted_id})
        r = await adm.delete(f"{API}/admin/users/{uid}")
        ok(r.status_code == 200, f"limpieza usuario de prueba -> {r.status_code}")

asyncio.run(main())
