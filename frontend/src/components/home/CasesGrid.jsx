import { motion } from "framer-motion";
import { Baby, Banknote, Briefcase, FileWarning, Home as HomeIcon, Landmark, ShieldAlert, Users } from "lucide-react";
import { CARD_DARK, Glow, SectionHead, WRAP, inView } from "@/components/home/ui";

const CASES = [
  { icon: HomeIcon, title: "Desalojos", desc: "Requerimiento notarial, liquidación de rentas impagas y borrador de demanda." },
  { icon: ShieldAlert, title: "Denuncias", desc: "Estafa, usurpación, apropiación ilícita o violencia, con hechos y pruebas ordenados." },
  { icon: Baby, title: "Pensión de alimentos", desc: "Demanda, aumento o reducción, y devengados liquidados mes por mes." },
  { icon: Banknote, title: "Cobro de deudas", desc: "Carta de requerimiento, reconocimiento de deuda y demanda de pago." },
  { icon: Briefcase, title: "Conflictos laborales", desc: "Beneficios sociales calculados, cartas de reclamo y orientación ante Sunafil." },
  { icon: FileWarning, title: "Reclamos Indecopi", desc: "Reclamos de consumo con la redacción y los plazos correctos." },
  { icon: Users, title: "Herencias y familia", desc: "Sucesión intestada, división y partición, tenencia y visitas." },
  { icon: Landmark, title: "SUNAT / Contable", desc: "Descargos, fraccionamientos y orden de las cuentas de tu negocio." },
];

export const CasesGrid = () => (
  <section id="casos" className="relative overflow-hidden bg-[#020617] py-20 lg:py-28 scroll-mt-16" data-testid="legal-cases">
    <Glow className="w-[640px] h-[640px] -bottom-72 right-0 opacity-50" />
    <div className={`${WRAP} relative`}>
      <SectionHead dark eyebrow="Casos que resolvemos" title="Situaciones reales, con un camino claro">
        Eliges tu tipo de caso y el agente empieza con las preguntas clave y la ruta del trámite.
      </SectionHead>
      <div className="mt-12 grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {CASES.map((c, i) => (
          <motion.div key={c.title} {...inView} custom={i % 4} data-testid={`legal-case-${i}`}
            className={`${CARD_DARK} p-4 sm:p-6 hover:border-[#0EA5E9]/50 hover:bg-white/[0.05] transition-colors`}>
            <span className="inline-flex w-10 h-10 items-center justify-center rounded-xl bg-[#0EA5E9]/10 text-[#0EA5E9]"><c.icon size={20} strokeWidth={1.75} /></span>
            <h3 className="font-heading font-bold text-sm sm:text-base text-white mt-4">{c.title}</h3>
            <p className="text-xs sm:text-sm text-slate-400 leading-relaxed mt-2">{c.desc}</p>
          </motion.div>
        ))}
      </div>
    </div>
  </section>
);
