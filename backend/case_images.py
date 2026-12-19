import re
import uuid
import base64
from datetime import datetime, timezone

from bson import ObjectId

from core import db, logger, UPLOAD_DIR, get_app_settings
from ai_engine import build_chat
from gemini_chat import UserMessage, FileContentWithMimeType
from credits import credits_left, with_wallet, charge_wallet
import case_memory

MARK_RE = re.compile(r"<<<IMAGEN_(PEDIDA|SUGERIDA):\s*(.*?)>>>", re.DOTALL)
SYSTEM = (
    "Eres un generador de imágenes profesionales para consultoría legal y contable en Perú. Responde siempre con una imagen. "
    "Estilo limpio y profesional, fondo claro, buena legibilidad. Todo el texto dentro de la imagen va en español, con ortografía "
    "correcta, y usa únicamente los datos que te dan: no inventes nombres, montos ni fechas."
)


class ImageError(Exception):
    pass


def image_credits(cfg: dict) -> int:
    return max(1, int(cfg["image_credits"]))


def prompt_rules(cfg: dict) -> str:
    n = image_credits(cfg)
    return (
        "\n\nIMÁGENES DEL CASO: puedes crear imágenes (esquemas, diagramas de flujo, líneas de tiempo, organigramas, cuadros ilustrados). "
        "Nunca digas que no puedes generar imágenes.\n"
        "- Si el cliente PIDE en su mensaje una imagen, esquema, diagrama, gráfico o dibujo, escribe en una línea propia, antes de las sugerencias: "
        "<<<IMAGEN_PEDIDA: título breve | descripción completa de la imagen>>> y dile que la imagen aparecerá debajo en unos segundos "
        f"y que gasta {n} créditos.\n"
        "- Si el cliente NO la pidió pero una imagen ayudaría de verdad a entender el caso (un flujo de dinero, la secuencia de un trámite, "
        "la relación entre varias partes), escribe en una línea propia: <<<IMAGEN_SUGERIDA: título breve | descripción completa de la imagen>>> "
        f"y dile que debajo verá una tarjeta para aprobarla o descartarla, y que solo si la aprueba se gastan {n} créditos.\n"
        "- La descripción debe entenderse sola, sin leer la conversación: incluye los datos concretos del caso que deben aparecer "
        "(partes, montos, fechas, pasos en orden), en español, en máximo 1200 caracteres.\n"
        "- Máximo una imagen por respuesta. No vuelvas a sugerir una imagen si ya sugeriste una en esta conversación, salvo que el cliente la pida."
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def generate(case_doc: dict, user: dict, prompt: str, title: str = "", request: bool = False, base: str = "") -> dict:
    """Genera la imagen, la guarda en el caso, cobra los créditos y devuelve el mensaje creado."""
    case_id = str(case_doc["_id"])
    is_admin = user.get("role") == "admin"
    cfg = await get_app_settings()
    case_dir = UPLOAD_DIR / "cases" / case_id
    ask, files = prompt, None
    if base:
        source = await db.case_messages.find_one({"case_id": case_id, "attachments": {"$elemMatch": {"stored_name": base, "kind": "generated"}}})
        att = next((a for a in (source or {}).get("attachments", []) if a["stored_name"] == base), None)
        if not att or not (case_dir / base).is_file():
            raise ImageError("La imagen que quieres corregir ya no está en el caso.")
        title = title or re.sub(r"\s*\(corregida\)$", "", att["filename"].rsplit(".", 1)[0]) + " (corregida)"
        ask = f"Corrige la imagen adjunta aplicando únicamente este cambio y conserva igual todo lo demás (diseño, colores, textos y datos): {prompt}"
        files = [FileContentWithMimeType(mime_type=att.get("mime_type") or "image/png", file_path=str(case_dir / base))]
    text, images = "", []
    for attempt in range(2):
        try:
            text, images = await build_chat(
                cfg, session_id=f"caseimg-{case_id}-{uuid.uuid4().hex[:8]}", system_message=SYSTEM, model=cfg["image_model"],
            ).with_params(modalities=["image", "text"]).send_message_multimodal_response(UserMessage(text=ask, file_contents=files))
        except Exception as e:
            logger.error(f"Error generando imagen con {cfg['image_model']}: {e}")
            detail = "No se pudo generar la imagen. Inténtalo de nuevo en unos segundos."
            if is_admin:
                detail = f"No se pudo generar la imagen con el modelo «{cfg['image_model']}». Revisa el modelo de imágenes en Ajustes. Detalle: {str(e)[:300]}"
            raise ImageError(detail)
        if images:
            break
        logger.warning(f"Imagen: {cfg['image_model']} no devolvió imagen (intento {attempt + 1})")
    if not images:
        raise ImageError("El modelo no devolvió ninguna imagen. Describe con más detalle lo que quieres ver e inténtalo otra vez.")
    img = images[0]
    mime = img.get("mime_type") or "image/png"
    ext = ".png" if "png" in mime else ".jpg"
    case_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (case_dir / stored_name).write_bytes(base64.b64decode(img["data"]))
    if request:
        await db.case_messages.insert_one({"case_id": case_id, "role": "user", "content": f"[{'Corrección de imagen' if base else 'Solicitud de imagen'}] {prompt}", "attachments": [], "created_at": _now()})
    credits = image_credits(cfg)
    await db.cases.update_one(
        {"_id": case_doc["_id"]},
        {"$inc": {"spent_usd": round(credits * float(cfg["credit_usd"]), 6), "credits_used": 0 if is_admin else credits}, "$set": {"updated_at": _now()}},
    )
    await charge_wallet(case_doc, 0 if is_admin else credits)
    safe = re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", title).strip()[:80]
    content = f"**{title}**\n\n{'Imagen corregida según tu pedido.' if base else 'Imagen generada con los datos de tu caso.'}" if title else ((text or "").strip() or "Imagen generada según lo solicitado.")
    message = {
        "case_id": case_id,
        "role": "assistant",
        "usage": {"credits": 0 if is_admin else credits, "image": True},
        "content": content,
        "attachments": [{"filename": f"{safe or 'imagen_generada'}{ext}", "stored_name": stored_name, "mime_type": mime,
                         "size": (case_dir / stored_name).stat().st_size, "kind": "generated"}],
        "created_at": _now(),
    }
    result = await db.case_messages.insert_one(dict(message))
    return {**message, "_id": result.inserted_id}


def clean(raw: dict):
    title = re.sub(r"\s+", " ", str(raw.get("title") or "")).strip()
    prompt = str(raw.get("prompt") or "").strip()
    if len(title) < 2 or len(prompt) < 10:
        return None
    return {"title": title[:120], "prompt": prompt[:2000]}


async def _auto(case_id: str, proposal_id, user: dict):
    try:
        case_doc = await with_wallet(await db.cases.find_one({"_id": ObjectId(case_id)}))
        p = await db.case_proposals.find_one({"_id": proposal_id})
        msg = await generate(case_doc, user, p["data"]["prompt"], p["data"]["title"])
        await db.case_proposals.update_one({"_id": proposal_id}, {"$set": {"status": "aplicada", "undo": {"id": str(msg["_id"])}}})
    except Exception as e:
        logger.error(f"No se pudo generar la imagen pedida en el caso {case_id}: {e}")
        await db.case_proposals.update_one({"_id": proposal_id}, {"$set": {"status": "pendiente", "auto": False}})


async def from_chat(case_id: str, message_id: str, mode: str, body: str, user: dict):
    """Crea la tarjeta de imagen que el agente dejó en su respuesta; si el cliente la pidió, la genera de inmediato."""
    title, _, prompt = body.partition("|")
    data = clean({"title": title, "prompt": prompt or title})
    if not data:
        return
    asked = mode == "PEDIDA"
    if not asked and await db.case_proposals.find_one({"case_id": case_id, "kind": "imagen", "status": "pendiente"}):
        return
    case_doc = await with_wallet(await db.cases.find_one({"_id": ObjectId(case_id)}))
    if asked and user.get("role") != "admin" and credits_left(case_doc) <= 0:
        asked = False
    res = await db.case_proposals.insert_one({
        "case_id": case_id, "message_id": message_id, "kind": "imagen", "data": data,
        "reason": "La pediste en el chat" if asked else "El agente cree que una imagen te ayudaría a entender el caso",
        "status": "aplicando" if asked else "pendiente", "auto": asked, "source": "chat", "created_at": _now(),
    })
    if asked:
        case_memory.spawn(_auto(case_id, res.inserted_id, user))
