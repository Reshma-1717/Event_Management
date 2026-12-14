import type { CampusEvent, Department, EventCategory, User } from "../types";

const TOKEN_KEY = "vvitu_eventhub_jwt";

export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(token: string): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let res: Response;
  try {
    res = await fetch(path, { ...options, headers });
  } catch {
    throw new Error("Unable to reach server. Make sure the Flask backend is running on port 5000.");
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
  publicOverview: () =>
    request<{
      stats: { departments: number; students: number; events?: number; categories?: number };
      about: {
        university_name: string;
        short_name: string;
        founded_year: number;
        location: string;
        milestone: string;
      };
    }>("/api/public/overview"),

  login: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  register: (payload: Record<string, unknown>) =>
    request<{ access_token: string; user: User }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  forgotPassword: (email: string) =>
    request<{ message: string; dev_reset_token?: string }>("/api/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  resetPassword: (payload: { token: string; new_password: string }) =>
    request<{ message: string }>("/api/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request<User>("/api/auth/me"),
  updateProfile: (payload: Record<string, unknown>) =>
    request<User>("/api/auth/me", { method: "PATCH", body: JSON.stringify(payload) }),
  logout: () => request<{ message: string }>("/api/auth/logout", { method: "POST" }),

  listDepartments: (includeInactive = false) =>
    request<Department[]>(`/api/departments?include_inactive=${includeInactive}`),

  listCategories: () => request<EventCategory[]>("/api/categories"),

  listEvents: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const search = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== "" && val !== false) {
        search.set(key, String(val));
      }
    });
    const qs = search.toString();
    return request<CampusEvent[]>(`/api/events${qs ? `?${qs}` : ""}`);
  },

  getEvent: (eventId: number | string) => request<CampusEvent>(`/api/events/${eventId}`),

  createEvent: (payload: Record<string, unknown>) =>
    request<CampusEvent>("/api/events", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateEvent: (eventId: number | string, payload: Record<string, unknown>) =>
    request<CampusEvent>(`/api/events/${eventId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listApprovals: (status = "pending_approval") =>
    request<CampusEvent[]>(`/api/approvals?status=${encodeURIComponent(status)}`),

  reviewEvent: (
    eventId: number | string,
    payload: {
      action: "approved" | "rejected" | "changes_requested";
      remarks?: string;
      publish_immediately?: boolean;
    }
  ) =>
    request<CampusEvent>(`/api/approvals/${eventId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
