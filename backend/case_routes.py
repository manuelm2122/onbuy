from typing import Optional


def _s(key: str, title: str, desc: str) -> dict:
    return {"key": key, "title": title, "desc": desc}


CASE_TYPES = {
    "laboral": {
        "label": "Laboral",
        "checklist": "laboral",
        "stages": [
            _s("pruebas", "Reúne tus pruebas", "Contrato, boletas, carta de despido o renuncia y todo lo que pruebe el vínculo laboral."),
            _s("liquidacion", "Calcula lo que te deben", "Liquidación de beneficios sociales e indemnización con la calculadora del expediente."),
            _s("reclamo", "Reclamo al empleador", "Carta de requerimiento, denuncia ante SUNAFIL o conciliación administrativa ante el Ministerio de Trabajo."),
            _s("demanda", "Demanda laboral", "Presentación de la demanda. Para impugnar un despido el plazo es de 30 días hábiles desde el cese."),
            _s("audiencias", "Audiencias", "Audiencia de conciliación y audiencia de juzgamiento ante el juzgado laboral."),
            _s("sentencia", "Sentencia y apelación", "El juez resuelve; cualquiera de las partes puede apelar dentro del plazo."),
            _s("cobro", "Ejecución y cobro", "Se exige el pago de lo ordenado en la sentencia, con intereses."),
        ],
        "questions": [
            "¿Qué ocurrió: despido, renuncia, o te deben pagos (sueldos, CTS, gratificaciones, vacaciones)?",
            "¿En qué fecha ingresaste a trabajar y en qué fecha terminó el vínculo (o sigues trabajando)?",
            "¿Cuál era tu remuneración mensual y tenías contrato escrito o boletas de pago?",
            "¿Te entregaron carta de despido, liquidación o algún documento al salir?",
            "¿Qué quieres lograr: que te paguen, que te repongan en el puesto o una indemnización?",
        ],
    },
    "desalojo": {
        "label": "Desalojo y arrendamiento",
        "checklist": "desalojo",
        "stages": [
            _s("pruebas", "Contrato y pruebas", "Contrato de arrendamiento, documento de propiedad y registro de las rentas impagas."),
            _s("carta", "Carta notarial", "Requerimiento de pago o aviso de conclusión del contrato, entregado por notario."),
            _s("conciliacion", "Conciliación extrajudicial", "Invitación a conciliar en un centro autorizado; el acta es requisito para demandar en la mayoría de casos."),
            _s("demanda", "Demanda de desalojo", "Presentación de la demanda ante el juzgado (o desalojo notarial si el contrato lo permite)."),
            _s("audiencia", "Contestación y audiencia única", "El inquilino contesta y el juez cita a audiencia para revisar pruebas."),
            _s("sentencia", "Sentencia", "El juez ordena la desocupación del inmueble."),
            _s("lanzamiento", "Lanzamiento", "Si el inquilino no sale, el juzgado ejecuta la entrega del inmueble con apoyo policial."),
        ],
        "questions": [
            "¿Eres el propietario/arrendador o el inquilino?",
            "¿Hay contrato escrito? ¿Desde qué fecha, por cuánto de renta mensual y cuándo vence o venció?",
            "¿Cuál es el problema: rentas impagas (¿desde qué mes?), contrato vencido u ocupación sin contrato?",
            "¿Ya enviaste alguna carta notarial o invitaste a conciliar?",
            "¿El contrato tiene firmas legalizadas ante notario o cláusula de allanamiento futuro?",
        ],
    },
    "deuda": {
        "label": "Cobro de deudas",
        "checklist": "deuda",
        "stages": [
            _s("pruebas", "Documento de la deuda", "Contrato, pagaré, letra, factura o reconocimiento de deuda y constancias de pagos parciales."),
            _s("liquidacion", "Liquidación de la deuda", "Capital más intereses legales o pactados, con la calculadora del expediente."),
            _s("carta", "Carta notarial de requerimiento", "Se exige el pago por conducto notarial y se fija un plazo."),
            _s("conciliacion", "Conciliación extrajudicial", "Necesaria cuando el documento no es título ejecutivo."),
            _s("demanda", "Demanda de cobro", "Proceso de obligación de dar suma de dinero o proceso de ejecución, según el documento."),
            _s("sentencia", "Sentencia o auto final", "El juez ordena el pago de la deuda."),
            _s("ejecucion", "Embargo y cobro", "Medidas cautelares, embargo de cuentas o bienes y cobro efectivo."),
        ],
        "questions": [
            "¿Quién te debe (persona o empresa) y cuánto es el monto total?",
            "¿Qué documento prueba la deuda: contrato, pagaré, letra de cambio, factura, transferencias o solo mensajes?",
            "¿Desde qué fecha debió pagarte y ha hecho pagos parciales?",
            "¿Ya le requeriste el pago por escrito o por carta notarial?",
            "¿Conoces el domicilio del deudor y si tiene bienes o cuentas?",
        ],
    },
    "familia": {
        "label": "Familia",
        "checklist": None,
        "stages": [
            _s("pruebas", "Partidas y pruebas", "Partidas de nacimiento o matrimonio, DNI y pruebas de gastos, ingresos o de la situación familiar."),
            _s("acuerdo", "Intento de acuerdo", "Conciliación en DEMUNA, centro de conciliación o acuerdo directo entre las partes."),
            _s("demanda", "Demanda", "Presentación de la demanda de alimentos, tenencia, régimen de visitas o divorcio."),
            _s("audiencia", "Audiencia única", "Las partes exponen su posición y el juez revisa las pruebas."),
            _s("sentencia", "Sentencia", "El juez fija la pensión, la tenencia, las visitas o declara el divorcio."),
            _s("cumplimiento", "Cumplimiento", "Liquidación de pensiones devengadas y medidas si no se cumple lo ordenado."),
        ],
        "questions": [
            "¿De qué trata tu caso: pensión de alimentos, tenencia, régimen de visitas, divorcio u otro?",
            "¿Quiénes son las partes y qué edades tienen los hijos, si los hay?",
            "¿Existe algún acuerdo, acta de conciliación o sentencia anterior?",
            "Si es por alimentos: ¿cuánto necesitas al mes y qué sabes de los ingresos de la otra parte?",
            "¿Conoces el domicilio actual de la otra parte para notificarla?",
        ],
    },
    "otro": {
        "label": "Otro / por definir",
        "checklist": None,
        "stages": [],
        "questions": [
            "Cuéntame con tus palabras qué pasó y desde cuándo.",
            "¿Quiénes están involucrados (personas, empresas, entidades)?",
            "¿Hay dinero, un inmueble, un contrato o un trabajo de por medio? ¿De cuánto hablamos?",
            "¿Qué documentos o pruebas tienes (contratos, mensajes, recibos, fotos)?",
            "¿Qué resultado esperas conseguir?",
        ],
    },
}


