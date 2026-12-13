from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from core import db
from security import get_current_user
from routes.case_tools import _get_case, _require_enabled
from routes.case_records import _facts, _ledger, _fmt, _safe
import case_templates as tpl

router = APIRouter(prefix="/cases")
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class TemplateInput(BaseModel):
    values: Dict[str, str] = Field(default_factory=dict, max_length=40)


async def _from_case(case_doc: dict) -> dict:
    case_id = str(case_doc["_id"])
    out = {"asunto": case_doc.get("title", "")}
    owner = await db.users.find_one({"_id": ObjectId(case_doc["user_id"])}) if ObjectId.is_valid(str(case_doc.get("user_id"))) else None
    if owner and owner.get("role") != "admin":
        billing = owner.get("billing") or {}
        out["remitente_nombre"] = billing.get("business_name") or billing.get("full_name") or owner.get("name", "")
        out["remitente_doc"] = billing.get("ruc") or billing.get("dni") or ""
        out["remitente_email"] = owner.get("email", "")
    ledger = await _ledger(case_doc)
    if ledger["saldo"] > 0:
        out["monto"] = f"{ledger['saldo']:.2f}"
        out["moneda"] = ledger["currency"]
    out["hechos"] = "\n".join(f"Con fecha {_fmt(f['date'])}: {f['text']}" for f in await _facts(case_id))
    return tpl.clean(out)


@router.get("/{case_id}/templates")
async def list_templates(case_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    from_case = await _from_case(case_doc)
    saved = tpl.clean(case_doc.get("template_data") or {})
    defaults = {"ciudad": "Lima", "moneda": "PEN", "plazo_dias": "5", "fecha": datetime.now(ZoneInfo("America/Lima")).date().isoformat()}
    return {
        "templates": tpl.catalog(),
        "values": {**defaults, **from_case, **saved},
        "from_case": [k for k in from_case if k not in saved],
    }


@router.post("/{case_id}/templates/{key}/docx")
async def download_template(case_id: str, key: str, data: TemplateInput, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    if key not in tpl.TEMPLATES:
        raise HTTPException(status_code=404, detail="Plantilla no disponible")
    values = tpl.clean(data.values)
    if values.get("monto"):
        try:
            if not 0 < float(values["monto"]) <= 1_000_000_000:
                raise ValueError
        except ValueError:
            raise HTTPException(status_code=400, detail="El monto debe ser un número mayor que cero")
    if values.get("plazo_dias") and not values["plazo_dias"].isdigit():
        raise HTTPException(status_code=400, detail="El plazo debe ser un número de días")
    keep = {k: v for k, v in values.items() if k != "fecha"}
    await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"template_data": {**(case_doc.get("template_data") or {}), **keep}}})
    name = f'{tpl.TEMPLATES[key]["label"]} - {case_doc["title"]}'
    return StreamingResponse(
        BytesIO(tpl.build_template_docx(key, values)),
        media_type=DOCX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{_safe(name, 70).replace(" ", "_")}.docx"'},
    )
