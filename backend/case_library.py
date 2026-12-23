import re
import json
import unicodedata
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from bson import ObjectId

from core import db, logger
import case_memory
import case_agent

TRASH_DAYS = 30
MAX_AI_NAMES = 60
MAX_ANNEXES = 20
DOC_RE = re.compile(r"<<<DOCUMENTO:\s*(.*?)\s*>>>\s*\n?(.*?)<<<FIN_DOCUMENTO>>>", re.DOTALL)
ATTACH_RE = re.compile(r"<<<ADJUNTOS:\s*(.*?)>>>", re.DOTALL)

PROMPT_RULE = """
- ADJUNTOS DEL TRÁMITE: cada vez que redactes un documento para presentar ante una autoridad o para enviar (demanda, apelación, denuncia, reclamo, solicitud, escrito, carta, correo), y cada vez que el cliente pida los adjuntos o anexos de un documento ya redactado en este caso, determina qué documentos deben acompañarlo y añade al final de tu respuesta, en una línea propia, exactamente así: <<<ADJUNTOS: nombre 1 | nombre 2 | FALTA: descripción breve>>>. Usa el nombre EXACTO tal como figura en ARCHIVOS DEL EXPEDIENTE o en DOCUMENTOS REDACTADOS EN ESTE CASO. Por cada adjunto necesario que no esté en ninguna de las dos listas escribe "FALTA: " seguido de qué documento es, y en el texto de tu respuesta explica cómo conseguirlo y que debe subirlo con el botón "Documentos" → "Subir archivos". El sistema convierte esa línea en una lista con un botón de descarga por cada adjunto: no pegues enlaces ni digas que no puedes entregar archivos. No incluyas en la línea el documento que redactas en esa misma respuesta. Si el trámite no lleva adjuntos, no escribas la línea."""

