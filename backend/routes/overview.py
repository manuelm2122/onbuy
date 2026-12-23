from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from core import db
from security import get_current_user, require_admin
import case_reply

router = APIRouter(prefix="/admin")

LIMA = timezone(timedelta(hours=-5))
DUE_SOON_DAYS = 5


def _month_bounds(now: datetime):
    start = now.astimezone(LIMA).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    prev_start = (start - timedelta(days=1)).replace(day=1)
    to_utc = lambda d: d.astimezone(timezone.utc).isoformat()
    return to_utc(prev_start), to_utc(start)


def _parse(value):
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


async def _sales(start: str, end: str = None):
    total, count = 0.0, 0
    async for p in db.payments.find({"status": "completed"}, {"amount_usd": 1, "captured_at": 1, "created_at": 1}):
        when = p.get("captured_at") or p.get("created_at") or ""
        if when >= start and (end is None or when < end):
            total += float(p.get("amount_usd") or 0)
            count += 1
    return {"total_usd": round(total, 2), "count": count}


async def _complaints_due(now: datetime):
    overdue, soon = 0, 0
    async for c in db.complaints.find({"status": {"$ne": "respondido"}}, {"due_date": 1}):
        due = _parse(c.get("due_date"))
        if not due:
            continue
        days = (due - now).total_seconds() / 86400
        if days < 0:
            overdue += 1
        elif days <= DUE_SOON_DAYS:
            soon += 1
    return overdue, soon


async def _recent(collection, query, build, limit=6):
    docs = await db[collection].find(query).sort("created_at", -1).to_list(limit)
    return [build(d) for d in docs if _parse(d.get("created_at"))]


async def _activity():
    money = lambda p: f"US$ {float(p.get('amount_usd') or 0):.2f}"
    items = []
    items += await _recent("payments", {"status": {"$in": ["completed", "pending_manual"]}}, lambda p: {
        "type": "pago", "section": "pagos", "at": p.get("captured_at") or p["created_at"],
        "title": "Pago recibido" if p["status"] == "completed" else "Pago por aprobar",
        "detail": f"{money(p)} · {p.get('user_email', '—')}",
    })
    items += await _recent("cases", {"owner_role": {"$ne": "admin"}}, lambda c: {
        "type": "caso", "section": "consultoria", "at": c["created_at"],
        "title": "Caso nuevo", "detail": f"{c.get('title', 'Sin título')} · {c.get('owner_email', '—')}",
    })
    items += await _recent("contacts", {}, lambda c: {
        "type": "mensaje", "section": "mensajes", "at": c["created_at"],
        "title": "Mensaje de contacto", "detail": f"{c.get('name', '—')} · {c.get('service') or c.get('email', '')}",
    })
    items += await _recent("complaints", {}, lambda c: {
        "type": "reclamo", "section": "reclamos", "at": c["created_at"],
        "title": f"{c.get('request_type', 'Reclamo')} {c.get('code', '')}".strip(), "detail": c.get("consumer_name", "—"),
    })
    items += await _recent("users", {"role": {"$ne": "admin"}}, lambda u: {
        "type": "usuario", "section": "clientes", "at": u["created_at"],
        "title": "Usuario registrado", "detail": f"{u.get('name', '—')} · {u.get('email', '')}",
    })
    items.sort(key=lambda i: str(i["at"]), reverse=True)
    return items[:10]


@router.get("/overview")
async def admin_overview(user: dict = Depends(get_current_user)):
    require_admin(user)
    now = datetime.now(timezone.utc)
    prev_start, month_start = _month_bounds(now)
    active = {"status": {"$nin": ["archivado", "cerrado"]}}
    overdue, soon = await _complaints_due(now)
    return {
        "sales": {"month": await _sales(month_start), "previous": await _sales(prev_start, month_start)},
        "cases": {
            "active": await db.cases.count_documents(active),
            "clients": await db.cases.count_documents({**active, "owner_role": {"$ne": "admin"}}),
        },
        "audits": {
            "in_progress": await db.audits.count_documents({"status": {"$in": ["pendiente", "analizando"]}}),
            "total": await db.audits.count_documents({}),
        },
        "attention": {
            "payments_pending": await db.payments.count_documents({"status": "pending_manual"}),
            "invoices_pending": await db.payments.count_documents({"invoice_status": "pending", "billing": {"$ne": None}}),
            "contacts_unread": await db.contacts.count_documents({"read": {"$ne": True}}),
            "mail_unread": await db.mail_messages.count_documents({"direction": "inbound", "read": False}),
            "complaints_overdue": overdue,
            "complaints_due_soon": soon,
        },
        "reply_cuts": await case_reply.stats(month_start),
        "activity": await _activity(),
    }
