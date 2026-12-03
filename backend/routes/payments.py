import base64
import html
import uuid
from datetime import datetime, timezone, timedelta

import httpx
from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from core import db, logger, get_app_settings
from typing import Optional

from models import CreateOrderInput, ManualPaymentInput, FreeActivationInput
from routes.coupons import apply_coupon, coupon_fields, record_redemption
from security import get_current_user, require_admin
from email_service import send_email
from credits import credit_guide

router = APIRouter(prefix="/payments")

RATE_CACHE_HOURS = 6
PLAN_LABELS = {
    "small": "Condominio pequeño (menos de 50 dptos.)",
    "medium": "Condominio mediano-grande (50 a 150 dptos.)",
    "consulting": "Consulta legal-contable con IA",
}


def billing_html(b: dict) -> str:
    rows = [("Nombres y apellidos", b["full_name"]), ("DNI", b["dni"]), ("Correo", b["email"]),
            ("Comprobante", "Factura" if b["doc_type"] == "factura" else "Boleta")]
    if b["doc_type"] == "factura":
        rows += [("RUC", b["ruc"]), ("Razón social", b["business_name"])]
    return "<p><b>Datos para el comprobante</b><br>" + "<br>".join(f"{k}: {html.escape(v)}" for k, v in rows) + "</p>"


async def _save_billing(user: dict, data) -> dict:
    billing = data.billing.model_dump()
    await db.users.update_one({"_id": ObjectId(user["_id"])}, {"$set": {"billing": billing}})
    return billing


def _billing_prefill(user: dict) -> dict:
    return user.get("billing") or {"full_name": user.get("name", ""), "dni": "", "email": user["email"], "doc_type": "boleta", "ruc": "", "business_name": ""}


def _paypal_base(mode: str) -> str:
    return "https://api-m.sandbox.paypal.com" if mode == "sandbox" else "https://api-m.paypal.com"


async def _paypal_token(cfg: dict) -> str:
    if not cfg.get("paypal_client_id") or not cfg.get("paypal_secret"):
        raise HTTPException(status_code=503, detail="Los pagos con PayPal no están configurados. Contacta a OnBuySolutions.")
    auth = base64.b64encode(f"{cfg['paypal_client_id']}:{cfg['paypal_secret']}".encode()).decode()
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{_paypal_base(cfg['paypal_mode'])}/v1/oauth2/token",
            headers={"Authorization": f"Basic {auth}"},
            data={"grant_type": "client_credentials"},
        )
    if r.status_code != 200:
        logger.error(f"PayPal token error {r.status_code}: {r.text[:300]}")
        raise HTTPException(status_code=502, detail="No se pudo conectar con PayPal. Verifica las credenciales en Configuración.")
    return r.json()["access_token"]


async def get_pen_usd_rate() -> float:
    now = datetime.now(timezone.utc)
    cached = await db.cache.find_one({"_id": "pen_usd"})
    if cached and datetime.fromisoformat(cached["fetched_at"]) > now - timedelta(hours=RATE_CACHE_HOURS):
        return cached["rate"]
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get("https://open.er-api.com/v6/latest/PEN")
            r.raise_for_status()
            rate = float(r.json()["rates"]["USD"])
        await db.cache.update_one({"_id": "pen_usd"}, {"$set": {"rate": rate, "fetched_at": now.isoformat()}}, upsert=True)
        return rate
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo tipo de cambio: {e}")
        if cached:
            return cached["rate"]
        raise HTTPException(status_code=503, detail="No se pudo obtener el tipo de cambio del día. Intenta nuevamente en unos minutos.")


@router.get("/config")
async def payment_config(user: dict = Depends(get_current_user)):
    cfg = await get_app_settings()
    if not cfg.get("paypal_client_id"):
        raise HTTPException(status_code=503, detail="Los pagos con PayPal no están configurados.")
    return {"client_id": cfg["paypal_client_id"], "mode": cfg["paypal_mode"], "currency": "USD"}


