import { Scale, CheckCircle2 } from "lucide-react";
import { LEGAL_BENEFITS_SHORT } from "@/constants/legalBenefits";

export const CaseEmptyState = ({ isAdmin }) => (
  <div className="bg-white border border-dashed border-slate-300 h-[72vh] flex flex-col items-center justify-center text-center px-8" data-testid="no-case-selected">
    <Scale className="text-slate-300" size={48} strokeWidth={1} />
    <h3 className="font-heading font-bold text-[#0F172A] mt-5">Consultoría legal y contable con IA</h3>
    <p className="text-sm text-slate-500 mt-2 max-w-md leading-relaxed">
      Selecciona un caso o crea uno nuevo. El consultor actúa como abogado civil, abogado penal y
      contador peruano: analiza documentos, imágenes, audios y videos, busca normativa en la web y
      redacta documentos listos para exportar a PDF.
    </p>
    {!isAdmin && (
      <ul className="mt-6 text-left space-y-2 max-w-md" data-testid="panel-benefits">
        <li className="text-[11px] tracking-[0.15em] uppercase text-[#0284C7] font-semibold">Incluido al habilitar tu chat</li>
        {LEGAL_BENEFITS_SHORT.map((b) => (
          <li key={b} className="flex items-start gap-2 text-xs text-slate-600 leading-relaxed">
            <CheckCircle2 size={13} className="text-[#0284C7] shrink-0 mt-0.5" /> {b}
          </li>
        ))}
      </ul>
    )}
  </div>
);