def route_out(case_doc: dict) -> Optional[dict]:
    meta = CASE_TYPES.get(case_doc.get("case_type"))
    if not meta:
        return None
    stages = meta["stages"]
    current = min(max(int(case_doc.get("stage") or 0), 0), max(len(stages) - 1, 0))
    return {"type": case_doc["case_type"], "label": meta["label"], "stages": stages, "current": current}


def welcome(case_type: str) -> str:
    meta = CASE_TYPES[case_type]
    questions = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(meta["questions"]))
    title = "Empecemos con tu caso" if case_type == "otro" else f"Empecemos con tu caso: {meta['label']}"
    extra = (
        "Con tus respuestas identificaré el tipo de caso y te propondré la ruta del trámite."
        if case_type == "otro"
        else "Arriba verás la **Ruta del caso**: las etapas del trámite de principio a fin y en cuál estás ahora."
    )
    if meta["checklist"]:
        extra += " En **Herramientas → Checklist de requisitos** ya dejé cargada la lista de documentos que necesitarás."
    return (
        f"## {title}\n\nPara orientarte bien necesito algunos datos. Respóndeme lo que sepas, con tus palabras:\n\n{questions}\n\n"
        f"También puedes adjuntar tus documentos (contratos, cartas, boletas, capturas de pantalla) y los leeré. {extra}"
    )


def context(case_doc: dict) -> str:
    route = route_out(case_doc)
    if not route:
        return ""
    if not route["stages"]:
        return "\nTIPO DE CASO: aún por definir. Haz las preguntas necesarias para identificar si es laboral, desalojo/arrendamiento, cobro de deuda o familia."
    stage = route["stages"][route["current"]]
    steps = " → ".join(s["title"] for s in route["stages"])
    return (
        f"\nRUTA DEL CASO ({route['label']}): {steps}.\nETAPA ACTUAL: {route['current'] + 1}. {stage['title']} ({stage['desc']}) "
        "Orienta al cliente sobre qué le falta para pasar a la siguiente etapa."
    )
