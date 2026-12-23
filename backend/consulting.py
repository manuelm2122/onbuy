import re
import uuid
import asyncio
import base64
import shutil
import logging
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import StreamingResponse, FileResponse
from bson import ObjectId
from pydantic import BaseModel, Field


from ai_engine import build_chat
import case_memory
import case_agent
import case_routes
from credits import usage_cost, credits_for, credits_left, check_upload_cap, with_wallet, with_wallets, charge_wallet
import case_images
import case_library
import case_reply

from gemini_chat import UserMessage, FileContentWithMimeType, TextDelta, StreamDone

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors as rl_colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle, Image as RLImage, KeepTogether

logger = logging.getLogger(__name__)

MAX_CASE_FILE_SIZE = 50 * 1024 * 1024
AI_ERROR = "El servicio de IA no pudo completar la respuesta. Inténtalo de nuevo en unos segundos."
KEEPALIVE = "\u200b"
KEEPALIVE_SECONDS = 10
STREAM_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
AI_FAILURES = (
    (("429", "resource_exhausted", "ratelimit", "rate limit", "quota"),
     "La IA rechazó la consulta por límite de uso o cuota agotada (error 429). Revisa el saldo o la cuota de la clave de IA.",
     "El servicio de IA está saturado en este momento. Inténtalo de nuevo en unos minutos."),
    (("401", "403", "api key", "api_key", "permission_denied", "unauthenticated", "authentication"),
     "La IA rechazó la clave configurada (error de autenticación). Revisa la clave de IA en Configuración.",
     "El servicio de IA no está disponible en este momento. Inténtalo más tarde."),
    (("404", "not_found", "not found", "is not supported"),
     "El modelo de IA configurado no está disponible (error 404). Revisa el modelo en Configuración.",
     "El servicio de IA no está disponible en este momento. Inténtalo más tarde."),
)


def _ai_failure(error: Exception, is_admin: bool) -> str:
    """Devuelve el aviso de error del chat; '[ERROR!]' marca fallos que no se arreglan reintentando."""
    detail = str(error)
    low = detail.lower()
    for needles, admin_msg, client_msg in AI_FAILURES:
        if any(n in low for n in needles):
            return f"\n\n[ERROR!] {admin_msg if is_admin else client_msg}"
    if is_admin:
        return f"\n\n[ERROR] {AI_ERROR} Detalle: {' '.join(detail.split())[:200]}"
    return f"\n\n[ERROR] {AI_ERROR}"
HISTORY_MESSAGES = 24
HISTORY_CHARS = 12000
HISTORY_FULL_MESSAGES = 12
HISTORY_FULL_CHARS = 80000
HISTORY_CUT_NOTE = "\n[...texto restante de este mensaje omitido del historial por longitud; el mensaje original SÍ se entregó y se mostró completo al usuario. No lo trates como una respuesta cortada...]"


def _fit_history(content: str, limit: int) -> str:
    if len(content) <= limit:
        return content
    cut = content[:limit]
    space = cut.rfind(" ")
    return (cut[:space] if space > limit - 200 else cut) + HISTORY_CUT_NOTE
MAX_REREAD_FILES = 5
MAX_CHAT_FILES = 10
PAGE_MESSAGES = 40

CASE_EXT_MIME = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".avi": "video/x-msvideo",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
}

CONSULTING_SYSTEM_PROMPT = """Eres el Consultor Integral de OnBuySolutions: un profesional multidisciplinario de élite para casos de condominios, juntas de propietarios, administradoras y clientes en el Perú. Combinas tres especialidades con dominio profundo del marco normativo peruano:

1. ABOGADO CIVIL: Código Civil peruano, Ley N° 27157 y su Reglamento (D.S. N° 035-2006-VIVIENDA), contratos, obligaciones, propiedad horizontal, responsabilidad civil, cartas notariales, procesos civiles y arbitraje.
2. ABOGADO PENAL: Código Penal peruano, delitos patrimoniales (apropiación ilícita, estafa, administración fraudulenta, falsificación de documentos), denuncias ante la Fiscalía, proceso penal peruano (NCPP).
3. CONTADOR PÚBLICO COLEGIADO: NIIF, NIA, tributación SUNAT, peritajes contables, conciliaciones bancarias, auditoría financiera de juntas de propietarios.

Trabajas dentro de un CASO (expediente). Toda la conversación y los archivos aportados (texto, imágenes, PDFs, hojas de cálculo, audios, videos) forman parte del expediente y debes recordarlos y organizarlos mentalmente.

REGLAS:
- Redacta SIEMPRE en español formal profesional peruano.
- Organiza la información del caso: cuando recibas nuevos datos o archivos, intégralos con lo ya conocido y señala inconsistencias o vacíos.
- Si falta información clave para aconsejar bien, pídela explícitamente al final de tu respuesta.
- Tienes acceso a búsqueda de Google: úsala cuando necesites normativa vigente, jurisprudencia, tasas, plazos o datos actuales. Cita la fuente y la norma exacta.
- Cuando el usuario pida un documento (carta notarial, denuncia, contrato, informe pericial, requerimiento, acta), redáctalo COMPLETO y listo para usar, con estructura formal peruana y campos entre corchetes [ ] para datos faltantes. OBLIGATORIO: delimita cada documento formal exactamente así, con los marcadores en líneas propias:
<<<DOCUMENTO: Título del documento>>>
(contenido completo del documento en Markdown)
<<<FIN_DOCUMENTO>>>
Dentro de los marcadores escribe SOLO el texto final del documento, sin comentarios ni explicaciones; esos van fuera de los marcadores. Esto permite exportar a PDF únicamente el documento limpio.
- El expediente tiene herramientas propias que el cliente abre con los botones "Calculadoras" y "Plazos": calculadoras exactas por fórmula (beneficios sociales, intereses legales, pensiones de alimentos devengadas, alquileres impagos) y una línea de tiempo con recordatorios por correo. En el menú "Herramientas" también tiene: checklist de requisitos por trámite, cuaderno de hechos (cronología que se exporta como relación de hechos), registro de pagos y deudas (estado de cuenta), "Expediente para presentar" (un solo PDF foliado con el escrito, el índice y los anexos numerados) y la descarga completa del caso en ZIP. Recomiéndalas cuando ayuden y usa tal cual los registros que el cliente añada a esta conversación. Cuando haga falta una liquidación de ese tipo, indica qué datos reunir y recomienda usar la calculadora en lugar de hacer tú la aritmética; sus resultados aparecen en esta conversación y debes usarlos tal cual. Además, después de cada respuesta tuya el sistema ordena el expediente por sí solo: anota en el cuaderno de hechos los hechos con fecha exacta, pone nombres claros a los archivos y muestra al cliente tarjetas para aprobar plazos, pagos o deudas, cálculos y avances del checklist. Por eso nunca digas que no puedes escribir en las herramientas: menciona con exactitud fechas, montos, partes y el nombre del archivo que prueba cada dato, y avisa al cliente que revise las tarjetas de sugerencia que aparecen debajo de tu respuesta.
- Solo tienes a la vista los archivos adjuntos al mensaje actual; de los archivos anteriores conservas lo que ya analizaste (está en la conversación y en la memoria del caso). Si para responder bien necesitas volver a leer un archivo anterior, pide al cliente que escriba su nombre exacto en el mensaje o que use el botón "Releer estos archivos". De cada archivo del expediente tienes un resumen en la lista de archivos, y el sistema vuelve a adjuntar por sí solo los originales que la pregunta necesita: cuando veas archivos adjuntos que el cliente no acaba de subir, son relecturas. Nunca pidas que suba otra vez un archivo que ya está en la lista. Si un dato exacto no está ni en la ficha ni en lo adjunto, dilo y pide releer el archivo por su nombre; no lo inventes.
- Analiza a fondo cualquier archivo adjunto: extrae montos, fechas, nombres, cláusulas e irregularidades relevantes para el caso.
- Responde en Markdown (títulos ##, listas, tablas, negritas).
- Escribe para una persona sin formación legal: frases cortas, explica cada término jurídico la primera vez que lo uses y termina indicando el siguiente paso concreto.
- Al final de CADA respuesta, en una línea propia, propone de 2 a 3 mensajes breves (máximo 60 caracteres cada uno) que el cliente podría enviarte a continuación, redactados en primera persona como si los escribiera el cliente, exactamente así: <<<SUGERENCIAS: mensaje 1 | mensaje 2 | mensaje 3>>>
- En temas de alto riesgo legal, recuerda que tu consultoría no reemplaza el patrocinio de un abogado colegiado ni la firma de un contador público, e indícalo brevemente cuando corresponda.""" + case_library.PROMPT_RULE + case_reply.PROMPT_RULE


