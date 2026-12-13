import re
import json
from datetime import datetime, timezone, timedelta, date
from pathlib import Path
from typing import List, Optional

from bson import ObjectId
from dateutil.relativedelta import relativedelta

from core import db, logger
from calculators import CALCULATORS
import case_memory
import case_routes

AUTO_KINDS = {"hecho", "renombrar"}
LIMITS = {"imagen": 1, "hecho": 8, "plazo": 5, "pago": 10, "renombrar": 10, "checklist": 1, "calculo": 2, "aviso": 3, "ruta": 1, "tipo": 1}
FILE_KEYS = ("filename", "stored_name", "mime_type", "size")
working = set()

SYSTEM = (
    "Eres el agente que mantiene ordenado un expediente legal y contable en el Perú. Lees el caso y propones qué registrar "
    "en las herramientas del expediente. Solo usas datos que constan en la conversación o en los archivos: nunca inventas "
    "fechas, montos ni nombres. Respondes ÚNICAMENTE un arreglo JSON válido."
)

FORMAT = """Devuelve un arreglo JSON con las acciones que falten (si no falta nada, responde []). Tipos permitidos:
{"kind":"hecho","date":"AAAA-MM-DD","text":"hecho ya ocurrido, en tercera persona y redacción formal, como iría en una relación de hechos","file":"nombre exacto del archivo que lo prueba o \\"\\"","reason":"de dónde sale el dato"}
{"kind":"plazo","title":"texto breve","date":"AAAA-MM-DD","tipo":"plazo" (fecha límite) o "etapa" (hito del proceso),"note":"por qué importa y base legal, máx. 200 caracteres","reason":"..."}
{"kind":"pago","tipo":"cargo" (monto que se debe) o "pago" (monto pagado),"date":"AAAA-MM-DD","amount":número,"concept":"texto breve","repeat_until":"AAAA-MM solo si el mismo monto se repite cada mes hasta ese mes; si no, \\"\\"","file":"comprobante o \\"\\"","reason":"..."}
{"kind":"renombrar","file":"nombre actual exacto","new_name":"AAAA-MM-DD Tipo de documento - detalle breve (sin extensión; omite la fecha si no consta)","reason":"..."}
{"kind":"checklist","tramite":"desalojo|alimentos|indecopi|deuda|laboral","done":["texto exacto de cada requisito que ya consta cumplido"],"reason":"..."}
{"kind":"calculo","type":"beneficios|intereses|alimentos|alquileres|dias_habiles|tasas","inputs":{...},"reason":"..."}
{"kind":"aviso","text":"documento que falta o dato que no coincide entre dos fuentes, máx. 300 caracteres"}

DATOS DE CADA CÁLCULO (el resultado lo calcula una fórmula; tú solo entregas los datos y solo si constan TODOS los obligatorios):
- beneficios: fecha_ingreso, fecha_cese (AAAA-MM-DD), sueldo; opcionales asignacion_familiar (true/false), vacaciones_pendientes_dias, despido_arbitrario (true/false)
- intereses: capital, fecha_inicio, fecha_fin (AAAA-MM-DD), tipo ("civil" o "laboral"), tasa_anual (porcentaje)
- alimentos: monto_mensual, mes_inicio, mes_fin (AAAA-MM); opcional pagos (una línea "AAAA-MM monto" por pago)
- alquileres: renta_mensual, mes_inicio, mes_fin (AAAA-MM); opcionales pagos, moneda ("PEN" o "USD"), penalidad_mensual, garantia
- dias_habiles (vencimiento de un plazo legal): fecha_inicio (fecha de la notificación o del hecho, AAAA-MM-DD), dias (número), tipo ("habiles" o "calendario")
- tasas (aranceles judiciales): cuantia (monto de la pretensión en soles), cedulas (número de cédulas de notificación); opcionales (true/false) ofrecimiento_pruebas, nulidad_acto, apelacion_auto, apelacion_sentencia, casacion, queja, medida_cautelar; monto_cautelar (monto de la medida cautelar en soles si difiere de la cuantía); beneficio ("alimentos" si es demandante de alimentos o "laboral" si es trabajador demandante)

REGLAS:
- No repitas nada que ya esté en los registros ni en las sugerencias anteriores.
- Montos que se repiten cada mes (rentas, pensiones, cuotas): UNA sola acción "pago" con repeat_until, nunca una por mes.
- Hechos: solo con fecha exacta conocida. Plazos: solo fechas iguales o posteriores a hoy.
- Renombrar: solo archivos con nombre poco claro (IMG_1234, scan, WhatsApp Image, documento(1)…). No toques los que ya se entienden.
- Checklist: solo si el caso corresponde claramente a uno de los trámites. Marca como cumplido un requisito únicamente si el documento mismo está entre los archivos del expediente; que se mencione un dato (por ejemplo un número de DNI) no basta.
- Avisos: máximo 3 y solo si son importantes para el caso."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _iso(value) -> str:
    return date.fromisoformat(str(value)[:10]).isoformat()


async def _ctx(case_id: str) -> dict:
    files = await case_memory.files_index(case_id)
    return {"case": await db.cases.find_one({"_id": ObjectId(case_id)}) or {}, "files": files, "by_name": {f["filename"].lower(): f for f in files}, "by_stored": {f["stored_name"]: f for f in files}}


def _stored(ctx: dict, raw: dict) -> str:
    if raw.get("stored_name") in ctx["by_stored"]:
        return raw["stored_name"]
    found = ctx["by_name"].get(str(raw.get("file") or "").strip().lower())
    return found["stored_name"] if found else ""


def clean_name(new_name: str, old_name: str) -> Optional[str]:
    ext = Path(old_name).suffix
    name = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", str(new_name or ""))
    if ext and name.lower().endswith(ext.lower()):
        name = name[: -len(ext)]
    name = re.sub(r"\s+", " ", name).strip(" .")[:110]
    if len(name) < 4 or f"{name}{ext}" == old_name:
        return None
    return f"{name}{ext}"


def validate(kind: str, raw: dict, ctx: dict) -> Optional[dict]:
    from routes.case_records import CHECKLISTS
    try:
        if kind == "hecho":
            text = str(raw["text"]).strip()
            return {"date": _iso(raw["date"]), "text": text[:2000], "stored_name": _stored(ctx, raw)} if len(text) >= 3 else None
        if kind == "plazo":
            title = str(raw["title"]).strip()
            if len(title) < 2:
                return None
            return {"title": title[:160], "date": _iso(raw["date"]),
                    "tipo": raw.get("tipo") if raw.get("tipo") in ("plazo", "etapa") else "plazo", "note": str(raw.get("note") or "")[:500]}
        if kind == "pago":
            amount, concept = round(float(raw["amount"]), 2), str(raw["concept"]).strip()
            if not 0 < amount <= 1_000_000_000 or len(concept) < 2 or raw.get("tipo") not in ("cargo", "pago"):
                return None
            start, until = _iso(raw["date"]), str(raw.get("repeat_until") or "")[:7]
            if until:
                months = (int(until[:4]) - int(start[:4])) * 12 + int(until[5:7]) - int(start[5:7])
                if not 0 < months < 120:
                    until = ""
            return {"tipo": raw["tipo"], "date": start, "amount": amount, "concept": concept[:200], "repeat_until": until, "stored_name": _stored(ctx, raw)}
        if kind == "renombrar":
            f = ctx["by_stored"].get(_stored(ctx, raw))
            name = clean_name(raw.get("new_name"), f["filename"]) if f else None
            return {"stored_name": f["stored_name"], "old_name": f["filename"], "new_name": name} if name else None
        if kind == "checklist":
            if raw.get("tramite") not in CHECKLISTS:
                return None
            done = [str(t)[:300] for t in raw.get("done") or [] if isinstance(t, str)][:60]
            return {"tramite": raw["tramite"], "label": CHECKLISTS[raw["tramite"]][0], "done": done}
        if kind == "calculo":
            inputs = {str(k)[:40]: v for k, v in (raw.get("inputs") or {}).items() if isinstance(v, (str, int, float, bool))}
            title, _ = CALCULATORS[raw["type"]](inputs)
            return {"type": raw["type"], "title": title, "inputs": inputs}
        if kind == "ruta":
            route = case_routes.route_out(ctx["case"])
            index = next((i for i, s in enumerate(route["stages"]) if s["key"] == raw.get("stage")), None) if route else None
            if index is None or index == route["current"]:
                return None
            return {"stage": raw["stage"], "index": index, "title": route["stages"][index]["title"]}
        if kind == "tipo":
            meta = case_routes.CASE_TYPES.get(raw.get("case_type"))
            if ctx["case"].get("case_type") != "otro" or not meta or raw["case_type"] == "otro":
                return None
            return {"case_type": raw["case_type"], "label": meta["label"]}
        if kind == "imagen":
            import case_images
            return case_images.clean(raw)
        if kind == "aviso":
            text = str(raw["text"]).strip()
            return {"text": text[:400]} if len(text) >= 5 else None
    except (KeyError, ValueError, TypeError, OverflowError, ZeroDivisionError):
        return None
    return None


async def _exists(case_id: str, kind: str, data: dict) -> bool:
    base = {"case_id": case_id}
    if kind == "renombrar":
        return bool(await db.case_proposals.find_one({**base, "kind": kind, "data.stored_name": data["stored_name"]}))
    if kind == "hecho" and await db.case_facts.find_one({**base, "date": data["date"], "text": data["text"]}):
        return True
    if kind == "plazo" and await db.case_events.find_one({**base, "date": data["date"], "title": data["title"]}):
        return True
    if kind == "pago" and await db.case_ledger.find_one({**base, "type": data["tipo"], "date": data["date"], "amount": data["amount"]}):
        return True
    key = {"hecho": ("date", "text"), "plazo": ("date", "title"), "pago": ("tipo", "date", "amount"), "aviso": ("text",),
           "checklist": ("tramite", "done"), "calculo": ("type", "inputs"), "ruta": ("stage",), "tipo": ("case_type",), "imagen": ("title",)}[kind]
    return bool(await db.case_proposals.find_one({**base, "kind": kind, **{f"data.{k}": data[k] for k in key}}))


async def rename_file(case_id: str, stored_name: str, filename: str):
    match = {"case_id": case_id}
    await db.case_files.update_one({**match, "stored_name": stored_name}, {"$set": {"filename": filename}})
    await db.case_messages.update_many(
        {**match, "attachments.stored_name": stored_name},
        {"$set": {"attachments.$[a].filename": filename}}, array_filters=[{"a.stored_name": stored_name}],
    )
    for collection in (db.case_facts, db.case_ledger):
        await collection.update_many({**match, "file.stored_name": stored_name}, {"$set": {"file.filename": filename}})


async def _file_ref(case_id: str, stored_name: str) -> Optional[dict]:
    f = await db.case_files.find_one({"case_id": case_id, "stored_name": stored_name}) if stored_name else None
    return {k: f.get(k) for k in FILE_KEYS} if f else None


async def apply(case_doc: dict, p: dict, user: Optional[dict] = None) -> dict:
    from routes.case_records import CHECKLISTS
    case_id, d, now = str(case_doc["_id"]), p["data"], _now()
    base = {"case_id": case_id, "created_at": now, "source": "agente"}
    if p["kind"] == "hecho":
        res = await db.case_facts.insert_one({**base, "date": d["date"], "text": d["text"], "file": await _file_ref(case_id, d["stored_name"])})
        return {"id": str(res.inserted_id)}
    if p["kind"] == "plazo":
        res = await db.case_events.insert_one({**base, "title": d["title"], "date": d["date"], "kind": d["tipo"], "note": d["note"], "done": False, "reminded": []})
        return {"id": str(res.inserted_id)}
    if p["kind"] == "pago":
        start, until = date.fromisoformat(d["date"]), d.get("repeat_until") or d["date"][:7]
        dates = [start]
        while (nxt := start + relativedelta(months=len(dates))).strftime("%Y-%m") <= until:
            dates.append(nxt)
        proof = await _file_ref(case_id, d["stored_name"])
        res = await db.case_ledger.insert_many([
            {**base, "type": d["tipo"], "date": day.isoformat(), "amount": d["amount"], "concept": d["concept"], "file": proof if i == 0 else None}
            for i, day in enumerate(dates)
        ])
        return {"ids": [str(i) for i in res.inserted_ids]}
    if p["kind"] == "renombrar":
        current = await db.case_files.find_one({"case_id": case_id, "stored_name": d["stored_name"]})
        await rename_file(case_id, d["stored_name"], d["new_name"])
        return {"old_name": (current or {}).get("filename") or d["old_name"]}
    if p["kind"] == "checklist":
        prev = case_doc.get("checklist")
        items = prev["items"] if prev and prev.get("tramite") == d["tramite"] else [{"text": t, "done": False} for t in CHECKLISTS[d["tramite"]][1]]
        items = [{"text": i["text"], "done": i["done"] or i["text"] in d["done"]} for i in items]
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"checklist": {"tramite": d["tramite"], "items": items}}})
        return {"checklist": prev}
    if p["kind"] == "calculo":
        title, body = CALCULATORS[d["type"]](d["inputs"])
        content = (f"## {title}\n\n*Cálculo exacto por fórmula con la calculadora del expediente. Los datos los propuso el agente a partir "
                   "del caso y tú los aprobaste: verifica que coincidan con tus documentos.*\n\n" + body)
        res = await db.case_messages.insert_one({"case_id": case_id, "role": "assistant", "content": content, "attachments": [], "kind": "calculation", "created_at": now})
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"updated_at": now}})
        return {"id": str(res.inserted_id)}
    if p["kind"] == "ruta":
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"stage": d["index"], "updated_at": now}})
        return {"stage": int(case_doc.get("stage") or 0)}
    if p["kind"] == "tipo":
        updates = {"case_type": d["case_type"], "stage": 0, "updated_at": now}
        tramite = case_routes.CASE_TYPES[d["case_type"]]["checklist"]
        if tramite and not case_doc.get("checklist"):
            updates["checklist"] = {"tramite": tramite, "items": [{"text": t, "done": False} for t in CHECKLISTS[tramite][1]]}
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": updates})
        return {"case_type": case_doc.get("case_type"), "stage": int(case_doc.get("stage") or 0), "checklist": case_doc.get("checklist")}
    if p["kind"] == "imagen":
        import case_images
        msg = await case_images.generate(case_doc, user or {}, d["prompt"], d["title"])
        return {"id": str(msg["_id"])}
    raise ValueError("Esta sugerencia es solo informativa")


async def undo(case_doc: dict, p: dict):
    case_id, u = str(case_doc["_id"]), p.get("undo") or {}
    collection = {"hecho": db.case_facts, "plazo": db.case_events, "pago": db.case_ledger, "calculo": db.case_messages}.get(p["kind"])
    if collection is not None and (u.get("id") or u.get("ids")):
        for record_id in u.get("ids") or [u["id"]]:
            await collection.delete_one({"_id": ObjectId(record_id), "case_id": case_id})
    elif p["kind"] == "renombrar":
        await rename_file(case_id, p["data"]["stored_name"], u["old_name"])
    elif p["kind"] == "checklist":
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"checklist": u.get("checklist")}})
    elif p["kind"] == "ruta":
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"stage": u.get("stage", 0)}})
    elif p["kind"] == "tipo":
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {k: u.get(k) for k in ("case_type", "stage", "checklist")}})


async def create(case_id: str, raw_items: List[dict], message_id: Optional[str], source: str, limits: Optional[dict] = None) -> int:
    limits = {**LIMITS, **(limits or {})}
    case_doc = await db.cases.find_one({"_id": ObjectId(case_id)})
    if not case_doc:
        return 0
    ctx, counts, made = await _ctx(case_id), {}, 0
    for raw in raw_items:
        kind = raw.get("kind")
        if kind not in limits or counts.get(kind, 0) >= limits[kind]:
            continue
        data = validate(kind, raw, ctx)
        if not data or await _exists(case_id, kind, data):
            continue
        counts[kind] = counts.get(kind, 0) + 1
        doc = {"case_id": case_id, "message_id": message_id, "kind": kind, "data": data, "reason": str(raw.get("reason") or "")[:300],
               "status": "pendiente", "auto": False, "source": source, "created_at": _now()}
        if kind in AUTO_KINDS:
            try:
                doc.update({"undo": await apply(case_doc, doc), "status": "aplicada", "auto": True})
            except Exception as e:
                logger.error(f"No se pudo aplicar sola una sugerencia del caso {case_id}: {e}")
        await db.case_proposals.insert_one(doc)
        made += 1
    return made


async def _prompt(case_doc: dict, exchange: Optional[dict]) -> str:
    from routes.case_records import CHECKLISTS
    case_id = str(case_doc["_id"])
    files = await case_memory.files_index(case_id)
    listing, budget = [], 24000
    for f in files:
        line = f"- {f['filename']}: [{f.get('tipo') or 'sin leer'}] {(f.get('ficha') or f.get('resumen') or '')[:600]}"
        budget -= len(line)
        if budget < 0:
            break
        listing.append(line)
    facts = await db.case_facts.find({"case_id": case_id}).sort("date", 1).to_list(200)
    ledger = await db.case_ledger.find({"case_id": case_id}).sort("date", 1).to_list(200)
    events = await db.case_events.find({"case_id": case_id}).sort("date", 1).to_list(100)
    previous = await db.case_proposals.find({"case_id": case_id, "kind": {"$ne": "renombrar"}}).sort("created_at", -1).to_list(60)
    checklist = case_doc.get("checklist") or {}
    today = (datetime.now(timezone.utc) - timedelta(hours=5)).date().isoformat()
    parts = [
        f"Hoy es {today}. CASO: {case_doc.get('title', '')}. {case_doc.get('description') or ''}",
        "FICHA DEL CASO:\n" + ((case_doc.get("ficha") or case_doc.get("memoria") or "(vacía)")[-14000:]),
        "ARCHIVOS DEL EXPEDIENTE:\n" + ("\n".join(listing) or "- ninguno"),
        "HECHOS YA REGISTRADOS:\n" + ("\n".join(f"- {f['date']}: {f['text'][:200]}" for f in facts) or "- ninguno"),
        "PAGOS Y DEUDAS YA REGISTRADOS:\n" + ("\n".join(f"- {e['date']} {e['type']} {e['amount']:.2f} {e['concept'][:80]}" for e in ledger) or "- ninguno"),
        "PLAZOS Y ETAPAS YA REGISTRADOS:\n" + ("\n".join(f"- {e['date']}: {e['title']}" for e in events) or "- ninguno"),
        "CHECKLIST ACTUAL: " + (f"{checklist.get('tramite')}: " + "; ".join(f"[{'x' if i['done'] else ' '}] {i['text']}" for i in checklist.get("items", [])) if checklist.get("tramite") else "sin elegir"),
        "REQUISITOS POR TRÁMITE:\n" + "\n".join(f"- {k}: " + " | ".join(v[1]) for k, v in CHECKLISTS.items() if v[1]),
        "SUGERENCIAS ANTERIORES (no las repitas):\n" + ("\n".join(f"- {p['kind']}: {json.dumps(p['data'], ensure_ascii=False)[:160]}" for p in previous) or "- ninguna"),
    ]
    if exchange:
        parts.append(
            f"ÚLTIMO INTERCAMBIO (céntrate en lo nuevo que aporta)\nCliente: {exchange['user'][:6000]}\n"
            f"Archivos adjuntos: {', '.join(exchange['files']) or 'ninguno'}\nAgente: {exchange['answer'][:14000]}"
        )
    else:
        parts.append("TAREA: revisa TODO el expediente y propón lo que falte registrar para dejarlo ordenado.")
    route, extra = case_routes.route_out(case_doc), ""
    if route and route["stages"]:
        parts.append(
            f"RUTA DEL CASO ({route['label']}). Etapa actual: {route['stages'][route['current']]['key']}\n"
            + "\n".join(f"- {s['key']}: {s['title']}. {s['desc']}" for s in route["stages"])
        )
        extra += (
            '\n{"kind":"ruta","stage":"clave de la etapa en la que ya está el caso","reason":"hecho o documento que lo demuestra"}'
            '\n- Ruta: propón "ruta" solo si un hecho ya ocurrido o un documento del expediente demuestra que el caso pasó a otra etapa '
            "(por ejemplo, la carta notarial ya fue entregada o la demanda ya fue presentada). Nunca por planes o intenciones."
        )
    if case_doc.get("case_type") == "otro":
        extra += (
            '\n{"kind":"tipo","case_type":"laboral|desalojo|deuda|familia","reason":"por qué corresponde"}'
            '\n- Tipo: propón "tipo" solo cuando lo conversado deje claro que el caso es de una de esas materias.'
        )
    return "\n\n".join(parts) + "\n\n" + FORMAT + extra


async def propose(case_id: str, message_id: Optional[str] = None, exchange: Optional[dict] = None):
    try:
        case_doc = await db.cases.find_one({"_id": ObjectId(case_id)})
        raw = await case_memory._ask(case_id, SYSTEM, await _prompt(case_doc, exchange))
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        items = [x for x in json.loads(match.group(0)) if isinstance(x, dict)] if match else []
        await create(case_id, items, message_id, "chat" if exchange else "ordenar")
    except Exception as e:
        logger.error(f"No se pudieron generar sugerencias del caso {case_id}: {e}")
    finally:
        working.discard(case_id)


def start(case_id: str, message_id: Optional[str] = None, exchange: Optional[dict] = None) -> bool:
    if case_id in working:
        return False
    working.add(case_id)
    case_memory.spawn(propose(case_id, message_id, exchange))
    return True