async def _own_case(case_id: str, user: dict) -> dict:
    if user.get("role") == "admin":
        raise HTTPException(status_code=400, detail="Los casos del administrador no requieren pago")
    try:
        case = await db.cases.find_one({"_id": ObjectId(case_id), "user_id": user["_id"]})
    except Exception:
        case = None
    if not case:
        raise HTTPException(status_code=404, detail="Consulta no encontrada")
    return case


async def case_offer(cfg: dict, case: dict) -> dict:
    extra = case.get("payment_status") == "autorizada"
    amount_usd = round(float(cfg["price_extra_usd" if extra else "price_chat_usd"]), 2)
    rate = await get_pen_usd_rate()
    return {
        "plan": "extra" if extra else "chat",
        "credits": int(cfg["extra_credits" if extra else "chat_credits"]),
        "amount_usd": amount_usd,
        "amount_pen": round(amount_usd / rate, 2),
        "rate_pen_per_usd": round(1 / rate, 4),
    }


async def priced_offer(cfg: dict, case: dict, user: dict, coupon: Optional[str]) -> dict:
    offer = await case_offer(cfg, case)
    return await apply_coupon(coupon, user, offer) if coupon and coupon.strip() else offer


async def grant_case_purchase(pay: dict, cfg: dict):
    await record_redemption(pay)
    credits = int(pay.get("credits") or cfg["extra_credits" if pay.get("plan") == "extra" else "chat_credits"])
    await db.cases.update_one(
        {"_id": ObjectId(pay["item_id"])},
        {"$set": {"payment_status": "autorizada", "updated_at": datetime.now(timezone.utc).isoformat()},
         "$inc": {"credits_limit": credits, "budget_usd": round(credits * float(cfg["credit_usd"]), 4)}},
    )
    return credits


@router.get("/case-offer/{case_id}")
async def get_case_offer(case_id: str, coupon: Optional[str] = None, user: dict = Depends(get_current_user)):
    cfg = await get_app_settings()
    case = await _own_case(case_id, user)
    offer = await priced_offer(cfg, case, user, coupon)
    pending = await db.payments.find_one({"item_id": case_id, "status": "pending_manual"})
    return {
        **offer,
        "credit_guide": credit_guide(cfg),
        "paypal_client_id": cfg.get("paypal_client_id") or None,
        "paypal_mode": cfg["paypal_mode"],
        "bank_account_pen": cfg["bank_account_pen"],
        "bank_account_usd": cfg["bank_account_usd"],
        "whatsapp_number": cfg["whatsapp_number"],
        "pending_manual": {"currency": pending["currency"], "amount": pending["amount"], "reference": pending["order_id"], "billing": pending.get("billing")} if pending else None,
        "billing": _billing_prefill(user),
    }


