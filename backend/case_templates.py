from io import BytesIO
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

from case_docx import _runs
from documents_generator import monto_en_letras

BLANK = "____________________"
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
ORDINALS = ["PRIMERO", "SEGUNDO", "TERCERO", "CUARTO", "QUINTO", "SEXTO", "SÉPTIMO", "OCTAVO", "NOVENO", "DÉCIMO"]

FIELDS = {
    "ciudad": {"label": "Ciudad", "group": "Datos generales", "max": 60},
    "fecha": {"label": "Fecha de la carta", "group": "Datos generales", "type": "date", "max": 10},
    "remitente_nombre": {"label": "Tu nombre completo o razón social", "group": "Quien envía", "max": 150},
    "remitente_doc": {"label": "Tu DNI o RUC", "group": "Quien envía", "max": 20},
    "remitente_domicilio": {"label": "Tu domicilio", "group": "Quien envía", "max": 250},
    "remitente_email": {"label": "Correo para la respuesta", "group": "Quien envía", "max": 120},
    "remitente_telefono": {"label": "Teléfono", "group": "Quien envía", "max": 30},
    "destinatario_nombre": {"label": "Nombre completo o razón social", "group": "Quien recibe", "max": 150},
    "destinatario_doc": {"label": "DNI o RUC (si lo conoces)", "group": "Quien recibe", "max": 20},
    "destinatario_domicilio": {"label": "Domicilio donde se entregará", "group": "Quien recibe", "max": 250},
    "asunto": {"label": "Asunto", "group": "Contenido", "max": 200},
    "bien": {"label": "Producto o servicio reclamado", "group": "Contenido", "max": 200},
    "fecha_compra": {"label": "Fecha de compra o contratación", "group": "Contenido", "type": "date", "max": 10},
    "moneda": {"label": "Moneda", "group": "Contenido", "type": "select", "options": [["PEN", "Soles (S/)"], ["USD", "Dólares (US$)"]], "max": 3},
    "monto": {"label": "Monto", "group": "Contenido", "type": "number", "max": 15},
    "concepto": {"label": "Origen de la deuda", "group": "Contenido", "max": 300, "placeholder": "Ej.: préstamo entregado el 10/01/2026"},
    "hechos": {"label": "Hechos (uno por línea)", "group": "Contenido", "type": "textarea", "max": 6000},
    "pedido": {"label": "Qué pides", "group": "Contenido", "type": "textarea", "max": 1500, "placeholder": "Ej.: la devolución del dinero pagado"},
    "plazo_dias": {"label": "Plazo que otorgas (días calendario)", "group": "Contenido", "type": "number", "max": 3},
    "forma_pago": {"label": "Dónde o cómo debe pagar", "group": "Contenido", "max": 250, "placeholder": "Ej.: cuenta BCP soles 000-0000000-0-00"},
}

PARTIES = ["ciudad", "fecha", "remitente_nombre", "remitente_doc", "remitente_domicilio", "destinatario_nombre", "destinatario_doc", "destinatario_domicilio"]
TEMPLATES = {
    "carta_notarial": {
        "label": "Carta notarial", "hint": "Requerimiento formal por conducto notarial",
        "fields": PARTIES + ["asunto", "hechos", "pedido", "plazo_dias"],
    },
    "requerimiento_pago": {
        "label": "Requerimiento de pago", "hint": "Exige el pago de una deuda y constituye en mora",
        "fields": PARTIES + ["moneda", "monto", "concepto", "hechos", "plazo_dias", "forma_pago"],
    },
    "reclamo": {
        "label": "Reclamo al proveedor", "hint": "Reclamo de consumo con plazo legal de respuesta",
        "fields": PARTIES + ["remitente_email", "remitente_telefono", "bien", "fecha_compra", "moneda", "monto", "hechos", "pedido"],
    },
}


def catalog() -> list:
    return [
        {"key": k, "label": t["label"], "hint": t["hint"], "fields": [{"name": n, **{x: y for x, y in FIELDS[n].items() if x != "max"}, "maxLength": FIELDS[n]["max"]} for n in t["fields"]]}
        for k, t in TEMPLATES.items()
    ]


def clean(values: dict) -> dict:
    return {n: str(values[n]).strip()[:FIELDS[n]["max"]] for n in FIELDS if str(values.get(n) or "").strip()}


def _long_date(iso: str) -> str:
    try:
        d = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return f"___ de __________ de {date.today().year}"
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def _money(v: dict) -> str:
    symbol = "US$" if v.get("moneda") == "USD" else "S/"
    try:
        amount = round(float(v["monto"]), 2)
    except (KeyError, ValueError):
        return f"{symbol} {BLANK}"
    words = monto_en_letras(amount)
    if symbol == "US$":
        words = words.replace(" SOLES", " DÓLARES AMERICANOS")
    return f"{symbol} {amount:,.2f} ({words})"


