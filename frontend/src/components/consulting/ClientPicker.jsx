import { useEffect, useRef, useState } from "react";
import { Search, UserRound, X, Loader2, Eye } from "lucide-react";
import { api } from "@/lib/api";

export const ClientPicker = ({ client, onSelect }) => {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [open, setOpen] = useState(false);
  const boxRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    setResults(null);
    const timer = setTimeout(() => {
      api.get("/cases/clients", { params: { q: query.trim() } }).then(({ data }) => setResults(data)).catch(() => setResults([]));
    }, 250);
    return () => clearTimeout(timer);
  }, [query, open]);

  useEffect(() => {
    const close = (e) => boxRef.current && !boxRef.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  const pick = (c) => {
    onSelect(c);
    setOpen(false);
    setQuery("");
  };

  return (
    <div className="lg:col-span-2 bg-white border border-slate-200 p-4 flex flex-col md:flex-row md:items-center gap-3" data-testid="client-picker">
      <div className="relative flex-1 min-w-0" ref={boxRef}>
        <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => setOpen(true)}
          placeholder="Buscar cliente por nombre o correo para ver sus chats…"
          data-testid="client-search-input"
          className="w-full border border-slate-300 focus:border-[#0284C7] outline-none pl-9 pr-3 py-2.5 text-sm transition-colors"
        />
        {open && (
          <div className="absolute z-30 left-0 right-0 mt-1 bg-white border border-slate-200 shadow-lg max-h-72 overflow-y-auto" data-testid="client-search-results">
            {!results ? (
              <p className="p-4 flex justify-center"><Loader2 className="animate-spin text-[#0284C7]" size={16} /></p>
            ) : results.length === 0 ? (
              <p className="p-4 text-xs text-slate-500" data-testid="client-search-empty">No se encontraron clientes.</p>
            ) : (
              results.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => pick(c)}
                  data-testid={`client-option-${c.id}`}
                  className="w-full text-left px-4 py-2.5 border-b border-slate-50 hover:bg-sky-50 transition-colors flex items-center justify-between gap-3"
                >
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold text-[#0F172A] truncate">{c.name}</span>
                    <span className="block text-[11px] text-slate-400 truncate">{c.email}</span>
                  </span>
                  <span className="text-[10px] text-slate-500 shrink-0">{c.case_count} {c.case_count === 1 ? "chat" : "chats"}</span>
                </button>
              ))
            )}
          </div>
        )}
      </div>
      {client ? (
        <div className="flex items-center gap-2 bg-amber-50 border border-amber-200 px-3 py-2 min-w-0" data-testid="client-viewing-banner">
          <Eye size={14} className="text-amber-700 shrink-0" />
          <p className="text-xs text-amber-800 min-w-0 truncate">
            Viendo los chats de <b>{client.name}</b> <span className="text-amber-700">({client.email})</span>
          </p>
          <button
            type="button"
            onClick={() => onSelect(null)}
            data-testid="client-clear-btn"
            className="shrink-0 inline-flex items-center gap-1 text-[11px] font-semibold text-amber-800 hover:text-[#0284C7] transition-colors"
          >
            <X size={13} /> Volver a mis chats
          </button>
        </div>
      ) : (
        <p className="flex items-center gap-2 text-xs text-slate-500 shrink-0" data-testid="client-own-label">
          <UserRound size={14} className="text-[#0284C7]" /> Viendo mis chats
        </p>
      )}
    </div>
  );
};
