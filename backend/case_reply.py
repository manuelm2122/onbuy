import re
from datetime import datetime, timezone

from core import db, logger
from gemini_chat import UserMessage, TextDelta, StreamDone

MAX_CONTINUES = 3
OVERLAP_CHARS = 400
CUT_REASONS = {"max_tokens", "length"}
DOC_OPEN, DOC_CLOSE, CLOSING_MARK = "<<<DOCUMENTO:", "<<<FIN_DOCUMENTO>>>", "<<<SUGERENCIAS:"
END_OK = re.compile(r"[.!?:;)\]»\"'*_`|>\-]\s*$")

CONTINUE_PROMPT = (
    "[AVISO DEL SISTEMA, no es un mensaje del cliente] Tu respuesta anterior se cortó antes de terminar. Continúa EXACTAMENTE "
    "desde el último carácter que escribiste: no repitas nada de lo ya escrito, no saludes, no expliques que continúas ni menciones "
    "este aviso. Si quedó un documento abierto, complétalo hasta el final (fundamentos, petitorio, anexos, fecha y firma) y ciérralo "
    "con <<<FIN_DOCUMENTO>>>. Termina la respuesta como siempre, con la línea <<<SUGERENCIAS: ...>>>."
)
CUT_NOTE = "\n\n*Esta respuesta quedó incompleta por su extensión. Escribe «continúa» y el agente te entrega el resto.*"

REPORT_CONTINUE = (
    "[AVISO DEL SISTEMA] El informe se cortó antes de terminar. Continúa EXACTAMENTE desde el último carácter que escribiste: "
    "no repitas nada de lo ya escrito, no expliques que continúas ni menciones este aviso. Completa todas las secciones que falten "
    "hasta terminar la sección 8 (CONCLUSIÓN DEL CONSULTOR). No uses marcadores <<<...>>>."
)
REPORT_NOTE = "\n\n*Nota: este informe quedó incompleto por su extensión.*"
REPORT_END = re.compile(r"(?im)^\W*8\.\s*CONCLUSI")

PROMPT_RULE = """
- RESPUESTAS COMPLETAS: nunca entregues un documento a medias. Antes de cerrar tu respuesta comprueba que cada documento esté completo de principio a fin (todas sus secciones numeradas, petitorio, anexos, lugar, fecha y firma) y cerrado con <<<FIN_DOCUMENTO>>>. Si el documento es muy extenso, reduce la explicación de fuera del documento, nunca el documento."""


def is_cut(text: str, reason: str = None, needs=None) -> bool:
    if not text.strip():
        return False
    if (reason or "").lower() in CUT_REASONS:
        return True
    if needs and not needs.search(text):
        return True
    if text.count(DOC_OPEN) > text.count(DOC_CLOSE):
        return True
    return CLOSING_MARK not in text and len(text) > 1200 and not END_OK.search(text)


def join(done: str, more: str) -> str:
    more = more.lstrip("\n") if done.endswith("\n") else more
    tail = done[-OVERLAP_CHARS:]
    for size in range(min(len(tail), len(more)), 19, -1):
        if tail.endswith(more[:size]):
            return more[size:]
    return more


async def stream_complete(chat, message, on_text, add_usage, prompt=CONTINUE_PROMPT, note=CUT_NOTE, needs=None) -> dict:
    """Transmite la respuesta y, si se cortó, pide al modelo que la continúe hasta terminarla."""
    text, reason, rounds = "", None, 0
    while True:
        part, reason = [], None
        async for ev in chat.stream_message(message):
            if isinstance(ev, TextDelta):
                part.append(ev.content)
                if not rounds:
                    on_text(ev.content)
            elif isinstance(ev, StreamDone):
                add_usage(ev.usage)
                reason = getattr(ev, "finish_reason", None)
                break
        piece = "".join(part)
        if rounds:
            piece = join(text, piece)
            if piece:
                on_text(piece)
        text += piece
        if not is_cut(text, reason, needs) or rounds >= MAX_CONTINUES or not piece.strip():
            break
        rounds += 1
        message = UserMessage(text=prompt)
    cut = is_cut(text, reason, needs)
    if cut:
        on_text(note)
        text += note
    return {"text": text, "continued": rounds, "cut": cut}


async def record(case_id: str, kind: str, outcome: dict):
    if not outcome["continued"] and not outcome["cut"]:
        return
    logger.warning(f"Respuesta cortada ({kind}) en el caso {case_id}: se continuó {outcome['continued']} vez/veces (incompleta al final: {outcome['cut']})")
    try:
        await db.reply_cuts.insert_one({
            "case_id": case_id, "kind": kind, "rounds": outcome["continued"], "cut": outcome["cut"],
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as e:
        logger.error(f"No se pudo registrar el corte de respuesta: {e}")


async def stats(month_start: str) -> dict:
    month = {"created_at": {"$gte": month_start}}
    return {
        "month": await db.reply_cuts.count_documents(month),
        "month_incomplete": await db.reply_cuts.count_documents({**month, "cut": True}),
        "total": await db.reply_cuts.count_documents({}),
        "total_incomplete": await db.reply_cuts.count_documents({"cut": True}),
    }
