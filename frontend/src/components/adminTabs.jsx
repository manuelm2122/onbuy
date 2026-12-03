import { lazy, Suspense } from "react";
import { Loader2 } from "lucide-react";

const fallback = (
  <div className="py-16 flex justify-center" data-testid="tab-loading">
    <Loader2 className="animate-spin text-[#0284C7]" size={22} />
  </div>
);

const lazyTab = (loader, name) => {
  const Tab = lazy(() => loader().then((m) => ({ default: m[name] })));
  return (props) => (
    <Suspense fallback={fallback}>
      <Tab {...props} />
    </Suspense>
  );
};

export const AdminDocGenerator = lazyTab(() => import("@/components/AdminDocGenerator"), "AdminDocGenerator");
export const AdminAuthorizations = lazyTab(() => import("@/components/AdminAuthorizations"), "AdminAuthorizations");
export const AdminUsers = lazyTab(() => import("@/components/AdminUsers"), "AdminUsers");
export const AdminSettings = lazyTab(() => import("@/components/AdminSettings"), "AdminSettings");
export const AdminConsulting = lazyTab(() => import("@/components/AdminConsulting"), "AdminConsulting");
export const AdminContacts = lazyTab(() => import("@/components/AdminContacts"), "AdminContacts");
export const AdminComplaints = lazyTab(() => import("@/components/AdminComplaints"), "AdminComplaints");
export const AdminPayments = lazyTab(() => import("@/components/AdminPayments"), "AdminPayments");
export const AdminCoupons = lazyTab(() => import("@/components/AdminCoupons"), "AdminCoupons");
export const AdminBlog = lazyTab(() => import("@/components/AdminBlog"), "AdminBlog");
export const AdminMail = lazyTab(() => import("@/components/AdminMail"), "AdminMail");
export const AdminAuditClients = lazyTab(() => import("@/components/AdminAuditClients"), "AdminAuditClients");
export const AdminPerformance = lazyTab(() => import("@/components/AdminPerformance"), "AdminPerformance");
export const AdminSocial = lazyTab(() => import("@/components/AdminSocial"), "AdminSocial");
