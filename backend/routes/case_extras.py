import re
import json
import uuid
import shutil
import asyncio
import zipfile
import secrets
import tempfile
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone, timedelta

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from core import db, UPLOAD_DIR, logger
from security import get_current_user, rate_limit
from consulting import CASE_EXT_MIME, MAX_CASE_FILE_SIZE, DOC_BLOCK_RE, export_response
from routes.case_tools import _get_case, _require_enabled
from credits import check_upload_cap
import case_memory
import case_agent
import case_routes
import case_media
from gemini_chat import FileContentWithMimeType

router = APIRouter(prefix="/cases")
public_router = APIRouter(prefix="/public/case-share", dependencies=[Depends(rate_limit("case-share", 120, 600))])
cases_dir = UPLOAD_DIR / "cases"

SHARE_DAYS = 30
WA_LINE_RE = re.compile(r"^\u200e?\[?\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}", re.MULTILINE)
WA_CHUNK = 50000
WA_MAX_CHUNKS = 6
WA_MAX_MEDIA = 40
MEDIA_PREFIXES = ("audio/", "video/")
TRANSCRIBE_INLINE = 19 * 1024 * 1024
MAX_SEGMENTS = 24
DICTATION_MAX = 12 * 1024 * 1024
CHUNK_MAX = 8 * 1024 * 1024
MAX_CHUNKS = 100
BIG_FILE_MAX = 500 * 1024 * 1024
UPLOAD_ID_RE = re.compile(r"^[a-f0-9]{32}$")
chunks_dir = Path(tempfile.gettempdir()) / "onbuy_case_chunks"

WA_SYSTEM = "Extraes de un chat de WhatsApp los hechos relevantes para un expediente legal en el Perú. No inventas nada. Respondes ÚNICAMENTE un arreglo JSON válido."
WA_PROMPT = """CASO: {title}. {description}

Este es un fragmento de un chat de WhatsApp exportado (las fechas están en formato día/mes/año). Extrae como máximo 15 hechos relevantes para el caso: acuerdos, pagos, montos, reconocimientos de deuda, amenazas, incumplimientos, entregas, fechas pactadas. Ignora saludos y conversación sin valor probatorio.
Formato exacto:
[{{"kind":"hecho","date":"AAAA-MM-DD","text":"hecho en tercera persona y redacción formal, indicando quién lo dijo o hizo y citando entre comillas la frase clave","file":"nombre exacto del archivo adjunto mencionado en ese mensaje o \\"\\"","reason":"mensaje de (autor) a las hh:mm"}}]
Si no hay hechos relevantes responde [].

CHAT:
{chat}"""

T_SYSTEM = "Transcribes audios y videos para un expediente legal en el Perú. Tu transcripción es literal: no resumes, no corriges y no inventas."
T_PROMPT = """Transcribe de forma literal el archivo adjunto "{name}".
Formato: una línea por intervención, así: **[mm:ss] Hablante 1:** texto. Usa [h:mm:ss] si dura más de una hora. Si se menciona el nombre de quien habla, úsalo en lugar de "Hablante 1". Marca [inaudible] donde no se entienda y describe entre corchetes los sonidos relevantes.
Al final añade la sección "### Puntos clave" con hasta 5 viñetas, cada una con su minuto y segundo.
Si el archivo no contiene voz, responde solo: SIN VOZ."""
T_PART_PROMPT = """Transcribe de forma literal este audio: es la parte {n} de {total} de la grabación "{name}".
Formato: una línea por intervención, así: **[mm:ss] Hablante 1:** texto, contando el tiempo desde el inicio de esta parte. Si se menciona el nombre de quien habla, úsalo en lugar de "Hablante 1". Marca [inaudible] donde no se entienda y describe entre corchetes los sonidos relevantes.
No añadas títulos, resúmenes ni comentarios. Si esta parte no contiene voz, responde solo: SIN VOZ."""
T_KEYS_PROMPT = """De esta transcripción escribe únicamente la sección "### Puntos clave" con hasta 8 viñetas, cada una con su marca de tiempo tal como aparece en el texto. No inventes nada.

TRANSCRIPCIÓN:
"""
D_SYSTEM = "Conviertes a texto el dictado de voz de un cliente que escribe a su asesor legal en el Perú. No respondes ni comentas: solo transcribes."
D_PROMPT = "Transcribe este dictado en español con puntuación correcta. Devuelve solo el texto dictado, sin comillas ni marcas de tiempo. Si no hay voz, responde solo: SIN VOZ."


