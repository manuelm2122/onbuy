import { useEffect, useState } from "react";
import { Briefcase, HandCoins, HelpCircle, Home, Users } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";

const fieldCls = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-4 py-3 text-sm transition-colors";
const TYPES = [
  { key: "laboral", label: "Laboral", hint: "Despido, beneficios impagos, hostigamiento", icon: Briefcase },
  { key: "desalojo", label: "Desalojo y arrendamiento", hint: "Inquilino que no paga o no se va", icon: Home },
  { key: "deuda", label: "Cobro de deudas", hint: "Préstamos, letras, pagarés, facturas", icon: HandCoins },
  { key: "familia", label: "Familia", hint: "Alimentos, tenencia, divorcio", icon: Users },
  { key: "otro", label: "Otro / no estoy seguro", hint: "El agente te pregunta y clasifica el caso", icon: HelpCircle },
];

export const CaseFormDialog = ({ open, onOpenChange, editing, onSubmit }) => {
  const [form, setForm] = useState({ title: "", description: "", case_type: "" });
  const [saving, setSaving] = useState(false);
  const prefix = editing ? "case-edit" : "case";

  useEffect(() => {
    if (open) setForm({ title: editing?.title || "", description: editing?.description || "", case_type: "" });
  }, [open, editing]);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    const ok = await onSubmit(editing ? { title: form.title, description: form.description } : form);
    setSaving(false);
    if (ok) onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg max-h-[92dvh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{editing ? "Editar caso" : "Nuevo caso"}</DialogTitle>
          <DialogDescription>
            {editing
              ? "Actualiza el título o la descripción del expediente."
              : "Elige de qué trata tu caso: el agente empezará con las preguntas clave y verás la ruta del trámite paso a paso."}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-4 mt-2">
          {!editing && (
            <div className="grid sm:grid-cols-2 gap-2" data-testid="case-type-picker">
              {TYPES.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setForm({ ...form, case_type: t.key })}
                  data-testid={`case-type-${t.key}`}
                  aria-pressed={form.case_type === t.key}
                  className={`text-left border px-3 py-2.5 flex items-start gap-2.5 transition-colors ${t.key === "otro" ? "sm:col-span-2" : ""} ${
                    form.case_type === t.key ? "border-[#0284C7] bg-sky-50" : "border-slate-300 hover:border-[#0284C7]"
                  }`}
                >
                  <t.icon size={16} className="text-[#0284C7] shrink-0 mt-0.5" />
                  <span>
                    <span className="block text-sm font-semibold text-[#0F172A]">{t.label}</span>
                    <span className="block text-[11px] text-slate-500">{t.hint}</span>
                  </span>
                </button>
              ))}
            </div>
          )}
          <input
            required
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="Título del caso * (ej.: Despido de la empresa X)"
            data-testid={`${prefix}-title-input`}
            className={fieldCls}
          />
          <textarea
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Descripción breve del caso (opcional)"
            data-testid={`${prefix}-description-input`}
            className={`${fieldCls} resize-none`}
          />
          <button
            type="submit"
            disabled={saving || (!editing && !form.case_type)}
            data-testid={editing ? "case-edit-submit-btn" : "case-create-submit-btn"}
            className={`w-full disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors ${
              editing ? "bg-[#0F172A] hover:bg-slate-800" : "bg-[#0284C7] hover:bg-[#0EA5E9]"
            }`}
          >
            {editing ? (saving ? "Guardando…" : "Guardar cambios") : saving ? "Creando…" : form.case_type ? "Crear caso" : "Elige el tipo de caso"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
