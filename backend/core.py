from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import logging

from motor.motor_asyncio import AsyncIOMotorClient

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("onbuysolutions")

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

SAMPLES_DIR = ROOT_DIR / "sample_files"

MAX_FILE_SIZE = 20 * 1024 * 1024


async def ensure_indexes():
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.audits.create_index("user_id")
    await db.audits.create_index("client_id")
    await db.documents.create_index("audit_id")
    await db.documents.create_index("user_id")
    await db.cases.create_index([("user_id", 1), ("updated_at", -1)])
    await db.cases.create_index([("updated_at", -1)])
    await db.case_messages.create_index("case_id")
    await db.case_messages.create_index([("case_id", 1), ("created_at", -1)])
    await db.case_files.create_index([("case_id", 1), ("stored_name", 1)], unique=True)
    await db.case_events.create_index([("case_id", 1), ("date", 1)])
    await db.case_events.create_index([("kind", 1), ("date", 1)])
    await db.case_ledger.create_index([("case_id", 1), ("date", 1)])
    await db.case_facts.create_index([("case_id", 1), ("date", 1)])
    await db.case_proposals.create_index([("case_id", 1), ("created_at", 1)])
    await db.payments.create_index("order_id")
    await db.payments.create_index([("item_id", 1), ("status", 1)])
    await db.payments.create_index([("created_at", -1)])
    await db.audit_clients.create_index("email")
    await db.audit_links.create_index("token", unique=True)
    await db.audit_quotes.create_index("client_id")
    await db.audit_client_files.create_index("client_id")
    await db.coupons.create_index("code", unique=True)
    await db.coupon_redemptions.create_index([("coupon_id", 1), ("user_id", 1)])
    await db.blog_posts.create_index("slug", unique=True)
    await db.mail_messages.create_index("resend_id", unique=True, sparse=True)
    await db.mail_messages.create_index([("direction", 1), ("created_at", -1)])
    await db.assistant_messages.create_index([("session_id", 1), ("created_at", -1)])
    await db.assistant_messages.create_index([("day", 1), ("role", 1)])


async def count_by(collection, field: str, values: list) -> dict:
    if not values:
        return {}
    rows = await collection.aggregate([
        {"$match": {field: {"$in": values}}},
        {"$group": {"_id": f"${field}", "n": {"$sum": 1}}},
    ]).to_list(len(values))
    return {r["_id"]: r["n"] for r in rows}

EXT_MIME = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
}

CATEGORY_LABELS = {
    "factura": "Factura / Comprobante de pago",
    "estado_cuenta": "Estado de cuenta bancario",
    "recibo": "Recibo de mantenimiento / cuotas",
    "contrato": "Contrato de servicios",
    "libro_actas": "Libro de actas / Acta de asamblea",
    "presupuesto": "Presupuesto / Balance",
    "clasificando": "Pendiente de clasificación",
    "otro": "Otro documento",
}

SAMPLE_META = {
    "estado_cuenta_enero_2025.pdf": {"category": "estado_cuenta", "description": "Estado de cuenta bancario del condominio (Enero 2025) con todos los movimientos del mes."},
    "factura_limpieza_E001-1234.pdf": {"category": "factura", "description": "Factura del servicio de limpieza de áreas comunes por S/ 1,850."},
    "factura_ascensores_E001-0456.pdf": {"category": "factura", "description": "Factura de mantenimiento de ascensores por S/ 2,200."},
    "factura_jardineria_E001-0789.pdf": {"category": "factura", "description": "Factura de jardinería y áreas verdes por S/ 950."},
    "recibos_mantenimiento_enero_2025.csv": {"category": "recibo", "description": "Detalle de cuotas de mantenimiento cobradas a los 30 departamentos."},
    "presupuesto_anual_2025.xlsx": {"category": "presupuesto", "description": "Presupuesto anual 2025 del condominio (egresos e ingresos)."},
}