class StageInput(BaseModel):
    stage: int = Field(ge=0, le=20)


class TranscribeInput(BaseModel):
    stored_name: str = Field(min_length=5, max_length=80)


class RenameInput(BaseModel):
    name: str = Field(min_length=1, max_length=150)


class UploadCompleteInput(BaseModel):
    upload_id: str
    total_chunks: int = Field(ge=1, le=MAX_CHUNKS)
    filename: str = Field(min_length=1, max_length=255)
    batch_id: str = Field(min_length=6, max_length=40)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------- RUTA DEL CASO ----------

@router.put("/{case_id}/stage")
async def set_stage(case_id: str, data: StageInput, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    route = case_routes.route_out(case_doc)
    if not route or data.stage >= len(route["stages"]):
        raise HTTPException(status_code=400, detail="Este caso no tiene esa etapa en su ruta")
    await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"stage": data.stage, "updated_at": _now()}})
    return {**route, "current": data.stage}


# ---------- IMPORTAR CHAT DE WHATSAPP ----------

def _store(case_id: str, filename: str, content: bytes) -> dict:
    ext = Path(filename).suffix.lower()
    stored = f"{uuid.uuid4().hex}{ext}"
    folder = cases_dir / case_id
    folder.mkdir(exist_ok=True)
    (folder / stored).write_bytes(content)
    return {"filename": Path(filename).name[:150], "stored_name": stored, "mime_type": CASE_EXT_MIME[ext], "size": len(content), "kind": "upload"}


def _read_export(filename: str, content: bytes):
    if Path(filename).suffix.lower() != ".zip":
        return filename, content, []
    try:
        archive = zipfile.ZipFile(BytesIO(content))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="El archivo ZIP está dañado")
    chat, media = None, []
    for info in archive.infolist():
        ext = Path(info.filename).suffix.lower()
        if info.is_dir() or info.file_size > MAX_CASE_FILE_SIZE:
            continue
        if ext == ".txt" and chat is None:
            chat = (Path(info.filename).name, archive.read(info))
        elif ext in CASE_EXT_MIME and ext != ".txt" and len(media) < WA_MAX_MEDIA:
            media.append((Path(info.filename).name, archive.read(info)))
    if not chat:
        raise HTTPException(status_code=400, detail="El ZIP no contiene el archivo de texto del chat")
    return chat[0], chat[1], media


async def _extract_whatsapp(case_id: str, chat_name: str, text: str):
    try:
        case_doc = await db.cases.find_one({"_id": ObjectId(case_id)})
        for start in range(0, min(len(text), WA_CHUNK * WA_MAX_CHUNKS), WA_CHUNK):
            raw = await case_memory._ask(case_id, WA_SYSTEM, WA_PROMPT.format(
                title=case_doc.get("title", ""), description=case_doc.get("description") or "", chat=text[start:start + WA_CHUNK],
            ))
            match = re.search(r"\[.*\]", raw, re.DOTALL)
            items = [x for x in json.loads(match.group(0)) if isinstance(x, dict) and x.get("kind") == "hecho"] if match else []
            for item in items:
                item["file"] = item.get("file") or chat_name
            await case_agent.create(case_id, items, None, "whatsapp", limits={"hecho": 15})
    except Exception as e:
        logger.error(f"No se pudo analizar el chat de WhatsApp del caso {case_id}: {e}")
    finally:
        case_agent.working.discard(case_id)


