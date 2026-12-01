import asyncio, sys, time, json
sys.path.insert(0, '/app/backend')
from core import db
import case_memory
from datetime import datetime, timezone

PLANTED = [
 ("Mi inquilino se llama Rigoberto Malpartida Quispe, DNI 40718823. Le alquilo el departamento 502 de Av. Brasil 1840, Pueblo Libre.",
  "Entendido. Registro al arrendatario Rigoberto Malpartida Quispe (DNI 40718823) y el inmueble de Av. Brasil 1840, dpto. 502, Pueblo Libre."),
 ("El contrato es el N° ARR-2023-0917, firmado el 14 de marzo de 2023, renta mensual S/ 2,350. Dejó de pagar desde agosto de 2026.",
  "Anotado: contrato ARR-2023-0917 del 14/03/2023, renta S/ 2,350; impago desde agosto de 2026."),
 ("Corrijo: la renta no es 2,350 sino S/ 2,480 desde la adenda de enero de 2025. Y no quiero conciliar, quiero ir directo a desalojo notarial.",
  "Corregido: renta vigente S/ 2,480 (adenda enero 2025). Estrategia elegida por usted: desalojo notarial, sin conciliación."),
]
TOPICS = ["los requisitos de la carta notarial","la cláusula de allanamiento futuro","las tasas judiciales","cómo notificar al fiador","los intereses moratorios","la garantía de dos meses","el inventario del inmueble","los recibos de luz pendientes","la competencia del juez de paz letrado","el plazo de lanzamiento","la inscripción del contrato en Sunarp","el uso de firmas legalizadas","la penalidad diaria pactada","los daños en el inmueble","la devolución de llaves","la prueba de los pagos parciales","el domicilio procesal","la casilla electrónica","los honorarios del notario","la medida cautelar","el embargo de cuentas","la conciliación extrajudicial previa","la mora automática","el abandono del inmueble","los bienes dejados por el inquilino","la constatación policial","el pago de arbitrios"]

async def main():
    r = await db.cases.insert_one({"title":"VERIF memoria desalojo","description":"","status":"activo","user_id":None,"owner_role":"admin","payment_status":"autorizada","credits_limit":0,"credits_used":0,"spent_usd":0.0,"created_at":datetime.now(timezone.utc).isoformat(),"updated_at":datetime.now(timezone.utc).isoformat()})
    cid = str(r.inserted_id); print("case", cid, flush=True)
    t0=time.time()
    for u,a in PLANTED:
        await case_memory.update_ficha(cid,u,a,[])
    for i,t in enumerate(TOPICS):
        u=f"Explícame {t} en mi caso."
        a=(f"Sobre {t}: en el proceso de desalojo peruano corresponde revisar el Código Civil y el Código Procesal Civil. " 
           f"Para su caso recomiendo documentar {t} con cargo de recepción y conservar copias. Punto {i+1}: no hay datos nuevos del cliente en este tema. ")*6
        await case_memory.update_ficha(cid,u,a,[])
        if i%9==8: print("turno",i+4,round(time.time()-t0),"s",flush=True)
    c = await db.cases.find_one({"_id":r.inserted_id})
    f = c.get("ficha","")
    checks = {"nombre":"Rigoberto Malpartida Quispe","dni":"40718823","direccion":"Brasil 1840","contrato":"ARR-2023-0917","fecha":"14","renta corregida":"2,480","estrategia":"notarial","impago":"agosto"}
    print(json.dumps({k:(v in f) for k,v in checks.items()},ensure_ascii=False))
    print("renta antigua aparece:", "2,350" in f, "| chars", len(f), "| turnos", 3+len(TOPICS), "| seg/turno", round((time.time()-t0)/(3+len(TOPICS)),1))
    print("overhead", c.get("overhead_calls"), c.get("overhead_in"), c.get("overhead_out"))
    open('/app/test_reports/mem/ficha_final.md','w').write(f)

asyncio.run(main())
