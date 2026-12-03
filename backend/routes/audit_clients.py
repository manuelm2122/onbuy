import html
import secrets
from datetime import datetime, timezone, timedelta
from typing import List, Literal, Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, EmailStr, Field
from pymongo import ReturnDocument

from core import db, get_app_settings
from email_service import send_email
from models import BaseDocument
from quote_pdf import build_quote_pdf, quote_totals
from security import get_current_user, rate_limit, require_admin

router = APIRouter(prefix="/admin/audit-clients")
public_router = APIRouter(prefix="/public/audit-intake")

STATUSES = ("prospecto", "datos_recibidos", "cotizado", "aceptado", "en_proceso", "entregado", "cerrado")
LINK_DAYS = 30
QUOTE_FLOW = {"borrador": ("enviada", "anulada"), "enviada": ("aceptada", "rechazada", "anulada")}
QUOTE_STAGE = {"enviada": ("cotizado", 2), "aceptada": ("aceptado", 3)}
INTAKE_FIELDS = ("full_name", "dni", "phone", "email", "position", "company_name", "company_ruc", "company_address",
                 "district", "units", "period", "purpose", "docs_available", "billing_doc")


class AuditClientInput(BaseModel):
    full_name: str = Field(min_length=2)
    dni: str = ""
    phone: str = ""
    email: str = ""
    position: str = ""
    company_name: str = ""
    company_ruc: str = ""
    company_address: str = ""
    district: str = ""
    units: str = ""
    period: str = ""
    purpose: str = ""
    docs_available: str = ""
    billing_doc: str = ""
    status: str = "prospecto"
    notes: str = ""
    source: str = "manual"


class AuditClient(AuditClientInput, BaseDocument):
    case_id: Optional[str] = None
    client_message: str = ""
    history: List[dict] = []
    created_at: str
    updated_at: Optional[str] = None


class LinkInput(BaseModel):
    client_id: Optional[str] = None
    label: str = Field(default="", max_length=80)


class IntakeInput(BaseModel):
    full_name: str = Field(min_length=3, max_length=120)
    dni: str = Field(pattern=r"^\d{8}$")
    position: str = Field(default="", max_length=80)
    phone: str = Field(min_length=6, max_length=20)
    email: EmailStr
    company_name: str = Field(min_length=2, max_length=160)
    company_ruc: str = Field(default="", pattern=r"^(\d{11})?$")
    company_address: str = Field(default="", max_length=200)
    district: str = Field(default="", max_length=80)
    units: int = Field(ge=1, le=5000)
    period: str = Field(min_length=2, max_length=80)
    purpose: str = Field(default="", max_length=1000)
    docs_available: str = Field(default="", max_length=1000)
    billing_doc: Literal["boleta", "factura"]
    client_message: str = Field(default="", max_length=1000)


class QuoteItem(BaseModel):
    description: str = Field(min_length=2, max_length=300)
    amount: float = Field(gt=0)


class QuoteInput(BaseModel):
    items: List[QuoteItem] = Field(min_length=1, max_length=30)
    discount: float = Field(default=0, ge=0)
    delivery: str = Field(default="", max_length=300)
    payment_terms: str = Field(default="", max_length=500)
    valid_days: int = Field(default=15, ge=1, le=180)
    notes: str = Field(default="", max_length=1000)


class QuoteStatusInput(BaseModel):
    status: Literal["enviada", "aceptada", "rechazada", "anulada"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _oid(value: str, what: str = "Cliente") -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail=f"{what} no encontrado")


def _case_title(c: AuditClientInput) -> str:
    return f"Expediente — {c.company_name or c.full_name}"


def _case_description(c: AuditClientInput) -> str:
    rows = [
        ("Cliente", c.full_name), ("DNI", c.dni), ("Teléfono", c.phone), ("Correo", c.email), ("Cargo", c.position),
        ("Empresa o condominio a auditar", c.company_name), ("RUC", c.company_ruc), ("Dirección", c.company_address),
        ("Distrito", c.district), ("Unidades", c.units), ("Periodo", c.period), ("Motivo", c.purpose),
        ("Notas", c.notes),
    ]
    data = "; ".join(f"{k}: {v}" for k, v in rows if v)
    return f"Expediente interno de un cliente del servicio de auditorías (lo usa el equipo de OnBuySolutions, no el cliente). {data}"


async def _log(client_oid: ObjectId, text: str):
    await db.audit_clients.update_one({"_id": client_oid}, {"$push": {"history": {"at": _now(), "text": text}}})


