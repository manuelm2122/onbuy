import { useEffect, useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";

const fieldCls = "w-full border border-slate-300 focus:border-[#0284C7] outline-none px-4 py-3 text-sm transition-colors";

export const CaseFormDialog = ({ open, onOpenChange, editing, onSubmit }) => {
  const [form, setForm] = useState({ title: "", description: "" });
  const [saving, setSaving] = useState(false);
  const prefix = editing ? "case-edit" : "case";

  useEffect(() => {
    if (open) setForm({ title: editing?.title || "", description: editing?.description || "" });
  }, [open, editing]);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    const ok = await onSubmit(form);
    setSaving(false);
    if (ok) onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-heading text-xl">{editing ? "Editar caso" : "Nuevo caso"}</DialogTitle>
          <DialogDescription>
            {editing
              ? "Actualiza el título o la descripción del expediente."
              : "Cada caso es un expediente independiente con su propia memoria y archivos."}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} className="space-y-4 mt-2">
          <input
            required
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            placeholder="Título del caso *"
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
            disabled={saving}
            data-testid={editing ? "case-edit-submit-btn" : "case-create-submit-btn"}
            className={`w-full disabled:opacity-60 text-white font-semibold py-3 rounded-full text-sm transition-colors ${
              editing ? "bg-[#0F172A] hover:bg-slate-800" : "bg-[#0284C7] hover:bg-[#0EA5E9]"
            }`}
          >
            {editing ? (saving ? "Guardando…" : "Guardar cambios") : saving ? "Creando…" : "Crear caso"}
          </button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
