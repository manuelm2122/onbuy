from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import db, get_app_settings
from security import get_current_user, require_admin

router = APIRouter(prefix="/admin/audit-tools")

FOLLOWUP_DAYS = 3


class RateTier(BaseModel):
    up_to: int = Field(ge=1, le=100000)
    price: float = Field(gt=0, le=10_000_000)


class RatesInput(BaseModel):
    tiers: List[RateTier] = Field(min_length=1, max_length=20)


def _days(iso: str, now: datetime) -> int:
    return (now - datetime.fromisoformat(iso)).days


@router.get("/rates")
async def get_rates(user: dict = Depends(get_current_user)):
    require_admin(user)
    doc = await db.settings.find_one({"_id": "audit_rates"})
    if doc:
        return {"tiers": doc["tiers"]}
    cfg = await get_app_settings()
    return {"tiers": [{"up_to": 49, "price": cfg["price_small"]}, {"up_to": 150, "price": cfg["price_medium"]}]}


@router.put("/rates")
async def set_rates(data: RatesInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    tiers = sorted((t.model_dump() for t in data.tiers), key=lambda t: t["up_to"])
    await db.settings.update_one({"_id": "audit_rates"}, {"$set": {"tiers": tiers}}, upsert=True)
    return {"tiers": tiers}


@router.get("/followups")
async def followups(user: dict = Depends(get_current_user)):
    require_admin(user)
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    clients = await db.audit_clients.find({"status": {"$nin": ["entregado", "cerrado"]}}, {"history": 0}).to_list(2000)
    ids = [str(c["_id"]) for c in clients]
    quotes = {}
    async for q in db.audit_quotes.find({"client_id": {"$in": ids}, "status": {"$in": ["enviada", "aceptada"]}}).sort("created_at", 1):
        quotes.setdefault(q["client_id"], {})[q["status"]] = q
    uploads = {}
    async for f in db.audit_client_files.find({"client_id": {"$in": ids}, "kind": {"$ne": "informe"}}, {"client_id": 1, "req_id": 1, "created_at": 1}):
        entry = uploads.setdefault(f["client_id"], {"reqs": set(), "last": ""})
        entry["reqs"].add(f["req_id"])
        entry["last"] = max(entry["last"], f["created_at"])
    links = {}
    async for link in db.audit_links.find({"client_id": {"$in": ids}, "submitted_at": None, "revoked": False, "expires_at": {"$gt": now_iso}}):
        links[link["client_id"]] = link

    items = []
    for c in clients:
        cid = str(c["_id"])
        contact = c.get("last_contact_at") or ""

        def add(kind, text, since, template=None, always=False):
            days = _days(max(since, contact), now)
            if always or days >= FOLLOWUP_DAYS:
                items.append({"client_id": cid, "client_name": c["full_name"], "company_name": c.get("company_name", ""),
                              "kind": kind, "text": text, "days": _days(since, now), "template": template})

        payment = c.get("payment") or {}
        q = quotes.get(cid, {})
        if payment.get("status") == "reportado":
            add("pago_por_verificar", "Avisó que pagó: verifica el voucher y aprueba el pago", payment["reported_at"], always=True)
        elif payment.get("status") == "aprobado":
            reqs = c.get("required_docs") or []
            up = uploads.get(cid, {"reqs": set(), "last": ""})
            pending = [r for r in reqs if not r.get("received") and r["id"] not in up["reqs"]]
            if not reqs:
                add("definir_documentos", "Pago aprobado: falta definir los documentos requeridos", payment["approved_at"], always=True)
            elif pending:
                add("documentos_pendientes", f"Faltan {len(pending)} de {len(reqs)} documentos", max(payment["approved_at"], up["last"]), "recordar_documentos")
        elif "aceptada" in q:
            add("pago_pendiente", f"Aceptó la cotización {q['aceptada']['number']} y aún no avisa el pago", q["aceptada"].get("resolved_at") or q["aceptada"]["created_at"], "pago")
        elif "enviada" in q:
            sent = q["enviada"]
            if sent["valid_until"] < now_iso:
                add("cotizacion_vencida", f"La cotización {sent['number']} venció sin respuesta", sent["valid_until"], "recordar_cotizacion", always=not contact or contact < sent["valid_until"])
            else:
                add("cotizacion_sin_respuesta", f"Cotización {sent['number']} sin respuesta", sent.get("sent_at") or sent["created_at"], "recordar_cotizacion")
        elif c.get("status") == "datos_recibidos":
            add("preparar_cotizacion", "Envió sus datos: falta preparar y enviar la cotización", c.get("updated_at") or c["created_at"], always=True)
        elif cid in links:
            add("datos_pendientes", "No ha completado sus datos en el enlace", links[cid]["created_at"], "enlace")
    items.sort(key=lambda i: -i["days"])
    return {"days": FOLLOWUP_DAYS, "items": items}
