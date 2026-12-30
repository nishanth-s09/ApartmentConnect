import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import type { UserRole } from "./api/types";
import { LoadingState } from "./components/ui";
import HomePage from "./pages/public/HomePage";
import {
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
} from "./pages/auth/AuthPages";
import {
  ManagementAuditPage,
  ManagementComplaintsPage,
  ManagementFlatsPage,
  ManagementNoticesPage,
  ManagementOverviewPage,
  ManagementResidentsPage,
  ManagementSettingsPage,
} from "./pages/management/ManagementPages";
import {
  ResidentAlertsPage,
  ResidentComplaintsPage,
  ResidentHomePage,
  ResidentNoticesPage,
  ResidentProfilePage,
} from "./pages/resident/ResidentPages";
import {
  SecurityActivityPage,
  SecurityDirectoryPage,
  SecurityHomePage,
  SecurityNoticesPage,
} from "./pages/security/SecurityPages";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 20_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function ProtectedRoute({
  allowedRole,
  children,
}: {
  allowedRole: UserRole;
  children: React.ReactNode;
}) {
  const { user, loading, redirectPath } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 bg-warm-ivory">
        <LoadingState label="Checking your session..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== allowedRole) return <Navigate to={redirectPath || "/login"} replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public */}
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

            {/* Management */}
            <Route path="/management" element={<ProtectedRoute allowedRole="management"><ManagementOverviewPage /></ProtectedRoute>} />
            <Route path="/management/residents" element={<ProtectedRoute allowedRole="management"><ManagementResidentsPage /></ProtectedRoute>} />
            <Route path="/management/flats" element={<ProtectedRoute allowedRole="management"><ManagementFlatsPage /></ProtectedRoute>} />
            <Route path="/management/notices" element={<ProtectedRoute allowedRole="management"><ManagementNoticesPage /></ProtectedRoute>} />
            <Route path="/management/complaints" element={<ProtectedRoute allowedRole="management"><ManagementComplaintsPage /></ProtectedRoute>} />
            <Route path="/management/audit-logs" element={<ProtectedRoute allowedRole="management"><ManagementAuditPage /></ProtectedRoute>} />
            <Route path="/management/settings" element={<ProtectedRoute allowedRole="management"><ManagementSettingsPage /></ProtectedRoute>} />

            {/* Resident */}
            <Route path="/resident" element={<ProtectedRoute allowedRole="resident"><ResidentHomePage /></ProtectedRoute>} />
            <Route path="/resident/notices" element={<ProtectedRoute allowedRole="resident"><ResidentNoticesPage /></ProtectedRoute>} />
            <Route path="/resident/complaints" element={<ProtectedRoute allowedRole="resident"><ResidentComplaintsPage /></ProtectedRoute>} />
            <Route path="/resident/profile" element={<ProtectedRoute allowedRole="resident"><ResidentProfilePage /></ProtectedRoute>} />
            <Route path="/resident/alerts" element={<ProtectedRoute allowedRole="resident"><ResidentAlertsPage /></ProtectedRoute>} />

            {/* Security */}
            <Route path="/security" element={<ProtectedRoute allowedRole="security"><SecurityHomePage /></ProtectedRoute>} />
            <Route path="/security/notices" element={<ProtectedRoute allowedRole="security"><SecurityNoticesPage /></ProtectedRoute>} />
            <Route path="/security/directory" element={<ProtectedRoute allowedRole="security"><SecurityDirectoryPage /></ProtectedRoute>} />
            <Route path="/security/activity" element={<ProtectedRoute allowedRole="security"><SecurityActivityPage /></ProtectedRoute>} />

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
