import html
import secrets
import shutil
import uuid
from pathlib import Path
from typing import List, Literal

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from ai_engine import classify_uploaded_documents
from core import db, get_app_settings, EXT_MIME, MAX_FILE_SIZE, UPLOAD_DIR
from email_service import send_email
from pdf_report import build_audit_pdf
from quote_pdf import build_quote_pdf
from routes.audit_clients import _advance, _get_client, _log, _now, _oid, _open_link, _quote_out
from security import get_current_user, rate_limit, require_admin

router = APIRouter(prefix="/admin/audit-clients")
public_router = APIRouter(prefix="/public/audit-intake")

FILES_DIR = UPLOAD_DIR / "audit_clients"
MAX_FILES_PER_CLIENT = 400


class PaymentInput(BaseModel):
    status: Literal["pendiente", "aprobado"]


class RequiredDoc(BaseModel):
    id: str = ""
    name: str = Field(min_length=2, max_length=120)
    received: bool = False


class RequiredDocsInput(BaseModel):
    items: List[RequiredDoc] = Field(max_length=60)


class ChargeInput(BaseModel):
    amount: float = Field(gt=0, le=10_000_000)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    concept: Literal["adelanto", "saldo", "otro"] = "adelanto"
    note: str = Field(default="", max_length=200)


class ImportInput(BaseModel):
    audit_id: str


class ContactedInput(BaseModel):
    template: str = Field(default="", max_length=80)


def _file_out(f: dict) -> dict:
    return {"id": str(f["_id"]), "filename": f["filename"], "size": f["size"], "created_at": f["created_at"], "source": f["source"],
            "imported_to": f.get("imported_to", [])}


async def _notify(background_tasks: BackgroundTasks, subject: str, text: str):
    cfg = await get_app_settings()
    background_tasks.add_task(
        send_email, cfg["forward_email"] or cfg["complaints_notify_email"], f"[onbuysolutions.com] {subject}",
        f"<p>{html.escape(text)}</p><p>Revisa su ficha en el panel → Auditorías → Clientes.</p>",
    )


async def _visible_quote(client_id: str):
    quotes = await db.audit_quotes.find({"client_id": client_id, "status": {"$in": ["enviada", "aceptada"]}}).sort("created_at", -1).to_list(50)
    return next((q for q in quotes if q["status"] == "aceptada"), quotes[0] if quotes else None)


async def build_portal(client: dict) -> dict:
    cid = str(client["_id"])
    cfg = await get_app_settings()
    quote = await _visible_quote(cid)
    accepted = bool(quote and quote["status"] == "aceptada")
    payment = client.get("payment") or {}
    stored = await db.audit_client_files.find({"client_id": cid}).sort("created_at", 1).to_list(MAX_FILES_PER_CLIENT + 50)
    files = [f for f in stored if f.get("kind") != "informe"]
    charges = client.get("charges") or []
    total = quote["total"] if accepted else 0
    paid = round(sum(c["amount"] for c in charges), 2)
    reqs = client.get("required_docs") or []
    ids = {r["id"] for r in reqs}
    items = []
    for r in reqs:
        own = [_file_out(f) for f in files if f["req_id"] == r["id"]]
        items.append({"id": r["id"], "name": r["name"], "manual": bool(r.get("received")), "received": bool(r.get("received") or own), "files": own})
    return {
        "client_name": client.get("full_name", ""), "company_name": client.get("company_name", ""), "stage": client.get("status"),
        "quote": _quote_out(quote) if quote else None,
        "payment": {
            "status": payment.get("status", "pendiente"), "reported_at": payment.get("reported_at"), "approved_at": payment.get("approved_at"),
            "bank_account": cfg["bank_account_pen"] if accepted else "", "whatsapp_number": cfg.get("whatsapp_number", ""),
        },
        "documents": {
            "enabled": payment.get("status") == "aprobado", "items": items,
            "others": [_file_out(f) for f in files if f["req_id"] not in ids],
        },
        "billing": {"total": total, "paid": paid, "balance": round(max(total - paid, 0), 2), "charges": charges},
        "reports": [_file_out(f) for f in stored if f.get("kind") == "informe"],
    }


async def _portal_client(token: str):
    link = await _open_link(token)
    if not link.get("client_id"):
        raise HTTPException(status_code=404, detail="Primero completa tus datos en este enlace.")
    client = await db.audit_clients.find_one({"_id": ObjectId(link["client_id"])})
    if not client:
        raise HTTPException(status_code=404, detail="Este enlace no es válido. Pide uno nuevo a OnBuySolutions.")
    return link, client


async def _client_file(client_id: str, file_id: str) -> dict:
    f = await db.audit_client_files.find_one({"_id": _oid(file_id, "Archivo"), "client_id": client_id})
    if not f:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    return f


