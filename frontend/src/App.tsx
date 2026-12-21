import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import { EventDetailPage } from "./pages/EventDetailPage";
import { EventDiscoveryPage } from "./pages/EventDiscoveryPage";
import { AdminDashboardPage, FacultyDashboardPage } from "./pages/FacultyAdminPages";
import {
  AttendanceScannerPage,
  CreateEventPage,
  GalleryManagePage,
  ManageEventsPage,
  OrganizerDashboardPage,
  OrganizerReportsPage,
  ParticipantsPage,
} from "./pages/OrganizerPages";
import {
  AboutPage,
  ArchivePage,
  ChaptersPage,
  ContactPage,
  DepartmentsPage,
  HomePage,
} from "./pages/PublicPages";
import {
  MyRegistrationsPage,
  MyTeamsPage,
  NotificationsPage,
  ProfilePage,
  StudentDashboardPage,
} from "./pages/StudentPages";
import type { RoleName } from "./types";

const queryClient = new QueryClient();

// Guard private routes by checking authenticated user state and optional role whitelist.
function ProtectedRoute({
  children,
  roles,
}: {
  children: React.ReactNode;
  roles?: RoleName[];
}) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="p-12 text-center text-slate-500">Loading VVITU session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

const ORGANIZER_ROLES: RoleName[] = [
  "student_organizer",
  "dept_coordinator",
  "faculty_coordinator",
  "college_admin",
  "super_admin",
];
const FACULTY_ROLES: RoleName[] = [
  "faculty_coordinator",
  "dept_coordinator",
  "college_admin",
  "super_admin",
];
const ADMIN_ROLES: RoleName[] = ["college_admin", "super_admin"];

// Root React application configuring React Query, AuthProvider, and all public/role routes.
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
                    <Route path="/about" element={<AboutPage />} />
                    <Route path="/events" element={<EventDiscoveryPage />} />
                    <Route path="/events/:id" element={<EventDetailPage />} />
                    <Route path="/departments" element={<DepartmentsPage />} />
                    <Route path="/chapters" element={<ChaptersPage />} />
                    <Route path="/archive" element={<ArchivePage />} />
                    <Route path="/contact" element={<ContactPage />} />

                    <Route path="/dashboard" element={<ProtectedRoute><StudentDashboardPage /></ProtectedRoute>} />
                    <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
                    <Route path="/my-registrations" element={<ProtectedRoute><MyRegistrationsPage /></ProtectedRoute>} />
                    <Route path="/my-teams" element={<ProtectedRoute><MyTeamsPage /></ProtectedRoute>} />
                    <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />

                    <Route path="/organizer" element={<ProtectedRoute roles={ORGANIZER_ROLES}><OrganizerDashboardPage /></ProtectedRoute>} />
                    <Route path="/organizer/create-event" element={<ProtectedRoute roles={ORGANIZER_ROLES}><CreateEventPage /></ProtectedRoute>} />
                    <Route path="/organizer/events" element={<ProtectedRoute roles={ORGANIZER_ROLES}><ManageEventsPage /></ProtectedRoute>} />
                    <Route path="/organizer/participants" element={<ProtectedRoute roles={ORGANIZER_ROLES}><ParticipantsPage /></ProtectedRoute>} />
                    <Route path="/organizer/scanner" element={<ProtectedRoute roles={ORGANIZER_ROLES}><AttendanceScannerPage /></ProtectedRoute>} />
                    <Route path="/organizer/reports" element={<ProtectedRoute roles={ORGANIZER_ROLES}><OrganizerReportsPage /></ProtectedRoute>} />
                    <Route path="/organizer/gallery" element={<ProtectedRoute roles={ORGANIZER_ROLES}><GalleryManagePage /></ProtectedRoute>} />

                    <Route path="/faculty" element={<ProtectedRoute roles={FACULTY_ROLES}><FacultyDashboardPage /></ProtectedRoute>} />
                    <Route path="/faculty/approvals" element={<ProtectedRoute roles={FACULTY_ROLES}><FacultyDashboardPage /></ProtectedRoute>} />
                    <Route path="/faculty/assignments" element={<ProtectedRoute roles={FACULTY_ROLES}><FacultyDashboardPage /></ProtectedRoute>} />

                    <Route path="/admin" element={<ProtectedRoute roles={ADMIN_ROLES}><AdminDashboardPage /></ProtectedRoute>} />
                    <Route path="/admin/*" element={<ProtectedRoute roles={ADMIN_ROLES}><AdminDashboardPage /></ProtectedRoute>} />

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
