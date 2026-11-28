import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { Navbar } from "./components/Navbar";
import { LoginPage } from "./pages/LoginPage";
import { JobsPage } from "./pages/JobsPage";
import { JobFormPage } from "./pages/JobFormPage";
import { JobDetailPage } from "./pages/JobDetailPage";
import { CandidateDetailPage } from "./pages/CandidateDetailPage";
import { AuditPage } from "./pages/AuditPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      staleTime: 10000,
      retry: 1,
    },
  },
});

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen bg-canvas flex flex-col font-sans text-slate-800">
      <Navbar />
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {children}
      </main>
      <footer className="bg-white border-t border-slate-200 py-4 text-center text-xs text-slate-400">
        HIRE • Human-guided Intelligent Recruitment Engine • AI-Assisted Candidate Screening for HR
      </footer>
    </div>
  );
};

const PublicOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-teal"></div>
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to="/jobs" replace />;
  }

  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Auth Route */}
            <Route
              path="/login"
              element={
                <PublicOnlyRoute>
                  <LoginPage />
                </PublicOnlyRoute>
              }
            />

            {/* Protected Core Routes */}
            <Route
              path="/jobs"
              element={
                <ProtectedLayout>
                  <JobsPage />
                </ProtectedLayout>
              }
            />

            <Route
              path="/jobs/new"
              element={
                <ProtectedLayout>
                  <JobFormPage />
                </ProtectedLayout>
              }
            />

            <Route
              path="/jobs/:id"
              element={
                <ProtectedLayout>
                  <JobDetailPage />
                </ProtectedLayout>
              }
            />

            <Route
              path="/jobs/:id/edit"
              element={
                <ProtectedLayout>
                  <JobFormPage />
                </ProtectedLayout>
              }
            />

            <Route
              path="/candidates/:id"
              element={
                <ProtectedLayout>
                  <CandidateDetailPage />
                </ProtectedLayout>
              }
            />

            <Route
              path="/audit"
              element={
                <ProtectedLayout>
                  <AuditPage />
                </ProtectedLayout>
              }
            />

            {/* Default / Fallback */}
            <Route path="/" element={<Navigate to="/jobs" replace />} />
            <Route path="*" element={<Navigate to="/jobs" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
};

export default App;
