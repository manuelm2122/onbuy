"""Crea (o recrea) un caso de estrés visual para el cliente de prueba. `python seed_stress_case.py delete` lo borra."""
import os, sys, requests
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
TITLE = "ESTRES VISUAL: Despido arbitrario y cobro de beneficios sociales contra Comercial Andina del Pacífico S.A.C."
LONG = "Supercalifragilisticoespialidoso_sin_espacios_para_forzar_desbordes_0123456789_ABCDEFGHIJKLMNOPQRSTUVWXYZ"
URL = "https://www.gob.pe/institucion/pj/normas-legales/resolucion-administrativa-000481-2025-ce-pj-aranceles-judiciales-2026?utm_source=prueba&utm_medium=larga"

s = requests.Session()
assert s.post(f"{BASE}/auth/login", json={"email": "cliente.prueba@ejemplo.com", "password": "Cliente2026!"}).ok

for old in db.cases.find({"title": TITLE}):
    s.delete(f"{BASE}/cases/{old['_id']}")
if len(sys.argv) > 1 and sys.argv[1] == "delete":
    print("borrado")
    sys.exit()

r = s.post(f"{BASE}/cases", json={"title": TITLE, "description": "Descripción muy larga del expediente para comprobar que el encabezado no se rompe en pantallas pequeñas ni empuja los botones fuera de la vista", "case_type": "laboral"})
assert r.ok, r.text
cid = r.json()["id"]
db.cases.update_one({"_id": ObjectId(cid)}, {"$set": {"payment_status": "autorizada", "credits_limit": 875, "credits_used": 760, "stage": 2}})

for i in range(14):
    r = s.post(f"{BASE}/cases/{cid}/events", json={
        "title": f"Plazo {i + 1}: presentar la demanda de indemnización por despido arbitrario ante el Juzgado Especializado de Trabajo" if i % 2 else f"Audiencia {i + 1}",
        "date": (datetime.now() + timedelta(days=i * 9 - 20)).strftime("%Y-%m-%d"), "kind": "plazo" if i % 3 else "etapa",
        "note": f"Nota extensa con enlace {URL} y referencia {LONG}" if i % 2 else ""})
    assert r.ok, r.text
for i in range(9):
    r = s.post(f"{BASE}/cases/{cid}/facts", data={"date": f"2026-{i + 1:02d}-15", "text": f"Hecho {i + 1}: el empleador comunicó por WhatsApp que prescindía de mis servicios sin expresión de causa. {LONG if i % 3 == 0 else ''} Ver {URL}"})
    assert r.ok, r.text
for i in range(10):
    r = s.post(f"{BASE}/cases/{cid}/ledger", data={"type": "cargo" if i % 2 == 0 else "pago", "date": f"2026-{i + 1:02d}-05",
               "amount": 123456789.55 if i == 0 else 2800 + i * 111.11, "concept": f"Remuneración de {LONG[:40]} mes {i + 1} con bonificación extraordinaria y asignación familiar"})
    assert r.ok, r.text

now = datetime.now(timezone.utc)
def msg(role, content, minutes, **extra):
    d = {"_id": ObjectId(), "case_id": cid, "role": role, "content": content, "created_at": (now + timedelta(minutes=minutes)).isoformat(), **extra}
    db.case_messages.insert_one(d)
    return str(d["_id"])

