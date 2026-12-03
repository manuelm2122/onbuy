from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle

from documents_generator import ST, SKY, NAVY, LIGHT, _esc, _on_page, monto_en_letras

IGV_RATE = 0.18


def quote_totals(items: list, discount: float) -> dict:
    gross = round(sum(i["amount"] for i in items), 2)
    total = round(gross - discount, 2)
    base = round(total / (1 + IGV_RATE), 2)
    return {"gross": gross, "total": total, "base": base, "igv": round(total - base, 2)}


def _money(v: float) -> str:
    return f"S/ {v:,.2f}"


def _date(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%d/%m/%Y")


def build_quote_pdf(quote: dict, client: dict) -> bytes:
    p = lambda text, style="body": Paragraph(text, ST[style])  # noqa: E731
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2.2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm)
    story = [
        Spacer(1, 4),
        p(f"COTIZACIÓN N.º {quote['number']}", "title"),
        p(f"Fecha: {_date(quote['created_at'])} · Válida hasta: {_date(quote['valid_until'])}", "subtitle"),
        HRFlowable(width="100%", thickness=1, color=SKY, spaceAfter=12),
        p("DATOS DEL CLIENTE", "clause"),
    ]
    rows = [
        ("Cliente", client.get("full_name")), ("DNI", client.get("dni")), ("Cargo", client.get("position")),
        ("Condominio o empresa", client.get("company_name")), ("RUC", client.get("company_ruc")),
        ("Dirección", " — ".join(v for v in (client.get("company_address"), client.get("district")) if v)),
        ("N.º de unidades", client.get("units")), ("Periodo a auditar", client.get("period")),
    ]
    data = [[p(f"<b>{k}</b>", "cell"), p(_esc(v), "cell")] for k, v in rows if v]
    if data:
        table = Table(data, colWidths=[4.5 * cm, 12.5 * cm])
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), LIGHT), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(table)

    story.append(p("DETALLE DEL SERVICIO", "clause"))
    data = [[p("Concepto", "cellh"), p("Importe (incl. IGV)", "cellh")]]
    data += [[p(_esc(i["description"]), "cell"), p(_money(i["amount"]), "cell")] for i in quote["items"]]
    if quote["discount"]:
        data.append([p("Descuento", "cell"), p(f"- {_money(quote['discount'])}", "cell")])
    first_total = len(data)
    data += [
        [p("Valor de venta (sin IGV)", "cell"), p(_money(quote["base"]), "cell")],
        [p("IGV (18 %)", "cell"), p(_money(quote["igv"]), "cell")],
        [p("<b>TOTAL A PAGAR</b>", "cell"), p(f"<b>{_money(quote['total'])}</b>", "cell")],
    ]
    table = Table(data, colWidths=[12.5 * cm, 4.5 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, first_total), (-1, -1), LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story += [table, Spacer(1, 6), p(f"Son: {monto_en_letras(quote['total'])}. Precios en soles, incluyen IGV.")]

    story.append(p("CONDICIONES", "clause"))
    for label, key in (("Plazo de entrega", "delivery"), ("Forma de pago", "payment_terms"), ("Observaciones", "notes")):
        if quote.get(key):
            story.append(p(f"<b>{label}:</b> {_esc(quote[key])}"))
    story += [
        Spacer(1, 16),
        p("Cotización emitida por OnBuySolutions S.A.C. Los precios se mantienen hasta la fecha de validez indicada.", "small"),
    ]
    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    return buf.getvalue()
