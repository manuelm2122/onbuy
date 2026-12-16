import "@/App.css";
import "@/dark-theme.css";
import { lazy, Suspense, useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { ThemeProvider, useTheme } from "@/context/ThemeContext";
import Home from "@/pages/Home";
import { ChatWidget } from "@/components/ChatWidget";
import { ErrorBoundary } from "@/components/ErrorBoundary";

const Landing = lazy(() => import("@/pages/Landing"));
const Blog = lazy(() => import("@/pages/Blog"));
const BlogPost = lazy(() => import("@/pages/BlogPost"));
const AuthPage = lazy(() => import("@/pages/AuthPage"));
const Panel = lazy(() => import("@/pages/Panel"));
const AuditDetail = lazy(() => import("@/pages/AuditDetail"));
const LegalPage = lazy(() => import("@/pages/LegalPage"));
const ComplaintsPage = lazy(() => import("@/pages/ComplaintsPage"));
const AuditIntake = lazy(() => import("@/pages/AuditIntake"));
const CaseShared = lazy(() => import("@/pages/CaseShared"));

const PageLoader = () => (
  <div className="themeable min-h-screen flex items-center justify-center bg-[#F8FAFC]">
    <div className="w-8 h-8 border-2 border-[#0284C7] border-t-transparent rounded-full animate-spin" data-testid="page-loading-spinner" />
  </div>
);

const Protected = ({ children }) => {
  const { user } = useAuth();
  if (user === null)
    return (
      <div className="themeable min-h-screen flex items-center justify-center bg-[#F8FAFC]">
        <div className="w-8 h-8 border-2 border-[#0284C7] border-t-transparent rounded-full animate-spin" data-testid="auth-loading-spinner" />
      </div>
    );
  if (user === false) return <Navigate to="/acceso" replace />;
  return children;
};

const LegalRedirect = () => {
  const { search, hash } = useLocation();
  return <Navigate to={{ pathname: "/", search, hash }} replace />;
};

const ThemedToaster = () => {
  const { theme } = useTheme();
  return <Toaster position="top-right" richColors theme={theme} />;
};

const SITE = "OnBuySolutions";
const TITLES = [
  ["/auditorias-condominios", "Auditorías con IA para condominios"],
  ["/blog", "Blog legal y contable"],
  ["/acceso", "Acceso a tu cuenta"],
  ["/terminos", "Términos y condiciones"],
  ["/privacidad", "Política de privacidad"],
  ["/uso-ia", "Uso de inteligencia artificial"],
  ["/libro-de-reclamaciones", "Libro de reclamaciones"],
  ["/auditoria/datos", "Datos para tu auditoría"],
  ["/caso/compartido", "Caso compartido"],
  ["/panel", "Mi panel"],
];

const PageTitle = () => {
  const { pathname } = useLocation();
  useEffect(() => {
    const match = TITLES.find(([prefix]) => pathname === prefix || pathname.startsWith(`${prefix}/`));
    document.title = match ? `${match[1]} | ${SITE}` : `${SITE} — Asesoría Legal y Contable con IA | Perú`;
  }, [pathname]);
  return null;
};

function App() {
  return (
    <ThemeProvider>
    <AuthProvider>
      <BrowserRouter>
        <PageTitle />
        <ErrorBoundary>
        <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/auditorias-condominios" element={<Landing />} />
          <Route path="/asesoria-legal" element={<LegalRedirect />} />
          <Route path="/blog" element={<Blog />} />
          <Route path="/blog/:slug" element={<BlogPost />} />
          <Route path="/acceso" element={<AuthPage />} />
          <Route path="/terminos" element={<LegalPage />} />
          <Route path="/privacidad" element={<LegalPage />} />
          <Route path="/uso-ia" element={<LegalPage />} />
          <Route path="/libro-de-reclamaciones" element={<ComplaintsPage />} />
          <Route path="/auditoria/datos/:token" element={<AuditIntake />} />
          <Route path="/caso/compartido/:token" element={<CaseShared />} />
          <Route
            path="/panel"
            element={
              <Protected>
                <Panel />
              </Protected>
            }
          />
          <Route
            path="/panel/auditoria/:id"
            element={
              <Protected>
                <AuditDetail />
              </Protected>
            }
          />
        </Routes>
        </Suspense>
        </ErrorBoundary>
        <ChatWidget />
      </BrowserRouter>
      <ThemedToaster />
    </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
