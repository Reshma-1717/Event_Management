import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import { DepartmentsPage, HomePage, ProfilePage } from "./pages/CampusOverviewPages";
import { ApprovalsPage, EventDetailPage, EventsPage, ProposeEventPage } from "./pages/EventsPages";
import type { RoleName } from "./types";

const queryClient = new QueryClient();

const ORGANIZER_ROLES: RoleName[] = [
  "super_admin",
  "college_admin",
  "faculty_coordinator",
  "dept_coordinator",
  "student_organizer",
];
const FACULTY_ROLES: RoleName[] = [
  "super_admin",
  "college_admin",
  "faculty_coordinator",
  "dept_coordinator",
];

function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: React.ReactNode;
  allowedRoles?: RoleName[];
}) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="p-12 text-center text-slate-500">Loading session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/events" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route
              path="/*"
              element={
                <Layout>
                  <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/events" element={<EventsPage />} />
                    <Route
                      path="/events/new"
                      element={
                        <ProtectedRoute allowedRoles={ORGANIZER_ROLES}>
                          <ProposeEventPage />
                        </ProtectedRoute>
                      }
                    />
                    <Route path="/events/:id" element={<EventDetailPage />} />
                    <Route
                      path="/approvals"
                      element={
                        <ProtectedRoute allowedRoles={FACULTY_ROLES}>
                          <ApprovalsPage />
                        </ProtectedRoute>
                      }
                    />
                    <Route path="/departments" element={<DepartmentsPage />} />
                    <Route
                      path="/profile"
                      element={
                        <ProtectedRoute>
                          <ProfilePage />
                        </ProtectedRoute>
                      }
                    />
                    <Route path="*" element={<Navigate to="/" replace />} />
                  </Routes>
                </Layout>
              }
            />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