@router.post("/{case_id}/import-whatsapp", dependencies=[Depends(rate_limit("case-whatsapp", 6, 600))])
async def import_whatsapp(case_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    if Path(file.filename).suffix.lower() not in (".txt", ".zip"):
        raise HTTPException(status_code=400, detail="Sube el archivo .txt o .zip que genera WhatsApp al exportar el chat")
    content = await file.read()
    if len(content) > MAX_CASE_FILE_SIZE:
        raise HTTPException(status_code=400, detail="El archivo supera los 50MB. Exporta el chat sin archivos multimedia.")
    chat_name, chat_bytes, media = _read_export(file.filename, content)
    text = chat_bytes.decode("utf-8", errors="ignore")
    lines = len(WA_LINE_RE.findall(text))
    if lines < 3:
        raise HTTPException(status_code=400, detail="Este archivo no parece un chat exportado de WhatsApp")
    if case_id in case_agent.working:
        raise HTTPException(status_code=409, detail="El agente todavía está ordenando el expediente. Espera a que termine.")
    await check_upload_cap(case_doc, user, len(chat_bytes) + sum(len(c) for _, c in media))
    if not chat_name.lower().startswith("chat"):
        chat_name = f"Chat de WhatsApp - {chat_name}"
    attachments = [_store(case_id, chat_name, chat_bytes)] + [_store(case_id, name, data) for name, data in media]
    now = _now()
    await db.case_messages.insert_one({
        "case_id": case_id, "role": "user", "content": "Chat de WhatsApp importado al expediente.", "attachments": attachments,
        "kind": "upload", "batch_id": f"wa-{uuid.uuid4().hex[:10]}", "created_at": now,
    })
    await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"updated_at": now}})
    await case_memory.register_files(case_id, attachments)
    case_agent.working.add(case_id)
    case_memory.spawn(_extract_whatsapp(case_id, attachments[0]["filename"], text))
    return {"messages": lines, "media": len(media), "truncated": len(text) > WA_CHUNK * WA_MAX_CHUNKS}


# ---------- TRANSCRIPCIÓN ----------

async def _transcribe_long(case_id: str, f: dict) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        parts = await asyncio.to_thread(case_media.audio_segments, cases_dir / case_id / f["stored_name"], Path(tmp))
        texts = []
        for i, part in enumerate(parts[:MAX_SEGMENTS]):
            raw = await case_memory._ask(case_id, T_SYSTEM, T_PART_PROMPT.format(n=i + 1, total=len(parts), name=f["filename"]),
                                         [FileContentWithMimeType(file_path=str(part), mime_type="audio/mpeg")])
            if len(raw) >= 20:
                texts.append(case_media.shift_timestamps(raw, i * case_media.SEGMENT_SECONDS))
    body = "\n".join(texts)
    if not body:
        return ""
    keys = await case_memory._ask(case_id, T_SYSTEM, T_KEYS_PROMPT + body[:300000])
    hours = MAX_SEGMENTS * case_media.SEGMENT_SECONDS // 3600
    cut = f"\n\n*La grabación dura más de {hours} horas: solo se transcribieron las primeras {hours}.*" if len(parts) > MAX_SEGMENTS else ""
    return f"{body}\n\n{keys}{cut}"


async def _transcribe(case_id: str, f: dict):
    key = {"case_id": case_id, "stored_name": f["stored_name"]}
    try:
        if (f.get("size") or 0) > TRANSCRIBE_INLINE:
            text = await _transcribe_long(case_id, f)
        else:
            files = await case_memory.file_contents([f], cases_dir / case_id)
            text = await case_memory._ask(case_id, T_SYSTEM, T_PROMPT.format(name=f["filename"]), files)
        if len(text) < 20:
            raise RuntimeError("sin voz o respuesta vacía")
        text = re.sub(r"(?<!\n)\n(?=\*\*\[)", "\n\n", text)
        content = (
            f"## Transcripción de {f['filename']}\n\n*Transcripción automática hecha por IA, con marcas de minuto y segundo. Puede contener errores: "
            f"compárala con la grabación original antes de usarla como prueba.*\n\n{text}"
        )
        now = _now()
        await db.case_messages.insert_one({"case_id": case_id, "role": "assistant", "content": content, "attachments": [], "kind": "record", "created_at": now})
        await db.cases.update_one({"_id": ObjectId(case_id)}, {"$set": {"updated_at": now}})
        await db.case_files.update_one(key, {"$set": {"transcript": "listo"}})
    except Exception as e:
        logger.error(f"No se pudo transcribir {f['stored_name']} del caso {case_id}: {e}")
        await db.case_files.update_one(key, {"$set": {"transcript": "error"}})