async def _get_client(client_id: str) -> dict:
    found = await db.audit_clients.find({"_id": _oid(client_id)}).to_list(1)
    if not found:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return found[0]


async def _create_client(data: AuditClientInput, admin_id: str, admin_email: str, origin: str, extra: dict = None) -> AuditClient:
    now = _now()
    case = await db.cases.insert_one({
        "title": _case_title(data),
        "description": _case_description(data),
        "status": "activo",
        "user_id": admin_id,
        "owner_email": admin_email,
        "owner_role": "admin",
        "payment_status": "autorizada",
        "budget_usd": None,
        "spent_usd": 0.0,
        "created_at": now,
        "updated_at": now,
    })
    client = AuditClient(**data.model_dump(), **(extra or {}), case_id=str(case.inserted_id), created_at=now,
                         history=[{"at": now, "text": origin}])
    result = await db.audit_clients.insert_one(client.to_mongo())
    client.id = str(result.inserted_id)
    await db.cases.update_one({"_id": case.inserted_id}, {"$set": {"client_id": client.id}})
    return client


async def _advance(client: dict, status: str, rank: int):
    if client.get("status") in STATUSES[:rank]:
        await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {"status": status, "updated_at": _now()}})


def _link_out(link: dict, names: dict = None) -> dict:
    expired = link["expires_at"] < _now()
    state = "anulado" if link.get("revoked") else "completado" if link.get("submitted_at") else "vencido" if expired else "pendiente"
    return {
        "id": str(link["_id"]), "token": link["token"], "label": link.get("label", ""), "state": state,
        "client_id": link.get("client_id"), "client_name": (names or {}).get(link.get("client_id")),
        "created_at": link["created_at"], "expires_at": link["expires_at"], "submitted_at": link.get("submitted_at"),
    }


def _quote_out(q: dict) -> dict:
    status = q["status"]
    if status == "enviada" and q["valid_until"] < _now():
        status = "vencida"
    return {
        "id": str(q["_id"]), "number": q["number"], "status": status, "items": q["items"], "discount": q["discount"],
        "gross": q["gross"], "base": q["base"], "igv": q["igv"], "total": q["total"],
        "delivery": q["delivery"], "payment_terms": q["payment_terms"], "valid_days": q["valid_days"], "valid_until": q["valid_until"],
        "notes": q["notes"], "created_at": q["created_at"], "sent_at": q.get("sent_at"), "resolved_at": q.get("resolved_at"),
    }


def _quote_fields(data: QuoteInput, created_at: str) -> dict:
    items = [i.model_dump() for i in data.items]
    totals = quote_totals(items, data.discount)
    if totals["total"] <= 0:
        raise HTTPException(status_code=400, detail="El descuento no puede ser igual o mayor que el total")
    valid_until = (datetime.fromisoformat(created_at) + timedelta(days=data.valid_days)).isoformat()
    return {**data.model_dump(exclude={"items"}), "items": items, **totals, "valid_until": valid_until}


@router.get("")
async def list_clients(user: dict = Depends(get_current_user)):
    require_admin(user)
    docs = await db.audit_clients.find({}, {"history": 0}).sort("created_at", -1).to_list(2000)
    return [AuditClient.from_mongo(d).model_dump() for d in docs]