def _facts(v: dict) -> list:
    lines = [ln.strip() for ln in (v.get("hechos") or "").split("\n") if ln.strip()] or [BLANK * 3]
    return [("p", f"**{ORDINALS[i] if i < len(ORDINALS) else i + 1}.-** {ln}") for i, ln in enumerate(lines)]


def _blocks(key: str, v: dict) -> list:
    g = lambda name: v.get(name) or BLANK
    doc = lambda name: f"DNI/RUC N° {g(name)}"
    days = g("plazo_dias")
    head = [
        ("right", f"{g('ciudad')}, {_long_date(v.get('fecha'))}"),
        ("left", "\n".join(filter(None, [
            "Señor(a):" if key != "reclamo" else "Señores:", f"**{g('destinatario_nombre')}**",
            doc("destinatario_doc") if v.get("destinatario_doc") else "", g("destinatario_domicilio"), "Presente.-",
        ]))),
    ]
    me = f"Yo, **{g('remitente_nombre')}**, con {doc('remitente_doc')} y domicilio en {g('remitente_domicilio')}"
    sign = [("p", "Atentamente,"), ("sign", f"{g('remitente_nombre')}\n{doc('remitente_doc')}")]
    if key == "requerimiento_pago":
        return [("title", "CARTA NOTARIAL DE REQUERIMIENTO DE PAGO")] + head + [
            ("p", "**Asunto:** Requerimiento de pago e intimación en mora"),
            ("p", "De mi consideración:"),
            ("p", f"{me}, me dirijo a usted por conducto notarial para requerirle el pago de la suma de **{_money(v)}**, que me adeuda por el siguiente concepto: {g('concepto')}."),
            *(_facts(v) if v.get("hechos") else []),
            ("p", f"El pago deberá efectuarse dentro del plazo de **{days} días calendario** contados desde la recepción de la presente carta, de la siguiente forma: {g('forma_pago')}."),
            ("p", "La presente carta constituye intimación en mora conforme al artículo 1333 del Código Civil. A partir de su recepción, la suma adeudada devengará los intereses que correspondan."),
            ("p", "De persistir el incumplimiento, iniciaré las acciones legales para el cobro del capital, los intereses, las costas y los costos del proceso, sin necesidad de nueva comunicación."),
        ] + sign
    if key == "reclamo":
        bought = f", adquirido o contratado el {_long_date(v['fecha_compra'])}" if v.get("fecha_compra") else ""
        paid = f", por el que pagué {_money(v)}" if v.get("monto") else ""
        return [("title", "RECLAMO")] + head + [
            ("p", f"**Asunto:** Reclamo por {g('bien')}"),
            ("p", "De mi consideración:"),
            ("p", f"{me}, en mi condición de consumidor(a), presento reclamo formal por {g('bien')}{bought}{paid}, por los siguientes hechos:"),
            *_facts(v),
            ("p", f"**Solicito:** {g('pedido')}"),
            ("p", "Conforme al artículo 24 del Código de Protección y Defensa del Consumidor (Ley N° 29571), pido que este reclamo sea atendido en un plazo no mayor de quince (15) días hábiles. De no recibir respuesta, o de ser esta insatisfactoria, acudiré al Indecopi para hacer valer mis derechos."),
            ("p", f"Para la respuesta señalo el correo {g('remitente_email')} y el teléfono {g('remitente_telefono')}."),
        ] + sign
    return [("title", "CARTA NOTARIAL")] + head + [
        ("p", f"**Asunto:** {g('asunto')}"),
        ("p", "De mi consideración:"),
        ("p", f"{me}, me dirijo a usted por conducto notarial para manifestarle lo siguiente:"),
        *_facts(v),
        ("p", f"Por lo expuesto, **le requiero** {g('pedido')}, dentro del plazo de **{days} días calendario** contados desde la recepción de la presente carta."),
        ("p", "De no atender este requerimiento en el plazo indicado, iniciaré las acciones legales que correspondan en defensa de mis derechos, sin necesidad de nueva comunicación."),
    ] + sign


def build_template_docx(key: str, values: dict) -> bytes:
    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(3)
        s.top_margin = s.bottom_margin = Cm(2.5)
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(11)
    for kind, text in _blocks(key, values):
        if kind == "sign":
            doc.add_paragraph("\n\n")
            text = "______________________________\n" + text
        lines = text.split("\n")
        par = doc.add_paragraph()
        for i, line in enumerate(lines):
            _runs(par, line, bold=kind == "title")
            if i < len(lines) - 1:
                par.add_run().add_break()
        par.paragraph_format.space_after = Pt(18 if kind in ("title", "right", "left") else 10)
        par.alignment = {"title": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "p": WD_ALIGN_PARAGRAPH.JUSTIFY}.get(kind, WD_ALIGN_PARAGRAPH.LEFT)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
