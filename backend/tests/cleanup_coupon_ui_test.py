"""Cleanup after coupon UI E2E test."""
import asyncio, sys, requests, json
from bson import ObjectId
sys.path.insert(0, "/app/backend")
from core import db

API = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0] + '/api'
USER_EMAIL = "test_cupon.8dcfc8@ejemplo.com"
USER_ID = "6b0f57089682f79e468299c6"

with open("/tmp/coupon_codes.json") as f:
    CODES = json.load(f)

async def main():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"})
    assert r.status_code == 200
    # Find coupons by code
    coupons = s.get(f"{API}/admin/coupons").json()
    for c in coupons:
        if c["code"] in CODES.values():
            r = s.delete(f"{API}/admin/coupons/{c['id']}")
            print("Delete coupon", c["code"], r.status_code)
    # Delete payments + redemptions
    pr = await db.payments.delete_many({"user_email": USER_EMAIL})
    rr = await db.coupon_redemptions.delete_many({"user_email": USER_EMAIL})
    cr = await db.cases.delete_many({"user_email": USER_EMAIL})
    print(f"Deleted: payments={pr.deleted_count}, redemptions={rr.deleted_count}, cases={cr.deleted_count}")
    # Delete user via admin API
    r = s.delete(f"{API}/admin/users/{USER_ID}")
    print("Delete user", r.status_code, r.text[:200])

asyncio.run(main())
