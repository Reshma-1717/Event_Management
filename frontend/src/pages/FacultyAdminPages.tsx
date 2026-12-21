import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CheckCircle, Shield, UserCheck, XCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// Render Faculty & Department Coordinator dashboard to review pending proposals and assign student organizers.
export function FacultyDashboardPage() {
  const qc = useQueryClient();
  const { data: approvals } = useQuery({ queryKey: ["approvals"], queryFn: api.listApprovals });
  const { data: overview } = useQuery({ queryKey: ["admin-overview"], queryFn: api.adminOverview });
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const { data: usersData } = useQuery({ queryKey: ["users-all"], queryFn: () => api.listUsers() });

  const [remarks, setRemarks] = useState<Record<number, string>>({});
  const [assignEventId, setAssignEventId] = useState<number>(1);
  const [assignUserId, setAssignUserId] = useState<number>(5);
  const [assignDesig, setAssignDesig] = useState("Student Coordinator");
  const [msg, setMsg] = useState("");

  // Approve or reject a pending event proposal with faculty remarks.
  const decide = async (eventId: number, decision: "approved" | "rejected") => {
    await api.decideApproval(eventId, {
      decision,
      remarks: remarks[eventId] || (decision === "approved" ? "Approved for campus calendar." : "Needs revision."),
      publish: true,
    });
    setMsg(`Event ${decision}.`);
    qc.invalidateQueries({ queryKey: ["approvals"] });
    qc.invalidateQueries({ queryKey: ["admin-overview"] });
  };

  // Assign a student organizer and designation to the selected campus event.
  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.assignOrganizer({ event_id: assignEventId, user_id: assignUserId, designation: assignDesig });
    setMsg("Student organizer assigned.");
    qc.invalidateQueries({ queryKey: ["organizer-events"] });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div>
        <div className="text-xs font-bold uppercase text-[#E87555]">Faculty Governance</div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">Faculty &amp; Department Coordinator Dashboard</h1>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Pending Approvals</div><div className="text-2xl font-extrabold text-[#E87555]">{approvals?.pending_events.length ?? 0}</div></div>
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Total Events</div><div className="text-2xl font-extrabold text-[#172B45]">{overview?.metrics.total_events ?? 0}</div></div>
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Total Registrations</div><div className="text-2xl font-extrabold text-[#174A80]">{overview?.metrics.total_registrations ?? 0}</div></div>
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Verified Attendance</div><div className="text-2xl font-extrabold text-emerald-700">{overview?.metrics.total_attendance ?? 0}</div></div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h2 className="text-lg font-bold text-[#172B45]">Pending Event Proposals</h2>
        {approvals?.pending_events.length ? (
          <div className="space-y-4">
            {approvals.pending_events.map((ev) => (
              <div key={ev.id} className="p-4 rounded-xl bg-[#F3F6FA] border border-slate-200 flex flex-col md:flex-row justify-between gap-4">
                <div className="space-y-1">
                  <div className="text-xs font-bold text-[#174A80]">{ev.category_name} · {ev.department_name}</div>
                  <h3 className="font-bold text-base text-[#172B45]">{ev.title}</h3>
                  <p className="text-xs text-slate-600">{ev.description}</p>
                  <div className="text-xs text-slate-500">{ev.event_date} · {ev.venue} · Capacity: {ev.capacity}</div>
                </div>
                <div className="flex flex-col gap-2 min-w-[240px]">
                  <input
                    type="text"
                    placeholder="Faculty remarks..."
                    value={remarks[ev.id] || ""}
                    onChange={(e) => setRemarks({ ...remarks, [ev.id]: e.target.value })}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
                  />
                  <div className="flex gap-2">
                    <button onClick={() => decide(ev.id, "approved")} className="flex-1 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold inline-flex items-center justify-center gap-1 cursor-pointer">
                      <CheckCircle className="w-3.5 h-3.5" /> Approve &amp; Open
                    </button>
                    <button onClick={() => decide(ev.id, "rejected")} className="flex-1 py-1.5 rounded-lg bg-red-600 text-white text-xs font-semibold inline-flex items-center justify-center gap-1 cursor-pointer">
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500">All submitted event proposals have been reviewed.</p>
        )}
      </div>

      <form onSubmit={handleAssign} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h2 className="text-lg font-bold text-[#172B45]">Assign Student Organizer to Event</h2>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <select value={assignEventId} onChange={(e) => setAssignEventId(Number(e.target.value))} className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
            {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
          </select>
          <select value={assignUserId} onChange={(e) => setAssignUserId(Number(e.target.value))} className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
            {(usersData?.items || []).map((u) => <option key={u.id} value={u.id}>{u.full_name} ({u.role})</option>)}
          </select>
          <input type="text" value={assignDesig} onChange={(e) => setAssignDesig(e.target.value)} className="px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          <button className="px-4 py-2 rounded-lg bg-[#174A80] text-white text-sm font-semibold cursor-pointer">Assign Organizer</button>
        </div>
      </form>
    </div>
  );
}

// Render College & Super Admin control center with department analytics, users, departments, approvals, audit logs, and settings.
export function AdminDashboardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [tab, setTab] = useState<"analytics" | "users" | "departments" | "approvals" | "audit" | "settings">("analytics");

  const { data: overview } = useQuery({ queryKey: ["admin-overview"], queryFn: api.adminOverview });
  const { data: usersData } = useQuery({ queryKey: ["users-all"], queryFn: () => api.listUsers() });
  const { data: departments = [] } = useQuery({ queryKey: ["departments-all"], queryFn: () => api.listDepartments(true) });
  const { data: approvals } = useQuery({ queryKey: ["approvals"], queryFn: api.listApprovals });
  const { data: auditData } = useQuery({ queryKey: ["audit-logs"], queryFn: api.auditLogs });
  const { data: settings } = useQuery({ queryKey: ["admin-settings"], queryFn: api.getSettings });

  const [newDept, setNewDept] = useState({ code: "", name: "", hod_name: "", chapter_name: "", flagship_fest: "" });
  const [settingsDraft, setSettingsDraft] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const isSuperAdmin = user?.role === "super_admin";

  const m = overview?.metrics || {};

  // Update a user's assigned RBAC role in the administration panel.
  const handleRoleChange = async (userId: number, role: string) => {
    setErr("");
    setMsg("");
    try {
      await api.updateUserRole(userId, role);
      setMsg("User role updated.");
      qc.invalidateQueries({ queryKey: ["users-all"] });
      qc.invalidateQueries({ queryKey: ["audit-logs"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Role change failed.");
    }
  };

  // Create a new VVITU academic department from the admin console.
  const handleCreateDept = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await api.createDepartment(newDept);
      setNewDept({ code: "", name: "", hod_name: "", chapter_name: "", flagship_fest: "" });
      setMsg("Department created.");
      qc.invalidateQueries({ queryKey: ["departments-all"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Failed to create department.");
    }
  };

  // Save updated Super Admin platform configuration settings.
  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await api.updateSettings({ ...(settings || {}), ...settingsDraft });
      setMsg("Platform settings saved.");
      qc.invalidateQueries({ queryKey: ["admin-settings"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Failed to update settings.");
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="text-xs font-bold uppercase text-[#E87555] flex items-center gap-1.5">
            <Shield className="w-3.5 h-3.5" /> {isSuperAdmin ? "Super Admin Console" : "College Admin Console"}
          </div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU EventHub Administration</h1>
        </div>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}

      <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
        {[
          { label: "Total Events", val: m.total_events },
          { label: "Upcoming / Open", val: m.upcoming_events },
          { label: "Pending Approvals", val: m.pending_approvals },
          { label: "Students", val: m.total_students },
          { label: "Registrations", val: m.total_registrations },
        ].map((card) => (
          <div key={card.label} className="bg-white rounded-xl border border-slate-200 border-t-4 border-t-[#E87555] p-4">
            <div className="text-xs text-slate-500">{card.label}</div>
            <div className="text-2xl font-extrabold text-[#172B45] mt-1">{card.val ?? 0}</div>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          ["analytics", "Department Analytics"],
          ["users", "User Management"],
          ["departments", "Departments & Branches"],
          ["approvals", "Approvals Queue"],
          ["audit", "Audit Logs"],
          ...(isSuperAdmin ? [["settings", "Platform Settings"]] : []),
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key as typeof tab)}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold cursor-pointer ${
              tab === key ? "bg-[#174A80] text-white" : "bg-white border border-slate-200 text-[#172B45]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "analytics" && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-lg font-bold text-[#172B45]">Department-Wise Events &amp; Registrations (Live DB)</h2>
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview?.department_analytics || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="code" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend />
                <Bar dataKey="events" name="Events" fill="#174A80" radius={[4, 4, 0, 0]} />
                <Bar dataKey="registrations" name="Registrations" fill="#E87555" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {tab === "users" && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b">
                <th className="py-2">User</th><th>Email</th><th>Dept</th><th>Role</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {(usersData?.items || []).map((u) => (
                <tr key={u.id} className="border-b border-slate-100">
                  <td className="py-2.5 font-semibold flex items-center gap-1.5"><UserCheck className="w-3.5 h-3.5 text-[#174A80]" /> {u.full_name}</td>
                  <td>{u.email}</td>
                  <td>{u.department_code || "—"}</td>
                  <td>
                    <select
                      value={u.role}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      className="px-2 py-1 rounded border border-slate-300 text-xs bg-white"
                    >
                      <option value="student">student</option>
                      <option value="student_organizer">student_organizer</option>
                      <option value="dept_coordinator">dept_coordinator</option>
                      <option value="faculty_coordinator">faculty_coordinator</option>
                      <option value="college_admin">college_admin</option>
                      <option value="super_admin">super_admin</option>
                    </select>
                  </td>
                  <td>
                    <button
                      onClick={async () => {
                        await api.toggleUserStatus(u.id, !u.is_active);
                        qc.invalidateQueries({ queryKey: ["users-all"] });
                      }}
                      className={`px-2.5 py-1 rounded text-xs font-semibold cursor-pointer ${
                        u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"
                      }`}
                    >
                      {u.is_active ? "Active" : "Inactive"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "departments" && (
        <div className="space-y-6">
          <form onSubmit={handleCreateDept} className="bg-white rounded-xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-6 gap-3">
            <input type="text" required placeholder="Code (e.g. AI)" value={newDept.code} onChange={(e) => setNewDept({ ...newDept, code: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 text-xs" />
            <input type="text" required placeholder="Department Name" value={newDept.name} onChange={(e) => setNewDept({ ...newDept, name: e.target.value })} className="sm:col-span-2 px-3 py-2 rounded-lg border border-slate-300 text-xs" />
            <input type="text" placeholder="HOD Name" value={newDept.hod_name} onChange={(e) => setNewDept({ ...newDept, hod_name: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 text-xs" />
            <input type="text" placeholder="Flagship Fest" value={newDept.flagship_fest} onChange={(e) => setNewDept({ ...newDept, flagship_fest: e.target.value })} className="px-3 py-2 rounded-lg border border-slate-300 text-xs" />
            <button className="px-4 py-2 rounded-lg bg-[#E87555] text-white text-xs font-semibold cursor-pointer">Add Dept</button>
          </form>

          <div className="bg-white rounded-xl border border-slate-200 p-5 overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase text-slate-500 border-b">
                  <th className="py-2">Code</th><th>Department</th><th>HOD</th><th>Chapter / Fest</th><th>Active</th>
                </tr>
              </thead>
              <tbody>
                {departments.map((d) => (
                  <tr key={d.id} className="border-b border-slate-100">
                    <td className="py-2.5 font-bold">{d.code}</td>
                    <td>{d.name}</td>
                    <td>{d.hod_name}</td>
                    <td>{d.chapter_name} ({d.flagship_fest})</td>
                    <td>
                      <button
                        onClick={async () => {
                          await api.updateDepartment(d.id, { is_active: !d.is_active });
                          qc.invalidateQueries({ queryKey: ["departments-all"] });
                        }}
                        className={`px-2.5 py-1 rounded text-xs font-semibold cursor-pointer ${
                          d.is_active ? "bg-emerald-50 text-emerald-700" : "bg-slate-200 text-slate-600"
                        }`}
                      >
                        {d.is_active ? "Active" : "Deactivated"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "approvals" && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <h2 className="font-bold text-base">Pending Approvals ({approvals?.pending_events.length || 0})</h2>
          {(approvals?.pending_events || []).map((ev) => (
            <div key={ev.id} className="p-3 rounded-lg bg-[#F3F6FA] flex items-center justify-between">
              <div><strong>{ev.title}</strong><div className="text-xs text-slate-500">{ev.event_date} · {ev.venue}</div></div>
              <button
                onClick={async () => {
                  await api.decideApproval(ev.id, { decision: "approved", remarks: "Admin approved", publish: true });
                  qc.invalidateQueries({ queryKey: ["approvals"] });
                  qc.invalidateQueries({ queryKey: ["admin-overview"] });
                }}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold cursor-pointer"
              >
                Approve &amp; Publish
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === "audit" && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left uppercase text-slate-500 border-b">
                <th className="py-2">Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Details</th>
              </tr>
            </thead>
            <tbody>
              {(auditData?.items || []).map((log) => (
                <tr key={log.id} className="border-b border-slate-100">
                  <td className="py-2 text-slate-500">{log.created_at}</td>
                  <td className="font-semibold">{log.actor_name}</td>
                  <td className="font-mono">{log.action}</td>
                  <td>{log.entity_type} #{log.entity_id}</td>
                  <td>{log.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "settings" && isSuperAdmin && settings && (
        <form onSubmit={saveSettings} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4 max-w-2xl">
          <h2 className="font-bold text-lg text-[#172B45]">Super Admin Platform Settings</h2>
          {Object.entries(settings).map(([k, v]) => (
            <label key={k} className="block text-xs font-semibold">
              {k}
              <input
                type="text"
                value={settingsDraft[k] ?? v}
                onChange={(e) => setSettingsDraft({ ...settingsDraft, [k]: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
          ))}
          <button className="px-5 py-2.5 rounded-lg bg-[#E87555] text-white text-sm font-semibold cursor-pointer">
            Save Platform Settings
          </button>
        </form>
      )}
    </div>
  );
}
