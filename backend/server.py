from core import db, client, logger, SAMPLES_DIR, UPLOAD_DIR, get_app_settings, ensure_indexes

import os
import asyncio
from datetime import datetime, timezone

from bson.errors import InvalidId
from fastapi import FastAPI, APIRouter
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

from credits import migrate_wallets
from security import hash_password, verify_password, get_current_user
from consulting import create_consulting_router
from routes.auth import router as auth_router
from routes.audits import router as audits_router
from routes.admin import router as admin_router
from routes.backup import router as backup_router
from routes.public import router as public_router
from routes.complaints import router as complaints_router
from routes.payments import router as payments_router
from routes.blog import router as blog_router, seed_blog
from routes.mail import router as mail_router
from routes.audit_clients import router as audit_clients_router, public_router as audit_intake_router
from routes.audit_followup import router as audit_followup_router
from routes.audit_portal import router as audit_portal_router, public_router as audit_portal_public_router
from routes.assistant import router as assistant_router
from routes.case_tools import router as case_tools_router, reminder_loop
from routes.case_library import router as case_library_router
from routes.case_records import router as case_records_router
from routes.case_proposals import router as case_proposals_router
from routes.case_extras import router as case_extras_router, public_router as case_share_router
from routes.coupons import router as coupons_router
from routes.case_templates import router as case_templates_router
from routes.performance import router as performance_router
from routes.overview import router as overview_router
from perf_monitor import RequestStatsMiddleware, monitor_loop

app = FastAPI(title="OnBuySolutions API")

api_router = APIRouter(prefix="/api")
api_router.include_router(auth_router)
api_router.include_router(audits_router)
api_router.include_router(admin_router)
api_router.include_router(overview_router)
api_router.include_router(backup_router)
api_router.include_router(public_router)
api_router.include_router(complaints_router)
api_router.include_router(payments_router)
api_router.include_router(blog_router)
api_router.include_router(mail_router)
api_router.include_router(audit_clients_router)
api_router.include_router(audit_portal_router)
api_router.include_router(audit_followup_router)
api_router.include_router(audit_portal_public_router)
api_router.include_router(audit_intake_router)
api_router.include_router(assistant_router)
api_router.include_router(case_tools_router)
api_router.include_router(case_records_router)
api_router.include_router(case_proposals_router)
api_router.include_router(case_extras_router)
api_router.include_router(case_library_router)
api_router.include_router(case_share_router)
api_router.include_router(coupons_router)
api_router.include_router(case_templates_router)
api_router.include_router(performance_router)
api_router.include_router(create_consulting_router(db, get_current_user, get_app_settings, UPLOAD_DIR))
app.include_router(api_router)

app.add_middleware(RequestStatsMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(InvalidId)
async def invalid_id_handler(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Recurso no encontrado"})


@app.on_event("startup")
async def startup():
    await ensure_indexes()
    await db.case_shares.create_index("token")
    await seed_blog()
    asyncio.create_task(reminder_loop())
    asyncio.create_task(monitor_loop())
    await db.settings.update_one({"_id": "app"}, {"$unset": {"price_consulting": ""}})
    if not SAMPLES_DIR.exists() or not any(SAMPLES_DIR.iterdir()):
        from generate_samples import generate_all
        generate_all(SAMPLES_DIR)
        logger.info("Sample files generated")
    await db.audits.update_many(
        {"payment_status": {"$exists": False}},
        {"$set": {"payment_status": "autorizada"}},
    )
    await db.users.update_many(
        {"email_verified": {"$exists": False}},
        {"$set": {"email_verified": True}},
    )
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@onbuysolutions.com")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    existing = await db.users.find_one({"email": admin_email})
    if not admin_password:
        if existing is None:
            logger.warning("ADMIN_PASSWORD no está definido en backend/.env: no se creó el usuario administrador")
    elif existing is None:
        await db.users.insert_one({
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "name": "Administrador OnBuySolutions",
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info("Admin user seeded")
    elif not existing.get("password_changed_at") and not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one({"email": admin_email}, {"$set": {"password_hash": hash_password(admin_password)}})
    await db.settings.update_one(
        {"_id": "app", "models_v2": {"$ne": True}},
        {"$set": {"models_v2": True, "ai_model": "gemini-4-neon", "ai_price_in_usd": 3.0, "ai_price_out_usd": 15.0}},
    )
    await migrate_to_credits(await get_app_settings())
    await migrate_wallets()


async def migrate_to_credits(cfg: dict):
    import math
    await db.settings.update_one({"_id": "app"}, {"$unset": {"chat_messages": "", "extra_messages": "", "trial_messages": "", "consulting_budget_usd": ""}})
    credit = float(cfg["credit_usd"])
    async for c in db.cases.find({"credits_limit": {"$exists": False}}):
        msg_limit, msg_used = int(c.get("messages_limit", 0) or 0), int(c.get("messages_used", 0) or 0)
        if c.get("payment_status") == "autorizada" and c.get("budget_usd"):
            limit = round(c["budget_usd"] / credit)
            used = limit if msg_limit and msg_used >= msg_limit else min(limit, math.ceil((c.get("spent_usd") or 0) / credit))
        elif c.get("payment_status") == "prueba" and msg_limit:
            limit = int(cfg["trial_credits"])
            used = round(limit * min(msg_used, msg_limit) / msg_limit)
        else:
            limit = used = 0
        await db.cases.update_one({"_id": c["_id"]}, {"$set": {"credits_limit": limit, "credits_used": used}})


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
