import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";

const ANALYZING_STEPS = [
  "Leyendo tu mensaje y el expediente",
  "Revisando los documentos del caso",
  "Consultando la normativa aplicable",
  "Procesando la información",
];

export const CaseAgentStatus = ({ writing }) => {
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (writing) return undefined;
    const timer = setInterval(() => setStep((s) => Math.min(s + 1, ANALYZING_STEPS.length - 1)), 3500);
    return () => clearInterval(timer);
  }, [writing]);

  const label = writing ? "Redactando la respuesta" : ANALYZING_STEPS[step];

  return (
    <div className="flex items-start" data-testid="agent-thinking">
      <div className="inline-flex items-center gap-2.5 bg-white border border-slate-200 rounded-2xl rounded-bl-sm px-4 py-3 text-xs text-slate-500">
        <Loader2 className="animate-spin text-[#0284C7] shrink-0" size={14} />
        <span key={label} className="animate-in fade-in duration-300" data-testid="agent-status-label">
          {label}…
        </span>
      </div>
    </div>
  );
};