class CaseCreate(BaseModel):
    title: str = Field(min_length=2)
    description: Optional[str] = None
    case_type: Optional[str] = None


class CaseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class ImageGenInput(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    base: Optional[str] = Field(default=None, max_length=120)


class ExportPdfInput(BaseModel):
    message_id: str
    only_document: bool = False
    doc_index: Optional[int] = None
    format: str = "pdf"


CASE_IMAGE_RE = re.compile(r"!\[(.*?)\]\(caso:([\w.\-]+)\)")
SUGGEST_RE = re.compile(r"<<<SUGERENCIAS:\s*(.*?)>>>", re.DOTALL)
DOC_BLOCK_RE = re.compile(r"<<<DOCUMENTO:\s*(.*?)\s*>>>\s*\n?(.*?)<<<FIN_DOCUMENTO>>>", re.DOTALL)

FINAL_REPORT_PROMPT = """Genera el INFORME FINAL DEL EXPEDIENTE para el cierre de este caso, dirigido al cliente. Analiza TODA la conversación y archivos aportados en el expediente.

DATOS PARA EL INFORME:
- Documentos formales emitidos durante el caso: {emitted}
- Archivos aportados por el cliente: {uploads}

ESTRUCTURA EXACTA (Markdown, sin marcadores <<<DOCUMENTO>>>):

## 1. DATOS DEL EXPEDIENTE
Título del caso, materia (civil/penal/contable), período de trabajo, partes involucradas identificadas.

## 2. RESUMEN DE LOS HECHOS
Narración cronológica y objetiva de los hechos del caso según lo aportado.

## 3. ANÁLISIS LEGAL (CIVIL Y PENAL)
Normas aplicables citadas con precisión, delitos o infracciones identificados, viabilidad de las acciones.

## 4. ANÁLISIS CONTABLE-FINANCIERO
Montos involucrados, movimientos analizados, hallazgos contables. Si no hubo análisis contable, indícalo.

## 5. DOCUMENTOS EMITIDOS Y EVIDENCIA APORTADA
Tabla Markdown: Documento/Archivo | Tipo | Propósito. NO transcribas los documentos completos (se anexan automáticamente al final del PDF).

## 6. ESTADO DEL CASO Y ACCIONES REALIZADAS
Qué se hizo durante la consultoría y en qué estado queda el caso al cierre.

## 7. RECOMENDACIONES Y PRÓXIMOS PASOS
Lista numerada de acciones concretas que el cliente debe ejecutar, con plazos sugeridos.

## 8. CONCLUSIÓN DEL CONSULTOR
Opinión profesional integral de cierre, con la reserva de que la ejecución procesal requiere abogado colegiado."""


NAVY = rl_colors.HexColor("#0F172A")
SKY = rl_colors.HexColor("#0284C7")
GRAY = rl_colors.HexColor("#64748B")
LIGHT = rl_colors.HexColor("#F1F5F9")


def _md_inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", text)
    return text


def _consulting_pdf(case_title: str, content: str, case_id: str) -> bytes:
    buf = BytesIO()
    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, textColor=NAVY, spaceAfter=6, leading=24),
        "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=10, textColor=GRAY, spaceAfter=4),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, textColor=NAVY, spaceBefore=14, spaceAfter=7),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, textColor=SKY, spaceBefore=10, spaceAfter=5),
        "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, textColor=rl_colors.HexColor("#1E293B"), alignment=TA_JUSTIFY, leading=14, spaceAfter=6),
        "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=9.5, textColor=rl_colors.HexColor("#1E293B"), leading=14, leftIndent=14, spaceAfter=4),
        "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8, textColor=rl_colors.HexColor("#1E293B"), leading=11),
        "cellh": ParagraphStyle("cellh", fontName="Helvetica-Bold", fontSize=8, textColor=rl_colors.white, leading=11),
        "legal": ParagraphStyle("legal", fontName="Helvetica-Oblique", fontSize=8, textColor=GRAY, alignment=TA_JUSTIFY, leading=11),
    }

    def on_page(canvas, doc_):
        canvas.saveState()
        canvas.setStrokeColor(SKY)
        canvas.setLineWidth(2)
        canvas.line(2 * cm, A4[1] - 1.3 * cm, A4[0] - 2 * cm, A4[1] - 1.3 * cm)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(NAVY)
        canvas.drawString(2 * cm, A4[1] - 1.1 * cm, "ONBUYSOLUTIONS")
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(GRAY)
        canvas.drawRightString(A4[0] - 2 * cm, A4[1] - 1.1 * cm, "Consultoría Legal y Contable")
        canvas.drawCentredString(A4[0] / 2, 1 * cm, f"OnBuySolutions — Documento de consultoría asistida por IA | Página {doc_.page}")
        canvas.restoreState()

    pdf = SimpleDocTemplate(buf, pagesize=A4, topMargin=2.2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm)
    story = [
        Spacer(1, 8),
        Paragraph(_md_inline(case_title), styles["title"]),
        Paragraph(f"Documento de consultoría — Emitido el {datetime.now(timezone.utc).strftime('%d/%m/%Y')} — Expediente {case_id}", styles["subtitle"]),
        HRFlowable(width="100%", thickness=1, color=SKY, spaceAfter=12),
    ]

    lines = (content or "").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.strip().startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            rows = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    continue
                rows.append(cells)
            if rows:
                ncols = max(len(r) for r in rows)
                data = []
                for ridx, r in enumerate(rows):
                    r = r + [""] * (ncols - len(r))
                    style = styles["cellh"] if ridx == 0 else styles["cell"]
                    data.append([Paragraph(_md_inline(c), style) for c in r])
                t = Table(data, colWidths=[17.0 / ncols * cm] * ncols, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, LIGHT]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.append(t)
                story.append(Spacer(1, 8))
            continue
        s = line.strip()
        picture = CASE_IMAGE_RE.fullmatch(s)
        if picture:
            path = case_images.UPLOAD_DIR / "cases" / case_id / picture.group(2)
            try:
                from PIL import Image as PILImage
                with PILImage.open(path) as src:
                    src = src.convert("RGB")
                    src.thumbnail((1600, 1600))
                    w, h = src.size
                    light = BytesIO()
                    src.save(light, "JPEG", quality=82)
                light.seek(0)
                scale = min(17 * cm / w, 21 * cm / h)
                story.append(KeepTogether([Paragraph(_md_inline(picture.group(1)), styles["h3"]), RLImage(light, width=w * scale, height=h * scale), Spacer(1, 10)]))
            except Exception as e:
                logger.warning(f"No se pudo insertar la imagen {picture.group(2)} en el PDF: {e}")
            i += 1
            continue
        if s.startswith("### "):
            story.append(Paragraph(_md_inline(s[4:]), styles["h3"]))
        elif s.startswith("## "):
            story.append(Paragraph(_md_inline(s[3:]), styles["h2"]))
        elif s.startswith("# "):
            story.append(Paragraph(_md_inline(s[2:]), styles["h2"]))
        elif re.match(r"^[-*]\s+", s):
            story.append(Paragraph("•&nbsp;&nbsp;" + _md_inline(re.sub(r"^[-*]\s+", "", s)), styles["bullet"]))
        elif re.match(r"^\d+\.\s+", s):
            story.append(Paragraph(_md_inline(s), styles["bullet"]))
        else:
            story.append(Paragraph(_md_inline(s), styles["body"]))
        i += 1

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY, spaceAfter=8))
    story.append(Paragraph(
        "Documento elaborado por el módulo de Consultoría de OnBuySolutions mediante Inteligencia Artificial (Google Gemini) con supervisión humana requerida "
        "(Ley N° 31814 y D.S. N° 115-2025-PCM). No sustituye el patrocinio de un abogado colegiado ni la firma de un contador público colegiado. "
        f"Expediente de referencia: {case_id}.",
        styles["legal"],
    ))
    pdf.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buf.getvalue()


