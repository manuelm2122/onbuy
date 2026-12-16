import { ArrowRight, BadgeCheck, Calculator, Coins, FolderArchive, Gift, Link2 } from "lucide-react";
import { CARD_LIGHT, SectionHead, WRAP } from "@/components/home/ui";

const STEPS = [
  ["Abre tu chat", "Crea tu cuenta, describe tu situación y prueba el agente gratis."],
  ["Sube tus documentos", "Contratos, mensajes, vouchers o resoluciones quedan en tu expediente."],
  ["Recibe análisis y escritos", "Estrategia clara y documentos listos para descargar o llevar a tu abogado."],
  ["Haz seguimiento", "Registra cada novedad y obtén un informe final al cerrar el caso."],
];

const proof = (cfg) => [
  [Gift, cfg.trial_credits > 0 ? `${cfg.trial_credits} créditos gratis para probar` : "Lo pruebas en tu propio caso", "Usas el agente con tu caso real antes de decidir si lo habilitas."],
  [Coins, "Gasto visible en cada respuesta", "Debajo de cada mensaje ves cuántos créditos usó. Sin cargos ocultos."],
  [Link2, "Cada cita con su enlace", "«Verificar citas» te lleva a la fuente de la norma y marca las dudosas."],
  [Calculator, "Cálculos que puedes revisar", "Las calculadoras muestran el detalle mes a mes, no un número suelto."],
  [FolderArchive, "Tu caso se va contigo", "Descargas todo en un ZIP o en un PDF foliado cuando quieras."],
  [BadgeCheck, "Empresa peruana identificable", "RUC 20606439327, Libro de Reclamaciones y datos bajo la Ley N° 29733."],
];

const USES = [
  ["Inquilino que dejó de pagar", ["Subes el contrato y los vouchers", "La calculadora liquida las rentas impagas mes a mes", "Descargas la carta notarial en Word", "Armas el expediente foliado para tu abogado"]],
  ["Pensión de alimentos atrasada", ["Registras cada pago con su comprobante", "La calculadora obtiene los devengados", "El agente redacta la solicitud de liquidación", "Los plazos te avisan por correo"]],
  ["Despido sin liquidación", ["Cuentas lo ocurrido y subes tus boletas", "Se calculan tus beneficios sociales por fórmula", "Recibes la carta de reclamo lista", "Sigues la ruta del caso etapa por etapa"]],
];

export const HowItWorks = ({ cfg }) => (
  <section id="como-funciona" className="bg-white text-[#0F172A] py-20 lg:py-28 scroll-mt-16" data-testid="legal-steps">
    <div className={WRAP}>
      <SectionHead eyebrow="Cómo funciona" title="De la preocupación al plan, en cuatro pasos" />
      <ol className="mt-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {STEPS.map(([title, desc], i) => (
          <li key={title} className={`${CARD_LIGHT} p-6`} data-testid={`legal-step-${i + 1}`}>
            <span className="inline-flex w-9 h-9 items-center justify-center rounded-full bg-[#0284C7] text-white font-heading font-bold text-sm">{i + 1}</span>
            <h3 className="font-heading font-bold text-base mt-4">{title}</h3>
            <p className="text-sm text-slate-600 leading-relaxed mt-1.5">{desc}</p>
          </li>
        ))}
      </ol>

      <div className="mt-20" data-testid="legal-proof">
        <SectionHead eyebrow="Sin promesas vacías" title="Lo que puedes comprobar tú mismo desde el primer día" />
        <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
          {proof(cfg).map(([Icon, title, desc], i) => (
            <div key={title} className="rounded-2xl border border-slate-200/80 bg-[#F8FAFC] p-5 sm:p-6 flex gap-4" data-testid={`proof-card-${i}`}>
              <span className="shrink-0 inline-flex w-10 h-10 items-center justify-center rounded-xl bg-emerald-50 text-[#10B981]"><Icon size={20} strokeWidth={1.75} /></span>
              <div>
                <h3 className="font-heading font-bold text-base">{title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed mt-1">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-14 grid md:grid-cols-3 gap-3 sm:gap-4" data-testid="legal-use-cases">
        {USES.map(([title, steps], i) => (
          <div key={title} className={`${CARD_LIGHT} p-6`} data-testid={`use-case-${i}`}>
            <p className="text-[11px] tracking-[0.18em] uppercase font-semibold text-[#0284C7]">Así se usa</p>
            <h3 className="font-heading font-bold text-lg mt-2">{title}</h3>
            <ul className="mt-4 space-y-2.5">
              {steps.map((s) => (
                <li key={s} className="flex items-start gap-2.5 text-sm text-slate-600 leading-relaxed">
                  <ArrowRight size={15} className="text-[#0284C7] shrink-0 mt-1" /> {s}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  </section>
);
