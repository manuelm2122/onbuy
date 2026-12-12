import { Pencil, ImagePlus, Loader2, FolderOpen, FileBadge, Maximize2, Minimize2 } from "lucide-react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CaseTools } from "@/components/CaseTools";
import { pillBtn } from "@/components/consulting/caseMeta";

export const CaseHeader = ({ selected, report, onEdit, onLibrary, onImage, onChanged, onOrganize, tool, setTool, full, onFull }) => (
  <div className="bg-white border-b border-slate-200 px-3 py-2.5 sm:px-5 sm:py-3.5 flex flex-wrap items-center justify-between gap-2 sm:gap-3">
    <div className="min-w-0">
      <p className="font-heading font-bold text-[#0F172A] text-sm truncate" data-testid="case-title">
        {selected.title}
      </p>
      {selected.description && <p className="text-xs text-slate-400 truncate">{selected.description}</p>}
    </div>
    <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
      <Select value={selected.status} onValueChange={report.setStatus}>
        <SelectTrigger className="h-8 text-xs w-[104px] sm:w-[120px]" data-testid="case-status-select">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="activo" data-testid="case-status-activo">Activo</SelectItem>
          <SelectItem value="archivado" data-testid="case-status-archivado">Archivado</SelectItem>
          <SelectItem value="cerrado" data-testid="case-status-cerrado">Cerrado</SelectItem>
        </SelectContent>
      </Select>
      <button onClick={onFull} data-testid="chat-fullscreen-btn" title={full ? "Salir de pantalla completa" : "Chat a pantalla completa"} aria-label="Pantalla completa" className="lg:hidden text-slate-400 hover:text-[#0284C7] transition-colors p-1.5">
        {full ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
      </button>
      <button
        onClick={onEdit}
        data-testid="edit-case-btn"
        className="text-slate-400 hover:text-[#0284C7] transition-colors p-1.5"
        title="Editar caso"
      >
        <Pencil size={15} />
      </button>
      <button
        onClick={report.onReportClick}
        disabled={report.generating}
        data-testid="final-report-btn"
        title={selected.final_report ? "Descargar informe final del expediente" : "Generar informe final del expediente"}
        className={`inline-flex items-center gap-1.5 font-semibold px-3 py-1.5 rounded-full text-xs transition-colors ${
          selected.final_report
            ? "bg-[#0F172A] hover:bg-slate-800 text-white"
            : "border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] text-slate-500"
        } disabled:opacity-50`}
      >
        {report.generating ? <Loader2 className="animate-spin" size={13} /> : <FileBadge size={13} />}
        <span className="hidden sm:inline">{report.generating ? "Generando…" : "Informe final"}</span>
      </button>
      <CaseTools caseId={selected.id} onChanged={onChanged} onOrganize={onOrganize} active={tool} setActive={setTool} />
      <button onClick={onLibrary} data-testid="library-btn" title="Documentos" aria-label="Documentos" className={pillBtn}>
        <FolderOpen size={13} /> <span className="hidden sm:inline">Documentos</span>
      </button>
      <button onClick={onImage} data-testid="generate-image-btn" title="Imagen IA" aria-label="Imagen IA" className={pillBtn}>
        <ImagePlus size={13} /> <span className="hidden sm:inline">Imagen IA</span>
      </button>
    </div>
  </div>
);
