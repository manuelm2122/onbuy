from datetime import datetime, timezone, timedelta

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import db, get_app_settings
from security import get_current_user, rate_limit
from routes.case_tools import _get_case, _require_enabled, _require_paid
import case_agent
import case_images
from credits import credits_left

router = APIRouter(prefix="/cases")


class ProposalEdit(BaseModel):
    data: dict


async def _summary(case_id: str) -> dict:
    from routes.case_records import CHECKLISTS
    case_doc = await db.cases.find_one({"_id": ObjectId(case_id)}, {"checklist": 1, "ledger_currency": 1}) or {}
    today = (datetime.now(timezone.utc) - timedelta(hours=5)).date().isoformat()
    events = await db.case_events.find({"case_id": case_id, "done": {"$ne": True}}).sort("date", 1).to_list(200)
    nxt = events[0] if events else None
    ledger = await db.case_ledger.find({"case_id": case_id}, {"type": 1, "amount": 1}).to_list(2000)
    saldo = sum(e["amount"] if e["type"] == "cargo" else -e["amount"] for e in ledger)
    checklist = case_doc.get("checklist") or {}
    items = checklist.get("items") or []
    return {
        "next_event": {"title": nxt["title"], "date": nxt["date"], "overdue": nxt["date"] < today} if nxt else None,
        "events_pending": len(events),
        "ledger": {"count": len(ledger), "saldo": round(saldo, 2)},
        "currency": case_doc.get("ledger_currency") or "PEN",
        "checklist": {"label": CHECKLISTS.get(checklist.get("tramite"), ("",))[0], "done": sum(1 for i in items if i["done"]), "total": len(items)},
        "facts": await db.case_facts.count_documents({"case_id": case_id}),
    }


async def _list(case_id: str) -> dict:
    ctx = await case_agent._ctx(case_id)
    docs = await db.case_proposals.find({"case_id": case_id, "status": {"$ne": "descartada"}}).sort("created_at", 1).to_list(500)
    items = []
    for p in docs:
        f = ctx["by_stored"].get(p["data"].get("stored_name") or "")
        items.append({
            "id": str(p["_id"]), "message_id": p.get("message_id"), "kind": p["kind"], "data": p["data"], "reason": p.get("reason", ""),
            "status": p["status"], "auto": bool(p.get("auto")), "source": p.get("source"), "file_name": f["filename"] if f else "",
            "created_at": p["created_at"],
        })
    return {"working": case_id in case_agent.working, "items": items, "summary": await _summary(case_id),
            "image_credits": case_images.image_credits(await get_app_settings())}


async def _proposal(case_id: str, proposal_id: str, status: str) -> dict:
    p = await db.case_proposals.find_one({"_id": ObjectId(proposal_id), "case_id": case_id}) if ObjectId.is_valid(proposal_id) else None
    if not p:
        raise HTTPException(status_code=404, detail="Sugerencia no encontrada")
    if p["status"] != status:
        raise HTTPException(status_code=409, detail="Esta sugerencia ya fue atendida")
    return p


async def _apply(case_doc: dict, user: dict, p: dict):
    if p["kind"] == "aviso":
        raise HTTPException(status_code=400, detail="Este aviso es solo informativo")
    if p["kind"] == "plazo":
        _require_paid(case_doc, user)
    if p["kind"] == "imagen" and user.get("role") != "admin" and credits_left(case_doc) <= 0:
        raise HTTPException(status_code=402, detail="No te quedan créditos en este chat. Agrega un paquete adicional para generar la imagen.")
    claimed = await db.case_proposals.update_one({"_id": p["_id"], "status": "pendiente"}, {"$set": {"status": "aplicando"}})
    if not claimed.modified_count:
        return
    try:
        result = await case_agent.apply(case_doc, p, user)
    except Exception as e:
        await db.case_proposals.update_one({"_id": p["_id"]}, {"$set": {"status": "pendiente"}})
        if isinstance(e, case_images.ImageError):
            raise HTTPException(status_code=503, detail=str(e))
        raise HTTPException(status_code=400, detail="No se pudo aplicar la sugerencia. Revisa sus datos.")
    await db.case_proposals.update_one({"_id": p["_id"]}, {"$set": {"status": "aplicada", "undo": result}})


@router.get("/{case_id}/proposals")
async def list_proposals(case_id: str, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    return await _list(case_id)


@router.post("/{case_id}/proposals/organize", dependencies=[Depends(rate_limit("case-organize", 6, 600))])
async def organize(case_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    case_agent.start(case_id)
    return await _list(case_id)


@router.post("/{case_id}/proposals/apply-all")
async def apply_all(case_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    pending = await db.case_proposals.find({"case_id": case_id, "status": "pendiente", "kind": {"$nin": ["aviso", "imagen"]}}).sort("created_at", 1).to_list(200)
    for p in pending:
        try:
            await _apply(await _get_case(case_id, user), user, p)
        except HTTPException:
            continue
    return await _list(case_id)


@router.put("/{case_id}/proposals/{proposal_id}")
async def edit_proposal(case_id: str, proposal_id: str, body: ProposalEdit, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    p = await _proposal(case_id, proposal_id, "pendiente")
    raw = {**p["data"], **body.data}
    if p["kind"] in ("hecho", "pago", "renombrar"):
        raw["stored_name"] = p["data"]["stored_name"]
    data = case_agent.validate(p["kind"], raw, await case_agent._ctx(case_id))
    if not data:
        raise HTTPException(status_code=400, detail="Revisa los datos: hay una fecha, un monto o un texto inválido.")
    await db.case_proposals.update_one({"_id": p["_id"]}, {"$set": {"data": data}})
    return await _list(case_id)


@router.post("/{case_id}/proposals/{proposal_id}/apply")
async def apply_proposal(case_id: str, proposal_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    await _apply(case_doc, user, await _proposal(case_id, proposal_id, "pendiente"))
    return await _list(case_id)


@router.post("/{case_id}/proposals/{proposal_id}/dismiss")
async def dismiss_proposal(case_id: str, proposal_id: str, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    p = await _proposal(case_id, proposal_id, "pendiente")
    await db.case_proposals.update_one({"_id": p["_id"]}, {"$set": {"status": "descartada"}})
    return await _list(case_id)


@router.post("/{case_id}/proposals/{proposal_id}/undo")
async def undo_proposal(case_id: str, proposal_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    p = await _proposal(case_id, proposal_id, "aplicada")
    if p["kind"] == "imagen":
        raise HTTPException(status_code=400, detail="Una imagen ya generada no se puede deshacer.")
    await case_agent.undo(case_doc, p)
    await db.case_proposals.update_one({"_id": p["_id"]}, {"$set": {"status": "deshecha"}})
    return await _list(case_id)
