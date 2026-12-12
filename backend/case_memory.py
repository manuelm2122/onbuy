import re
import json
import uuid
import shutil
import tempfile
import asyncio
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional

from bson import ObjectId

from core import db, get_app_settings, logger, UPLOAD_DIR
from ai_engine import build_chat
from credits import PDF_PAGE_TOKENS, IMAGE_TOKENS
from gemini_chat import UserMessage, FileContentWithMimeType, TextDelta, StreamDone

CASES_DIR = UPLOAD_DIR / "cases"
INDEX_MAX_BYTES = 19 * 1024 * 1024
REREAD_MAX_BYTES = 15 * 1024 * 1024
AUTO_REREAD_FILES = 3
PDF_PART_BYTES = 12 * 1024 * 1024
PDF_MAX_PARTS = 30
BIG_FICHA_CHARS = 20000
FICHA_MAX_CHARS = 30000
INDEX_PROMPT_TOKENS = 230

_sem = asyncio.Semaphore(3)
_locks = {}
_tasks = set()
_indexing = set()

FICHA_SYSTEM = """Mantienes la FICHA de un caso legal y contable en el Perú. Es la memoria permanente del agente: lo que no esté en la ficha se olvida.
Recibes la ficha anterior y el último intercambio. Devuelve la ficha COMPLETA reescrita en Markdown, integrando lo nuevo.
REGLAS:
- Nunca elimines datos anteriores, salvo que el cliente los haya corregido: en ese caso deja el dato corregido.
- Conserva exactos los datos duros: nombres completos, DNI, RUC, direcciones, fechas, montos, números de contrato, expediente o comprobante.
- No inventes nada. No incluyas saludos ni explicaciones: solo la ficha.
- Máximo 1500 palabras. Si te pasas, resume la narración, nunca los datos duros.
SECCIONES (omite las vacías):
## Partes
## Hechos (cronología con fechas)
## Montos y cuentas
## Pretensiones y estrategia
## Documentos redactados por el agente
## Decisiones e instrucciones del cliente
## Pendientes y plazos
## Datos por confirmar"""

INDEX_SYSTEM = "Eres un asistente que cataloga los archivos de un expediente legal y contable en el Perú. Respondes únicamente JSON válido."
INDEX_PROMPT = """Lee el archivo adjunto "{name}" y responde SOLO un objeto JSON con este formato:
{{"tipo": "tipo de documento en 2 a 4 palabras", "resumen": "qué es y de quién, en máximo 30 palabras", "ficha": "máximo 250 palabras con partes, fechas, montos, números de documento y puntos clave, con los datos exactos", "nombre": "si el nombre actual del archivo no deja claro qué es (IMG_1234, scan, WhatsApp Image, documento(1)), un nombre claro con el formato AAAA-MM-DD Tipo de documento - detalle breve, sin extensión y sin la fecha si no consta; si el nombre actual ya se entiende, cadena vacía"}}"""

PICK_SYSTEM = "Decides qué archivos de un expediente debe volver a leer un abogado para responder. Respondes únicamente JSON válido."
PICK_PROMPT = """PREGUNTA DEL CLIENTE:
{question}

ARCHIVOS DEL EXPEDIENTE (nombre: resumen):
{index}

Responde SOLO un arreglo JSON con los nombres exactos de los archivos cuyo contenido original hace falta para responder (cifras, cláusulas, citas textuales o detalles que no están en el resumen). Máximo {limit}. Si la pregunta se puede responder sin volver a leer ninguno, responde []."""


def spawn(coro):
    task = asyncio.create_task(coro)
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return task


async def file_contents(attachments: List[dict], case_dir: Path) -> List[FileContentWithMimeType]:
    import pandas as pd
    contents = []
    for a in attachments:
        path = case_dir / a["stored_name"]
        if not path.exists():
            continue
        mime = a["mime_type"]
        if "spreadsheet" in mime or mime == "application/vnd.ms-excel":
            csv_path = path.with_suffix(".converted.csv")
            if not csv_path.exists():
                sheets = pd.read_excel(path, sheet_name=None)
                parts = [f"--- Hoja: {name} ---\n{df.to_csv(index=False)}" for name, df in sheets.items()]
                csv_path.write_text("\n\n".join(parts), encoding="utf-8")
            contents.append(FileContentWithMimeType(file_path=str(csv_path), mime_type="text/csv"))
        else:
            contents.append(FileContentWithMimeType(file_path=str(path), mime_type=mime))
    return contents