SETTINGS_DEFAULTS = {
    "ai_model": "gemini-4-neon",
    "memory_model": "gemini-3.1-flash-lite",
    "audit_model": "gemini-4-carbon",
    "image_model": "gemini-3.1-flash-image-preview",
    "image_credits": 13,
    "price_small": 1100.0,
    "price_medium": 2100.0,
    "contact_email": "contacto@onbuysolutions.com",
    "empresa_razon_social": "OnBuySolutions S.A.C.",
    "empresa_ruc": "",
    "empresa_representante": "",
    "empresa_dni": "",
    "empresa_direccion": "",
    "empresa_ciudad": "Lima",
    "resend_sender": "onboarding@resend.dev",
    "complaints_notify_email": "onbuysolutions@gmail.com",
    "paypal_mode": "sandbox",
    "assistant_enabled": True,
    "assistant_model": "gemini-2.5-flash",
    "assistant_daily_limit": 1500,
    "credit_usd": 0.004,
    "ai_price_in_usd": 3.0,
    "ai_price_out_usd": 15.0,
    "ai_search_usd": 0.014,
    "price_chat_usd": 15.99,
    "chat_credits": 1200,
    "price_extra_usd": 7.99,
    "extra_credits": 600,
    "trial_credits": 50,
    "upload_cap_trial_mb": 25,
    "upload_cap_paid_mb": 500,
    "bank_account_pen": "Banco Ejemplo — Cuenta corriente soles 000-0000000-0-00 — CCI 00200000000000000000 — Titular: OnBuySolutions S.A.C. (DATOS FICTICIOS)",
    "bank_account_usd": "Banco Ejemplo — Cuenta corriente dólares 000-0000000-1-00 — CCI 00200000000000000001 — Titular: OnBuySolutions S.A.C. (DATOS FICTICIOS)",
    "llm_provider": "google",
    "vertex_location": "us-central1",
    "whatsapp_enabled": True,
    "whatsapp_number": "51999888777",
    "whatsapp_message": "Hola OnBuySolutions, estoy interesado en: {servicio}",
}


async def get_app_settings() -> dict:
    doc = await db.settings.find_one({"_id": "app"}) or {}
    merged = {**SETTINGS_DEFAULTS, **{k: v for k, v in doc.items() if k != "_id" and v not in (None, "")}}
    merged["llm_key"] = doc.get("llm_key") or os.environ.get("EMERGENT_LLM_KEY", "")
    merged["resend_api_key"] = doc.get("resend_api_key") or os.environ.get("RESEND_API_KEY", "")
    if not doc.get("resend_sender"):
        merged["resend_sender"] = os.environ.get("SENDER_EMAIL", SETTINGS_DEFAULTS["resend_sender"])
    if not doc.get("complaints_notify_email"):
        merged["complaints_notify_email"] = os.environ.get("COMPLAINTS_NOTIFY_EMAIL", SETTINGS_DEFAULTS["complaints_notify_email"])
    merged["paypal_client_id"] = doc.get("paypal_client_id") or os.environ.get("PAYPAL_CLIENT_ID", "")
    merged["paypal_secret"] = doc.get("paypal_secret") or os.environ.get("PAYPAL_SECRET", "")
    if not doc.get("paypal_mode"):
        merged["paypal_mode"] = os.environ.get("PAYPAL_MODE", SETTINGS_DEFAULTS["paypal_mode"])
    merged["google_api_key"] = doc.get("google_api_key") or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY", "")
    merged.setdefault("vertex_service_account_json", "")
    merged.setdefault("mail_addresses", "")
    merged.setdefault("forward_email", "")
    merged.setdefault("assistant_extra_info", "")
    merged["resend_webhook_secret"] = doc.get("resend_webhook_secret") or os.environ.get("RESEND_WEBHOOK_SECRET", "")
    merged.setdefault("vertex_project", "")
    if merged.get("llm_provider") == "google" and merged["google_api_key"]:
        merged["active_llm_key"] = merged["google_api_key"]
    elif merged.get("llm_provider") == "vertex" and merged["vertex_service_account_json"]:
        merged["active_llm_key"] = "vertex-service-account"
    else:
        merged["llm_provider"] = "emergent"
        merged["active_llm_key"] = merged["llm_key"]
    return merged
