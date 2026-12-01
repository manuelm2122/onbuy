import re
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from core import db
from models import BaseDocument
from security import get_current_user, require_admin

router = APIRouter()

CODE_RE = re.compile(r"^[A-Z0-9_-]{3,24}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PLAN_LABELS = {"all": "Cualquier compra", "chat": "Solo habilitar un chat", "extra": "Solo créditos adicionales"}


class CouponInput(BaseModel):
    code: str
    description: str = Field(default="", max_length=200)
    discount_type: str = "percent"
    value: float = Field(default=0, ge=0)
    bonus_credits: int = Field(default=0, ge=0)
    applies_to: str = "all"
    max_uses: Optional[int] = Field(default=None, ge=1)
    max_uses_per_user: int = Field(default=1, ge=0)
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None
    first_purchase_only: bool = False
    allowed_emails: str = Field(default="", max_length=2000)
    featured: bool = False
    banner_text: str = Field(default="", max_length=120)
    active: bool = True


class Coupon(CouponInput, BaseDocument):
    uses: int = 0
    created_at: str
    updated_at: Optional[str] = None


class ActiveInput(BaseModel):
    active: bool


def today_lima() -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=5)).date().isoformat()


def coupon_status(c: dict) -> str:
    today = today_lima()
    if not c.get("active"):
        return "pausado"
    if c.get("expires_at") and c["expires_at"] < today:
        return "vencido"
    if c.get("max_uses") and c.get("uses", 0) >= c["max_uses"]:
        return "agotado"
    if c.get("starts_at") and c["starts_at"] > today:
        return "programado"
    return "activo"


def coupon_label(c: dict) -> str:
    parts = []
    if c["value"] > 0:
        parts.append(f"{c['value']:g}% de descuento" if c["discount_type"] == "percent" else f"US$ {c['value']:.2f} de descuento")
    if c.get("bonus_credits"):
        parts.append(f"{c['bonus_credits']} créditos de regalo")
    return " + ".join(parts)


def _clean(data: CouponInput) -> dict:
    doc = data.model_dump()
    doc["code"] = doc["code"].strip().upper()
    if not CODE_RE.match(doc["code"]):
        raise HTTPException(status_code=400, detail="El código debe tener de 3 a 24 caracteres: letras, números, guion o guion bajo")
    if doc["discount_type"] not in ("percent", "fixed"):
        raise HTTPException(status_code=400, detail="Tipo de descuento inválido")
    if doc["applies_to"] not in PLAN_LABELS:
        raise HTTPException(status_code=400, detail="Alcance inválido")
    if doc["discount_type"] == "percent" and doc["value"] > 100:
        raise HTTPException(status_code=400, detail="El porcentaje no puede pasar de 100")
    if doc["value"] <= 0 and doc["bonus_credits"] <= 0:
        raise HTTPException(status_code=400, detail="El cupón debe dar un descuento o créditos de regalo")
    for field in ("starts_at", "expires_at"):
        doc[field] = (doc[field] or "").strip() or None
        if doc[field] and not DATE_RE.match(doc[field]):
            raise HTTPException(status_code=400, detail="Las fechas deben tener el formato AAAA-MM-DD")
    if doc["starts_at"] and doc["expires_at"] and doc["starts_at"] > doc["expires_at"]:
        raise HTTPException(status_code=400, detail="La fecha de inicio no puede ser posterior al vencimiento")
    emails = [e.strip().lower() for e in re.split(r"[,;\s]+", doc["allowed_emails"]) if e.strip()]
    doc["allowed_emails"] = ", ".join(dict.fromkeys(emails))
    return doc


async def apply_coupon(code: str, user: dict, offer: dict) -> dict:
    c = await db.coupons.find_one({"code": (code or "").strip().upper()})
    if not c:
        raise HTTPException(status_code=400, detail="Ese cupón no existe. Revisa que esté bien escrito.")
    reasons = {
        "pausado": "Este cupón no está disponible en este momento.",
        "vencido": "Este cupón ya venció.",
        "agotado": "Este cupón ya alcanzó su límite de usos.",
        "programado": f"Este cupón será válido desde el {c.get('starts_at')}.",
    }
    status = coupon_status(c)
    if status != "activo":
        raise HTTPException(status_code=400, detail=reasons[status])
    if c["applies_to"] != "all" and c["applies_to"] != offer["plan"]:
        raise HTTPException(status_code=400, detail=f"Este cupón es válido para: {PLAN_LABELS[c['applies_to']].lower()}.")
    if c.get("allowed_emails") and user["email"].lower() not in c["allowed_emails"].split(", "):
        raise HTTPException(status_code=400, detail="Este cupón no está habilitado para tu cuenta.")
    if c.get("max_uses_per_user"):
        used = await db.coupon_redemptions.count_documents({"coupon_id": str(c["_id"]), "user_id": user["_id"]})
        if used >= c["max_uses_per_user"]:
            raise HTTPException(status_code=400, detail="Ya usaste este cupón.")
    if c.get("first_purchase_only") and await db.payments.find_one({"user_id": user["_id"], "status": "completed"}):
        raise HTTPException(status_code=400, detail="Este cupón es solo para tu primera compra.")
    listed = offer["amount_usd"]
    discount = round(listed * c["value"] / 100, 2) if c["discount_type"] == "percent" else min(round(c["value"], 2), listed)
    final = round(listed - discount, 2)
    return {
        **offer,
        "amount_usd": final,
        "amount_pen": round(final * offer["rate_pen_per_usd"], 2),
        "credits": offer["credits"] + int(c.get("bonus_credits") or 0),
        "coupon": {
            "id": str(c["_id"]),
            "code": c["code"],
            "label": coupon_label(c),
            "discount_usd": discount,
            "list_amount_usd": listed,
            "list_amount_pen": offer["amount_pen"],
            "bonus_credits": int(c.get("bonus_credits") or 0),
        },
    }