async def _ask(case_id: str, system: str, prompt: str, files=None, stats: Optional[dict] = None) -> str:
    cfg = await get_app_settings()
    chat = build_chat(cfg, session_id=f"mem-{uuid.uuid4().hex[:10]}", system_message=system, model=cfg["memory_model"])
    chunks, usage = [], None
    async for ev in chat.stream_message(UserMessage(text=prompt, file_contents=files or None)):
        if isinstance(ev, TextDelta):
            chunks.append(ev.content)
        elif isinstance(ev, StreamDone):
            usage = ev.usage
            break
    await db.cases.update_one({"_id": ObjectId(case_id)}, {"$inc": {
        "overhead_calls": 1,
        "overhead_in": int(getattr(usage, "input_tokens", 0) or 0),
        "overhead_out": int(getattr(usage, "output_tokens", 0) or 0),
    }})
    if stats is not None:
        stats["input_tokens"] = int(getattr(usage, "input_tokens", 0) or 0)
    return "".join(chunks).strip()


async def update_ficha(case_id: str, user_text: str, answer: str, filenames: List[str]):
    async with _locks.setdefault(case_id, asyncio.Lock()):
        try:
            case_doc = await db.cases.find_one({"_id": ObjectId(case_id)}) or {}
            previous = case_doc.get("ficha") or case_doc.get("memoria") or "(vacía: es el primer intercambio)"
            prompt = (
                f"CASO: {case_doc.get('title', '')}. {case_doc.get('description') or ''}\n\n"
                f"FICHA ANTERIOR:\n{previous[-24000:]}\n\n"
                f"ÚLTIMO INTERCAMBIO\nCliente: {user_text[:6000]}\n"
                f"Archivos adjuntos: {', '.join(filenames) or 'ninguno'}\n"
                f"Agente: {answer[:14000]}"
            )
            ficha = await _ask(case_id, FICHA_SYSTEM, prompt)
            if len(ficha) < 80:
                raise RuntimeError("ficha vacía")
            await db.cases.update_one({"_id": ObjectId(case_id)}, {"$set": {
                "ficha": ficha[:FICHA_MAX_CHARS], "ficha_updated_at": datetime.now(timezone.utc).isoformat(),
            }})
        except Exception as e:
            logger.error(f"No se pudo actualizar la ficha del caso {case_id}: {e}")


async def _index_big_pdf(case_id: str, att: dict) -> dict:
    import case_media
    with tempfile.TemporaryDirectory() as tmp:
        parts = await asyncio.to_thread(case_media.split_pdf, CASES_DIR / case_id / att["stored_name"], Path(tmp), PDF_PART_BYTES, PDF_MAX_PARTS)
        first, fichas = None, []
        for label, path in parts:
            try:
                if path.stat().st_size > INDEX_MAX_BYTES:
                    raise RuntimeError("páginas demasiado pesadas")
                raw = await _ask(case_id, INDEX_SYSTEM, INDEX_PROMPT.format(name=f"{att['filename']} ({label})"),
                                 [FileContentWithMimeType(file_path=str(path), mime_type="application/pdf")])
                data = json.loads(re.search(r"\{.*\}", raw, re.DOTALL).group(0))
            except Exception as e:
                logger.error(f"No se pudo leer {label} de {att.get('filename')} del caso {case_id}: {e}")
                fichas.append(f"[{label}] No se pudo leer esta parte.")
                continue
            first = first or data
            fichas.append(f"[{label}] {str(data.get('ficha', ''))[:1500]}")
    if not first:
        raise RuntimeError("ninguna parte del PDF se pudo leer")
    return {"tipo": first.get("tipo", ""), "resumen": f"PDF pesado leído en {len(parts)} partes. Empieza con: {str(first.get('resumen', ''))[:300]}",
            "ficha": "\n".join(fichas)}


