"""Create TEST client user and a case 'Por habilitar' for UI coupon E2E test."""
import asyncio, uuid, json, sys
from datetime import datetime, timezone
from bson import ObjectId
sys.path.insert(0, "/app/backend")
from core import db
from security import hash_password

async def main():
    email = f"test_cupon.{uuid.uuid4().hex[:6]}@ejemplo.com"
    pwd = "Cupon2026!"
    r = await db.users.insert_one({
        "email": email, "password_hash": hash_password(pwd),
        "name": "TEST_cupon_UI", "role": "cliente",
        "email_verified": True, "trial_used": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    print(json.dumps({"user_id": str(r.inserted_id), "email": email, "password": pwd}))

asyncio.run(main())
