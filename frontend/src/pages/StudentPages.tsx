import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Calendar, CheckCheck, QrCode, Users, XCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// Render the student dashboard summary with active registrations, attendance count, and recent notifications.
export function StudentDashboardPage() {
  const { user } = useAuth();
  const { data: regs = [] } = useQuery({ queryKey: ["my-registrations"], queryFn: api.myRegistrations });
  const { data: notifs } = useQuery({ queryKey: ["notifications"], queryFn: api.notifications });

  const confirmed = regs.filter((r) => r.status === "confirmed");

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="text-xs font-bold uppercase text-[#E87555]">Student Hub</div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">Welcome back, {user?.full_name}</h1>
          <p className="text-sm text-slate-600">
            {user?.department_name || "VVITU"} {user?.student_id ? `· ID: ${user.student_id}` : ""} {user?.academic_year ? `· ${user.academic_year}` : ""}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/events" className="px-4 py-2 rounded-lg bg-[#E87555] text-white text-xs font-semibold">Discover Events</Link>
          <Link to="/my-registrations" className="px-4 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold">My Registrations</Link>
          <Link to="/my-teams" className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold">My Teams</Link>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          { label: "Active Registrations", val: confirmed.length, to: "/my-registrations", icon: QrCode },
          { label: "Attended Events", val: regs.filter((r) => r.attended).length, to: "/my-registrations", icon: Calendar },
          { label: "Unread Alerts", val: notifs?.unread_count || 0, to: "/notifications", icon: Bell },
        ].map((card) => (
          <Link key={card.label} to={card.to} className="bg-white rounded-xl border border-slate-200 p-5 hover:border-[#E87555] transition-colors">
            <card.icon className="w-5 h-5 text-[#E87555] mb-2" />
            <div className="text-2xl font-extrabold text-[#172B45]">{card.val}</div>
            <div className="text-xs text-slate-500">{card.label}</div>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base text-[#172B45]">My Confirmed Registrations</h2>
            <Link to="/my-registrations" className="text-xs font-semibold text-[#174A80]">View all</Link>
          </div>
          {confirmed.slice(0, 3).map((r) => (
            <div key={r.id} className="p-3 rounded-lg bg-[#F3F6FA] flex items-center justify-between gap-3">
              <div>
                <div className="text-xs font-mono text-[#174A80] font-bold">{r.registration_code}</div>
                <div className="font-semibold text-sm text-[#172B45]">{r.event_title}</div>
                <div className="text-xs text-slate-500">{r.event_date} · {r.event_venue} · {r.participant_count} participant(s)</div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-bold shrink-0">
                Notified
              </span>
            </div>
          ))}
          {!confirmed.length && <p className="text-sm text-slate-500">No active registrations yet.</p>}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base text-[#172B45]">Recent Notifications</h2>
            <Link to="/notifications" className="text-xs font-semibold text-[#174A80]">Open inbox</Link>
          </div>
          {(notifs?.items || []).slice(0, 4).map((n) => (
            <div key={n.id} className={`p-3 rounded-lg border text-xs ${n.is_read ? "bg-white border-slate-200" : "bg-blue-50/60 border-blue-200"}`}>
              <div className="font-bold text-[#172B45]">{n.title}</div>
              <div className="text-slate-600 mt-0.5">{n.message}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Render the editable student profile page for updating department, branch, year, section, and student ID.
export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: () => api.listDepartments() });

  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    department_id: user?.department_id ? String(user.department_id) : "",
    branch_id: user?.branch_id ? String(user.branch_id) : "",
    academic_year: user?.academic_year || "",
    section: user?.section || "",
    student_id: user?.student_id || "",
    phone: user?.phone || "",
  });
  const [statusMsg, setStatusMsg] = useState("");
  const [err, setErr] = useState("");

  const selectedDept = departments.find((d) => String(d.id) === form.department_id);

  // Save updated student profile details via /api/auth/me and refresh auth context.
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg("");
    setErr("");
    try {
      await api.updateProfile({
        ...form,
        department_id: form.department_id ? Number(form.department_id) : null,
        branch_id: form.branch_id ? Number(form.branch_id) : null,
      });
      await refreshUser();
      setStatusMsg("Profile updated successfully.");
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Failed to update profile.");
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4 shadow-xs">
        <h1 className="text-xl font-extrabold text-[#172B45]">My Campus Profile</h1>
        {statusMsg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{statusMsg}</div>}
        {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}

        <label className="block text-xs font-semibold">
          Full Name
          <input
            type="text"
            required
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </label>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label className="block text-xs font-semibold">
            Department
            <select
              value={form.department_id}
              onChange={(e) => setForm({ ...form, department_id: e.target.value, branch_id: "" })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="">Select Department</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>{d.code} — {d.name}</option>
              ))}
            </select>
          </label>
          <label className="block text-xs font-semibold">
            Branch
            <select
              value={form.branch_id}
              onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="">Select Branch</option>
              {(selectedDept?.branches || []).map((b) => (
                <option key={b.id} value={b.id}>{b.name}</option>
              ))}
            </select>
          </label>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <label className="block text-xs font-semibold">
            Academic Year
            <input
              type="text"
              value={form.academic_year}
              onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
          <label className="block text-xs font-semibold">
            Section
            <input
              type="text"
              value={form.section}
              onChange={(e) => setForm({ ...form, section: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
          <label className="block text-xs font-semibold">
            Student ID
            <input
              type="text"
              value={form.student_id}
              onChange={(e) => setForm({ ...form, student_id: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
        </div>

        <label className="block text-xs font-semibold">
          Phone
          <input
            type="text"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </label>

        <button className="px-5 py-2.5 rounded-lg bg-[#E87555] text-white text-sm font-semibold cursor-pointer">
          Save Changes
        </button>
      </form>
    </div>
  );
}

// Render all confirmed and cancelled event registrations for the logged-in student.
export function MyRegistrationsPage() {
  const qc = useQueryClient();
  const { data: regs = [] } = useQuery({ queryKey: ["my-registrations"], queryFn: api.myRegistrations });
  const [msg, setMsg] = useState("");

  // Cancel a pending confirmed registration and refresh the student's registrations list.
  const handleCancel = async (id: number) => {
    try {
      await api.cancelRegistration(id);
      setMsg("Registration cancelled.");
      qc.invalidateQueries({ queryKey: ["my-registrations"] });
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Could not cancel.");
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">My Event Registrations</h1>
          <p className="text-sm text-slate-600">Use your Registration ID at the venue check-in desk; confirmation notifications are saved in your inbox.</p>
        </div>
        <Link to="/my-teams" className="px-4 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold">
          Manage My Teams
        </Link>
      </div>
      {msg && <div className="p-3 rounded-lg bg-blue-50 text-[#174A80] text-sm">{msg}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {regs.map((r) => (
          <div key={r.id} className="bg-white rounded-xl border border-slate-200 p-5 flex gap-4 justify-between items-start shadow-xs">
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-xs font-mono bg-[#172B45] text-white px-2 py-0.5 rounded">{r.registration_code}</span>
                <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${r.status === "confirmed" ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"}`}>
                  {r.status}
                </span>
                {r.attended && (
                  <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-blue-50 text-[#174A80]">Attended</span>
                )}
              </div>
              <h3 className="font-bold text-base text-[#172B45]">{r.event_title}</h3>
              <div className="text-xs text-slate-600">{r.event_date} · {r.event_venue} · Participants: {r.participant_count}</div>
              {r.team_name && <div className="text-xs font-semibold text-[#E87555]">Team: {r.team_name}</div>}
              {r.status === "confirmed" && !r.attended && (
                <button
                  onClick={() => handleCancel(r.id)}
                  className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-red-600 hover:underline cursor-pointer"
                >
                  <XCircle className="w-3.5 h-3.5" /> Cancel Registration
                </button>
              )}
            </div>
            {r.status === "confirmed" && (
              <div className="text-right shrink-0 space-y-1">
                <span className="inline-block px-2.5 py-1 rounded-lg bg-blue-50 text-[#174A80] text-[11px] font-semibold">
                  Notification Sent
                </span>
                <div className="text-[11px] text-slate-500">Free Entry</div>
              </div>
            )}
          </div>
        ))}
        {!regs.length && <div className="text-sm text-slate-500">No registrations yet.</div>}
      </div>
    </div>
  );
}

// Render student event teams and allow team leaders to add team members.
export function MyTeamsPage() {
  const qc = useQueryClient();
  const { data: teams = [] } = useQuery({ queryKey: ["my-teams"], queryFn: api.myTeams });
  const [newMember, setNewMember] = useState<Record<number, { member_name: string; member_email: string; student_id: string }>>({});
  const [err, setErr] = useState("");

  // Add a new member to a team led by the current student and reload team records.
  const handleAdd = async (teamId: number) => {
    setErr("");
    const m = newMember[teamId];
    if (!m?.member_name || !m?.member_email) return;
    try {
      await api.addTeamMember(teamId, m);
      setNewMember({ ...newMember, [teamId]: { member_name: "", member_email: "", student_id: "" } });
      qc.invalidateQueries({ queryKey: ["my-teams"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Could not add member.");
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <h1 className="text-2xl font-extrabold text-[#172B45]">My Event Teams</h1>
      {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}
      <div className="space-y-5">
        {teams.map((t) => (
          <div key={t.id} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-bold text-[#E87555]">{t.event_title}</div>
                <h2 className="text-lg font-bold text-[#172B45] flex items-center gap-2">
                  <Users className="w-4 h-4 text-[#174A80]" /> {t.name}
                </h2>
              </div>
              <span className="text-xs font-mono bg-[#F3F6FA] px-2.5 py-1 rounded border">{t.team_code}</span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {t.members.map((m) => (
                <div key={m.id} className="p-2.5 rounded-lg bg-[#F3F6FA] text-xs">
                  <strong>{m.member_name}</strong> ({m.role_in_team})<br />
                  <span className="text-slate-500">{m.member_email} {m.student_id ? `· ${m.student_id}` : ""}</span>
                </div>
              ))}
            </div>
            <div className="pt-2 flex flex-wrap gap-2">
              <input
                type="text"
                placeholder="Member Name"
                value={newMember[t.id]?.member_name || ""}
                onChange={(e) =>
                  setNewMember({
                    ...newMember,
                    [t.id]: { ...(newMember[t.id] || { member_email: "", student_id: "" }), member_name: e.target.value },
                  })
                }
                className="px-2.5 py-1.5 rounded border border-slate-300 text-xs"
              />
              <input
                type="email"
                placeholder="Member Email"
                value={newMember[t.id]?.member_email || ""}
                onChange={(e) =>
                  setNewMember({
                    ...newMember,
                    [t.id]: { ...(newMember[t.id] || { member_name: "", student_id: "" }), member_email: e.target.value },
                  })
                }
                className="px-2.5 py-1.5 rounded border border-slate-300 text-xs"
              />
              <button
                onClick={() => handleAdd(t.id)}
                className="px-3 py-1.5 rounded bg-[#174A80] text-white text-xs font-semibold cursor-pointer"
              >
                Add Member
              </button>
            </div>
          </div>
        ))}
        {!teams.length && <div className="text-sm text-slate-500">You have not created or joined any teams yet.</div>}
      </div>
    </div>
  );
}

// Render the in-app notification inbox with single-item and mark-all-read actions.
export function NotificationsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["notifications"], queryFn: api.notifications });

  // Mark an individual notification as read and refresh unread badge counts.
  const markRead = async (id: number) => {
    await api.markNotificationRead(id);
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  // Mark all unread notifications for the logged-in user as read.
  const markAll = async () => {
    await api.markAllNotificationsRead();
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-extrabold text-[#172B45]">Notifications</h1>
        <button
          onClick={markAll}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold cursor-pointer"
        >
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>
      <div className="space-y-3">
        {(data?.items || []).map((n) => (
          <div
            key={n.id}
            className={`p-4 rounded-xl border flex items-start justify-between gap-4 ${
              n.is_read ? "bg-white border-slate-200" : "bg-blue-50/70 border-blue-200"
            }`}
          >
            <div>
              <div className="text-xs font-bold uppercase text-[#E87555]">{n.category}</div>
              <div className="font-bold text-sm text-[#172B45]">{n.title}</div>
              <p className="text-xs text-slate-600 mt-1">{n.message}</p>
            </div>
            {!n.is_read && (
              <button
                onClick={() => markRead(n.id)}
                className="px-2.5 py-1 rounded bg-white border border-slate-300 text-xs font-semibold cursor-pointer shrink-0"
              >
                Mark Read
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
