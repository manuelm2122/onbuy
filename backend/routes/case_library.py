import re
import asyncio
import zipfile
import tempfile
from pathlib import Path
from typing import List

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from core import db
from pydantic import BaseModel, Field

from core import logger
from security import get_current_user, rate_limit
from routes.case_tools import _get_case, _require_enabled
import case_library

router = APIRouter(prefix="/cases")
case_memory_dir = case_library.case_memory.CASES_DIR


class KeysInput(BaseModel):
    keys: List[str] = Field(min_length=1, max_length=500)


class SuggestInput(BaseModel):
    keys: List[str] = Field(default_factory=list, max_length=500)


class NameInput(BaseModel):
    key: str = Field(min_length=3, max_length=120)
    name: str = Field(min_length=1, max_length=150)


class NamesInput(BaseModel):
    items: List[NameInput] = Field(min_length=1, max_length=100)


class AnnexFileInput(BaseModel):
    stored_name: str = Field(min_length=5, max_length=80)


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


@router.get("/{case_id}/library")
async def get_library(case_id: str, trash: bool = False, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    return {
        "items": await case_library.listing(case_id, trash),
        "trash_count": await case_library.trash_count(case_id),
        "trash_days": case_library.TRASH_DAYS,
    }


@router.post("/{case_id}/library/trash")
async def trash_items(case_id: str, data: KeysInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    n = await case_library.trash(case_id, data.keys)
    if not n:
        raise HTTPException(status_code=404, detail="No se encontró ningún documento para eliminar")
    return {"count": n, "message": f"{_plural(n, 'documento enviado', 'documentos enviados')} a la papelera. Se borran solos en {case_library.TRASH_DAYS} días."}


@router.post("/{case_id}/library/restore")
async def restore_items(case_id: str, data: KeysInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    n = await case_library.restore(case_id, data.keys)
    if not n:
        raise HTTPException(status_code=404, detail="Esos documentos ya no están en la papelera")
    return {"count": n, "message": f"{_plural(n, 'documento restaurado', 'documentos restaurados')}"}


@router.post("/{case_id}/library/purge")
async def purge_items(case_id: str, data: KeysInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    n = await case_library.purge(case_id, data.keys)
    if not n:
        raise HTTPException(status_code=404, detail="Esos documentos ya no están en la papelera")
    return {"count": n, "message": f"{_plural(n, 'documento borrado', 'documentos borrados')} definitivamente"}


@router.put("/{case_id}/library/name")
async def rename_item(case_id: str, data: NameInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    name = await case_library.rename(case_id, data.key, data.name)
    if not name:
        raise HTTPException(status_code=400, detail="Escribe un nombre distinto al actual, de al menos 4 caracteres.")
    return {"name": name}


@router.post("/{case_id}/library/suggest-names", dependencies=[Depends(rate_limit("case-names", 10, 600))])
async def suggest_names(case_id: str, data: SuggestInput, user: dict = Depends(get_current_user)):
    _require_enabled(await _get_case(case_id, user), user)
    try:
        return {"suggestions": await case_library.suggest_names(case_id, data.keys)}
    except Exception as e:
        logger.error(f"No se pudieron proponer nombres en el caso {case_id}: {e}")
        raise HTTPException(status_code=502, detail="La IA no pudo proponer nombres en este momento. Inténtalo de nuevo en unos segundos.")


@router.post("/{case_id}/library/apply-names")
async def apply_names(case_id: str, data: NamesInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    n = 0
    for item in data.items:
        n += bool(await case_library.rename(case_id, item.key, item.name))
    return {"count": n, "message": f"{_plural(n, 'nombre actualizado', 'nombres actualizados')}"}


@router.get("/{case_id}/library/doc/{message_id}/{doc_index}")
async def get_document_text(case_id: str, message_id: str, doc_index: int, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    msg = await db.case_messages.find_one({"_id": ObjectId(message_id), "case_id": case_id}) if ObjectId.is_valid(message_id) else None
    blocks = case_library.DOC_RE.findall((msg or {}).get("content", ""))
    if not 0 <= doc_index < len(blocks):
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    return {"title": blocks[doc_index][0].strip() or "Documento sin título", "content": blocks[doc_index][1].strip()}


@router.put("/{case_id}/messages/{message_id}/annexes/{index}")
async def attach_annex(case_id: str, message_id: str, index: int, data: AnnexFileInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    msg = await db.case_messages.find_one({"_id": ObjectId(message_id), "case_id": case_id}) if ObjectId.is_valid(message_id) else None
    annexes = (msg or {}).get("annexes") or []
    f = await db.case_files.find_one({"case_id": case_id, "stored_name": data.stored_name})
    if not f or not 0 <= index < len(annexes) or annexes[index]["type"] != "missing":
        raise HTTPException(status_code=404, detail="Ese adjunto ya no está pendiente")
    annex = {"type": "file", "name": f["filename"], "stored_name": f["stored_name"], "wanted": annexes[index]["name"]}
    done = await db.case_messages.update_one({"_id": msg["_id"], f"annexes.{index}.type": "missing"}, {"$set": {f"annexes.{index}": annex}})
    if not done.modified_count:
        raise HTTPException(status_code=404, detail="Ese adjunto ya no está pendiente")
    return annex


def _zip_name(name: str, used: set) -> str:
    base = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", name).strip(" .")[:150] or "documento"
    stem, ext = (base[: base.rfind(".")], base[base.rfind("."):]) if "." in base[1:] else (base, "")
    candidate, n = base, 2
    while candidate.lower() in used:
        candidate, n = f"{stem} ({n}){ext}", n + 1
    used.add(candidate.lower())
    return candidate


def _build_zip(target: str, entries: list):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, source in entries:
            if isinstance(source, Path):
                z.write(source, name, compress_type=zipfile.ZIP_STORED)
            else:
                z.writestr(name, source)


@router.post("/{case_id}/library/zip")
async def download_selection(case_id: str, data: KeysInput, user: dict = Depends(get_current_user)):
    from consulting import _consulting_pdf
    case_doc = await _get_case(case_id, user)
    wanted, used, entries = set(data.keys), set(), []
    for d in await case_library.docs(case_id):
        if d["key"] in wanted:
            msg = await db.case_messages.find_one({"_id": ObjectId(d["message_id"])})
            body = case_library.DOC_RE.findall(msg["content"])[d["doc_index"]][1].strip()
            pdf = await asyncio.to_thread(_consulting_pdf, d["name"], body, case_id)
            entries.append((_zip_name(f"{d['name']}.pdf", used), pdf))
    for f in await case_library.files(case_id):
        path = case_memory_dir / case_id / f["stored_name"]
        if f["key"] in wanted and path.is_file():
            entries.append((_zip_name(f["name"], used), path))
    if not entries:
        raise HTTPException(status_code=404, detail="Esos documentos ya no están en la biblioteca")
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp.close()
    await asyncio.to_thread(_build_zip, tmp.name, entries)
    label = re.sub(r"[^\w\-]+", "_", case_doc["title"].encode("ascii", "ignore").decode())[:40] or "caso"
    return FileResponse(tmp.name, media_type="application/zip", filename=f"Documentos_{label}.zip", background=BackgroundTask(Path(tmp.name).unlink, missing_ok=True))
