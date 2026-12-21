import type {
  Department,
  EventCategory,
  EventItem,
  GalleryItem,
  NotificationItem,
  Registration,
  Team,
  User,
} from "../types";

const TOKEN_KEY = "vvitu_eventhub_jwt";
const SNAP_PREFIX = "vvitu_snap_v1_";

// Read a locally cached API snapshot and timestamp from localStorage for instant 0ms UI rendering.
export function getCachedSnap<T>(key: string): { data: T; ts: number } | undefined {
  try {
    const raw = localStorage.getItem(`${SNAP_PREFIX}${key}`);
    if (!raw) return undefined;
    const parsed = JSON.parse(raw) as { data?: T; ts?: number };
    if (parsed && parsed.data !== undefined && typeof parsed.ts === "number") {
      return { data: parsed.data, ts: parsed.ts };
    }
  } catch {
  }
  return undefined;
}

// Save an API response snapshot into browser localStorage without blocking rendering.
export function setCachedSnap<T>(key: string, data: T): T {
  try {
    localStorage.setItem(`${SNAP_PREFIX}${key}`, JSON.stringify({ data, ts: Date.now() }));
  } catch {
  }
  return data;
}

// Retrieve the stored JWT authentication token from browser localStorage.
export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) || "";
}

// Persist or clear the JWT authentication token in browser localStorage.
export function setToken(token: string): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

// Execute an HTTP request against the Flask API with automatic JWT authorization and error parsing.
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let res: Response;
  try {
    res = await fetch(path, { ...options, headers });
  } catch {
    throw new Error("Unable to reach server. Make sure the Flask backend is running on port 5000.");
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  let data: Record<string, unknown> | null = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { error: text };
  }

  if (!res.ok) {
    const message = (data?.error as string) || (data?.msg as string) || `Request failed (${res.status})`;
    throw new Error(message);
  }

  return data as T;
}

