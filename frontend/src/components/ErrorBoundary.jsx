import { Component } from "react";
import { AlertTriangle, RotateCw, Home } from "lucide-react";

const RELOAD_FLAG = "obs-chunk-reload";

export class ErrorBoundary extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error) {
    const stale = error?.name === "ChunkLoadError" || /Loading (CSS )?chunk/i.test(error?.message || "");
    if (stale && !sessionStorage.getItem(RELOAD_FLAG)) {
      sessionStorage.setItem(RELOAD_FLAG, "1");
      window.location.reload();
      return;
    }
    console.error(error);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="min-h-screen bg-[#020617] text-white flex items-center justify-center px-6" data-testid="error-screen">
        <div className="max-w-md">
          <AlertTriangle className="text-[#38BDF8]" size={40} strokeWidth={1.5} />
          <h1 className="font-heading font-bold text-3xl mt-6">Algo salió mal</h1>
          <p className="text-slate-400 text-sm leading-relaxed mt-3">
            Ocurrió un error inesperado al mostrar esta página. Tus datos están guardados. Vuelve a cargar la
            página; si el problema continúa, escríbenos desde el formulario de contacto.
          </p>
          <div className="flex flex-wrap gap-3 mt-8">
            <button
              onClick={() => window.location.reload()}
              data-testid="error-reload-btn"
              className="inline-flex items-center gap-2 bg-[#0284C7] hover:bg-[#0EA5E9] text-white font-semibold px-5 py-2.5 rounded-full text-sm transition-colors"
            >
              <RotateCw size={15} /> Volver a cargar
            </button>
            <a
              href="/"
              data-testid="error-home-link"
              className="inline-flex items-center gap-2 border border-slate-600 hover:border-[#38BDF8] hover:text-[#38BDF8] text-slate-300 font-semibold px-5 py-2.5 rounded-full text-sm transition-colors"
            >
              <Home size={15} /> Ir al inicio
            </a>
          </div>
        </div>
      </div>
    );
  }
}
