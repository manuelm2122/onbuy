import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogTrigger } from "@/components/ui/dialog";
import { api, formatApiErrorDetail } from "@/lib/api";

const emptyForm = { condominium_name: "", address: "", district: "", period: "", purpose: "", notes: "" };
const cls = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-4 py-3 text-sm transition-colors";

export const NewAuditDialog = () => {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [creating, setCreating] = useState(false);
  const field = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }), className: cls });

  const createAudit = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      const { data } = await api.post("/audits", form);
      toast.success("Auditoría creada. Ahora sube los documentos.");
      setOpen(false);
      setForm(emptyForm);
      navigate(`/panel/auditoria/${data.id}`);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setCreating(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <button data-testid="new-audit-btn" className="inline-flex items-center justify-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors">
          <Plus size={17} /> Nueva auditoría
        </button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">Nueva auditoría</DialogTitle>
          <DialogDescription>Registra los datos del condominio a auditar.</DialogDescription>
        </DialogHeader>
        <form onSubmit={createAudit} className="space-y-4 mt-2">
          <input required data-testid="audit-name-input" placeholder="Nombre del condominio *" {...field("condominium_name")} />
          <div className="grid grid-cols-2 gap-4">
            <input data-testid="audit-address-input" placeholder="Dirección" {...field("address")} />
            <input data-testid="audit-district-input" placeholder="Distrito / Ciudad" {...field("district")} />
          </div>
          <input required data-testid="audit-period-input" placeholder="Período a auditar (ej. Enero - Diciembre 2025) *" {...field("period")} />
          <input data-testid="audit-purpose-input" placeholder="Finalidad del informe (ej. presentar a la junta)" {...field("purpose")} />
          <textarea rows={3} data-testid="audit-notes-input" placeholder="Notas o sospechas específicas (opcional)" {...field("notes")} className={`${cls} resize-none`} />
          <button type="submit" disabled={creating} data-testid="audit-create-submit-btn" className="w-full bg-[#0284C7] hover:bg-[#0EA5E9] disabled:opacity-60 text-white font-semibold py-3.5 rounded-full text-sm transition-colors">
            {creating ? "Creando…" : "Crear auditoría"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
