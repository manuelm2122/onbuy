import { useState } from "react";
import { ArrowLeft, FolderArchive, Loader2, RotateCcw, Search, Sparkles, Trash2, UploadCloud, X } from "lucide-react";

const btn = "inline-flex items-center justify-center gap-1.5 border border-slate-300 hover:border-[#0284C7] hover:text-[#0284C7] disabled:opacity-50 text-slate-600 font-semibold px-3 py-2 rounded-full text-xs transition-colors";
const KINDS = [["all", "Todos"], ["doc", "Redactados"], ["file", "Subidos"]];

export const LibraryToolbar = ({ lib, onUpload }) => {
  const [searching, setSearching] = useState(false);
  const count = (k) => lib.items.filter((i) => k === "all" || i.type === k).length;
  const keys = lib.chosen.map((i) => i.key);
  const closeSearch = () => { setSearching(false); lib.setQuery(""); };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {lib.trash ? (
          <button onClick={() => lib.setTrash(false)} data-testid="library-back-btn" className={btn}><ArrowLeft size={13} /> Volver a la biblioteca</button>
        ) : (
          <>
            <button onClick={() => (searching ? closeSearch() : setSearching(true))} data-testid="library-search-btn" className={`${btn} ${searching ? "border-[#0284C7] text-[#0284C7]" : ""}`}>
              <Search size={13} /> Buscar
            </button>
            <button onClick={lib.suggest} disabled={lib.busy === "suggest" || lib.visible.length === 0} data-testid="library-ai-rename-btn"
              title="La IA lee los documentos y propone nombres claros. Tú confirmas antes de aplicarlos."
              className="inline-flex items-center justify-center gap-1.5 bg-[#0F172A] hover:bg-slate-800 disabled:opacity-50 text-white font-semibold px-3 py-2 rounded-full text-xs transition-colors">
              {lib.busy === "suggest" ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
              {lib.busy === "suggest" ? "Analizando…" : lib.chosen.length ? `Renombrar ${lib.chosen.length} con IA` : "Renombrar con IA"}
            </button>
            <button onClick={onUpload} data-testid="library-upload-btn" className={btn}><UploadCloud size={13} /> Subir archivos</button>
            <button onClick={() => lib.setTrash(true)} data-testid="library-trash-btn" className={`${btn} sm:ml-auto`}>
              <Trash2 size={13} /> Papelera{lib.data?.trash_count ? <span className="bg-slate-200 text-slate-700 rounded-full px-1.5 text-[10px]" data-testid="library-trash-count">{lib.data.trash_count}</span> : null}
            </button>
          </>
        )}
        {lib.trash && (
          <button onClick={() => setSearching((v) => !v)} data-testid="library-search-btn" className={`${btn} ${searching ? "border-[#0284C7] text-[#0284C7]" : ""}`}>
            <Search size={13} /> Buscar
          </button>
        )}
      </div>

      {searching && (
        <div className="relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input autoFocus value={lib.query} onChange={(e) => lib.setQuery(e.target.value)} placeholder="Buscar por nombre…" data-testid="library-search-input"
            className="w-full border border-slate-300 focus:border-[#0284C7] outline-none pl-9 pr-9 py-2.5 text-sm bg-white rounded-full transition-colors" />
          <button onClick={closeSearch} aria-label="Cerrar búsqueda" data-testid="library-search-clear" className="absolute right-1.5 top-1/2 -translate-y-1/2 p-1.5 text-slate-400 hover:text-red-600 transition-colors"><X size={14} /></button>
        </div>
      )}

      <div className="flex flex-wrap gap-1.5" data-testid="library-kind-filter">
        {KINDS.map(([k, label]) => (
          <button key={k} onClick={() => lib.setKind(k)} data-testid={`library-kind-${k}`}
            className={`px-3 py-1.5 rounded-full text-[11px] font-semibold border transition-colors ${lib.kind === k ? "bg-[#0284C7] border-[#0284C7] text-white" : "border-slate-200 text-slate-500 hover:border-slate-400"}`}>
            {label} · {count(k)}
          </button>
        ))}
      </div>

      {lib.visible.length > 0 && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2" data-testid="library-selection-bar">
          <label className="flex items-center gap-2 text-xs font-semibold text-slate-600 cursor-pointer mr-auto">
            <input type="checkbox" checked={lib.chosen.length === lib.visible.length} onChange={lib.toggleAll} data-testid="library-select-all" className="w-[18px] h-[18px] accent-[#0284C7]" />
            {lib.chosen.length ? <span data-testid="library-selected-count">{lib.chosen.length} seleccionado{lib.chosen.length === 1 ? "" : "s"}</span> : "Seleccionar todos"}
          </label>
          {lib.chosen.length > 0 && (lib.trash ? (
            <>
              <button onClick={() => lib.restore(keys)} disabled={!!lib.busy} data-testid="library-restore-selected" className={btn}><RotateCcw size={13} /> Restaurar</button>
              <button onClick={() => lib.purge(keys)} disabled={!!lib.busy} data-testid="library-purge-selected" className={`${btn} border-red-300 text-red-600 hover:border-red-500 hover:text-red-700`}><Trash2 size={13} /> Borrar definitivamente</button>
            </>
          ) : (
            <>
              <button onClick={() => lib.zip(keys)} disabled={!!lib.busy} data-testid="library-zip-selected" className={btn}>
                {lib.busy === "zip" ? <Loader2 size={13} className="animate-spin" /> : <FolderArchive size={13} />} Descargar ZIP
              </button>
            <button onClick={() => lib.remove(keys)} disabled={!!lib.busy} data-testid="library-delete-selected" className={`${btn} border-red-300 text-red-600 hover:border-red-500 hover:text-red-700`}><Trash2 size={13} /> Eliminar</button>
            </>
          ))}
        </div>
      )}
    </div>
  );
};
