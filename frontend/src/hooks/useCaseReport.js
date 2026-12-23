import { useState } from "react";
import { toast } from "sonner";
import { api, formatApiErrorDetail } from "@/lib/api";
import { downloadFromApi } from "@/lib/download";
import { STATUS_META } from "@/components/consulting/caseMeta";

export const useCaseReport = ({ selected, setSelected, isAdmin, openCase, loadCases }) => {
  const [generating, setGenerating] = useState(false);

  const download = (caseId, report) =>
    downloadFromApi(`/cases/${caseId}/files/${report.stored_name}`, { fallback: report.filename });

  const generate = async (caseData) => {
    setGenerating(true);
    toast.info("Generando informe final del expediente… esto puede tardar un momento.");
    try {
      const { data } = await api.post(`/cases/${caseData.id}/final-report`);
      await openCase(caseData.id);
      loadCases();
      await download(caseData.id, data);
      if (data.incomplete) toast.warning("El informe es muy extenso y quedó incompleto al final. Puedes volver a generarlo cambiando el estado del caso a Cerrado.");
      toast.success(data.credits ? `Informe final generado y descargado (usó ${data.credits} créditos)` : "Informe final generado y descargado");
    } catch (err) {
      toast.error(err.response ? formatApiErrorDetail(err.response.data?.detail) : err.message);
    } finally {
      setGenerating(false);
    }
  };

  const confirmReport = () =>
    isAdmin ||
    window.confirm("Generar el informe final consume créditos de tu saldo (más que un mensaje normal, según el tamaño del expediente), porque la IA relee el caso. ¿Generarlo ahora?");

  const onReportClick = async () => {
    if (generating) return;
    if (!selected.final_report) {
      if (confirmReport()) generate(selected);
      return;
    }
    if (!window.confirm(`Ya existe un informe final generado. Aceptar = descargar el existente. Cancelar = no hacer nada. (Para generar uno nuevo, cambia el estado del caso a Cerrado${isAdmin ? "" : "; cada informe nuevo consume créditos"}.)`)) return;
    try {
      await download(selected.id, selected.final_report);
      toast.success("Informe final descargado");
    } catch (err) {
      toast.error(err.message);
    }
  };

  const setStatus = async (status) => {
    try {
      const { data } = await api.put(`/cases/${selected.id}`, { status });
      setSelected(data);
      loadCases();
      toast.success(`Caso marcado como ${STATUS_META[status].label.toLowerCase()}`);
      if (status === "cerrado" && confirmReport()) generate(data);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail));
    }
  };

  return { generating, onReportClick, setStatus };
};
