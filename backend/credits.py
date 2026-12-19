import math

from bson import ObjectId
from fastapi import HTTPException

from core import db, UPLOAD_DIR, get_app_settings

LONG_PROMPT_TOKENS = 200_000
PDF_PAGE_TOKENS = 560
IMAGE_TOKENS = 1120
AUDIO_TOKENS_PER_MIN = 25 * 60
VIDEO_TOKENS_PER_MIN = (70 + 25) * 60
EXAMPLE_USAGE = {"short": (3000, 450), "document": (4000, 2200), "final_report": (12000, 2600)}


def usage_cost(cfg: dict, input_tokens: int, output_tokens: int, searches: int = 0) -> float:
    price_in, price_out = float(cfg["ai_price_in_usd"]), float(cfg["ai_price_out_usd"])
    if input_tokens > LONG_PROMPT_TOKENS:
        price_in, price_out = price_in * 2, price_out * 1.5
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000 + searches * float(cfg["ai_search_usd"])


def credits_for(cost_usd: float, cfg: dict) -> int:
    if cost_usd <= 0:
        return 0
    return max(1, math.ceil(cost_usd / float(cfg["credit_usd"])))


def credits_left(case_doc: dict) -> int:
    return max(0, int(case_doc.get("credits_limit", 0) or 0) - int(case_doc.get("credits_used", 0) or 0))


WALLET_FIELDS = {"credits_total": 1, "credits_used": 1, "paid": 1}


def is_client_case(case_doc: dict) -> bool:
    return ObjectId.is_valid(case_doc.get("user_id") or "") and case_doc.get("owner_role") != "admin"


def apply_wallet(case_doc: dict, owner: dict) -> dict:
    owner = owner or {}
    total = int(owner.get("credits_total", 0) or 0)
    case_doc["case_credits_used"] = int(case_doc.get("credits_used", 0) or 0)
    case_doc["credits_limit"] = total
    case_doc["credits_used"] = int(owner.get("credits_used", 0) or 0)
    case_doc["payment_status"] = "autorizada" if owner.get("paid") else ("prueba" if total > 0 else "pendiente_pago")
    return case_doc


async def with_wallet(case_doc: dict) -> dict:
    if case_doc and is_client_case(case_doc):
        apply_wallet(case_doc, await db.users.find_one({"_id": ObjectId(case_doc["user_id"])}, WALLET_FIELDS))
    return case_doc


async def with_wallets(docs: list) -> list:
    ids = {c["user_id"] for c in docs if is_client_case(c)}
    owners = {str(u["_id"]): u async for u in db.users.find({"_id": {"$in": [ObjectId(i) for i in ids]}}, WALLET_FIELDS)} if ids else {}
    return [apply_wallet(c, owners.get(c["user_id"])) if is_client_case(c) else c for c in docs]


async def charge_wallet(case_doc: dict, credits: int):
    if credits > 0 and case_doc and is_client_case(case_doc):
        await db.users.update_one({"_id": ObjectId(case_doc["user_id"])}, {"$inc": {"credits_used": credits}})


async def migrate_wallets():
    async for u in db.users.find({"role": {"$ne": "admin"}, "credits_total": {"$exists": False}}):
        uid = str(u["_id"])
        cases = await db.cases.find({"user_id": uid}, {"credits_limit": 1, "credits_used": 1, "payment_status": 1}).to_list(None)
        total = sum(int(c.get("credits_limit", 0) or 0) for c in cases)
        paid = any(c.get("payment_status") == "autorizada" for c in cases) or bool(await db.payments.find_one({"user_id": uid, "status": "completed"}))
        await db.users.update_one({"_id": u["_id"]}, {"$set": {"credits_total": total, "credits_used": total - sum(credits_left(c) for c in cases), "paid": paid}})


def credit_guide(cfg: dict) -> dict:
    credit = float(cfg["credit_usd"])
    read_tokens = credit / float(cfg["ai_price_in_usd"]) * 1_000_000
    return {
        "read_tokens_per_credit": int(round(read_tokens, -2)),
        "credits_per_1k_written": round(float(cfg["ai_price_out_usd"]) / 1000 / credit, 1),
        "search_credits": round(float(cfg["ai_search_usd"]) / credit, 1),
        "image_credits": max(1, int(cfg["image_credits"])),
        "examples": {k: credits_for(usage_cost(cfg, i, o), cfg) for k, (i, o) in EXAMPLE_USAGE.items()},
        "pdf_pages_per_credit": max(1, round(read_tokens / PDF_PAGE_TOKENS)),
        "photos_per_credit": max(1, round(read_tokens / IMAGE_TOKENS)),
        "audio_credits_per_min": round(AUDIO_TOKENS_PER_MIN / read_tokens, 1),
        "video_credits_per_min": round(VIDEO_TOKENS_PER_MIN / read_tokens, 1),
    }


def case_dir_size(case_id: str) -> int:
    folder = UPLOAD_DIR / "cases" / case_id
    return sum(p.stat().st_size for p in folder.iterdir() if p.is_file()) if folder.is_dir() else 0


async def check_upload_cap(case_doc: dict, user: dict, incoming_bytes: int):
    if user.get("role") == "admin" or incoming_bytes <= 0:
        return
    cfg = await get_app_settings()
    paid = case_doc.get("payment_status") == "autorizada"
    cap_mb = float(cfg["upload_cap_paid_mb" if paid else "upload_cap_trial_mb"])
    if case_dir_size(str(case_doc["_id"])) + incoming_bytes > cap_mb * 1024 * 1024:
        extra = "" if paid else " Al habilitar el chat el espacio sube a " + f"{float(cfg['upload_cap_paid_mb']):g} MB."
        raise HTTPException(
            status_code=413,
            detail=f"Este caso llegó a su espacio máximo de archivos ({cap_mb:g} MB en total).{extra} Sube un archivo más liviano o elimina alguno.",
        )