async def _index_file(case_id: str, att: dict):
    key = {"case_id": case_id, "stored_name": att["stored_name"]}
    if att["stored_name"] in _indexing:
        return
    _indexing.add(att["stored_name"])
    async with _sem:
        try:
            mime = att.get("mime_type") or ""
            big = (att.get("size") or 0) > INDEX_MAX_BYTES
            if big and mime != "application/pdf":
                media = mime.startswith(("audio/", "video/"))
                await db.case_files.update_one(key, {"$set": {
                    "status": "grande", "tipo": "Audio o video pesado" if media else "Archivo grande",
                    "resumen": "Grabación pesada: usa «Transcribir con minuto y segundo» para que el agente conozca su contenido." if media
                    else "Archivo pesado sin lectura previa: se lee cuando el cliente lo pide por su nombre.",
                }})
                return
            stats = {}
            if big:
                data = await _index_big_pdf(case_id, att)
            else:
                files = await file_contents([att], CASES_DIR / case_id)
                raw = await _ask(case_id, INDEX_SYSTEM, INDEX_PROMPT.format(name=att["filename"]), files, stats)
                data = json.loads(re.search(r"\{.*\}", raw, re.DOTALL).group(0))
            await db.case_files.update_one(key, {"$set": {
                "status": "listo",
                "tipo": str(data.get("tipo", ""))[:80],
                "resumen": str(data.get("resumen", ""))[:400],
                "ficha": str(data.get("ficha", ""))[:BIG_FICHA_CHARS if big else 3000],
                "tokens": max(0, stats.get("input_tokens", 0) - INDEX_PROMPT_TOKENS),
            }})
            if data.get("nombre"):
                import case_agent
                await case_agent.create(case_id, [{"kind": "renombrar", "stored_name": att["stored_name"], "new_name": data["nombre"],
                                                   "reason": "Nombre poco claro al subirlo"}], None, "subida")
        except Exception as e:
            logger.error(f"No se pudo catalogar {att.get('filename')} del caso {case_id}: {e}")
            await db.case_files.update_one(key, {"$set": {"status": "error", "resumen": "No se pudo leer automáticamente."}})
        finally:
            _indexing.discard(att["stored_name"])


async def register_files(case_id: str, attachments: List[dict]):
    for a in attachments:
        result = await db.case_files.update_one(
            {"case_id": case_id, "stored_name": a["stored_name"]},
            {"$setOnInsert": {
                "filename": a["filename"], "mime_type": a["mime_type"], "size": a.get("size") or 0,
                "status": "pendiente", "created_at": datetime.now(timezone.utc).isoformat(),
            }},
            upsert=True,
        )
        if result.upserted_id:
            spawn(_index_file(case_id, a))


async def backfill(case_id: str):
    found = []
    async for m in db.case_messages.find({"case_id": case_id, "attachments.0": {"$exists": True}}):
        found.extend(a for a in m["attachments"] if a.get("kind") == "upload")
    for collection in (db.case_ledger, db.case_facts):
        async for e in collection.find({"case_id": case_id, "file": {"$ne": None}}):
            found.append(e["file"])
    await register_files(case_id, [a for a in found if (CASES_DIR / case_id / a["stored_name"]).is_file()])
    async for f in db.case_files.find({"case_id": case_id, "status": "pendiente"}):
        if f["stored_name"] not in _indexing:
            spawn(_index_file(case_id, f))


async def files_index(case_id: str) -> List[dict]:
    return await db.case_files.find({"case_id": case_id}).sort("created_at", 1).to_list(2000)


async def pick_files(case_id: str, question: str, index: List[dict], exclude: set) -> List[dict]:
    candidates = [f for f in index if f["status"] == "listo" and f["stored_name"] not in exclude]
    if not candidates or not question.strip():
        return []
    try:
        listing = "\n".join(f"- {f['filename']}: {f.get('resumen', '')}" for f in candidates)
        raw = await _ask(case_id, PICK_SYSTEM, PICK_PROMPT.format(question=question[:3000], index=listing, limit=AUTO_REREAD_FILES))
        names = json.loads(re.search(r"\[.*\]", raw, re.DOTALL).group(0))
        by_name = {f["filename"]: f for f in candidates}
        return [by_name[n] for n in names if n in by_name][:AUTO_REREAD_FILES]
    except Exception as e:
        logger.error(f"No se pudo elegir archivos a releer en el caso {case_id}: {e}")
        return []


def within_budget(files: List[dict]) -> List[dict]:
    kept, total = [], 0
    for f in files:
        size = f.get("size") or 0
        if total + size > REREAD_MAX_BYTES:
            continue
        total += size
        kept.append(f)
    return kept


