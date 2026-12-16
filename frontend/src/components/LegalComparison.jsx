import { useState } from "react";
import { Check, ChevronDown, Minus } from "lucide-react";

const ROWS = [
  ["Modelo de IA", "Los modelos de pago más avanzados del mercado, con mucha mayor capacidad de razonamiento, y los actualizamos constantemente a la versión más reciente", "Versiones gratuitas más limitadas, con menos razonamiento y topes de uso"],
  ["Tus archivos", "Almacenamiento por caso: el agente conserva tus documentos, los vuelve a consultar y cruza la información entre ellos", "Debes volver a subir y explicar tus archivos en cada conversación"],
  ["Seguimiento e instrucciones", "Ruta del caso con las etapas de tu trámite y en cuál estás; recuerda lo avanzado y te indica paso a paso qué hacer, dónde presentarlo y en qué orden", "Respuestas aisladas, sin memoria de tu caso ni plan de acción"],
  ["Tu caso guardado", "Expediente por caso con todo el historial y tus archivos; lo retomas cuando quieras", "Conversaciones sueltas que se pierden o se mezclan"],
  ["Especialización", "Agente configurado como abogado civil, penal y contador del Perú", "Asistente genérico para cualquier tema y país"],
  ["Documentos", "Redacta cartas notariales, denuncias y demandas listas en PDF o Word editable y las guarda en la biblioteca de tu caso, con informe final", "Texto para copiar, pegar y dar formato por tu cuenta"],
  ["Cálculos", "Calculadoras exactas por fórmula: beneficios sociales, intereses legales, alimentos devengados y alquileres mes a mes, plazos en días hábiles con feriados peruanos y tasas judiciales", "Aritmética hecha por la IA, que puede equivocarse"],
  ["Plazos", "Línea de tiempo del caso con recordatorios por correo antes de cada vencimiento", "No te avisa de nada"],
  ["WhatsApp, audios y videos", "Importas el chat de WhatsApp y el agente anota los hechos en tu cronología; transcribe audios y videos con minuto y segundo", "Copias y pegas mensajes a mano; sin cronología ni prueba guardada"],
  ["Citas legales", "Botón \"Verificar citas\": busca cada norma citada en fuentes públicas, te muestra el enlace y marca las dudosas", "Puede citar artículos que no existen sin advertirlo"],
  ["Listo para presentar", "Un solo PDF foliado con el escrito, el índice y los anexos numerados; además checklist de requisitos, cuaderno de hechos, registro de pagos, descarga completa del caso y enlace de solo lectura para tu abogado", "Tú ordenas, numeras e imprimes todo por tu cuenta"],
  ["Respaldo", "Empresa peruana con RUC, Libro de Reclamaciones y protección de datos bajo la ley peruana", "Sin atención local ni responsable en el Perú"],
];

const FIRST = 6;

export const LegalComparison = () => {
  const [all, setAll] = useState(false);
  const rows = all ? ROWS : ROWS.slice(0, FIRST);
  return (
    <section id="comparativa" className="bg-[#F8FAFC] text-[#0F172A] py-20 lg:py-28 scroll-mt-16" data-testid="legal-comparison">
      <div className="max-w-7xl mx-auto px-5 sm:px-6 lg:px-10">
        <p className="text-xs tracking-[0.25em] uppercase text-[#0284C7] font-semibold mb-4">La pregunta que más nos hacen</p>
        <h2 className="font-heading font-black text-2xl sm:text-3xl lg:text-4xl tracking-tight max-w-3xl">
          ¿Qué obtengo aquí que no me da una IA gratuita?
        </h2>
        <p className="mt-4 text-slate-600 text-sm md:text-base leading-relaxed max-w-2xl">
          Las versiones gratuitas de ChatGPT, Gemini, Copilot o Grok sirven para dudas generales. Llevar un caso real
          necesita modelos más capaces, tus archivos guardados, cálculos exactos y documentos listos.
        </p>
        <div className="mt-12 rounded-2xl border border-slate-200/80 bg-white shadow-sm shadow-slate-200/50 overflow-hidden" data-testid="comparison-table">
          <div className="hidden md:grid grid-cols-[190px_1fr_1fr] text-xs tracking-[0.15em] uppercase font-semibold border-b border-slate-200/80">
            <span className="p-5" />
            <span className="p-5 bg-[#020617] text-white">OnBuySolutions</span>
            <span className="p-5 text-slate-500">IA gratuita de uso general</span>
          </div>
          {rows.map(([topic, ours, theirs], i) => (
            <div key={topic} className="grid md:grid-cols-[190px_1fr_1fr] border-b last:border-b-0 border-slate-200/80" data-testid={`comparison-row-${i}`}>
              <p className="px-5 pt-5 md:pb-5 font-heading font-bold text-sm">{topic}</p>
              <p className="mx-3 mt-3 md:m-0 rounded-xl md:rounded-none bg-sky-50/70 p-4 md:p-5 text-sm leading-relaxed flex items-start gap-3">
                <span className="shrink-0 inline-flex w-5 h-5 items-center justify-center rounded-full bg-[#10B981] text-white mt-0.5"><Check size={13} strokeWidth={3} /></span> {ours}
              </p>
              <p className="p-5 pt-3 md:pt-5 text-sm leading-relaxed text-slate-500 flex items-start gap-3">
                <Minus size={18} className="text-slate-300 shrink-0 mt-0.5" /> {theirs}
              </p>
            </div>
          ))}
        </div>
        <button type="button" onClick={() => setAll(!all)} aria-expanded={all} data-testid="comparison-toggle-btn"
          className="mt-5 inline-flex items-center gap-2 rounded-full border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] bg-white px-5 py-2.5 text-sm font-semibold transition-colors">
          {all ? "Ver menos" : `Ver la comparación completa (${ROWS.length} puntos)`}
          <ChevronDown size={16} className={`transition-transform ${all ? "rotate-180" : ""}`} />
        </button>
        <p className="text-[11px] text-slate-400 mt-5 max-w-3xl leading-relaxed">
          La asesoría es orientación informativa y no reemplaza el patrocinio de un abogado colegiado en un proceso judicial.
          La verificación de citas es una comprobación automática: confirma siempre en la fuente oficial.
        </p>
      </div>
    </section>
  );
};
