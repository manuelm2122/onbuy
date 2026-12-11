import asyncio, sys, json
from datetime import datetime, timezone
from bson import ObjectId
from core import db
import case_agent

USER = ("Soy Rosa Quispe, arrendadora. El 01/03/2025 firmé contrato de alquiler con Luis Paredes por un departamento en Av. Arequipa 1234, Lince, "
        "renta de S/ 1,500 mensuales y garantía de S/ 3,000. Pagó marzo y abril de 2025 completos. Desde mayo de 2025 no paga. El 10/11/2026 le envié "
        "carta notarial requiriendo el pago y dándole 15 días. Quiero desalojarlo y cobrar lo adeudado hasta noviembre 2026.")
ANSWER = ("[Mensaje de prueba] Con esos datos procede el desalojo por falta de pago (más de dos meses y quince días de renta impaga, art. 1697 inc. 1 del Código Civil). "
          "Antes de demandar debes invitar a conciliar. Reúne el contrato, la carta notarial con cargo y la partida registral.")

async def main(case_id, mode):
    if mode == "chat":
        now = datetime.now(timezone.utc).isoformat()
        await db.case_messages.insert_one({"case_id": case_id, "role": "user", "content": USER, "attachments": [], "created_at": now})
        res = await db.case_messages.insert_one({"case_id": case_id, "role": "assistant", "content": ANSWER, "attachments": [], "created_at": datetime.now(timezone.utc).isoformat()})
        await case_agent.propose(case_id, str(res.inserted_id), {"user": USER, "answer": ANSWER, "files": []})
    else:
        await case_agent.propose(case_id)
    async for p in db.case_proposals.find({"case_id": case_id}).sort("created_at", 1):
        print(p["kind"], p["status"], p.get("auto"), json.dumps(p["data"], ensure_ascii=False)[:260])

asyncio.run(main(sys.argv[1], sys.argv[2]))