export const api = {
  publicOverview: async () => {
    const data = await request<{
      stats: Record<string, number>;
      clubs: { name: string; departments: string; flagship: string; focus: string; image_url?: string }[];
      sac_councils: { number: number; name: string; events: string[]; focus: string; image_url: string }[];
      achievements: {
        title: string;
        metric: string;
        category: string;
        summary: string;
        evidence_label: string;
        evidence_url: string;
      }[];
      about: Record<string, string | number>;
      settings: Record<string, string>;
    }>("/api/public/overview");
    return setCachedSnap("overview", data);
  },
  submitContact: (payload: { name: string; email: string; message: string }) =>
    request<{ message: string }>("/api/contact", { method: "POST", body: JSON.stringify(payload) }),

  // Authenticate using email and password credentials.
  login: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  // Fetch Google OAuth configuration status and client ID from the backend.
  googleConfig: () => request<{ enabled: boolean; client_id: string }>("/api/auth/google/config"),
  // Verify a Google Identity Services ID token with the backend and issue a JWT session.
  googleLogin: (credential: string) =>
    request<{ access_token: string; user: User }>("/api/auth/google", {
      method: "POST",
      body: JSON.stringify({ credential }),
    }),
  // Register a new student or organizer account.
  register: (payload: Record<string, unknown>) =>
    request<{ access_token: string; user: User }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  // Request a 6-digit OTP verification code and reset link via email or non-SMTP preview.
  forgotPassword: (email: string) =>
    request<{
      message: string;
      email_sent?: boolean;
      delivery_mode?: string;
      expires_in_minutes?: number;
      dev_reset_code?: string;
      dev_reset_token?: string;
    }>("/api/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  // Verify the 6-digit OTP code or email link token before updating the password.
  verifyResetCode: (payload: { email?: string; code?: string; token?: string }) =>
    request<{ valid: boolean; message: string }>("/api/auth/verify-reset-code", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  // Complete password reset using verified OTP code or link token and a new password.
  resetPassword: (payload: { token?: string; email?: string; code?: string; new_password: string }) =>
    request<{ message: string }>("/api/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request<User>("/api/auth/me"),
  updateProfile: (payload: Record<string, unknown>) =>
    request<User>("/api/auth/me", { method: "PATCH", body: JSON.stringify(payload) }),
  logout: () => request<{ message: string }>("/api/auth/logout", { method: "POST" }),

  listDepartments: async (includeInactive = false) => {
    const data = await request<Department[]>(`/api/departments?include_inactive=${includeInactive}`);
    return includeInactive ? data : setCachedSnap("departments", data);
  },
  createDepartment: (payload: Record<string, unknown>) =>
    request<Department>("/api/departments", { method: "POST", body: JSON.stringify(payload) }),
  updateDepartment: (id: number, payload: Record<string, unknown>) =>
    request<Department>(`/api/departments/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  addBranch: (deptId: number, payload: { code: string; name: string }) =>
    request(`/api/departments/${deptId}/branches`, { method: "POST", body: JSON.stringify(payload) }),
  listCategories: async () => setCachedSnap("categories", await request<EventCategory[]>("/api/categories")),

  listEvents: async (params: Record<string, string | number | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    const data = await request<{ items: EventItem[]; total: number; page: number; pages: number }>(`/api/events${suffix}`);
    const isDefaultCatalog =
      !params.q &&
      !params.department_id &&
      !params.category_id &&
      !params.scope &&
      !params.participation_type &&
      !params.featured &&
      !params.archive &&
      !params.include_all &&
      (!params.sort || params.sort === "date_asc");
    if (isDefaultCatalog) {
      setCachedSnap("events_default", data);
    }
    return data;
  },
  getEvent: (id: number | string) => request<EventItem>(`/api/events/${id}`),
  createEvent: (payload: Record<string, unknown>) =>
    request<EventItem>("/api/events", { method: "POST", body: JSON.stringify(payload) }),
  updateEvent: (id: number, payload: Record<string, unknown>) =>
    request<EventItem>(`/api/events/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  submitApproval: (id: number) =>
    request<EventItem>(`/api/events/${id}/submit-approval`, { method: "POST" }),
  changeEventStatus: (id: number, status: string) =>
    request<EventItem>(`/api/events/${id}/status`, { method: "POST", body: JSON.stringify({ status }) }),

  registerForEvent: (payload: Record<string, unknown>) =>
    request<Registration>("/api/registrations", { method: "POST", body: JSON.stringify(payload) }),
  myRegistrations: () => request<Registration[]>("/api/registrations/my"),
  cancelRegistration: (id: number) =>
    request<Registration>(`/api/registrations/${id}/cancel`, { method: "POST" }),
  myTeams: () => request<Team[]>("/api/teams/my"),
  addTeamMember: (teamId: number, payload: { member_name: string; member_email: string; student_id?: string }) =>
    request<Team>(`/api/teams/${teamId}/members`, { method: "POST", body: JSON.stringify(payload) }),

  organizerEvents: () => request<EventItem[]>("/api/organizer/events"),
  eventParticipants: (eventId: number) =>
    request<{ event: EventItem; participants: Registration[]; teams: Team[] }>(
      `/api/organizer/events/${eventId}/participants`
    ),
  exportParticipantsCsv: async (eventId: number) => {
    const res = await fetch(`/api/organizer/events/${eventId}/participants/export`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) throw new Error("Failed to export participants CSV.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `vvitu_event_${eventId}_participants.csv`;
    a.click();
    URL.revokeObjectURL(url);
  },
  scanAttendance: (payload: { qr_payload: string; event_id?: number }) =>
    request<{ message: string; registration: Registration }>("/api/attendance/scan", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  eventAttendance: (eventId: number) =>
    request<{ id: number; registration_code: string; user_name: string; student_id: string; marked_at: string }[]>(
      `/api/attendance/event/${eventId}`
    ),
  organizerReports: () =>
    request<
      {
        event_id: number;
        title: string;
        date: string;
        status: string;
        department_code: string;
        capacity: number;
        confirmed_registrations: number;
        attendance_count: number;
        attendance_rate: number;
      }[]
    >("/api/organizer/reports"),

  listApprovals: () =>
    request<{
      pending_events: EventItem[];
      history: { id: number; event_id: number; event_title: string; reviewer_name: string; decision: string; remarks: string; decided_at: string }[];
    }>("/api/approvals"),
  decideApproval: (eventId: number, payload: { decision: "approved" | "rejected"; remarks: string; publish: boolean }) =>
    request(`/api/approvals/${eventId}`, { method: "POST", body: JSON.stringify(payload) }),
  assignOrganizer: (payload: { event_id: number; user_id: number; designation: string }) =>
    request("/api/faculty/assign-organizer", { method: "POST", body: JSON.stringify(payload) }),
  adminOverview: () =>
    request<{
      metrics: Record<string, number>;
      department_analytics: { department_id: number | null; code: string; name: string; events: number; registrations: number }[];
    }>("/api/admin/overview"),
  listUsers: (role = "") =>
    request<{ items: User[]; total: number }>(`/api/admin/users?per_page=100${role ? `&role=${role}` : ""}`),
  updateUserRole: (userId: number, role: string) =>
    request<User>(`/api/admin/users/${userId}/role`, { method: "PATCH", body: JSON.stringify({ role }) }),
  toggleUserStatus: (userId: number, is_active: boolean) =>
    request<User>(`/api/admin/users/${userId}/status`, { method: "PATCH", body: JSON.stringify({ is_active }) }),
  auditLogs: () =>
    request<{ items: { id: number; actor_name: string; actor_email: string; action: string; entity_type: string; entity_id: string; details: string; created_at: string }[] }>("/api/admin/audit-logs"),
  getSettings: () => request<Record<string, string>>("/api/admin/settings"),
  updateSettings: (payload: Record<string, string>) =>
    request<Record<string, string>>("/api/admin/settings", { method: "PATCH", body: JSON.stringify(payload) }),

  notifications: () => request<{ items: NotificationItem[]; unread_count: number }>("/api/notifications"),
  markNotificationRead: (id: number) =>
    request<NotificationItem>(`/api/notifications/${id}/read`, { method: "PATCH" }),
  markAllNotificationsRead: () =>
    request<{ message: string }>("/api/notifications/read-all", { method: "POST" }),

  listGallery: async (eventId?: number) => {
    const data = await request<GalleryItem[]>(`/api/gallery${eventId ? `?event_id=${eventId}` : ""}`);
    return eventId ? data : setCachedSnap("gallery", data);
  },
  uploadGalleryImage: (eventId: number, formData: FormData) =>
    request<GalleryItem>(`/api/events/${eventId}/gallery`, { method: "POST", body: formData }),
  deleteGalleryItem: (id: number) => request<void>(`/api/gallery/${id}`, { method: "DELETE" }),
};