FILES = [{"filename": f"{LONG}_carta_de_despido_escaneada_pagina_{i}.pdf", "stored_name": f"{ObjectId()}.pdf", "mime_type": "application/pdf", "size": 1000, "kind": "upload"} for i in range(3)]
msg("user", f"Me despidieron sin causa. Adjunto todo. Mira este enlace: {URL}\n\n{LONG}{LONG}\n\nY mi correo es nombre.muy.largo.de.correo.electronico.para.pruebas@dominio-extremadamente-largo-de-ejemplo.com.pe", 1, attachments=FILES)
TABLE = """De acuerdo con los documentos, este es el detalle de su liquidación.

## 1. Resumen de conceptos adeudados por el empleador

| Concepto | Base legal | Periodo | Remuneración computable | Factor | Monto (S/) | Observaciones |
|---|---|---|---|---|---|---|
| CTS trunca | D.S. 001-97-TR, art. 3 | 01/11/2026 – 20/11/2026 | 3,266.67 | 20/360 | 181.48 | Depósito pendiente en la entidad financiera elegida |
| Gratificación trunca | Ley 27735, art. 7 | Julio – Octubre 2026 | 2,800.00 | 4/6 | 1,866.67 | Incluye bonificación extraordinaria del 9 % |
| Vacaciones truncas | D. Leg. 713, art. 22 | 01/03/2026 – 20/11/2026 | 2,800.00 | 8.67/12 | 2,022.22 | Más 15 días no gozados |
| Indemnización por despido arbitrario | D.S. 003-97-TR, art. 38 | 4 años, 8 meses, 20 días | 2,800.00 | 1.5 por año | 19,833.33 | Tope de 12 remuneraciones |

### Pasos a seguir

1. **Carta notarial** al empleador: `requerimiento_de_pago_de_beneficios_sociales_e_indemnizacion_por_despido_arbitrario.docx`
2. Solicitud de conciliación ante SUNAFIL o el Ministerio de Trabajo.
   - Lleve su DNI, boletas y la carta de despido.
   - Enlace: """ + URL + """
3. Demanda laboral dentro de los **30 días hábiles**.

> Importante: el plazo de caducidad no se suspende por la conciliación administrativa salvo las excepciones del artículo 36 del D.S. 003-97-TR.

```
CALCULO_DE_INDEMNIZACION = REMUNERACION_MENSUAL * 1.5 * AÑOS_COMPLETOS + (REMUNERACION_MENSUAL * 1.5 / 12) * MESES + (REMUNERACION_MENSUAL * 1.5 / 360) * DIAS
```

<<<DOCUMENTO: Carta Notarial de Requerimiento de Pago de Beneficios Sociales e Indemnización por Despido Arbitrario>>>
Lima, 12 de diciembre de 2026

Señores COMERCIAL ANDINA DEL PACÍFICO S.A.C.

De mi consideración: por medio de la presente les requiero el pago de mis beneficios sociales.
<<<FIN_DOCUMENTO>>>
"""
m1 = msg("assistant", TABLE, 2, usage={"credits": 12, "input_tokens": 12000, "output_tokens": 3000, "reread": [f["filename"] for f in FILES]})
msg("user", "¿Y cuánto es en total? Explícamelo simple.", 3)
m2 = msg("assistant", "El total estimado es **S/ 23,903.70**. " + LONG + "\n\nLe recomiendo enviar la carta notarial esta semana.", 4, usage={"credits": 4, "input_tokens": 100, "output_tokens": 50},
         suggestions=["¿Cómo envío la carta notarial y cuánto cuesta en una notaría de Lima Metropolitana?", "Redacta la solicitud de conciliación ante el Ministerio de Trabajo", "¿Qué pasa si el empleador no responde dentro del plazo?"])
msg("assistant", "## Liquidación de beneficios sociales\n\n| Concepto | Monto |\n|---|---|\n| CTS | S/ 181.48 |\n| Total | S/ 23,903.70 |", 5, kind="calculation")

def prop(mid, kind, data, status="pendiente", auto=False, reason="Lo deduje de la carta de despido y de lo que contaste en el chat sobre tus fechas de ingreso y cese."):
    db.case_proposals.insert_one({"case_id": cid, "message_id": mid, "kind": kind, "data": data, "reason": reason, "status": status, "auto": auto, "source": "chat", "created_at": now.isoformat(), **({"undo": {}} if status == "aplicada" else {})})

prop(m1, "hecho", {"date": "2026-11-20", "text": "Se emitió la carta de despido sin expresión de causa por parte de Comercial Andina del Pacífico S.A.C.", "stored_name": None}, "aplicada", True)
prop(m1, "renombrar", {"stored_name": FILES[0]["stored_name"], "old_name": "IMG_4471_escaneo_final_definitivo_v2.pdf", "new_name": "2026-11-20 Carta de despido - Carlos Mendoza Ríos - Comercial Andina del Pacífico.pdf"}, "aplicada", True)
prop(m1, "plazo", {"title": "Vencimiento para impugnar el despido arbitrario ante el juzgado laboral", "date": "2027-01-05", "tipo": "plazo", "note": "30 días hábiles desde el cese"}, "aplicada")
prop(m1, "pago", {"tipo": "cargo", "date": "2026-11-20", "amount": 23903.70, "concept": "Liquidación de beneficios sociales e indemnización", "repeat_until": "", "stored_name": None}, "deshecha")
prop(m2, "plazo", {"title": "Enviar carta notarial de requerimiento de pago al empleador", "date": "2026-12-20", "tipo": "plazo", "note": f"Notaría cercana. {URL}"})
prop(m2, "pago", {"tipo": "cargo", "date": "2026-11-20", "amount": 123456789.55, "concept": "Indemnización por despido arbitrario " + LONG[:50], "repeat_until": "2027-06", "stored_name": None})
prop(m2, "checklist", {"tramite": "laboral", "label": "Reclamo laboral (despido o beneficios impagos)", "done": ["Carta de despido, carta de renuncia o constancia de cese", "Boletas de pago de los últimos seis meses", "Contrato de trabajo"]})
prop(m2, "calculo", {"type": "beneficios", "title": "Liquidación de beneficios sociales", "inputs": {"fecha_ingreso": "2022-03-01", "fecha_cese": "2026-11-20", "sueldo": 2800, "asignacion_familiar": False, "vacaciones_pendientes_dias": 15, "despido_arbitrario": True}})
prop(m2, "aviso", {"text": "Hay una contradicción: en el chat indicaste que ingresaste el 01/03/2022, pero la carta de despido señala el 15/03/2022. Confirma la fecha correcta antes de calcular."}, reason="")
prop(m2, "ruta", {"stage": "conciliacion", "index": 3, "title": "Conciliación administrativa ante el Ministerio de Trabajo"})
print(cid)
