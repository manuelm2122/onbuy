import asyncio, requests, uuid
from datetime import datetime, timezone
from bson import ObjectId
from core import db
from security import hash_password
API = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0] + '/api'

def login(email, pw):
    s = requests.Session(); r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}); assert r.status_code == 200, r.text; return s

async def main():
    a = login("admin@onbuysolutions.com", "OnBuy2026!")
    email = f"cupon.{uuid.uuid4().hex[:6]}@ejemplo.com"
    u = await db.users.insert_one({"email": email, "password_hash": hash_password("Cupon2026!"), "name": "TEST Cupon", "role": "cliente", "email_verified": True, "trial_used": True, "created_at": datetime.now(timezone.utc).isoformat()})
    c = login(email, "Cupon2026!")
    cid = c.post(f"{API}/cases", json={"title": "TEST cupones"}).json()["id"]
    def mk(**kw):
        base = {"code": "T" + uuid.uuid4().hex[:6].upper(), "discount_type": "percent", "value": 20}
        base.update(kw); r = a.post(f"{API}/admin/coupons", json=base); assert r.status_code == 200, r.text; return r.json()
    p20 = mk(bonus_credits=100, featured=True, banner_text="Promo de prueba")
    full = mk(value=100)
    fixed = mk(discount_type="fixed", value=5)
    old = mk(expires_at="2020-01-01")
    extra = mk(applies_to="extra")
    priv = mk(allowed_emails="otro@x.com")
    print("dup", a.post(f"{API}/admin/coupons", json={"code": p20["code"], "value": 5}).status_code, "bad", a.post(f"{API}/admin/coupons", json={"code": "a b", "value": 5}).status_code, "zero", a.post(f"{API}/admin/coupons", json={"code": "ZERO1", "value": 0}).status_code)
    base = c.get(f"{API}/payments/case-offer/{cid}").json(); print("base", base["amount_usd"], base["credits"], base.get("coupon"))
    o = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": p20["code"].lower()}).json(); print("p20", o["amount_usd"], o["amount_pen"], o["credits"], o["coupon"])
    o = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": fixed["code"]}).json(); print("fixed", o["amount_usd"])
    for name, cp in (("old", old), ("extra", extra), ("priv", priv)):
        r = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": cp["code"]}); print(name, r.status_code, r.json()["detail"])
    r = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": "NOEXISTE"}); print("none", r.status_code, r.json()["detail"])
    print("promo", requests.get(f"{API}/public/promo").json())
    print("free with 20%", c.post(f"{API}/payments/free", json={"item_id": cid, "coupon": p20["code"]}).status_code)
    r = c.post(f"{API}/payments/manual", json={"item_id": cid, "currency": "USD", "coupon": p20["code"]}); print("manual", r.status_code, r.json())
    pay = await db.payments.find_one({"item_id": cid, "status": "pending_manual"}); print("pay", pay["amount"], pay["credits"], pay["coupon_code"], pay["discount_usd"])
    r = a.post(f"{API}/payments/manual/{pay['_id']}/approve"); print("approve", r.status_code, r.json())
    cd = await db.cases.find_one({"_id": ObjectId(cid)}); print("case", cd["payment_status"], cd["credits_limit"])
    r = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": p20["code"]}); print("reuse", r.status_code, r.json()["detail"])
    o = c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": full["code"]}).json(); print("full extra", o["plan"], o["amount_usd"], o["credits"])
    print("create-order w/ full", c.post(f"{API}/payments/create-order", json={"item_id": cid, "coupon": full["code"]}).status_code)
    r = c.post(f"{API}/payments/free", json={"item_id": cid, "coupon": full["code"]}); print("free", r.status_code, r.json())
    cd = await db.cases.find_one({"_id": ObjectId(cid)}); print("case", cd["credits_limit"])
    rows = {x["code"]: x for x in a.get(f"{API}/admin/coupons").json()}
    for k in (p20, full, old):
        x = rows[k["code"]]; print(x["code"], x["status"], x["uses"], x["discount_given_usd"], x["revenue_usd"], x["unique_users"], x["label"])
    print("redemptions", a.get(f"{API}/admin/coupons/{p20['id']}/redemptions").json())
    print("toggle", a.put(f"{API}/admin/coupons/{fixed['id']}/active", json={"active": False}).json(), c.get(f"{API}/payments/case-offer/{cid}", params={"coupon": fixed["code"]}).json()["detail"])
    print("client admin", c.get(f"{API}/admin/coupons").status_code, "pays", [p.get("coupon_code") for p in a.get(f"{API}/admin/payments").json()][:3])
    for k in (p20, full, fixed, old, extra, priv): a.delete(f"{API}/admin/coupons/{k['id']}")
    print("delete user", a.delete(f"{API}/admin/users/{u.inserted_id}").json())
    await db.payments.delete_many({"user_email": email}); await db.coupon_redemptions.delete_many({"user_email": email})
asyncio.run(main())