def _estimate_tokens(case_id: str, f: dict) -> int:
    path = CASES_DIR / case_id / f["stored_name"]
    mime = f.get("mime_type") or ""
    try:
        if mime == "application/pdf":
            from pypdf import PdfReader
            return len(PdfReader(str(path)).pages) * PDF_PAGE_TOKENS
        if mime.startswith("image/"):
            return IMAGE_TOKENS
        if "spreadsheet" in mime or mime == "application/vnd.ms-excel":
            path = path.with_suffix(".converted.csv")
        if mime.startswith("text/") or path.suffix == ".csv":
            return path.stat().st_size // 4
    except Exception:
        pass
    return 0


def reread_tokens(case_id: str, files: List[dict]) -> int:
    return sum(f.get("tokens") or _estimate_tokens(case_id, f) for f in files)


async def purge_case(case_id: str) -> int:
    for collection in (db.case_events, db.case_ledger, db.case_facts, db.case_files, db.case_proposals, db.case_shares):
        await collection.delete_many({"case_id": case_id})
    await db.payments.update_many(
        {"item_id": case_id, "status": "pending_manual"},
        {"$set": {"status": "rejected", "resolved_by": "caso eliminado", "captured_at": datetime.now(timezone.utc).isoformat()}},
    )
    shutil.rmtree(CASES_DIR / case_id, ignore_errors=True)
    deleted = await db.case_messages.delete_many({"case_id": case_id})
    await db.cases.delete_one({"_id": ObjectId(case_id)})
    return deleted.deleted_count


async def _records_block(case_id: str) -> str:
    lines = []
    facts = await db.case_facts.find({"case_id": case_id}).sort("date", 1).to_list(60)
    if facts:
        lines.append("CUADERNO DE HECHOS DEL CLIENTE:\n" + "\n".join(f"- {f['date']}: {f['text'][:300]}" for f in facts))
    ledger = await db.case_ledger.find({"case_id": case_id}).sort("date", 1).to_list(500)
    if ledger:
        charges = sum(e["amount"] for e in ledger if e["type"] == "cargo")
        paid = sum(e["amount"] for e in ledger if e["type"] == "pago")
        last = "\n".join(f"- {e['date']} {e['type']} {e['amount']:.2f}: {e['concept'][:80]}" for e in ledger[-15:])
        lines.append(f"REGISTRO DE PAGOS Y DEUDAS: cargos {charges:.2f}, pagos {paid:.2f}, saldo {charges - paid:.2f} ({len(ledger)} movimientos). Últimos:\n{last}")
    events = await db.case_events.find({"case_id": case_id, "done": {"$ne": True}}).sort("date", 1).to_list(30)
    if events:
        lines.append("PLAZOS Y ETAPAS PENDIENTES:\n" + "\n".join(f"- {e['date']}: {e['title']}" for e in events))
    return "\n".join(lines)


async def build_context(case_doc: dict, index: List[dict], new_attachments: Optional[List[dict]] = None) -> str:
    case_id = str(case_doc["_id"])
    new_names = {a["stored_name"] for a in new_attachments or []}
    files = []
    for f in index:
        if f["stored_name"] in new_names:
            continue
        detail = f"[{f.get('tipo')}] {f.get('resumen')}" if f.get("resumen") else "(lectura inicial en curso)"
        files.append(f"- {f['filename']}: {detail}")
    files.extend(f"- {a['filename']}: (adjunto en este mensaje)" for a in new_attachments or [])
    lines = [
        f"CASO ACTUAL: {case_doc.get('title') or ''}. {case_doc.get('description') or ''}",
        "ARCHIVOS DEL EXPEDIENTE (ya entregados; nunca pidas subirlos otra vez). Solo ves el resumen: el contenido original se vuelve a adjuntar cuando hace falta.",
        "\n".join(files) or "- ninguno todavía",
        "Usa solo este expediente. No mezcles hechos de otros casos.",
    ]
    memory = (case_doc.get("ficha") or case_doc.get("memoria") or "").strip()
    if memory:
        lines.append("FICHA DEL CASO (memoria permanente; la conversación antigua ya no está a la vista, confía en esta ficha):\n" + memory)
    records = await _records_block(case_id)
    if records:
        lines.append(records)
    return "\n".join(lines)