async def _remove_file(f: dict):
    (FILES_DIR / f["client_id"] / f["stored_name"]).unlink(missing_ok=True)
    await db.audit_client_files.delete_one({"_id": f["_id"]})
    await db.audit_clients.update_one({"_id": ObjectId(f["client_id"])}, {"$set": {"docs_notified": False}})


@router.get("/{client_id}/portal")
async def admin_portal(client_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    return await build_portal(await _get_client(client_id))


@router.post("/{client_id}/payment")
async def set_payment(client_id: str, data: PaymentInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    now = _now()
    updates = {"payment.status": data.status, "updated_at": now}
    if data.status == "aprobado":
        updates.update({"payment.approved_at": now, "payment.approved_by": user["email"]})
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": updates})
    await _log(client["_id"], "Pago aprobado: el cliente ya puede subir sus documentos" if data.status == "aprobado" else "Pago devuelto a pendiente")
    if data.status == "aprobado":
        await _advance(client, "en_proceso", 4)
    return await build_portal(await _get_client(client_id))


@router.put("/{client_id}/required-docs")
async def set_required_docs(client_id: str, data: RequiredDocsInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    old_ids = {r["id"] for r in client.get("required_docs") or []}
    items = [{"id": d.id if d.id in old_ids else secrets.token_hex(4), "name": d.name.strip(), "received": d.received} for d in data.items]
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {"required_docs": items, "docs_notified": False, "updated_at": _now()}})
    return await build_portal(await _get_client(client_id))


@router.get("/{client_id}/files/{file_id}")
async def download_file(client_id: str, file_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    f = await _client_file(client_id, file_id)
    path = FILES_DIR / client_id / f["stored_name"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="El archivo ya no está en el servidor")
    return FileResponse(path, media_type=f["mime_type"], filename=f["filename"])


@router.delete("/{client_id}/files/{file_id}")
async def delete_file(client_id: str, file_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    await _remove_file(await _client_file(client_id, file_id))
    return {"message": "Archivo eliminado"}


@router.post("/{client_id}/charges")
async def add_charge(client_id: str, data: ChargeInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    charge = {"id": secrets.token_hex(4), **data.model_dump(), "note": data.note.strip(), "created_at": _now(), "created_by": user["email"]}
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$push": {"charges": charge}, "$set": {"updated_at": _now()}})
    await _log(client["_id"], f"Cobro registrado: {data.concept} por S/ {data.amount:.2f}")
    return await build_portal(await _get_client(client_id))


@router.delete("/{client_id}/charges/{charge_id}")
async def remove_charge(client_id: str, charge_id: str, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    charge = next((c for c in client.get("charges") or [] if c["id"] == charge_id), None)
    if not charge:
        raise HTTPException(status_code=404, detail="Cobro no encontrado")
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$pull": {"charges": {"id": charge_id}}})
    await _log(client["_id"], f"Cobro anulado: {charge['concept']} por S/ {charge['amount']:.2f}")
    return await build_portal(await _get_client(client_id))


@router.post("/{client_id}/contacted")
async def mark_contacted(client_id: str, data: ContactedInput, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {"last_contact_at": _now()}})
    await _log(client["_id"], f"Mensaje abierto para enviar al cliente{f': {data.template}' if data.template else ''}")
    return {"message": "Contacto registrado"}


async def _client_audit(client_id: str, audit_id: str) -> dict:
    audit = await db.audits.find_one({"_id": _oid(audit_id, "Auditoría"), "client_id": client_id})
    if not audit:
        raise HTTPException(status_code=404, detail="Auditoría no encontrada para este cliente")
    return audit


@router.post("/{client_id}/files/import")
async def import_files(client_id: str, data: ImportInput, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    audit = await _client_audit(client_id, data.audit_id)
    files = await db.audit_client_files.find(
        {"client_id": client_id, "kind": {"$ne": "informe"}, "imported_to": {"$ne": data.audit_id}}
    ).to_list(MAX_FILES_PER_CLIENT)
    audit_dir = UPLOAD_DIR / data.audit_id
    audit_dir.mkdir(exist_ok=True)
    created = []
    for f in files:
        source = FILES_DIR / client_id / f["stored_name"]
        if not source.exists():
            continue
        target = audit_dir / f"{uuid.uuid4().hex}{Path(f['stored_name']).suffix}"
        shutil.copyfile(source, target)
        result = await db.documents.insert_one({
            "audit_id": data.audit_id, "user_id": audit["user_id"], "filename": f["filename"], "stored_path": str(target),
            "mime_type": f["mime_type"], "category": "clasificando", "size": f["size"], "created_at": _now(),
        })
        created.append(str(result.inserted_id))
        await db.audit_client_files.update_one({"_id": f["_id"]}, {"$addToSet": {"imported_to": data.audit_id}})
    if created:
        background_tasks.add_task(classify_uploaded_documents, created)
        await _log(client["_id"], f"{len(created)} documento(s) del cliente pasados a la auditoría «{audit['condominium_name']} — {audit['period']}»")
    return {"imported": len(created), "portal": await build_portal(client)}


@router.post("/{client_id}/report")
async def deliver_report(client_id: str, file: UploadFile = File(None), audit_id: str = Form(""), user: dict = Depends(get_current_user)):
    require_admin(user)
    client = await _get_client(client_id)
    if file is not None:
        if Path(file.filename or "").suffix.lower() != ".pdf":
            raise HTTPException(status_code=400, detail="El informe debe ser un archivo PDF")
        content = await file.read(MAX_FILE_SIZE + 1)
        if not content or len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="El informe está vacío o supera los 20 MB")
        filename = Path(file.filename).name[:200]
    elif audit_id:
        audit = await _client_audit(client_id, audit_id)
        if not audit.get("analysis"):
            raise HTTPException(status_code=400, detail="Esa auditoría aún no tiene un informe generado")
        content = build_audit_pdf(audit, await db.documents.count_documents({"audit_id": audit_id}))
        filename = f"Informe de auditoría — {audit['condominium_name']} ({audit['period']}).pdf".replace("/", "-")
    else:
        raise HTTPException(status_code=400, detail="Sube el PDF del informe o elige una auditoría con informe generado")
    folder = FILES_DIR / client_id
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.pdf"
    (folder / stored_name).write_bytes(content)
    now = _now()
    await db.audit_client_files.insert_one({
        "client_id": client_id, "req_id": "", "kind": "informe", "filename": filename, "stored_name": stored_name,
        "mime_type": "application/pdf", "size": len(content), "source": "admin", "created_at": now,
    })
    await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {"report_delivered_at": now, "updated_at": now}})
    await _log(client["_id"], f"Informe «{filename}» publicado en el enlace del cliente")
    await _advance(client, "entregado", 5)
    return await build_portal(await _get_client(client_id))


@public_router.get("/{token}/reports/{file_id}", dependencies=[Depends(rate_limit("audit_portal_pdf", 30, 600))])
async def portal_report(token: str, file_id: str):
    _, client = await _portal_client(token)
    cid = str(client["_id"])
    f = await _client_file(cid, file_id)
    path = FILES_DIR / cid / f["stored_name"]
    if f.get("kind") != "informe" or not path.exists():
        raise HTTPException(status_code=404, detail="Informe no encontrado")
    if not client.get("report_downloaded_at"):
        await db.audit_clients.update_one({"_id": client["_id"]}, {"$set": {"report_downloaded_at": _now()}})
        await _log(client["_id"], "El cliente descargó su informe")
    return FileResponse(path, media_type="application/pdf", filename=f["filename"])


@public_router.get("/{token}/portal", dependencies=[Depends(rate_limit("audit_intake_view", 60, 600))])
async def portal_view(token: str):
    link = await _open_link(token)
    client = await db.audit_clients.find_one({"_id": ObjectId(link["client_id"])}) if link.get("client_id") else None
    if not client:
        return {"portal": None}
    portal = await build_portal(client)
    if not link.get("submitted_at") and not portal["quote"]:
        return {"portal": None}
    return {"portal": portal}


@public_router.get("/{token}/quotes/{quote_id}/pdf", dependencies=[Depends(rate_limit("audit_portal_pdf", 30, 600))])
async def portal_quote_pdf(token: str, quote_id: str):
    _, client = await _portal_client(token)
    quote = await db.audit_quotes.find_one({"_id": _oid(quote_id, "Cotización"), "client_id": str(client["_id"]), "status": {"$in": ["enviada", "aceptada"]}})
    if not quote:
        raise HTTPException(status_code=404, detail="Cotización no encontrada")
    return Response(
        build_quote_pdf(quote, client), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Cotizacion_{quote["number"]}.pdf"'},
    )


@public_router.post("/{token}/quotes/{quote_id}/accept", dependencies=[Depends(rate_limit("audit_portal_action", 20, 600))])
async def portal_accept_quote(token: str, quote_id: str, background_tasks: BackgroundTasks):
    link, client = await _portal_client(token)
    cid = str(client["_id"])
    query = {"_id": _oid(quote_id, "Cotización"), "client_id": cid}
    now = _now()
    result = await db.audit_quotes.update_one(
        {**query, "status": "enviada", "valid_until": {"$gte": now}},
        {"$set": {"status": "aceptada", "resolved_at": now, "accepted_by": "cliente (enlace)"}},
    )
    if result.modified_count == 0:
        quote = await db.audit_quotes.find_one(query)
        if not quote or quote["status"] != "aceptada":
            raise HTTPException(status_code=400, detail="Esta cotización ya no está vigente. Escríbenos y te enviamos una nueva.")
        return {"portal": await build_portal(client)}
    quote = await db.audit_quotes.find_one(query)
    await db.audit_links.update_one({"_id": link["_id"], "submitted_at": None}, {"$set": {"submitted_at": now}})
    await _log(client["_id"], f"El cliente aceptó la cotización {quote['number']} por el enlace")
    await _advance(client, "aceptado", 3)
    await _notify(background_tasks, f"Cotización {quote['number']} aceptada — {client.get('company_name') or client['full_name']}",
                  f"{client['full_name']} aceptó en línea la cotización {quote['number']} por S/ {quote['total']:.2f}.")
    return {"portal": await build_portal(await _get_client(cid))}


@public_router.post("/{token}/payment-reported", dependencies=[Depends(rate_limit("audit_portal_action", 20, 600))])
async def portal_payment_reported(token: str, background_tasks: BackgroundTasks):
    _, client = await _portal_client(token)
    cid = str(client["_id"])
    quote = await db.audit_quotes.find_one({"client_id": cid, "status": "aceptada"})
    if not quote:
        raise HTTPException(status_code=400, detail="Primero acepta la cotización.")
    now = _now()
    result = await db.audit_clients.update_one(
        {"_id": client["_id"], "payment.status": {"$nin": ["reportado", "aprobado"]}},
        {"$set": {"payment.status": "reportado", "payment.reported_at": now, "updated_at": now}},
    )
    if result.modified_count:
        await _log(client["_id"], "El cliente avisó que realizó el pago (pendiente de verificar)")
        await _notify(background_tasks, f"Pago por verificar — {client.get('company_name') or client['full_name']}",
                      f"{client['full_name']} indicó que ya pagó la cotización {quote['number']} (S/ {quote['total']:.2f}). Verifica el voucher y aprueba el pago en su ficha.")
    return {"portal": await build_portal(await _get_client(cid))}


@public_router.post("/{token}/documents", dependencies=[Depends(rate_limit("audit_portal_upload", 150, 600))])
async def portal_upload(token: str, background_tasks: BackgroundTasks, file: UploadFile = File(...), req_id: str = Form("")):
    _, client = await _portal_client(token)
    cid = str(client["_id"])
    if (client.get("payment") or {}).get("status") != "aprobado":
        raise HTTPException(status_code=403, detail="Podrás subir documentos cuando confirmemos tu pago.")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in EXT_MIME:
        raise HTTPException(status_code=400, detail=f"Formato no soportado: {ext or 'sin extensión'}. Usa PDF, imágenes, Excel o CSV.")
    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"El archivo {file.filename} supera los 20 MB")
    if not content:
        raise HTTPException(status_code=400, detail=f"El archivo {file.filename} está vacío")
    if await db.audit_client_files.count_documents({"client_id": cid}) >= MAX_FILES_PER_CLIENT:
        raise HTTPException(status_code=413, detail="Se alcanzó el máximo de archivos. Escríbenos para coordinar el resto.")
    reqs = client.get("required_docs") or []
    req = next((r for r in reqs if r["id"] == req_id), None)
    folder = FILES_DIR / cid
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (folder / stored_name).write_bytes(content)
    doc = {
        "client_id": cid, "req_id": req["id"] if req else "", "filename": Path(file.filename).name[:200], "stored_name": stored_name,
        "mime_type": EXT_MIME[ext], "size": len(content), "source": "enlace", "created_at": _now(),
    }
    await db.audit_client_files.insert_one(doc)
    await _log(client["_id"], f"El cliente subió «{doc['filename']}»" + (f" ({req['name']})" if req else ""))
    portal = await build_portal(client)
    items = portal["documents"]["items"]
    if items and all(i["received"] for i in items):
        claimed = await db.audit_clients.update_one({"_id": client["_id"], "docs_notified": {"$ne": True}}, {"$set": {"docs_notified": True}})
        if claimed.modified_count:
            await _notify(background_tasks, f"Documentos completos — {client.get('company_name') or client['full_name']}",
                          f"{client['full_name']} ya subió todos los documentos requeridos para su auditoría.")
    return {"portal": portal}


@public_router.delete("/{token}/documents/{file_id}", dependencies=[Depends(rate_limit("audit_portal_action", 60, 600))])
async def portal_delete_file(token: str, file_id: str):
    _, client = await _portal_client(token)
    f = await _client_file(str(client["_id"]), file_id)
    if f["source"] != "enlace":
        raise HTTPException(status_code=403, detail="Este archivo no se puede quitar desde aquí")
    await _remove_file(f)
    await _log(client["_id"], f"El cliente quitó «{f['filename']}»")
    return {"portal": await build_portal(client)}
