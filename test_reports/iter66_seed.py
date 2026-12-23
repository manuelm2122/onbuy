"""Seed a long test case with 40 messages for performance testing (iteration 66)."""
import os
import sys
import json
import requests
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient

BASE_URL = "https://legal-audit-hub-4--1ip3uro9.preview.emergentagent.com"
MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "onbuy_database"

def heavy_assistant(idx):
    """Generate ~13,000 char assistant content with heavy markdown and GFM tables."""
    parts = [f"# Respuesta {idx}: Análisis legal detallado\n"]
    parts.append("## Resumen ejecutivo\n")
    parts.append("Este es un **análisis muy extenso** con *múltiples secciones* y referencias a `artículos del código`.\n\n")
    for s in range(6):
        parts.append(f"### Sección {s+1}. Consideraciones\n")
        parts.append("- Punto relevante uno con **negrita** y texto largo describiendo la situación procesal.\n")
        parts.append("- Punto relevante dos con *énfasis* y mención al artículo 1234 del Código Civil.\n")
        parts.append("- Punto relevante tres citando jurisprudencia **STC Nº 05854-2005-PA/TC** y otros precedentes.\n")
        parts.append("- Punto relevante cuatro con referencia a la Ley Nº 27444 del procedimiento administrativo general.\n\n")
        parts.append("| # | Concepto | Base legal | Monto S/ | Observación |\n")
        parts.append("|---|----------|------------|----------|-------------|\n")
        for r in range(12):
            parts.append(f"| {r+1} | Concepto largo número {r+1} de la sección {s+1} | Art. {100+r*7} CC | {(r+1)*1234.56:.2f} | Observación extensa de la fila {r+1} con mucho detalle legal y descripción pormenorizada del caso |\n")
        parts.append("\n")
        parts.append(f"> Cita textual sección {s+1}: *'El juez deberá motivar su resolución conforme al artículo 139 inciso 5 de la Constitución, considerando los hechos acreditados y las normas aplicables al caso concreto.'*\n\n")
        parts.append("```\n")
        parts.append(f"Ejemplo cálculo sección {s+1}:\n")
        parts.append("  base = 10,000\n  interes_legal = base * 0.065\n  total = base + interes_legal\n")
        parts.append("```\n\n")
    parts.append("## Conclusión\n")
    parts.append("En conclusión, se recomienda presentar los descargos en el plazo de 5 días hábiles acompañando los medios probatorios pertinentes.\n")
    text = "".join(parts)
    # pad to ~13000-15000
    pad = max(0, 13500 - len(text))
    if pad:
        text += "\n\nNota final extensa: " + ("Lorem ipsum dolor sit amet consectetur adipiscing elit. " * (pad // 55 + 1))
    return text[:15000]

def main():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@onbuysolutions.com", "password": "OnBuy2026!"})
    r.raise_for_status()
    r = s.post(f"{BASE_URL}/api/cases", json={"title": "TEST_iter66_perf_long_case", "branch": "civil", "description": "Caso largo para pruebas de performance de typing"})
    r.raise_for_status()
    case_id = r.json()["id"]
    print(f"Created case: {case_id}")

    client = MongoClient(MONGO_URL)
    db = client[DB_NAME]
    base = datetime.now(timezone.utc) - timedelta(days=2)
    docs = []
    for i in range(40):
        role = "user" if i % 2 == 0 else "assistant"
        created = (base + timedelta(minutes=i*3)).isoformat()
        if role == "user":
            content = f"Mensaje del usuario número {i}. Necesito analizar los documentos del expediente respecto al punto {i//2 + 1} del caso."
            doc = {"case_id": case_id, "role": "user", "content": content, "attachments": [], "client_msg_id": f"seed-{i}", "created_at": created}
        else:
            doc = {"case_id": case_id, "role": "assistant", "content": heavy_assistant(i), "attachments": [], "created_at": created}
        docs.append(doc)
    db.case_messages.insert_many(docs)
    print(f"Inserted {len(docs)} messages into case_messages")
    print(json.dumps({"case_id": case_id}))

if __name__ == "__main__":
    main()