def export_response(title: str, content: str, case_id: str, prefix: str, fmt: str = "pdf") -> StreamingResponse:
    import unicodedata
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    safe = re.sub(r"[^\w\-]", "_", ascii_title)[:50]
    if fmt == "docx":
        from case_docx import build_docx
        data, ext, mime = build_docx(title, content, case_id), "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        data, ext, mime = _consulting_pdf(title, content, case_id), "pdf", "application/pdf"
    return StreamingResponse(BytesIO(data), media_type=mime, headers={"Content-Disposition": f'attachment; filename="{prefix}_{safe}.{ext}"'})


def create_consulting_router(db, get_current_user, get_app_settings, upload_dir: Path) -> APIRouter:
    router = APIRouter(prefix="/cases")
    cases_dir = upload_dir / "cases"
    cases_dir.mkdir(exist_ok=True)
    _inflight = {}
    _busy = set()
    _failures = {}

    async def _wait_reply(task, case_id: str, client_msg_id: str):
        yield KEEPALIVE
        while not (await asyncio.wait({task}, timeout=KEEPALIVE_SECONDS))[0]:
            yield KEEPALIVE
        reply = await db.case_messages.find_one({"case_id": case_id, "role": "assistant", "reply_to": client_msg_id})
        if reply and not reply.get("partial"):
            yield reply["content"]
        else:
            yield _failures.pop(client_msg_id, None) or f"\n\n[ERROR] {AI_ERROR}"

    def _is_admin(user: dict) -> bool:
        return user.get("role") == "admin"

    async def _get_case(case_id: str, user: dict) -> dict:
        try:
            oid = ObjectId(case_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Caso no encontrado")
        case_doc = await db.cases.find_one({"_id": oid})
        if not case_doc:
            raise HTTPException(status_code=404, detail="Caso no encontrado")
        if not _is_admin(user) and case_doc.get("user_id") != user["_id"]:
            raise HTTPException(status_code=404, detail="Caso no encontrado")
        return await with_wallet(case_doc)

    def _require_usable(case_doc: dict, user: dict, need_paid: bool = False):
        if _is_admin(user):
            return
        left = credits_left(case_doc)
        paid = case_doc.get("payment_status") == "autorizada"
        if not paid and (need_paid or left <= 0):
            raise HTTPException(status_code=402, detail={
                "msg": "Tu cuenta aún no tiene créditos habilitados. Actívalos para seguir consultando con el agente.",
                "error_code": "CASE_NOT_PAID",
            })
        if left <= 0:
            raise HTTPException(status_code=402, detail={
                "msg": "Usaste todos tus créditos. Agrega un paquete adicional para continuar con tus casos.",
                "error_code": "QUOTA_EXHAUSTED",
            })

    async def _charge(case_id: str, cost_usd: float, user: dict, billable_usd: Optional[float] = None) -> int:
        if cost_usd <= 0:
            return 0
        billable = cost_usd if billable_usd is None else min(billable_usd, cost_usd)
        credits = 0 if _is_admin(user) else credits_for(billable, await get_app_settings())
        case_doc = await db.cases.find_one_and_update(
            {"_id": ObjectId(case_id)},
            {"$inc": {"spent_usd": round(cost_usd, 6), "credits_used": credits, "reread_usd": round(cost_usd - billable, 6)}},
            projection={"user_id": 1, "owner_role": 1},
        )
        await charge_wallet(case_doc, credits)
        return credits

    def _usage(cfg: dict, usage) -> dict:
        tokens_in = int(getattr(usage, "input_tokens", 0) or 0)
        tokens_out = int(getattr(usage, "output_tokens", 0) or 0)
        searches = int(getattr(usage, "searches", 0) or 0)
        return {"input_tokens": tokens_in, "output_tokens": tokens_out, "searches": searches,
                "cost": usage_cost(cfg, tokens_in, tokens_out, searches)}

    def _history(msgs: List[dict]) -> List[dict]:
        history = []
        msgs = msgs[-HISTORY_MESSAGES:]
        for i, m in enumerate(msgs):
            limit = HISTORY_FULL_CHARS if i >= len(msgs) - HISTORY_FULL_MESSAGES else HISTORY_CHARS
            content = m.get("content", "")
            if m.get("attachments"):
                names = ", ".join(a["filename"] for a in m["attachments"])
                content = f"{content}\n[Archivos adjuntados en este mensaje: {names}]".strip()
            if content:
                history.append({"role": m["role"], "content": _fit_history(content, limit)})
        return history

    def _is_named(text: str, filename: str) -> bool:
        low, name = text.lower(), filename.lower()
        stem = Path(name).stem
        return name in low or (len(stem) >= 4 and stem in low)

    def _serialize_message(m: dict) -> dict:
        return {
            "id": str(m["_id"]),
            "case_id": m["case_id"],
            "role": m["role"],
            "content": m.get("content", ""),
            "has_document": bool(DOC_BLOCK_RE.search(m.get("content", ""))),
            "attachments": [
                {k: a.get(k) for k in ("filename", "stored_name", "mime_type", "size", "kind")}
                for a in m.get("attachments", [])
            ],
            "created_at": m["created_at"],
            "usage": m.get("usage"),
            "citations": m.get("citations"),
            "kind": m.get("kind"),
            "suggestions": m.get("suggestions") or [],
            "annexes": m.get("annexes") or [],
        }

    async def _case_stats(case_ids: List[str]) -> dict:
        rows = await db.case_messages.aggregate([
            {"$match": {"case_id": {"$in": case_ids}}},
            {"$group": {
                "_id": "$case_id",
                "msgs": {"$sum": 1},
                "files": {"$sum": {"$cond": [{"$gt": [{"$size": {"$ifNull": ["$attachments", []]}}, 0]}, 1, 0]}},
            }},
        ]).to_list(len(case_ids) or 1)
        pending = await db.payments.distinct("user_id", {"status": "pending_manual"})
        return {"counts": {r["_id"]: r for r in rows}, "pending": set(pending)}

    async def _serialize_case(c: dict, stats: dict = None) -> dict:
        cid = str(c["_id"])
        stats = stats or await _case_stats([cid])
        count = stats["counts"].get(cid, {})
        msgs, files = count.get("msgs", 0), count.get("files", 0)
        is_admin_case = c.get("user_id") is None or c.get("owner_role") == "admin"
        return {
            "id": cid,
            "title": c["title"],
            "description": c.get("description") or "",
            "status": c.get("status", "activo"),
            "created_at": c["created_at"],
            "updated_at": c.get("updated_at", c["created_at"]),
            "message_count": msgs,
            "messages_with_files": files,
            "final_report": c.get("final_report"),
            "payment_status": "autorizada" if is_admin_case else c.get("payment_status", "pendiente_pago"),
            "budget_usd": None if is_admin_case else round(c.get("budget_usd", 0.0) or 0.0, 4),
            "spent_usd": None if is_admin_case else round(c.get("spent_usd", 0.0) or 0.0, 4),
            "owner_email": c.get("owner_email"),
            "is_admin_case": is_admin_case,
            "client_id": c.get("client_id"),
            "credits_limit": None if is_admin_case else int(c.get("credits_limit", 0) or 0),
            "credits_used": None if is_admin_case else int(c.get("credits_used", 0) or 0),
            "credits_left": None if is_admin_case else credits_left(c),
            "case_credits_used": None if is_admin_case else int(c.get("case_credits_used", 0) or 0),
            "pending_manual": False if is_admin_case else c.get("user_id") in stats["pending"],
            "case_type": c.get("case_type"),
            "route": case_routes.route_out(c),
        }

    @router.post("")
    async def create_case(data: CaseCreate, user: dict = Depends(get_current_user)):
        now = datetime.now(timezone.utc).isoformat()
        admin = _is_admin(user)
        trial = 0
        if not admin:
            cfg = await get_app_settings()
            claimed = await db.users.find_one_and_update(
                {"_id": ObjectId(user["_id"]), "trial_used": {"$ne": True}},
                {"$set": {"trial_used": True}, "$inc": {"credits_total": int(cfg["trial_credits"])}},
            )
            trial = int(cfg["trial_credits"]) if claimed else 0
        doc = {
            "title": data.title.strip(),
            "description": (data.description or "").strip(),
            "status": "activo",
            "user_id": user["_id"],
            "owner_email": user["email"],
            "owner_role": user.get("role", "cliente"),
            "payment_status": "autorizada" if admin else ("prueba" if trial else "pendiente_pago"),
            "budget_usd": None if admin else 0.0,
            "spent_usd": 0.0,
            "credits_limit": 0,
            "credits_used": 0,
            "created_at": now,
            "updated_at": now,
        }
        meta = case_routes.CASE_TYPES.get(data.case_type)
        if meta:
            doc.update({"case_type": data.case_type, "stage": 0})
            if meta["checklist"]:
                from routes.case_records import CHECKLISTS
                doc["checklist"] = {"tramite": meta["checklist"], "items": [{"text": t, "done": False} for t in CHECKLISTS[meta["checklist"]][1]]}
        result = await db.cases.insert_one(doc)
        (cases_dir / str(result.inserted_id)).mkdir(exist_ok=True)
        doc["_id"] = result.inserted_id
        if meta:
            await db.case_messages.insert_one({
                "case_id": str(result.inserted_id), "role": "assistant", "content": case_routes.welcome(data.case_type),
                "attachments": [], "kind": "welcome", "created_at": now,
            })
        return await _serialize_case(await with_wallet(doc))

    @router.get("/clients")
    async def search_clients(q: str = "", user: dict = Depends(get_current_user)):
        if not _is_admin(user):
            raise HTTPException(status_code=403, detail="Solo el administrador puede buscar clientes")
        activity = {}
        async for row in db.cases.aggregate([
            {"$match": {"user_id": {"$ne": None}}},
            {"$group": {"_id": "$user_id", "n": {"$sum": 1}, "last": {"$max": "$updated_at"}}},
        ]):
            activity[row["_id"]] = row
        query = {"role": {"$ne": "admin"}}
        term = q.strip()[:80]
        if term:
            rx = {"$regex": re.escape(term), "$options": "i"}
            query["$or"] = [{"name": rx}, {"email": rx}]
        else:
            query["_id"] = {"$in": [ObjectId(i) for i in activity if ObjectId.is_valid(i)]}
        users = await db.users.find(query, {"name": 1, "email": 1}).to_list(2000)
        out = [{
            "id": str(u["_id"]), "name": u.get("name") or u["email"], "email": u["email"],
            "case_count": activity.get(str(u["_id"]), {}).get("n", 0),
            "last_activity": activity.get(str(u["_id"]), {}).get("last"),
        } for u in users]
        out.sort(key=lambda c: c["last_activity"] or "", reverse=True)
        return out[:20]

    @router.get("")
    async def list_cases(owner_id: Optional[str] = None, user: dict = Depends(get_current_user)):
        if not _is_admin(user):
            query = {"user_id": user["_id"]}
        elif owner_id:
            query = {"user_id": owner_id}
        else:
            query = {"$or": [{"user_id": user["_id"]}, {"user_id": None}]}
        docs = await db.cases.find(query, {"ficha": 0, "memoria": 0, "checklist": 0}).sort("updated_at", -1).to_list(500)
        stats = await _case_stats([str(c["_id"]) for c in docs])
        return [await _serialize_case(c, stats) for c in await with_wallets(docs)]

    @router.get("/{case_id}")
    async def get_case(case_id: str, before: Optional[str] = None, limit: int = PAGE_MESSAGES, user: dict = Depends(get_current_user)):
        case_doc = await _get_case(case_id, user)
        query = {"case_id": case_id}
        if before:
            query["created_at"] = {"$lt": before}
        limit = max(1, min(limit, 200))
        msgs = await db.case_messages.find(query).sort("created_at", -1).to_list(limit + 1)
        has_more = len(msgs) > limit
        msgs = list(reversed(msgs[:limit]))
        return {"case": await _serialize_case(case_doc), "messages": [_serialize_message(m) for m in msgs], "has_more": has_more}

    @router.get("/{case_id}/file-index")
    async def get_file_index(case_id: str, user: dict = Depends(get_current_user)):
        await _get_case(case_id, user)
        await case_memory.backfill(case_id)
        return [
            {k: f.get(k) for k in ("filename", "stored_name", "size", "status", "tipo", "resumen", "mime_type", "transcript")}
            for f in await case_memory.files_index(case_id)
        ]

    async def _save_upload(case_doc: dict, user: dict, f: UploadFile) -> dict:
        ext = Path(f.filename).suffix.lower()
        if ext not in CASE_EXT_MIME:
            raise HTTPException(status_code=400, detail=f"Formato no soportado: {ext}. Usa PDF, imágenes, Excel/CSV, audio o video.")
        content = await f.read()
        if len(content) > MAX_CASE_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"El archivo {f.filename} supera los 50MB")
        await check_upload_cap(case_doc, user, len(content))
        case_dir = cases_dir / str(case_doc["_id"])
        case_dir.mkdir(exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{ext}"
        (case_dir / stored_name).write_bytes(content)
        return {"filename": f.filename, "stored_name": stored_name, "mime_type": CASE_EXT_MIME[ext], "size": len(content), "kind": "upload"}

    @router.post("/{case_id}/files")
    async def upload_case_file(
        case_id: str,
        file: UploadFile = File(...),
        batch_id: str = Form(min_length=6, max_length=40),
        user: dict = Depends(get_current_user),
    ):
        case_doc = await _get_case(case_id, user)
        if not _is_admin(user) and case_doc.get("payment_status") not in ("autorizada", "prueba"):
            raise HTTPException(status_code=402, detail="Habilita tu cuenta para subir archivos al expediente.")
        att = await _save_upload(case_doc, user, file)
        now = datetime.now(timezone.utc).isoformat()
        await db.case_messages.update_one(
            {"case_id": case_id, "kind": "upload", "batch_id": batch_id},
            {"$push": {"attachments": att},
             "$setOnInsert": {"role": "user", "content": "Archivos añadidos al expediente.", "created_at": now}},
            upsert=True,
        )
        await db.cases.update_one({"_id": case_doc["_id"]}, {"$set": {"updated_at": now}})
        await case_memory.register_files(case_id, [att])
        return att

    @router.put("/{case_id}")
    async def update_case(case_id: str, data: CaseUpdate, user: dict = Depends(get_current_user)):
        await _get_case(case_id, user)
        updates = {}
        if data.title is not None and data.title.strip():
            updates["title"] = data.title.strip()
        if data.description is not None:
            updates["description"] = data.description.strip()
        if data.status is not None:
            if data.status not in ("activo", "archivado", "cerrado"):
                raise HTTPException(status_code=400, detail="Estado inválido")
            updates["status"] = data.status
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.cases.update_one({"_id": ObjectId(case_id)}, {"$set": updates})
        return await _serialize_case(await _get_case(case_id, user))

    @router.delete("/{case_id}")
    async def delete_case(case_id: str, user: dict = Depends(get_current_user)):
        await _get_case(case_id, user)
        deleted = await case_memory.purge_case(case_id)
        return {"message": f"Caso eliminado por completo ({deleted} mensajes y sus archivos)"}

    @router.post("/{case_id}/chat")
    async def case_chat(
        case_id: str,
        text: str = Form(...),
        files: List[UploadFile] = File(default=[]),
        client_msg_id: Optional[str] = Form(None),
        user: dict = Depends(get_current_user),
    ):
        case_doc = await _get_case(case_id, user)
        existing = None
        if client_msg_id:
            existing = await db.case_messages.find_one({"case_id": case_id, "role": "user", "client_msg_id": client_msg_id})
        if existing:
            reply = await db.case_messages.find_one({"case_id": case_id, "role": "assistant", "reply_to": client_msg_id})
            if reply and not reply.get("partial"):
                async def replay():
                    yield reply["content"]
                return StreamingResponse(replay(), media_type="text/plain; charset=utf-8", headers=STREAM_HEADERS)
            running = _inflight.get(existing["_id"])
            if running and not reply:
                return StreamingResponse(_wait_reply(running, case_id, client_msg_id), media_type="text/plain; charset=utf-8", headers=STREAM_HEADERS)
            if reply:
                await db.case_messages.delete_one({"_id": reply["_id"]})
        _require_usable(case_doc, user)
        if not text.strip() and not files:
            raise HTTPException(status_code=400, detail="Escribe un mensaje o adjunta un archivo")
        if not _is_admin(user) and case_id in _busy:
            raise HTTPException(status_code=409, detail="El agente todavía está respondiendo tu mensaje anterior. Espera a que termine para enviar otro.")
        if len(files) > MAX_CHAT_FILES:
            raise HTTPException(status_code=400, detail=f"Adjunta como máximo {MAX_CHAT_FILES} archivos por mensaje. Para subir un expediente completo usa Herramientas → Archivos del expediente.")
        case_dir = cases_dir / case_id
        case_dir.mkdir(exist_ok=True)

        attachments = existing.get("attachments", []) if existing else []
        incoming = []
        for f in [] if existing else files or []:
            ext = Path(f.filename).suffix.lower()
            if ext not in CASE_EXT_MIME:
                raise HTTPException(status_code=400, detail=f"Formato no soportado: {ext}. Usa PDF, imágenes, Excel/CSV, audio o video.")
            content = await f.read()
            if len(content) > MAX_CASE_FILE_SIZE:
                raise HTTPException(status_code=400, detail=f"El archivo {f.filename} supera los 50MB")
            incoming.append((f, ext, content))
        await check_upload_cap(case_doc, user, sum(len(c) for _, _, c in incoming))
        for f, ext, content in incoming:
            stored_name = f"{uuid.uuid4().hex}{ext}"
            (case_dir / stored_name).write_bytes(content)
            attachments.append({
                "filename": f.filename,
                "stored_name": stored_name,
                "mime_type": CASE_EXT_MIME[ext],
                "size": len(content),
                "kind": "upload",
            })

        now = datetime.now(timezone.utc).isoformat()
        user_msg = existing or {
            "case_id": case_id, "role": "user", "content": text.strip(), "attachments": attachments,
            "client_msg_id": client_msg_id, "created_at": now,
        }
        if not existing:
            await db.case_messages.insert_one(user_msg)

        await case_memory.register_files(case_id, attachments)
        await case_memory.backfill(case_id)
        index = await case_memory.files_index(case_id)
        prior = await db.case_messages.find({"case_id": case_id, "_id": {"$ne": user_msg["_id"]}}).sort("created_at", -1).to_list(HISTORY_MESSAGES)
        history = _history(list(reversed(prior)))
        expediente = await case_memory.build_context(case_doc, index, attachments)

        current = {a["stored_name"] for a in attachments}
        named = [f for f in index if f["stored_name"] not in current and _is_named(text, f["filename"])][-MAX_REREAD_FILES:]
        picked = await case_memory.pick_files(case_id, text, index, current | {f["stored_name"] for f in named})
        reread = case_memory.within_budget(named + picked)
        auto = [f for f in reread if f in picked]
        free_tokens = case_memory.reread_tokens(case_id, auto)
        file_contents = await case_memory.file_contents(attachments + reread, case_dir)
        prompt_text = text.strip() or "Analiza los archivos adjuntos e intégralos al expediente del caso."
        if reread:
            prompt_text += "\n[El sistema vuelve a adjuntar para releer: " + ", ".join(f["filename"] for f in reread) + "]"

        cfg = await get_app_settings()
        chat = build_chat(
            cfg,
            session_id=f"case-{case_id}",
            system_message=CONSULTING_SYSTEM_PROMPT + case_images.prompt_rules(cfg) + "\n\n" + expediente + await case_library.context(case_id) + case_routes.context(case_doc),
            initial_messages=history,
        ).with_tools([{"googleSearch": {}}])
        queue = asyncio.Queue()

        async def run():
            chunks = []
            used = None
            failed = False
            reply_id = None
            failure = f"\n\n[ERROR] {AI_ERROR}"
            try:
                def on_text(piece):
                    chunks.append(piece)
                    queue.put_nowait(piece)

                def add_usage(u):
                    nonlocal used
                    step = _usage(cfg, u)
                    used = {k: used[k] + step[k] for k in step} if used else step

                msg = UserMessage(text=prompt_text, file_contents=file_contents or None)
                outcome = await case_reply.stream_complete(chat, msg, on_text, add_usage)
                await case_reply.record(case_id, "chat", outcome)
            except Exception as e:
                logger.error(f"Error en chat de consultoría: {e}")
                failed = True
                failure = _ai_failure(e, _is_admin(user))
            answer = "".join(chunks)
            found = SUGGEST_RE.search(answer)
            suggestions = [t.strip()[:90] for t in found.group(1).split("|") if t.strip()][:3] if found else []
            answer = SUGGEST_RE.sub("", answer).strip()
            listed = case_library.ATTACH_RE.search(answer)
            answer = case_library.ATTACH_RE.sub("", answer).strip()
            image = case_images.MARK_RE.search(answer)
            answer = case_images.MARK_RE.sub("", answer).strip()
            try:
                if answer.strip():
                    cost = used.pop("cost") if used else 0.0
                    if used:
                        billable = usage_cost(cfg, max(0, used["input_tokens"] - free_tokens), used["output_tokens"], used["searches"])
                        used["credits"] = await _charge(case_id, cost, user, billable)
                        used["reread"] = [f["filename"] for f in reread]
                        used["reread_free"] = [f["filename"] for f in auto]
                    reply_id = (await db.case_messages.insert_one({
                        "case_id": case_id,
                        "role": "assistant",
                        "content": answer,
                        "attachments": [],
                        "reply_to": client_msg_id,
                        "partial": failed,
                        "usage": used,
                        "suggestions": [] if failed else suggestions,
                        "annexes": await case_library.resolve_annexes(case_id, listed.group(1), index, answer) if listed and not failed else [],
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    })).inserted_id
                    nombres = ", ".join(a["filename"] for a in attachments) or "ninguno"
                    bloque = (
                        f"[{datetime.now(timezone.utc).isoformat()}] "
                        f"Usuario: {text.strip()[:800]}\n"
                        f"Archivos de este turno: {nombres}\n"
                        f"Conclusión: {answer[:3000]}"
                    )
                    memoria = ((case_doc.get("memoria") or "") + "\n\n" + bloque).strip()
                    if len(memoria) > 24000:
                        memoria = memoria[-24000:]
                    await db.cases.update_one(
                        {"_id": ObjectId(case_id)},
                        {"$set": {"updated_at": datetime.now(timezone.utc).isoformat(), "memoria": memoria}},
                    )
                else:
                    failed = True
            except Exception as e:
                logger.error(f"Error guardando respuesta de consultoría: {e}")
            finally:
                _inflight.pop(user_msg["_id"], None)
                _busy.discard(case_id)
                if failed:
                    if client_msg_id:
                        if len(_failures) > 200:
                            _failures.clear()
                        _failures[client_msg_id] = failure
                    queue.put_nowait(failure)
                queue.put_nowait(None)
            if answer.strip() and not failed:
                if reply_id and image:
                    await case_images.from_chat(case_id, str(reply_id), image.group(1), image.group(2), user)
                if reply_id:
                    case_agent.start(case_id, str(reply_id), {"user": text.strip(), "answer": answer, "files": [a["filename"] for a in attachments]})
                await case_memory.update_ficha(case_id, text.strip(), answer, [a["filename"] for a in attachments])

        _busy.add(case_id)
        _inflight[user_msg["_id"]] = asyncio.create_task(run())

        async def generate():
            yield KEEPALIVE
            while True:
                try:
                    chunk = await asyncio.wait_for(queue.get(), KEEPALIVE_SECONDS)
                except asyncio.TimeoutError:
                    yield KEEPALIVE
                    continue
                if chunk is None:
                    break
                yield chunk

        return StreamingResponse(generate(), media_type="text/plain; charset=utf-8", headers=STREAM_HEADERS)

    @router.post("/{case_id}/generate-image")
    async def generate_case_image(case_id: str, data: ImageGenInput, user: dict = Depends(get_current_user)):
        case_doc = await _get_case(case_id, user)
        _require_usable(case_doc, user)
        try:
            msg = await case_images.generate(case_doc, user, data.prompt, request=True, base=data.base or "")
        except case_images.ImageError as e:
            raise HTTPException(status_code=503, detail=str(e))
        return _serialize_message(msg)

    @router.post("/{case_id}/final-report")
    async def generate_final_report(case_id: str, user: dict = Depends(get_current_user)):
        case_doc = await _get_case(case_id, user)
        _require_usable(case_doc, user, need_paid=True)
        msgs = await db.case_messages.find({"case_id": case_id}).sort("created_at", 1).to_list(1000)
        if not msgs:
            raise HTTPException(status_code=400, detail="El caso no tiene conversación aún; no hay expediente que informar")

        history = _history(msgs)
        system = CONSULTING_SYSTEM_PROMPT + "\n\n" + await case_memory.build_context(case_doc, await case_memory.files_index(case_id))

        emitted = []
        for m in msgs:
            if m["role"] == "assistant":
                emitted.extend(DOC_BLOCK_RE.findall(m.get("content", "")))
        uploads = [a["filename"] for m in msgs for a in m.get("attachments", []) if a.get("kind") == "upload"]

        prompt = FINAL_REPORT_PROMPT.format(
            emitted="; ".join(t.strip() for t, _ in emitted) or "Ninguno",
            uploads="; ".join(uploads) or "Ninguno",
        )

        cfg = await get_app_settings()
        chat = build_chat(
            cfg,
            session_id=f"final-{case_id}-{uuid.uuid4().hex[:8]}",
            system_message=system,
            initial_messages=history,
        )

        chunks = []
        used = None
        def add_usage(u):
            nonlocal used
            step = _usage(cfg, u)
            used = {k: used[k] + step[k] for k in step} if used else step

        try:
            outcome = await case_reply.stream_complete(
                chat, UserMessage(text=prompt), chunks.append, add_usage,
                prompt=case_reply.REPORT_CONTINUE, note=case_reply.REPORT_NOTE, needs=case_reply.REPORT_END,
            )
            await case_reply.record(case_id, "informe", outcome)
        except Exception as e:
            logger.error(f"Error generando informe final: {e}")
            raise HTTPException(status_code=502, detail="No se pudo generar el informe final. Inténtalo de nuevo en unos segundos.")
        report_md = SUGGEST_RE.sub("", "".join(chunks)).strip()
        if not report_md:
            raise HTTPException(status_code=502, detail="No se pudo generar el informe final. Inténtalo de nuevo en unos segundos.")
        credits = await _charge(case_id, used["cost"], user) if used else 0
        report_md = DOC_BLOCK_RE.sub(lambda mt: f"### {mt.group(1).strip()}\n\n{mt.group(2).strip()}", report_md)
        if emitted:
            report_md += "\n\n## ANEXOS — DOCUMENTOS EMITIDOS EN EL EXPEDIENTE\n"
            for i, (t, b) in enumerate(emitted, 1):
                report_md += f"\n### Anexo {i}: {t.strip()}\n\n{b.strip()}\n"

        report_md = CASE_IMAGE_RE.sub("", report_md)
        pictures = [a for m in msgs for a in m.get("attachments", []) if a.get("kind") == "generated" and (a.get("mime_type") or "").startswith("image/")
                    and (cases_dir / case_id / a["stored_name"]).is_file()]
        if pictures:
            report_md += "\n\n## IMÁGENES Y ESQUEMAS DEL EXPEDIENTE\n\nElaborados con inteligencia artificial a partir de los datos del caso; son material de apoyo, no prueba.\n"
            for i, a in enumerate(pictures, 1):
                report_md += f"\n![Imagen {i}: {a['filename'].rsplit('.', 1)[0]}](caso:{a['stored_name']})\n"

        pdf_bytes = _consulting_pdf(f"Informe Final del Expediente — {case_doc['title']}", report_md, case_id)
        case_dir = cases_dir / case_id
        case_dir.mkdir(exist_ok=True)
        stored_name = f"informe_final_{uuid.uuid4().hex[:8]}.pdf"
        (case_dir / stored_name).write_bytes(pdf_bytes)

        import unicodedata
        ascii_title = unicodedata.normalize("NFKD", case_doc["title"]).encode("ascii", "ignore").decode("ascii")
        safe_title = re.sub(r"[^\w\-]", "_", ascii_title)[:50]
        final_report = {
            "stored_name": stored_name,
            "filename": f"Informe_Final_{safe_title}.pdf",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "credits": credits,
            "continued": outcome["continued"],
            "incomplete": outcome["cut"],
        }
        await db.cases.update_one(
            {"_id": ObjectId(case_id)},
            {"$set": {"final_report": final_report, "updated_at": datetime.now(timezone.utc).isoformat()}},
        )
        return final_report

    @router.get("/{case_id}/files/{stored_name}")
    async def download_case_file(case_id: str, stored_name: str, user: dict = Depends(get_current_user)):
        await _get_case(case_id, user)
        if "/" in stored_name or ".." in stored_name:
            raise HTTPException(status_code=400, detail="Nombre inválido")
        path = cases_dir / case_id / stored_name
        if not path.is_file():
            raise HTTPException(status_code=404, detail="Archivo no encontrado")
        meta = await db.case_messages.find_one({"case_id": case_id, "attachments.stored_name": stored_name})
        filename = stored_name
        if meta:
            for a in meta.get("attachments", []):
                if a["stored_name"] == stored_name:
                    filename = a["filename"]
        else:
            case_doc = await db.cases.find_one({"_id": ObjectId(case_id)})
            fr = (case_doc or {}).get("final_report") or {}
            record = await db.case_ledger.find_one({"case_id": case_id, "file.stored_name": stored_name}) or await db.case_facts.find_one({"case_id": case_id, "file.stored_name": stored_name})
            if fr.get("stored_name") == stored_name:
                filename = fr.get("filename", stored_name)
            elif record:
                filename = record["file"]["filename"]
        return FileResponse(path, filename=filename)

    @router.get("/{case_id}/documents")
    async def list_case_documents(case_id: str, user: dict = Depends(get_current_user)):
        await _get_case(case_id, user)
        return [
            {"message_id": d["message_id"], "doc_index": d["doc_index"], "title": d["name"], "preview": d["detail"][:160], "created_at": d["created_at"]}
            for d in await case_library.docs(case_id)
        ]

    @router.post("/{case_id}/export-pdf")
    async def export_case_pdf(case_id: str, data: ExportPdfInput, user: dict = Depends(get_current_user)):
        case_doc = await _get_case(case_id, user)
        try:
            msg = await db.case_messages.find_one({"_id": ObjectId(data.message_id), "case_id": case_id})
        except Exception:
            msg = None
        if not msg or not msg.get("content"):
            raise HTTPException(status_code=404, detail="Mensaje no encontrado")
        content = msg["content"]
        title = case_doc["title"]
        if data.only_document:
            blocks = DOC_BLOCK_RE.findall(content)
            if not blocks:
                raise HTTPException(status_code=400, detail="Este mensaje no contiene un documento delimitado. Usa 'Exportar respuesta completa' o pide al consultor que redacte el documento.")
            if data.doc_index is not None:
                if data.doc_index < 0 or data.doc_index >= len(blocks):
                    raise HTTPException(status_code=404, detail="Documento no encontrado en este mensaje")
                blocks = [blocks[data.doc_index]]
            title = blocks[0][0].strip() or case_doc["title"]
            content = "\n\n".join(b[1].strip() for b in blocks)
        else:
            content = DOC_BLOCK_RE.sub(lambda mt: f"## {mt.group(1).strip()}\n\n{mt.group(2).strip()}", content)
        if data.format not in ("pdf", "docx"):
            raise HTTPException(status_code=400, detail="Formato no disponible")
        return export_response(title, content, case_id, "Documento" if data.only_document else "Consultoria", data.format)

    return router
