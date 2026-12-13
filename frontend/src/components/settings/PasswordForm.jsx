import { useState } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";

const FIELDS = [["current", "Contraseña actual", "password-current-input"], ["next", "Nueva contraseña", "password-new-input"], ["confirm", "Confirmar nueva contraseña", "password-confirm-input"]];

export const PasswordForm = () => {
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (pw.next !== pw.confirm) return toast.error("La nueva contraseña y su confirmación no coinciden");
    setBusy(true);
    try {
      const { data } = await api.post("/auth/change-password", { current_password: pw.current, new_password: pw.next });
      toast.success(data.message);
      setPw({ current: "", next: "", confirm: "" });
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    } finally {
      setBusy(false);
    }
    return null;
  };

  return (
    <form onSubmit={submit} className="p-5 sm:p-6 space-y-4 max-w-md" data-testid="password-form">
      {FIELDS.map(([key, label, testId]) => (
        <div key={key}>
          <label className="text-[11px] tracking-[0.12em] uppercase text-slate-500 font-semibold">{label}</label>
          <input required type="password" minLength={key === "current" ? undefined : 8} value={pw[key]} onChange={(e) => setPw({ ...pw, [key]: e.target.value })} data-testid={testId}
            className="mt-1.5 w-full border border-slate-300 focus:border-[#0284C7] outline-none px-3 py-2.5 text-sm transition-colors rounded-md" />
        </div>
      ))}
      <p className="text-xs text-slate-500">Mínimo 8 caracteres. Al cambiarla se cierran tus otras sesiones abiertas.</p>
      <button type="submit" disabled={busy} data-testid="change-password-btn" className="bg-[#0F172A] hover:bg-slate-800 disabled:opacity-60 text-white font-semibold px-6 py-2.5 rounded-full text-sm transition-colors">
        {busy ? "Actualizando…" : "Actualizar contraseña"}
      </button>
    </form>
  );
};