def coupon_fields(offer: dict) -> dict:
    c = offer.get("coupon")
    if not c:
        return {}
    return {"coupon_id": c["id"], "coupon_code": c["code"], "discount_usd": c["discount_usd"], "list_amount_usd": c["list_amount_usd"]}


async def record_redemption(pay: dict):
    if not pay.get("coupon_id"):
        return
    await db.coupon_redemptions.insert_one({
        "coupon_id": pay["coupon_id"],
        "code": pay["coupon_code"],
        "user_id": pay["user_id"],
        "user_email": pay["user_email"],
        "order_id": pay["order_id"],
        "concept": pay.get("concept"),
        "plan": pay.get("plan"),
        "discount_usd": pay.get("discount_usd", 0),
        "paid_usd": pay.get("amount_usd", 0),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    await db.coupons.update_one({"_id": ObjectId(pay["coupon_id"])}, {"$inc": {"uses": 1}})


@router.get("/public/promo")
async def public_promo():
    async for c in db.coupons.find({"featured": True, "active": True}).sort("created_at", -1):
        if coupon_status(c) == "activo":
            return {
                "code": c["code"],
                "label": coupon_label(c),
                "text": c.get("banner_text") or "",
                "expires_at": c.get("expires_at"),
                "applies_to": c["applies_to"],
                "first_purchase_only": bool(c.get("first_purchase_only")),
            }
    return None


@router.get("/admin/coupons")
async def list_coupons(user: dict = Depends(get_current_user)):
    require_admin(user)
    docs = await db.coupons.find({}).sort("created_at", -1).to_list(1000)
    rows = await db.coupon_redemptions.aggregate([
        {"$group": {"_id": "$coupon_id", "discount": {"$sum": "$discount_usd"}, "revenue": {"$sum": "$paid_usd"}, "users": {"$addToSet": "$user_id"}}},
    ]).to_list(1000)
    stats = {r["_id"]: r for r in rows}
    out = []
    for d in docs:
        s = stats.get(str(d["_id"]), {})
        out.append({
            **Coupon.from_mongo(d).model_dump(),
            "status": coupon_status(d),
            "label": coupon_label(d),
            "discount_given_usd": round(s.get("discount", 0), 2),
            "revenue_usd": round(s.get("revenue", 0), 2),
            "unique_users": len(s.get("users", [])),
        })
    return out


@router.get("/admin/coupons/generate-code")
async def generate_code(user: dict = Depends(get_current_user)):
    require_admin(user)
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return {"code": "OBS-" + "".join(secrets.choice(alphabet) for _ in range(6))}


@router.post("/admin/coupons")
async def create_coupon(data: CouponInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    coupon = Coupon(**_clean(data), created_at=datetime.now(timezone.utc).isoformat())
    try:
        result = await db.coupons.insert_one(coupon.to_mongo())
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Ya existe un cupón con ese código")
    coupon.id = str(result.inserted_id)
    return coupon.model_dump()


@router.put("/admin/coupons/{coupon_id}")
async def update_coupon(coupon_id: str, data: CouponInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    updates = {**_clean(data), "updated_at": datetime.now(timezone.utc).isoformat()}
    try:
        result = await db.coupons.update_one({"_id": ObjectId(coupon_id)}, {"$set": updates})
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Ya existe un cupón con ese código")
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cupón no encontrado")
    return {"message": "Cupón actualizado"}


@router.put("/admin/coupons/{coupon_id}/active")
async def set_coupon_active(coupon_id: str, data: ActiveInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    result = await db.coupons.update_one({"_id": ObjectId(coupon_id)}, {"$set": {"active": data.active}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Cupón no encontrado")
    return {"message": "Cupón activado" if data.active else "Cupón pausado"}


@router.delete("/admin/coupons/{coupon_id}")
async def delete_coupon(coupon_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    result = await db.coupons.delete_one({"_id": ObjectId(coupon_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cupón no encontrado")
    return {"message": "Cupón eliminado. El historial de canjes se conserva."}


@router.get("/admin/coupons/{coupon_id}/redemptions")
async def coupon_redemptions(coupon_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    docs = await db.coupon_redemptions.find({"coupon_id": coupon_id}).sort("created_at", -1).to_list(1000)
    return [
        {k: d.get(k) for k in ("user_email", "order_id", "concept", "plan", "discount_usd", "paid_usd", "created_at")}
        for d in docs
    ]