@router.post("/{case_id}/transcribe", dependencies=[Depends(rate_limit("case-transcribe", 10, 3600))])
async def transcribe(case_id: str, data: TranscribeInput, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    f = await db.case_files.find_one({"case_id": case_id, "stored_name": data.stored_name})
    if not f or not (cases_dir / case_id / f["stored_name"]).is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    if not (f.get("mime_type") or "").startswith(MEDIA_PREFIXES):
        raise HTTPException(status_code=400, detail="Solo se transcriben audios y videos")
    claimed = await db.case_files.update_one({"_id": f["_id"], "transcript": {"$ne": "pendiente"}}, {"$set": {"transcript": "pendiente"}})
    if claimed.modified_count:
        case_memory.spawn(_transcribe(case_id, f))
    return {"message": "Transcripción en curso. Aparecerá en la conversación del caso en unos minutos."}


@router.post("/{case_id}/dictation", dependencies=[Depends(rate_limit("case-dictation", 40, 3600))])
async def dictation(case_id: str, file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    content = await file.read(DICTATION_MAX + 1)
    if not content or len(content) > DICTATION_MAX:
        raise HTTPException(status_code=400, detail="La grabación está vacía o es demasiado larga. Dicta mensajes de hasta 3 minutos.")
    with tempfile.TemporaryDirectory() as tmp:
        source, audio = Path(tmp) / "dictado", Path(tmp) / "dictado.mp3"
        source.write_bytes(content)
        try:
            await asyncio.to_thread(case_media.to_mp3, source, audio)
        except Exception:
            raise HTTPException(status_code=400, detail="No se pudo leer la grabación. Inténtalo otra vez.")
        try:
            text = await case_memory._ask(case_id, D_SYSTEM, D_PROMPT, [FileContentWithMimeType(file_path=str(audio), mime_type="audio/mpeg")])
        except Exception as e:
            logger.error(f"No se pudo convertir el dictado del caso {case_id}: {e}")
            raise HTTPException(status_code=502, detail="No se pudo convertir tu voz a texto. Inténtalo otra vez.")
    text = text.strip().strip('"')
    if not text or text.upper().startswith("SIN VOZ"):
        raise HTTPException(status_code=422, detail="No se escuchó ninguna voz en la grabación.")
    return {"text": text}


# ---------- RENOMBRAR Y SUBIDA POR PARTES ----------

@router.put("/{case_id}/files/{stored_name}/name")
async def rename_case_file(case_id: str, stored_name: str, data: RenameInput, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    f = await db.case_files.find_one({"case_id": case_id, "stored_name": stored_name})
    if not f:
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    name = case_agent.clean_name(data.name, f["filename"])
    if not name:
        raise HTTPException(status_code=400, detail="Escribe un nombre distinto al actual, de al menos 4 caracteres.")
    await case_agent.rename_file(case_id, stored_name, name)
    return {"filename": name}


def _big_upload(upload_id: str, filename: str, size: int) -> str:
    ext = Path(filename).suffix.lower()
    if not UPLOAD_ID_RE.match(upload_id):
        raise HTTPException(status_code=400, detail="Identificador de subida inválido")
    if ext not in CASE_EXT_MIME:
        raise HTTPException(status_code=400, detail=f"Formato no soportado: {ext}. Usa PDF, imágenes, Excel/CSV, audio o video.")
    if size > BIG_FILE_MAX:
        raise HTTPException(status_code=400, detail=f"El archivo {filename} supera los 500 MB")
    return ext


def _assemble(parts: list, target: Path):
    target.parent.mkdir(exist_ok=True)
    with open(target, "wb") as out:
        for part in parts:
            with open(part, "rb") as src:
                shutil.copyfileobj(src, out)


@router.post("/{case_id}/uploads/chunk")
async def upload_chunk(
    case_id: str,
    upload_id: str = Form(...),
    chunk_index: int = Form(ge=0, lt=MAX_CHUNKS),
    total_size: int = Form(gt=0),
    filename: str = Form(min_length=1, max_length=255),
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    _big_upload(upload_id, filename, total_size)
    if chunk_index == 0:
        await check_upload_cap(case_doc, user, total_size)
    data = await file.read(CHUNK_MAX + 1)
    if not data or len(data) > CHUNK_MAX:
        raise HTTPException(status_code=400, detail="Fragmento vacío o demasiado grande")
    part_dir = chunks_dir / f"{case_id}-{upload_id}"
    part_dir.mkdir(parents=True, exist_ok=True)
    (part_dir / f"{chunk_index:05d}.part").write_bytes(data)
    return {"received": chunk_index}


@router.post("/{case_id}/uploads/complete")
async def upload_complete(case_id: str, data: UploadCompleteInput, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    part_dir = chunks_dir / f"{case_id}-{data.upload_id}"
    try:
        parts = sorted(part_dir.glob("*.part")) if part_dir.is_dir() else []
        size = sum(p.stat().st_size for p in parts)
        ext = _big_upload(data.upload_id, data.filename, size)
        if len(parts) != data.total_chunks:
            raise HTTPException(status_code=400, detail=f"Faltan partes del archivo ({len(parts)} de {data.total_chunks}). Vuelve a subirlo.")
        await check_upload_cap(case_doc, user, size)
        stored = f"{uuid.uuid4().hex}{ext}"
        await asyncio.to_thread(_assemble, parts, cases_dir / case_id / stored)
    finally:
        shutil.rmtree(part_dir, ignore_errors=True)
    att = {"filename": Path(data.filename).name[:150], "stored_name": stored, "mime_type": CASE_EXT_MIME[ext], "size": size, "kind": "upload"}
    now = _now()
    await db.case_messages.update_one(
        {"case_id": case_id, "kind": "upload", "batch_id": data.batch_id},
        {"$push": {"attachments": att}, "$setOnInsert": {"role": "user", "content": "Archivos añadidos al expediente.", "created_at": now}},
        upsert=True,
    )
    await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"updated_at": now}})
    await case_memory.register_files(case_id, [att])
    return att


# ---------- ENLACE DE SOLO LECTURA ----------

async def _active_share(case_id: str):
    return await db.case_shares.find_one({"case_id": case_id, "revoked": {"$ne": True}, "expires_at": {"$gt": _now()}})


def _share_out(share) -> dict:
    return {"token": share["token"], "created_at": share["created_at"], "expires_at": share["expires_at"]} if share else {"token": None}


@router.get("/{case_id}/share")
async def get_share(case_id: str, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    return _share_out(await _active_share(case_id))


@router.post("/{case_id}/share")
async def create_share(case_id: str, user: dict = Depends(get_current_user)):
    case_doc = await _get_case(case_id, user)
    _require_enabled(case_doc, user)
    await db.case_shares.update_many({"case_id": case_id}, {"$set": {"revoked": True}})
    now = datetime.now(timezone.utc)
    share = {"case_id": case_id, "token": secrets.token_urlsafe(32), "created_by": user["_id"], "created_at": now.isoformat(),
             "expires_at": (now + timedelta(days=SHARE_DAYS)).isoformat(), "revoked": False}
    await db.case_shares.insert_one(share)
    return _share_out(share)


@router.delete("/{case_id}/share")
async def revoke_share(case_id: str, user: dict = Depends(get_current_user)):
    await _get_case(case_id, user)
    await db.case_shares.update_many({"case_id": case_id}, {"$set": {"revoked": True}})
    return {"token": None}


async def _shared_case(token: str) -> dict:
    share = await db.case_shares.find_one({"token": token, "revoked": {"$ne": True}, "expires_at": {"$gt": _now()}}) if len(token) >= 20 else None
    case_doc = await db.cases.find_one({"_id": ObjectId(share["case_id"])}) if share else None
    if not case_doc:
        raise HTTPException(status_code=404, detail="Este enlace no existe, venció o fue anulado por el cliente")
    case_doc["_share"] = share
    return case_doc


async def _documents(case_id: str) -> list:
    out = []
    async for m in db.case_messages.find({"case_id": case_id, "role": "assistant"}).sort("created_at", 1):
        for idx, (title, body) in enumerate(DOC_BLOCK_RE.findall(m.get("content", ""))):
            out.append({"message_id": str(m["_id"]), "doc_index": idx, "title": title.strip() or "Documento sin título", "created_at": m["created_at"], "body": body.strip()})
    return out


@public_router.get("/{token}")
async def shared_case(token: str):
    case_doc = await _shared_case(token)
    case_id = str(case_doc["_id"])
    facts = await db.case_facts.find({"case_id": case_id}).sort([("date", 1), ("created_at", 1)]).to_list(1000)
    events = await db.case_events.find({"case_id": case_id}).sort("date", 1).to_list(500)
    ledger = await db.case_ledger.find({"case_id": case_id}).sort("date", 1).to_list(2000)
    charges = sum(e["amount"] for e in ledger if e["type"] == "cargo")
    paid = sum(e["amount"] for e in ledger if e["type"] == "pago")
    files = await case_memory.files_index(case_id)
    return {
        "title": case_doc["title"], "description": case_doc.get("description") or "", "status": case_doc.get("status", "activo"),
        "expires_at": case_doc["_share"]["expires_at"], "route": case_routes.route_out(case_doc),
        "summary": case_doc.get("ficha") or "",
        "facts": [{"date": f["date"], "text": f["text"], "file": (f.get("file") or {}).get("filename", "")} for f in facts],
        "events": [{"date": e["date"], "title": e["title"], "kind": e["kind"], "note": e.get("note", ""), "done": bool(e.get("done"))} for e in events],
        "ledger": {
            "currency": case_doc.get("ledger_currency") or "PEN", "charges": round(charges, 2), "paid": round(paid, 2), "balance": round(charges - paid, 2),
            "entries": [{"date": e["date"], "type": e["type"], "amount": e["amount"], "concept": e["concept"]} for e in ledger],
        },
        "documents": [{k: d[k] for k in ("message_id", "doc_index", "title", "created_at")} for d in await _documents(case_id)],
        "files": [{"filename": f["filename"], "stored_name": f["stored_name"], "size": f.get("size") or 0, "tipo": f.get("tipo") or "", "resumen": f.get("resumen") or ""} for f in files],
    }


@public_router.get("/{token}/files/{stored_name}")
async def shared_file(token: str, stored_name: str):
    case_doc = await _shared_case(token)
    case_id = str(case_doc["_id"])
    f = await db.case_files.find_one({"case_id": case_id, "stored_name": stored_name, "deleted_at": {"$exists": False}})
    path = cases_dir / case_id / stored_name
    if not f or "/" in stored_name or ".." in stored_name or not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    return FileResponse(path, filename=f["filename"])


@public_router.get("/{token}/documents/{message_id}/{doc_index}")
async def shared_document(token: str, message_id: str, doc_index: int, format: str = "pdf"):
    case_doc = await _shared_case(token)
    case_id = str(case_doc["_id"])
    doc = next((d for d in await _documents(case_id) if d["message_id"] == message_id and d["doc_index"] == doc_index), None)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    return export_response(doc["title"], doc["body"], case_id, "Documento", format)
