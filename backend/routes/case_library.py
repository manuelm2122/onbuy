from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from core import logger
from security import get_current_user, rate_limit
from routes.case_tools import _get_case, _require_enabled
import case_library

router = APIRouter(prefix="/cases")


class KeysInput(BaseModel):
    keys: List[str] = Field(min_length=1, max_length=500)


class SuggestInput(BaseModel):
    keys: List[str] = Field(default_factory=list, max_length=500)


class NameInput(BaseModel):
    key: str = Field(min_length=3, max_length=120)
    name: str = Field(min_length=1, max_length=150)


class NamesInput(BaseModel):
    items: List[NameInput] = Field(min_length=1, max_length=100)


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
