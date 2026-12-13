import { useEffect, useState, useCallback } from "react";
import { Inbox, Mail, MailOpen, Phone, Trash2, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { confirmDialog } from "@/components/panel/confirm";
import { EmptyState, FilterChips, ICON_BTN, ICON_BTN_DANGER, LoadingState, ResultCount, SearchInput, Section, Toolbar, ToolbarRow, matches, useParamFilter } from "@/components/panel/kit";

const fmtDate = (iso) =>
  new Date(iso).toLocaleString("es-PE", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

const ContactItem = ({ c, acting, onToggle, onClient, onRemove }) => (
  <li className={`px-4 sm:px-6 py-5 ${!c.read ? "bg-sky-50/50" : ""}`} data-testid={`contact-item-${c.id}`}>
    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
      <div className="min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          {!c.read && <span className="w-2 h-2 rounded-full bg-[#0284C7] shrink-0" data-testid={`contact-unread-dot-${c.id}`} />}
          <p className={`text-sm truncate ${!c.read ? "font-bold text-[#0F172A]" : "font-semibold text-slate-700"}`}>{c.name}</p>
          <a href={`mailto:${c.email}`} className="text-xs text-[#0284C7] hover:underline truncate" data-testid={`contact-email-${c.id}`}>{c.email}</a>
          {c.phone && <span className="inline-flex items-center gap-1 text-xs text-slate-500"><Phone size={11} /> {c.phone}</span>}
        </div>
        {c.service && <p className="text-[11px] font-semibold text-[#0284C7] mt-2" data-testid={`contact-service-${c.id}`}>Servicio: {c.service}</p>}
        <p className="text-sm text-slate-600 mt-2 leading-relaxed whitespace-pre-wrap break-words">{c.message}</p>
        <p className="text-[11px] text-slate-400 mt-2">{fmtDate(c.created_at)}</p>
      </div>
      <div className="flex items-center gap-1 shrink-0 -ml-2 sm:ml-0">
        <button onClick={() => onToggle(c)} disabled={acting === c.id} data-testid={`contact-toggle-read-${c.id}`} title={c.read ? "Marcar como no leído" : "Marcar como leído"} className={ICON_BTN}>
          {c.read ? <Mail size={16} /> : <MailOpen size={16} />}
        </button>
        <button onClick={() => onClient(c)} disabled={acting === c.id} title="Crear ficha de cliente de auditoría" data-testid={`contact-to-client-${c.id}`} className={ICON_BTN}><UserPlus size={16} /></button>
        <button onClick={() => onRemove(c)} disabled={acting === c.id} data-testid={`contact-delete-${c.id}`} title="Eliminar mensaje" className={ICON_BTN_DANGER}><Trash2 size={16} /></button>
      </div>
    </div>
  </li>
);

export const AdminContacts = () => {
  const [contacts, setContacts] = useState(null);
  const [acting, setActing] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useParamFilter("");

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/contacts");
      setContacts(data);
    } catch {
      toast.error("No se pudieron cargar los mensajes");
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const run = async (c, request) => {
    setActing(c.id);
    try {
      const { data } = await request();
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setActing(null);
    }
  };

  const toggleRead = (c) => run(c, () => api.put(`/admin/contacts/${c.id}/read`, { read: !c.read }));

  const remove = async (c) => {
    const ok = await confirmDialog({ title: "¿Eliminar este mensaje?", description: `El mensaje de ${c.name} se borrará de forma permanente.`, confirmLabel: "Eliminar mensaje" });
    if (ok) run(c, () => api.delete(`/admin/contacts/${c.id}`));
  };

  const toClient = async (c) => {
    try {
      const { data } = await api.post("/admin/audit-clients", {
        full_name: c.name, email: c.email, phone: c.phone || "", source: "formulario",
        notes: `Mensaje del formulario${c.service ? ` (${c.service})` : ""}: ${c.message}`,
      });
      toast.success(data.already_existed ? "Ya existía una ficha con ese correo" : "Ficha creada en Clientes auditoría");
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  const all = contacts || [];
  const unread = all.filter((c) => !c.read).length;
  const options = [{ value: "", label: "Todos", count: all.length }, { value: "unread", label: "Sin leer", count: unread }, { value: "read", label: "Leídos", count: all.length - unread }];
  const shown = all.filter((c) => (!filter || (filter === "unread") === !c.read) && matches(query, c.name, c.email, c.phone, c.service, c.message));

  return (
    <Section data-testid="admin-contacts">
      <Toolbar>
        <ToolbarRow>
          <SearchInput value={query} onChange={setQuery} placeholder="Buscar por nombre, correo, servicio o texto…" testId="contacts-search-input" />
          {contacts && (
            <span className={`text-xs font-bold px-3 py-1.5 rounded-full border shrink-0 self-start sm:self-auto ${unread > 0 ? "bg-sky-50 text-[#0284C7] border-sky-200" : "bg-slate-100 text-slate-500 border-slate-200"}`} data-testid="contacts-unread-badge">
              {unread > 0 ? `${unread} sin leer` : "Todo leído"}
            </span>
          )}
        </ToolbarRow>
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <FilterChips options={options} value={filter} onChange={setFilter} testId="contacts-filter" />
          <ResultCount shown={shown.length} total={all.length} noun="mensaje(s)" />
        </div>
      </Toolbar>
      {!contacts ? <LoadingState testId="contacts-loading" /> : shown.length === 0 ? (
        <EmptyState icon={Inbox} testId="contacts-empty"
          title={all.length ? "Ningún mensaje coincide" : "Aún no hay mensajes de contacto"}
          hint={all.length ? "Prueba con otra búsqueda o quita el filtro." : "Las consultas del formulario de la web aparecerán aquí."} />
      ) : (
        <ul className="divide-y divide-slate-100" data-testid="contacts-list">
          {shown.map((c) => <ContactItem key={c.id} c={c} acting={acting} onToggle={toggleRead} onClient={toClient} onRemove={remove} />)}
        </ul>
      )}
    </Section>
  );
};
