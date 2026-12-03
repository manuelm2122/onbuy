import { useEffect, useState } from "react";
import { Copy, Mail, MessageCircle, MessageSquareText } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { TEMPLATES, cardCls, inputCls, labelCls, intakeUrl, money, fmtDate } from "@/components/audits/auditMeta";

const suggested = (client, portal) => {
  if (portal.reports.length) return "entrega";
  if (portal.documents.enabled) return portal.documents.items.some((i) => !i.received) ? "recordar_documentos" : "entrega";
  if (portal.quote?.status === "aceptada") return "pago";
  if (portal.quote) return "cotizacion";
  return "enlace";
};

export const ClientMessages = ({ client, portal, links, initialTemplate }) => {
  const link = links.find((l) => l.state === "pendiente" || l.state === "completado");
  const q = portal.quote;
  const ctx = {
    name: client.full_name.split(" ")[0],
    company: client.company_name || "tu condominio",
    url: link ? intakeUrl(link.token) : "[genera primero un enlace para este cliente]",
    number: q?.number || "[sin cotización enviada]",
    total: q ? money(q.total) : "",
    validUntil: q ? fmtDate(q.valid_until) : "",
    bank: portal.payment.bank_account || "[cuenta bancaria de Configuración]",
    required: portal.documents.items.map((i) => i.name),
    pending: portal.documents.items.filter((i) => !i.received).map((i) => i.name),
  };
  const [key, setKey] = useState(() => (TEMPLATES[initialTemplate] ? initialTemplate : suggested(client, portal)));
  const [text, setText] = useState("");
  const state = `${link?.token}|${q?.id}|${q?.status}|${portal.payment.status}|${ctx.required.join()}|${ctx.pending.join()}`;
  useEffect(() => {
    setText(TEMPLATES[key].body(ctx));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, state]);

  const contacted = () => api.post(`/admin/audit-clients/${client.id}/contacted`, { template: TEMPLATES[key].label }).catch(() => {});
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      toast.success("Mensaje copiado");
    } catch {
      window.prompt("Copia el mensaje:", text);
    }
  };
  const btn = "inline-flex items-center justify-center gap-2 font-semibold px-5 py-2.5 rounded-full text-xs transition-colors";
  return (
    <div className={cardCls} data-testid="client-messages">
      <h3 className="font-heading font-bold text-[#0F172A] flex items-center gap-2"><MessageSquareText size={17} className="text-[#0284C7]" /> Mensajes para el cliente</h3>
      <p className="text-xs text-slate-500 mt-1">Elige la plantilla, ajusta el texto si quieres y ábrelo en WhatsApp o en tu correo. Nada se envía solo.</p>
      {!link && <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 p-2.5 mt-3" data-testid="client-messages-no-link">Este cliente no tiene un enlace activo. Genera uno arriba para que el mensaje lo incluya.</p>}
      <div className="mt-4">
        <label className={labelCls}>Plantilla</label>
        <select value={key} onChange={(e) => setKey(e.target.value)} data-testid="client-message-template-select" className={inputCls}>
          {Object.entries(TEMPLATES).map(([k, t]) => <option key={k} value={k}>{t.label}</option>)}
        </select>
      </div>
      <textarea rows={7} value={text} onChange={(e) => setText(e.target.value)} data-testid="client-message-text" className={`${inputCls} mt-3 resize-y`} />
      <div className="mt-3 flex gap-2 flex-wrap">
        {client.phone && (
          <a href={`https://wa.me/${client.phone.replace(/\D/g, "")}?text=${encodeURIComponent(text)}`} target="_blank" rel="noopener noreferrer" onClick={contacted} data-testid="client-message-whatsapp-link" className={`${btn} bg-[#25D366] hover:bg-[#1FB855] text-white`}>
            <MessageCircle size={14} /> Abrir en WhatsApp
          </a>
        )}
        {client.email && (
          <a href={`mailto:${client.email}?subject=${encodeURIComponent(TEMPLATES[key].subject(ctx))}&body=${encodeURIComponent(text)}`} onClick={contacted} data-testid="client-message-email-link" className={`${btn} border border-[#0284C7] text-[#0284C7] hover:bg-sky-50`}>
            <Mail size={14} /> Abrir en correo
          </a>
        )}
        <button type="button" onClick={copy} data-testid="client-message-copy-btn" className={`${btn} border border-slate-300 text-slate-600 hover:border-[#0284C7] hover:text-[#0284C7]`}><Copy size={14} /> Copiar</button>
      </div>
      {!client.phone && !client.email && <p className="text-xs text-slate-500 mt-2">Agrega el teléfono o el correo en la ficha para abrir el mensaje directamente.</p>}
    </div>
  );
};