@router.post("/manual")
async def request_manual_payment(data: ManualPaymentInput, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    if data.currency not in ("PEN", "USD"):
        raise HTTPException(status_code=400, detail="Moneda inválida")
    cfg = await get_app_settings()
    case = await _own_case(data.item_id, user)
    if await db.payments.find_one({"item_id": data.item_id, "status": "pending_manual"}):
        raise HTTPException(status_code=400, detail="Ya tienes una solicitud de pago pendiente de aprobación para este chat")
    offer = await priced_offer(cfg, case, user, data.coupon)
    if offer["amount_usd"] <= 0:
        raise HTTPException(status_code=400, detail="Tu cupón cubre el total: usa el botón de activación gratuita.")
    billing = await _save_billing(user, data)
    reference = f"MAN-{uuid.uuid4().hex[:8].upper()}"
    amount = offer["amount_pen"] if data.currency == "PEN" else offer["amount_usd"]
    await db.payments.insert_one({
        "order_id": reference,
        "item_type": "case",
        "item_id": data.item_id,
        "concept": case["title"],
        "is_recharge": offer["plan"] == "extra",
        "user_id": user["_id"],
        "user_email": user["email"],
        "plan": offer["plan"],
        "credits": offer["credits"],
        "method": "manual",
        "amount_pen": offer["amount_pen"],
        "amount_usd": offer["amount_usd"],
        "exchange_rate_usd_per_pen": round(1 / offer["rate_pen_per_usd"], 6),
        "currency": data.currency,
        "amount": amount,
        "billing": billing,
        **coupon_fields(offer),
        "status": "pending_manual",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    symbol = "S/" if data.currency == "PEN" else "US$"
    background_tasks.add_task(
        send_email,
        cfg["forward_email"] or cfg["complaints_notify_email"],
        f"[onbuysolutions.com] Pago manual por aprobar — {reference}",
        f"<p>El usuario <b>{html.escape(user['email'])}</b> solicitó pagar por depósito o transferencia.</p>"
        f"<p>Chat: {html.escape(case['title'])}<br>Monto: {symbol} {amount:.2f}<br>Referencia: {reference}</p>"
        f"{billing_html(billing)}"
        "<p>Cuando verifiques el abono, apruébalo en el panel → Pagos.</p>",
    )
    return {"reference": reference, "currency": data.currency, "amount": amount, "message": "Solicitud registrada. Habilitaremos tu chat cuando confirmemos el abono."}


@router.post("/manual/{payment_id}/{action}")
async def resolve_manual_payment(payment_id: str, action: str, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    require_admin(user)
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=404, detail="Acción inválida")
    now = datetime.now(timezone.utc).isoformat()
    try:
        pay = await db.payments.find_one_and_update(
            {"_id": ObjectId(payment_id), "status": "pending_manual"},
            {"$set": {"status": "completed" if action == "approve" else "rejected", "captured_at": now, "resolved_by": user["email"],
                      **({"invoice_status": "pending"} if action == "approve" else {})}},
        )
    except Exception:
        pay = None
    if not pay:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada o ya resuelta")
    if action == "reject":
        return {"message": "Solicitud rechazada"}
    cfg = await get_app_settings()
    credits = await grant_case_purchase(pay, cfg)
    background_tasks.add_task(
        send_email,
        pay["user_email"],
        "Pago confirmado — tu chat fue habilitado",
        f"<p>Confirmamos tu pago (referencia {pay['order_id']}). Se agregaron <b>{credits} créditos</b> a tu chat "
        f"«{html.escape(pay.get('concept', ''))}». Ya puedes continuar desde tu panel.</p>",
    )
    return {"message": f"Pago aprobado: se agregaron {credits} créditos al chat"}


@router.post("/create-order")
async def create_order(data: CreateOrderInput, user: dict = Depends(get_current_user)):
    cfg = await get_app_settings()
    is_recharge = False

    if data.item_type != "case":
        raise HTTPException(status_code=400, detail="Las auditorías se gestionan con nuestro equipo; no se pagan en línea.")
    case = await _own_case(data.item_id, user)
    offer = await priced_offer(cfg, case, user, data.coupon)
    if offer["amount_usd"] <= 0:
        raise HTTPException(status_code=400, detail="Tu cupón cubre el total: usa el botón de activación gratuita.")
    plan, is_recharge, credits = offer["plan"], offer["plan"] == "extra", offer["credits"]
    description = f"Asesoría legal y contable — {case['title']}" + (" (créditos adicionales)" if is_recharge else "")
    concept = case["title"]
    rate = await get_pen_usd_rate()
    amount_usd, amount_pen = offer["amount_usd"], offer["amount_pen"]

    token = await _paypal_token(cfg)
    body = {
        "intent": "CAPTURE",
        "purchase_units": [{
            "reference_id": data.item_id,
            "description": description[:127],
            "amount": {"currency_code": "USD", "value": f"{amount_usd:.2f}"},
        }],
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{_paypal_base(cfg['paypal_mode'])}/v2/checkout/orders",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=body,
        )
    if r.status_code not in (200, 201):
        logger.error(f"PayPal create order error {r.status_code}: {r.text[:300]}")
        raise HTTPException(status_code=502, detail="PayPal no pudo crear la orden de pago. Intenta nuevamente.")
    order = r.json()
    billing = await _save_billing(user, data)

    await db.payments.insert_one({
        "order_id": order["id"],
        "item_type": data.item_type,
        "item_id": data.item_id,
        "concept": concept,
        "is_recharge": is_recharge,
        "user_id": user["_id"],
        "user_email": user["email"],
        "plan": plan,
        "credits": credits,
        "method": "paypal",
        "amount_pen": amount_pen,
        "exchange_rate_usd_per_pen": rate,
        "amount_usd": amount_usd,
        "currency": "USD",
        "billing": billing,
        **coupon_fields(offer),
        "status": "created",
        "paypal_mode": cfg["paypal_mode"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"order_id": order["id"], "amount_usd": amount_usd, "amount_pen": amount_pen}


@router.post("/free")
async def free_activation(data: FreeActivationInput, user: dict = Depends(get_current_user)):
    cfg = await get_app_settings()
    case = await _own_case(data.item_id, user)
    offer = await priced_offer(cfg, case, user, data.coupon)
    if offer["amount_usd"] > 0:
        raise HTTPException(status_code=400, detail="Este cupón no cubre el total del pago.")
    now = datetime.now(timezone.utc).isoformat()
    pay = {
        "order_id": f"CUP-{uuid.uuid4().hex[:8].upper()}",
        "item_type": "case",
        "item_id": data.item_id,
        "concept": case["title"],
        "is_recharge": offer["plan"] == "extra",
        "user_id": user["_id"],
        "user_email": user["email"],
        "plan": offer["plan"],
        "credits": offer["credits"],
        "method": "coupon",
        "amount_pen": 0.0,
        "amount_usd": 0.0,
        "currency": "USD",
        "amount": 0.0,
        **coupon_fields(offer),
        "status": "completed",
        "created_at": now,
        "captured_at": now,
    }
    await db.payments.insert_one(pay)
    credits = await grant_case_purchase(pay, cfg)
    return {"message": f"¡Cupón canjeado! Se agregaron {credits} créditos a tu chat sin costo."}


def _payment_email_html(name: str, concept_rows: str, pay: dict, capture_id: str, intro: str) -> str:
    from routes.auth import _email_shell
    return _email_shell(f"""
        <h2 style="color:#0F172A; font-size:17px; margin:0 0 12px;">¡Pago confirmado!</h2>
        <p style="color:#334155; font-size:13px; line-height:1.6; margin:0 0 16px;">
          Hola <b>{html.escape(name)}</b>: {intro}
        </p>
        <table cellpadding="6" cellspacing="0" style="font-size:13px; color:#334155; border:1px solid #E2E8F0; width:100%;">
          {concept_rows}
          <tr><td><b>Monto</b></td><td>USD {pay['amount_usd']:.2f} (S/ {pay['amount_pen']:.2f})</td></tr>
          <tr style="background:#F8FAFC;"><td><b>ID de transacción</b></td><td style="font-family:monospace; font-size:11px;">{capture_id}</td></tr>
        </table>
        <p style="margin:20px 0 0;">
          <a href="https://www.onbuysolutions.com/panel" style="background:#0284C7; color:#ffffff; text-decoration:none; padding:12px 28px; border-radius:999px; font-size:13px; font-weight:bold;">Ir a mi panel</a>
        </p>""")


@router.post("/capture/{order_id}")
async def capture_order(order_id: str, background_tasks: BackgroundTasks, user: dict = Depends(get_current_user)):
    pay = await db.payments.find_one({"order_id": order_id, "user_id": user["_id"]})
    if not pay:
        raise HTTPException(status_code=404, detail="Orden de pago no encontrada")
    if pay.get("status") == "completed":
        return {"message": "El pago ya fue procesado.", "already_captured": True}

    cfg = await get_app_settings()
    token = await _paypal_token(cfg)
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{_paypal_base(cfg['paypal_mode'])}/v2/checkout/orders/{order_id}/capture",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        data = r.json() if r.content else {}
        if r.status_code == 422 and any(i.get("issue") == "ORDER_ALREADY_CAPTURED" for i in data.get("details", [])):
            r = await client.get(
                f"{_paypal_base(cfg['paypal_mode'])}/v2/checkout/orders/{order_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            data = r.json()

    if r.status_code not in (200, 201) or data.get("status") != "COMPLETED":
        logger.error(f"PayPal capture error {r.status_code}: {str(data)[:300]}")
        raise HTTPException(status_code=400, detail="El pago no pudo completarse. No se realizó ningún cobro; intenta nuevamente.")

    captures = data["purchase_units"][0].get("payments", {}).get("captures", [])
    capture_id = captures[0]["id"] if captures else order_id
    payer_email = data.get("payer", {}).get("email_address")
    now = datetime.now(timezone.utc).isoformat()

    claimed = await db.payments.find_one_and_update(
        {"_id": pay["_id"], "status": {"$ne": "completed"}},
        {"$set": {"status": "completed", "capture_id": capture_id, "payer_email": payer_email, "captured_at": now,
                  **({"invoice_status": "pending"} if pay.get("billing") else {})}},
    )
    if not claimed:
        return {"message": "El pago ya fue procesado.", "already_captured": True}

    item_type = pay.get("item_type", "audit")
    item_id = pay.get("item_id") or pay.get("audit_id")

    if item_type == "case":
        await grant_case_purchase(pay, cfg)
        logger.info(f"Pago PayPal completado: {capture_id} — consulta {item_id} {'recargada' if pay.get('is_recharge') else 'activada'}")
        case = await db.cases.find_one({"_id": ObjectId(item_id)})
        if case and pay.get("billing"):
            doc = "Factura" if pay["billing"]["doc_type"] == "factura" else "Boleta"
            background_tasks.add_task(
                send_email,
                cfg["forward_email"] or cfg["complaints_notify_email"],
                f"[onbuysolutions.com] {doc} pendiente de emitir — pago PayPal {capture_id}",
                f"<p>El usuario <b>{html.escape(user['email'])}</b> pagó con PayPal y su chat ya está habilitado.</p>"
                f"<p>Chat: {html.escape(case['title'])}<br>Monto: US$ {pay['amount_usd']:.2f} (S/ {pay['amount_pen']:.2f})<br>Transacción: {capture_id}</p>"
                f"{billing_html(pay['billing'])}"
                "<p>Cuando emitas el comprobante, márcalo como emitido en el panel → Usuarios.</p>",
            )
        if case:
            intro = (
                "recibimos tu pago vía PayPal y tu consulta fue <b>recargada</b>: ya puedes seguir trabajando en el mismo caso."
                if pay.get("is_recharge")
                else "recibimos tu pago vía PayPal y tu consulta legal-contable quedó <b>activada automáticamente</b>. Ya puedes chatear con el consultor IA desde tu panel."
            )
            rows = f'<tr style="background:#F8FAFC;"><td><b>Consulta</b></td><td>{html.escape(case["title"])}</td></tr>'
            background_tasks.add_task(
                send_email,
                user["email"],
                f"Pago confirmado — Consulta '{case['title']}' {'recargada' if pay.get('is_recharge') else 'activada'}",
                _payment_email_html(user.get("name", ""), rows, pay, capture_id, intro),
            )
        msg = "¡Pago exitoso! Tu consulta fue recargada." if pay.get("is_recharge") else "¡Pago exitoso! Tu consulta fue activada automáticamente."
        return {"message": msg, "capture_id": capture_id}

    return {"message": "Pago registrado.", "capture_id": capture_id}
