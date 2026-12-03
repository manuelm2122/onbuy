import { Copy, MessageCircle, Ban, Link2 } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { LINK_STATE, badgeCls, fmtDate, intakeUrl, intakeMessage, portalMessage } from "@/components/audits/auditMeta";

export const createIntakeLink = async (payload) => {
  try {
    const { data } = await api.post("/admin/audit-clients/links", payload);
    toast.success("Enlace generado");
    return data;
  } catch (err) {
    toast.error(formatApiErrorDetail(err.response?.data?.detail));
    return null;
  }
};

export const LinkRow = ({ link, phone, onChanged }) => {
  const meta = LINK_STATE[link.state];
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(intakeUrl(link.token));
      toast.success("Enlace copiado");
    } catch {
      window.prompt("Copia el enlace:", intakeUrl(link.token));
    }
  };
  const revoke = async () => {
    if (!window.confirm("¿Anular este enlace? El cliente ya no podrá usarlo.")) return;
    try {
      await api.post(`/admin/audit-clients/links/${link.id}/revoke`);
      toast.success("Enlace anulado");
      onChanged();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };
  const wa = `https://wa.me/${(phone || "").replace(/\D/g, "")}?text=${encodeURIComponent(link.state === "pendiente" ? intakeMessage(link.token) : portalMessage(link.token))}`;
  const usable = link.state === "pendiente" || link.state === "completado";
  return (
    <li className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2" data-testid={`intake-link-${link.id}`}>
      <div className="min-w-0">
        <p className="text-sm text-[#0F172A] font-medium flex items-center gap-2 flex-wrap">
          <Link2 size={14} className="text-[#0284C7] shrink-0" />
          <span className="truncate">{link.client_name || link.label || "Prospecto nuevo"}</span>
          <span className={`${badgeCls} ${meta.cls}`} data-testid={`intake-link-state-${link.id}`}>{meta.label}</span>
        </p>
        <p className="text-[11px] text-slate-400 mt-0.5">
          Creado el {fmtDate(link.created_at)} · {link.submitted_at ? `completado el ${fmtDate(link.submitted_at)}` : `vence el ${fmtDate(link.expires_at)}`}
        </p>
        {usable && <p className="text-[11px] text-slate-500 mt-1 break-all" data-testid={`intake-link-url-${link.id}`}>{intakeUrl(link.token)}</p>}
      </div>
      {usable && (
        <div className="flex items-center gap-1 shrink-0">
          <button type="button" onClick={copy} data-testid={`intake-link-copy-${link.id}`} title="Copiar enlace" className="p-2 text-slate-400 hover:text-[#0284C7] transition-colors"><Copy size={16} /></button>
          <a href={wa} target="_blank" rel="noopener noreferrer" data-testid={`intake-link-whatsapp-${link.id}`} title="Enviar por WhatsApp" className="p-2 text-slate-400 hover:text-[#25D366] transition-colors"><MessageCircle size={16} /></a>
          {link.state === "pendiente" && <button type="button" onClick={revoke} data-testid={`intake-link-revoke-${link.id}`} title="Anular enlace" className="p-2 text-slate-400 hover:text-red-600 transition-colors"><Ban size={16} /></button>}
        </div>
      )}
    </li>
  );
};