@router.post("")
async def create_client(data: AuditClientInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    if data.status not in STATUSES:
        raise HTTPException(status_code=400, detail="Estado inválido")
    email = data.email.strip().lower()
    if email:
        existing = await db.audit_clients.find_one({"email": email})
        if existing:
            return {**AuditClient.from_mongo(existing).model_dump(), "already_existed": True}
    data.email = email
    client = await _create_client(data, user["_id"], user["email"], "Ficha creada por el administrador")
    return {**client.model_dump(), "already_existed": False}


@router.get("/links")
async def list_links(user: dict = Depends(get_current_user)):
    require_admin(user)
    links = await db.audit_links.find({}).sort("created_at", -1).to_list(100)
    ids = [ObjectId(link["client_id"]) for link in links if link.get("client_id")]
    names = {str(c["_id"]): c["full_name"] async for c in db.audit_clients.find({"_id": {"$in": ids}}, {"full_name": 1})}
    return [_link_out(link, names) for link in links]


@router.post("/links")
async def create_link(data: LinkInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    now = datetime.now(timezone.utc)
    if data.client_id:
        client = await _get_client(data.client_id)
        await db.audit_links.update_many(
            {"client_id": data.client_id, "submitted_at": None, "revoked": False}, {"$set": {"revoked": True}}
        )
        await _log(client["_id"], "Enlace de recolección de datos generado")
    link = {
        "token": secrets.token_urlsafe(24), "client_id": data.client_id, "label": data.label.strip(),
        "created_by": user["_id"], "created_by_email": user["email"],
        "created_at": now.isoformat(), "expires_at": (now + timedelta(days=LINK_DAYS)).isoformat(),
        "submitted_at": None, "revoked": False,
    }
    link["_id"] = (await db.audit_links.insert_one(link)).inserted_id
    return _link_out(link)


@router.post("/links/{link_id}/revoke")
async def revoke_link(link_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    result = await db.audit_links.update_one({"_id": _oid(link_id, "Enlace"), "submitted_at": None}, {"$set": {"revoked": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Enlace no encontrado o ya completado")
    return {"message": "Enlace anulado"}


@router.get("/{client_id}")
async def get_client(client_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    doc = await _get_client(client_id)
    audits = await db.audits.find({"client_id": client_id}).sort("created_at", -1).to_list(200)
    quotes = await db.audit_quotes.find({"client_id": client_id}).sort("created_at", -1).to_list(200)
    links = await db.audit_links.find({"client_id": client_id}).sort("created_at", -1).to_list(20)
    return {
        "client": AuditClient.from_mongo(doc).model_dump(),
        "audits": [
            {"id": str(a["_id"]), "condominium_name": a["condominium_name"], "period": a["period"], "status": a.get("status"), "created_at": a["created_at"]}
            for a in audits
        ],
        "quotes": [_quote_out(q) for q in quotes],
        "links": [_link_out(link) for link in links],
    }


@router.put("/{client_id}")
async def update_client(client_id: str, data: AuditClientInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    if data.status not in STATUSES:
        raise HTTPException(status_code=400, detail="Estado inválido")
    data.email = data.email.strip().lower()
    updates = {**data.model_dump(exclude={"source"}), "updated_at": _now()}
    doc = await db.audit_clients.find_one_and_update({"_id": _oid(client_id)}, {"$set": updates})
    if not doc:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if doc.get("status") != data.status:
        await _log(doc["_id"], f"Etapa cambiada a «{data.status.replace('_', ' ')}»")
    if doc.get("case_id"):
        await db.cases.update_one(
            {"_id": ObjectId(doc["case_id"])},
            {"$set": {"title": _case_title(data), "description": _case_description(data)}},
        )
    return AuditClient.from_mongo(await db.audit_clients.find_one({"_id": doc["_id"]})).model_dump()


@router.delete("/{client_id}")
async def delete_client(client_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    result = await db.audit_clients.delete_one({"_id": _oid(client_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return {"message": "Ficha eliminada. El expediente y las auditorías se conservan."}


@router.post("/{client_id}/quotes")
async def create_quote(client_id: str, data: QuoteInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    now = _now()
    year = now[:4]
    counter = await db.counters.find_one_and_update(
        {"_id": f"audit-quote-{year}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    quote = {
        "client_id": client_id, "number": f"COT-{year}-{counter['seq']:03d}", "status": "borrador",
        **_quote_fields(data, now), "created_at": now, "created_by": user["email"],
    }
    quote["_id"] = (await db.audit_quotes.insert_one(quote)).inserted_id
    await _log(client["_id"], f"Cotización {quote['number']} creada por S/ {quote['total']:.2f}")
    return _quote_out(quote)


@router.put("/{client_id}/quotes/{quote_id}")
async def update_quote(client_id: str, quote_id: str, data: QuoteInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    query = {"_id": _oid(quote_id, "Cotización"), "client_id": client_id}
    quote = await db.audit_quotes.find_one(query)
    if not quote:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    if quote["status"] != "borrador":
        raise HTTPException(status_code=400, detail="Solo se puede editar una cotización en borrador")
    quote.update(_quote_fields(data, quote["created_at"]))
    await db.audit_quotes.replace_one(query, quote)
    return _quote_out(quote)


@router.post("/{client_id}/quotes/{quote_id}/status")
async def set_quote_status(client_id: str, quote_id: str, data: QuoteStatusInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    query = {"_id": _oid(quote_id, "Cotización"), "client_id": client_id}
    quote = await db.audit_quotes.find_one(query)
    if not quote:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    if data.status not in QUOTE_FLOW.get(quote["status"], ()):
        raise HTTPException(status_code=400, detail=f"Una cotización «{quote['status']}» no puede pasar a «{data.status}»")
    stamp = "sent_at" if data.status == "enviada" else "resolved_at"
    quote.update({"status": data.status, stamp: _now()})
    await db.audit_quotes.update_one(query, {"$set": {"status": data.status, stamp: quote[stamp]}})
    await _log(client["_id"], f"Cotización {quote['number']} marcada como {data.status}")
    if data.status in QUOTE_STAGE:
        await _advance(client, *QUOTE_STAGE[data.status])
    return _quote_out(quote)


@router.get("/{client_id}/quotes/{quote_id}/pdf")
async def quote_pdf(client_id: str, quote_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    quote = await db.audit_quotes.find_one({"_id": _oid(quote_id, "Cotización"), "client_id": client_id})
    if not quote:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    return Response(
        build_quote_pdf(quote, client), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Cotizacion_{quote["number"]}.pdf"'},
    )


async def _open_link(token: str) -> dict:
    link = await db.audit_links.find_one({"token": token})
    if not link or link.get("revoked"):
        raise HTTPException(status_code=404, detail="Este enlace no es válido. Pide uno nuevo a OnBuySolutions.")
    if not link.get("submitted_at") and link["expires_at"] < _now():
        raise HTTPException(status_code=410, detail="Este enlace ha vencido. Pide uno nuevo a OnBuySolutions.")
    return link


@public_router.get("/{token}", dependencies=[Depends(rate_limit("audit_intake_view", 60, 600))])
async def intake_view(token: str):
    link = await _open_link(token)
    prefill = {}
    if link.get("client_id") and not link.get("submitted_at"):
        client = await db.audit_clients.find_one({"_id": ObjectId(link["client_id"])}) or {}
        prefill = {k: client.get(k, "") for k in INTAKE_FIELDS}
    return {"submitted": bool(link.get("submitted_at")), "submitted_at": link.get("submitted_at"), "prefill": prefill}


@public_router.post("/{token}", dependencies=[Depends(rate_limit("audit_intake_submit", 10, 600))])
async def intake_submit(token: str, data: IntakeInput, background_tasks: BackgroundTasks):
    link = await _open_link(token)
    now = _now()
    claimed = await db.audit_links.update_one({"_id": link["_id"], "submitted_at": None}, {"$set": {"submitted_at": now}})
    if claimed.modified_count == 0:
        raise HTTPException(status_code=409, detail="Ya recibimos tus datos con este enlace.")
    fields = {**data.model_dump(), "email": data.email.lower(), "units": str(data.units)}
    client = await db.audit_clients.find_one({"_id": ObjectId(link["client_id"])}) if link.get("client_id") else None
    if client:
        await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {**fields, "updated_at": now}})
        await _log(client["_id"], "El cliente completó sus datos por el enlace")
        await _advance(client, "datos_recibidos", 1)
        merged = AuditClientInput(**{**{k: client.get(k, "") for k in AuditClientInput.model_fields if k in client}, **{k: v for k, v in fields.items() if k != "client_message"}})
        if client.get("case_id"):
            await db.cases.update_one({"_id": ObjectId(client["case_id"])}, {"$set": {"title": _case_title(merged), "description": _case_description(merged)}})
    else:
        message = fields.pop("client_message")
        created = await _create_client(
            AuditClientInput(**fields, status="datos_recibidos", source="enlace"),
            link["created_by"], link["created_by_email"], "Ficha creada con los datos enviados por el enlace",
            {"client_message": message},
        )
        await db.audit_links.update_one({"_id": link["_id"]}, {"$set": {"client_id": created.id}})
    cfg = await get_app_settings()
    rows = "".join(f"<br>{html.escape(k)}: {html.escape(str(v))}" for k, v in (
        ("Cliente", data.full_name), ("DNI", data.dni), ("Teléfono", data.phone), ("Correo", data.email),
        ("Condominio o empresa", data.company_name), ("Unidades", data.units), ("Periodo", data.period),
        ("Comprobante", data.billing_doc),
    ))
    background_tasks.add_task(
        send_email,
        cfg["forward_email"] or cfg["complaints_notify_email"],
        f"[onbuysolutions.com] Datos para cotizar recibidos — {data.company_name}",
        f"<p>Un cliente completó el formulario de datos para cotizar una auditoría.</p><p>{rows[4:]}</p>"
        "<p>Revisa su ficha en el panel → Auditorías → Clientes para preparar la cotización.</p>",
    )
    return {"message": "Datos recibidos"}