NAMES_SYSTEM = "Pones nombres claros a los documentos de un expediente legal y contable en el Perú. Respondes únicamente JSON válido."
NAMES_PROMPT = """CASO: {case}

DOCUMENTOS (número. [clase] nombre actual || contenido):
{listing}

Propón un nombre claro y distinto para cada documento cuyo nombre actual no explique bien qué es.
- Archivos subidos: "AAAA-MM-DD Tipo de documento - detalle breve" (omite la fecha si no consta en el contenido). Sin extensión.
- Documentos redactados: "Tipo de documento - destinatario o asunto".
- Español, máximo 90 caracteres, sin los caracteres / \\ : * ? " < > |. No inventes datos que no estén en el contenido.
- Si el nombre actual ya es claro, no lo incluyas.
Responde SOLO un arreglo JSON: [{{"n": número, "nombre": "nombre nuevo"}}]"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _days_left(deleted_at: Optional[str]) -> Optional[int]:
    if not deleted_at:
        return None
    return max(0, TRASH_DAYS - (_now() - datetime.fromisoformat(deleted_at)).days)


def _split(keys: List[str]):
    files, docs = [], []
    for key in keys:
        parts = key.split(":")
        if parts[0] == "f" and len(parts) == 2:
            files.append(parts[1])
        elif parts[0] == "d" and len(parts) == 3 and parts[2].isdigit():
            docs.append((parts[1], int(parts[2])))
    return files, docs


async def docs(case_id: str, trash: bool = False) -> List[dict]:
    marks = {(d["message_id"], d["doc_index"]): d async for d in db.case_doc_trash.find({"case_id": case_id})}
    out = []
    query = {"case_id": case_id, "role": "assistant", "content": {"$regex": "<<<DOCUMENTO:"}}
    async for m in db.case_messages.find(query).sort("created_at", 1):
        mid = str(m["_id"])
        for idx, (title, body) in enumerate(DOC_RE.findall(m["content"])):
            mark = marks.get((mid, idx))
            if (mark or {}).get("purged") or bool(mark) != trash:
                continue
            plain = re.sub(r"\s+", " ", re.sub(r"[#*|>`\-]", "", body)).strip()
            out.append({
                "key": f"d:{mid}:{idx}", "type": "doc", "name": title.strip() or "Documento sin título",
                "detail": plain[:220], "excerpt": plain[:700], "created_at": m["created_at"],
                "message_id": mid, "doc_index": idx, "deleted_at": (mark or {}).get("deleted_at"),
            })
    return out


async def files(case_id: str, trash: bool = False) -> List[dict]:
    out = []
    async for f in db.case_files.find({"case_id": case_id, "deleted_at": {"$exists": trash}}).sort("created_at", 1):
        detail = " ".join(x for x in (f"{f['tipo']}." if f.get("tipo") else "", f.get("resumen") or "") if x)
        out.append({
            "key": f"f:{f['stored_name']}", "type": "file", "name": f["filename"], "detail": detail,
            "excerpt": (f.get("ficha") or detail)[:700], "created_at": f.get("created_at"), "stored_name": f["stored_name"],
            "size": f.get("size") or 0, "mime_type": f.get("mime_type"), "status": f.get("status"), "deleted_at": f.get("deleted_at"),
        })
    return out


async def listing(case_id: str, trash: bool = False) -> List[dict]:
    items = await docs(case_id, trash) + await files(case_id, trash)
    for item in items:
        item.pop("excerpt")
        item["days_left"] = _days_left(item["deleted_at"])
    return sorted(items, key=lambda i: i.get("deleted_at") or i.get("created_at") or "", reverse=True)


async def trash_count(case_id: str) -> int:
    return (await db.case_files.count_documents({"case_id": case_id, "deleted_at": {"$exists": True}})
            + await db.case_doc_trash.count_documents({"case_id": case_id, "purged": {"$ne": True}}))


async def trash(case_id: str, keys: List[str]) -> int:
    stored, doc_keys = _split(keys)
    now = _now().isoformat()
    moved = (await db.case_files.update_many(
        {"case_id": case_id, "stored_name": {"$in": stored}, "deleted_at": {"$exists": False}}, {"$set": {"deleted_at": now}},
    )).modified_count
    existing = {(d["message_id"], d["doc_index"]) for d in await docs(case_id)}
    for mid, idx in doc_keys:
        if (mid, idx) in existing:
            await db.case_doc_trash.update_one(
                {"case_id": case_id, "message_id": mid, "doc_index": idx}, {"$set": {"deleted_at": now, "purged": False}}, upsert=True,
            )
            moved += 1
    return moved


async def restore(case_id: str, keys: List[str]) -> int:
    stored, doc_keys = _split(keys)
    done = (await db.case_files.update_many(
        {"case_id": case_id, "stored_name": {"$in": stored}, "deleted_at": {"$exists": True}}, {"$unset": {"deleted_at": ""}},
    )).modified_count
    for mid, idx in doc_keys:
        done += (await db.case_doc_trash.delete_one({"case_id": case_id, "message_id": mid, "doc_index": idx, "purged": {"$ne": True}})).deleted_count
    return done


async def _purge_file(case_id: str, stored_name: str):
    path = case_memory.CASES_DIR / case_id / stored_name
    for p in (path, path.with_suffix(".converted.csv")):
        p.unlink(missing_ok=True)
    match = {"case_id": case_id}
    await db.case_files.delete_one({**match, "stored_name": stored_name})
    await db.case_messages.update_many({**match, "attachments.stored_name": stored_name}, {"$pull": {"attachments": {"stored_name": stored_name}}})
    for collection in (db.case_facts, db.case_ledger):
        await collection.update_many({**match, "file.stored_name": stored_name}, {"$set": {"file": None}})
    await db.case_proposals.delete_many({**match, "kind": "renombrar", "data.stored_name": stored_name})


async def purge(case_id: str, keys: List[str]) -> int:
    stored, doc_keys = _split(keys)
    done = 0
    async for f in db.case_files.find({"case_id": case_id, "stored_name": {"$in": stored}, "deleted_at": {"$exists": True}}):
        await _purge_file(case_id, f["stored_name"])
        done += 1
    for mid, idx in doc_keys:
        done += (await db.case_doc_trash.update_one(
            {"case_id": case_id, "message_id": mid, "doc_index": idx, "purged": {"$ne": True}}, {"$set": {"purged": True}},
        )).modified_count
    return done


async def purge_expired() -> int:
    cutoff = (_now() - timedelta(days=TRASH_DAYS)).isoformat()
    done = 0
    for f in await db.case_files.find({"deleted_at": {"$lt": cutoff}}).to_list(500):
        await _purge_file(f["case_id"], f["stored_name"])
        done += 1
    done += (await db.case_doc_trash.update_many({"deleted_at": {"$lt": cutoff}, "purged": {"$ne": True}}, {"$set": {"purged": True}})).modified_count
    if done:
        logger.info(f"Papelera de casos: {done} elemento(s) borrados tras {TRASH_DAYS} días")
    return done


def _doc_title(name: str) -> Optional[str]:
    title = re.sub(r"\s+", " ", re.sub(r'[<>\\/:*?"|\r\n\t]+', " ", str(name or ""))).strip(" .")[:150]
    return title if len(title) >= 4 else None


async def rename(case_id: str, key: str, name: str) -> Optional[str]:
    stored, doc_keys = _split([key])
    if stored:
        f = await db.case_files.find_one({"case_id": case_id, "stored_name": stored[0]})
        new = case_agent.clean_name(name, f["filename"]) if f else None
        if new:
            await case_agent.rename_file(case_id, stored[0], new)
        return new
    title = _doc_title(name)
    if not doc_keys or not title or not ObjectId.is_valid(doc_keys[0][0]):
        return None
    mid, idx = doc_keys[0]
    msg = await db.case_messages.find_one({"_id": ObjectId(mid), "case_id": case_id})
    blocks = list(DOC_RE.finditer((msg or {}).get("content", "")))
    if idx >= len(blocks) or blocks[idx].group(1).strip() == title:
        return None
    content = msg["content"][:blocks[idx].start(1)] + title + msg["content"][blocks[idx].end(1):]
    await db.case_messages.update_one({"_id": msg["_id"]}, {"$set": {"content": content}})
    return title


async def suggest_names(case_id: str, keys: List[str]) -> List[dict]:
    items = await docs(case_id) + await files(case_id)
    if keys:
        wanted = set(keys)
        items = [i for i in items if i["key"] in wanted]
    items = items[:MAX_AI_NAMES]
    if not items:
        return []
    case_doc = await db.cases.find_one({"_id": ObjectId(case_id)}) or {}
    lines = "\n".join(
        f"{n}. [{'documento redactado' if i['type'] == 'doc' else 'archivo subido'}] {i['name']} || {i['excerpt'] or 'sin lectura previa'}"
        for n, i in enumerate(items, 1)
    )
    raw = await case_memory._ask(case_id, NAMES_SYSTEM, NAMES_PROMPT.format(case=f"{case_doc.get('title', '')}. {case_doc.get('description') or ''}", listing=lines))
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    out, used = [], {_norm(i["name"]) for i in items}
    for row in json.loads(match.group(0)) if match else []:
        try:
            item = items[int(row["n"]) - 1]
        except (KeyError, ValueError, TypeError, IndexError):
            continue
        new = case_agent.clean_name(row.get("nombre"), item["name"]) if item["type"] == "file" else _doc_title(row.get("nombre"))
        if not new or new == item["name"] or _norm(new) in used:
            continue
        used.add(_norm(new))
        out.append({"key": item["key"], "type": item["type"], "old": item["name"], "new": new})
    return out


async def context(case_id: str) -> str:
    titles = [d["name"] for d in await docs(case_id)]
    return "\nDOCUMENTOS REDACTADOS EN ESTE CASO (están en la biblioteca del cliente):\n" + ("\n".join(f"- {t}" for t in titles[-80:]) or "- ninguno todavía")


def _close(table: dict, key: str) -> Optional[dict]:
    if len(key) < 8:
        return None
    return next((v for k, v in table.items() if len(k) >= 8 and (key in k or k in key)), None)


async def resolve_annexes(case_id: str, raw: str, index: List[dict], answer: str) -> List[dict]:
    own = {_norm(t) for t, _ in DOC_RE.findall(answer)}
    by_file = {}
    for f in index:
        by_file[_norm(f["filename"])] = f
        by_file.setdefault(_norm(Path(f["filename"]).stem), f)
    by_doc = {_norm(d["name"]): d for d in await docs(case_id)}
    out, seen = [], set()
    for part in raw.split("|"):
        label = re.sub(r"\s+", " ", part).strip(" .-")
        key = _norm(label)
        if not key or key in seen or key in own:
            continue
        seen.add(key)
        missing = re.match(r"(?i)^falta\s*:\s*(.+)$", label)
        f, d = by_file.get(key) or _close(by_file, key), by_doc.get(key) or _close(by_doc, key)
        if missing:
            out.append({"type": "missing", "name": missing.group(1)[:200]})
        elif f:
            out.append({"type": "file", "name": f["filename"], "stored_name": f["stored_name"]})
        elif d:
            out.append({"type": "doc", "name": d["name"], "message_id": d["message_id"], "doc_index": d["doc_index"]})
        else:
            out.append({"type": "missing", "name": label[:200]})
    return out[:MAX_ANNEXES]
