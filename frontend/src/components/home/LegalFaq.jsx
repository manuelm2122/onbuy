import { Link } from "react-router-dom";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { CARD_LIGHT, SectionHead, WRAP, nf } from "@/components/home/ui";

const faqs = (cfg) => [
  ["¿Reemplaza a un abogado?",
    "No. Es orientación informativa: ordena tu caso, te explica el camino, hace los cálculos y redacta borradores de tus escritos. Para un proceso judicial necesitas el patrocinio de un abogado colegiado, y puedes compartirle tu expediente con un enlace de solo lectura para que avance más rápido."],
  ["¿En qué supera a ChatGPT gratis?",
    "Usa modelos de IA de pago con más capacidad de razonamiento, guarda tus archivos por caso y los cruza entre sí, calcula por fórmula en lugar de «a ojo», verifica las citas legales en su fuente y te entrega un expediente ordenado. Una IA gratuita responde dudas sueltas y olvida tu caso."],
  ["¿Cómo funcionan los créditos?",
    `Pagas por el trabajo de la IA, no por mensaje. Tu compra incluye ${nf(cfg.chat_credits)} créditos que quedan en tu saldo y sirven para todos tus casos; una pregunta corta gasta pocos y un documento largo gasta más. Las herramientas del expediente (calculadoras, plazos, verificación de citas, foliado) no gastan créditos, y debajo de cada respuesta ves cuánto se usó.`],
  ["¿Mis archivos son privados?",
    <>No son públicos, no se comparten con terceros ajenos al servicio y no se usan para entrenar modelos de IA públicos. Para darte una respuesta, su contenido se procesa con nuestros proveedores de IA. Tratamos tus datos conforme a la Ley N° 29733; el detalle está en la <Link to="/privacidad" className="text-[#0284C7] underline underline-offset-2" data-testid="faq-privacy-link">Política de Privacidad</Link>.</>],
];

export const LegalFaq = ({ cfg }) => (
  <section id="preguntas" className="bg-[#F8FAFC] text-[#0F172A] py-20 lg:py-24 scroll-mt-16" data-testid="legal-faq">
    <div className={`${WRAP} grid lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] gap-10 lg:gap-16`}>
      <SectionHead eyebrow="Preguntas frecuentes" title="Lo que conviene saber antes de empezar" />
      <Accordion type="single" collapsible className={`${CARD_LIGHT} px-5 sm:px-7`}>
        {faqs(cfg).map(([q, a], i) => (
          <AccordionItem key={q} value={`faq-${i}`} className="border-slate-200/80 last:border-b-0" data-testid={`legal-faq-item-${i}`}>
            <AccordionTrigger className="text-left font-heading font-bold text-base hover:no-underline hover:text-[#0284C7]" data-testid={`legal-faq-trigger-${i}`}>{q}</AccordionTrigger>
            <AccordionContent className="text-sm text-slate-600 leading-relaxed">{a}</AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </div>
  </section>
);
