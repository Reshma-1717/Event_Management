import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Filter,
  MapPin,
  PlusCircle,
  Search,
  Users,
  XCircle,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { CampusEvent, EventScope, EventStatus, ParticipationMode } from "../types";

const SCOPE_LABELS: Record<EventScope, string> = {
  college_wide: "College-Wide",
  department_specific: "Department Specific",
  branch_specific: "Branch Specific",
  multi_department: "Multi-Department",
  inter_college: "Inter-College",
};

const STATUS_BADGE: Record<EventStatus, string> = {
  draft: "bg-slate-100 text-slate-700",
  pending_approval: "bg-amber-100 text-amber-800",
  changes_requested: "bg-orange-100 text-orange-800",
  approved: "bg-sky-100 text-sky-800",
  rejected: "bg-rose-100 text-rose-800",
  published: "bg-indigo-100 text-indigo-800",
  registration_open: "bg-emerald-100 text-emerald-800",
  completed: "bg-slate-200 text-slate-700",
  cancelled: "bg-rose-100 text-rose-700",
};

const FACULTY_ROLES = new Set([
  "super_admin",
  "college_admin",
  "faculty_coordinator",
  "dept_coordinator",
]);
const ORGANIZER_ROLES = new Set([...FACULTY_ROLES, "student_organizer"]);

function formatDateTime(iso: string | null) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function StatusPill({ status }: { status: EventStatus }) {
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase ${STATUS_BADGE[status] || "bg-slate-100 text-slate-700"}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function EventsPage() {
  const { user } = useAuth();
  const isOrganizer = Boolean(user && ORGANIZER_ROLES.has(user.role));

  const [q, setQ] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [scope, setScope] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [mode, setMode] = useState("");
  const [upcomingOnly, setUpcomingOnly] = useState(true);
  const [mineOnly, setMineOnly] = useState(false);

  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.listCategories });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: () => api.listDepartments() });

  const { data: events = [], isLoading, error } = useQuery({
    queryKey: ["events", { q, categoryId, scope, departmentId, mode, upcomingOnly, mineOnly }],
    queryFn: () =>
      api.listEvents({
        q,
        category_id: categoryId,
        scope,
        department_id: departmentId,
        participation_mode: mode,
        upcoming: upcomingOnly,
        mine: mineOnly,
      }),
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU Campus Events</h1>
          <p className="text-sm text-slate-600">
            Discover fests, hackathons, workshops, and SAC initiatives across all VVITU departments.
          </p>
        </div>
        {isOrganizer && (
          <Link
            to="/events/new"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#E87555] hover:bg-[#D35F3F] text-white text-sm font-semibold transition-colors self-start"
          >
            <PlusCircle className="w-4 h-4" />
            Propose Event
          </Link>
        )}
      </div>

      <div className="bg-white rounded-2xl p-4 sm:p-5 border border-slate-200 shadow-xs space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search title, venue, SAC council..."
              className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm focus:outline-none focus:border-[#174A80]"
            />
          </div>

          <select
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white focus:outline-none focus:border-[#174A80]"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>

          <select
            value={scope}
            onChange={(e) => setScope(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white focus:outline-none focus:border-[#174A80]"
          >
            <option value="">All Scopes</option>
            {(Object.keys(SCOPE_LABELS) as EventScope[]).map((s) => (
              <option key={s} value={s}>{SCOPE_LABELS[s]}</option>
            ))}
          </select>

          <select
            value={departmentId}
            onChange={(e) => setDepartmentId(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white focus:outline-none focus:border-[#174A80]"
          >
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 border-t border-slate-100 text-xs">
          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-[#174A80]" />
            <span className="font-semibold text-slate-600">Mode:</span>
            {["", "solo", "team", "both"].map((m) => (
              <button
                key={m || "all"}
                type="button"
                onClick={() => setMode(m)}
                className={`px-2.5 py-1 rounded-full font-semibold cursor-pointer ${
                  mode === m ? "bg-[#174A80] text-white" : "bg-[#F3F6FA] text-slate-700 hover:bg-slate-200"
                }`}
              >
                {m ? m.toUpperCase() : "All"}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex items-center gap-2 font-semibold text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={upcomingOnly}
                onChange={(e) => setUpcomingOnly(e.target.checked)}
                className="rounded border-slate-300"
              />
              Upcoming Events Only
            </label>
            {isOrganizer && (
              <label className="inline-flex items-center gap-2 font-semibold text-[#174A80] cursor-pointer">
                <input
                  type="checkbox"
                  checked={mineOnly}
                  onChange={(e) => setMineOnly(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Show My Event Proposals
              </label>
            )}
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="bg-white rounded-2xl p-10 text-center text-slate-500">Loading campus events...</div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-sm text-rose-700">
          {(error as Error).message}
        </div>
      ) : events.length === 0 ? (
        <div className="bg-white rounded-2xl p-10 text-center text-slate-500 border border-slate-200">
          No events match the current filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {events.map((ev) => (
            <Link
              key={ev.id}
              to={`/events/${ev.id}`}
              className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs hover:border-[#174A80] transition-colors flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#174A80] text-white">
                    {ev.category_name || "Campus Event"}
                  </span>
                  <StatusPill status={ev.status} />
                </div>

                <div>
                  <h2 className="text-lg font-bold text-[#172B45] leading-snug">{ev.title}</h2>
                  <p className="text-xs text-slate-600 mt-1 line-clamp-2">{ev.summary || ev.description}</p>
                </div>

                <div className="space-y-1.5 text-xs text-slate-600">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-3.5 h-3.5 text-[#E87555] shrink-0" />
                    <span>{formatDateTime(ev.start_at)}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <MapPin className="w-3.5 h-3.5 text-[#174A80] shrink-0" />
                    <span>{ev.venue}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Users className="w-3.5 h-3.5 text-[#E87555] shrink-0" />
                    <span>
                      {SCOPE_LABELS[ev.scope]} · {ev.participation_mode.toUpperCase()}
                      {ev.participation_mode !== "solo" ? ` (${ev.min_team_size}-${ev.max_team_size} members)` : ""}
                    </span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs font-semibold">
                <span className="text-[#174A80]">{ev.department_code || "University-Wide"}</span>
                <span className="text-[#E87555]">View Details →</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export function EventDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [actionError, setActionError] = useState("");

  const { data: event, isLoading, error } = useQuery({
    queryKey: ["event", id],
    queryFn: () => api.getEvent(id!),
    enabled: Boolean(id),
  });

  const statusMutation = useMutation({
    mutationFn: (nextStatus: EventStatus) => api.updateEvent(id!, { status: nextStatus }),
    onSuccess: () => {
      setActionError("");
      queryClient.invalidateQueries({ queryKey: ["event", id] });
      queryClient.invalidateQueries({ queryKey: ["events"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  if (isLoading) {
    return <div className="max-w-4xl mx-auto px-4 py-12 text-center text-slate-500">Loading event details...</div>;
  }
  if (error || !event) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12">
        <div className="bg-rose-50 border border-rose-200 rounded-2xl p-6 text-sm text-rose-700">
          {(error as Error)?.message || "Event not found."}
        </div>
      </div>
    );
  }

  const canManage = Boolean(
    user && (user.id === event.created_by_id || FACULTY_ROLES.has(user.role))
  );

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <Link to="/events" className="text-xs font-semibold text-[#174A80] hover:underline">
        ← Back to Campus Events
      </Link>

      <div className="bg-white rounded-2xl p-6 sm:p-8 border border-slate-200 shadow-xs space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#174A80] text-white">
              {event.category_name}
            </span>
            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#F3F6FA] text-[#172B45]">
              {SCOPE_LABELS[event.scope]}
            </span>
            {event.sac_council && (
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#fdece7] text-[#D35F3F]">
                SAC: {event.sac_council}
              </span>
            )}
          </div>
          <StatusPill status={event.status} />
        </div>

        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-[#172B45]">{event.title}</h1>
          {event.summary && <p className="text-slate-600 mt-2 text-sm sm:text-base">{event.summary}</p>}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-4 rounded-xl bg-[#F3F6FA] space-y-1">
            <div className="text-xs text-slate-500">Schedule</div>
            <div className="font-semibold text-[#172B45]">{formatDateTime(event.start_at)}</div>
            <div className="text-xs text-slate-600">Ends: {formatDateTime(event.end_at)}</div>
          </div>
          <div className="p-4 rounded-xl bg-[#F3F6FA] space-y-1">
            <div className="text-xs text-slate-500">Venue &amp; Capacity</div>
            <div className="font-semibold text-[#172B45]">{event.venue}</div>
            <div className="text-xs text-slate-600">
              Max {event.max_participants} participants · Reg closes {formatDateTime(event.registration_deadline)}
            </div>
          </div>
          <div className="p-4 rounded-xl bg-[#F3F6FA] space-y-1">
            <div className="text-xs text-slate-500">Department / Eligibility</div>
            <div className="font-semibold text-[#172B45]">
              {event.department_name || "All VVITU Departments"}
            </div>
            {event.allowed_department_codes.length > 0 && (
              <div className="text-xs text-slate-600">
                Allowed: {event.allowed_department_codes.join(", ")}
              </div>
            )}
          </div>
          <div className="p-4 rounded-xl bg-[#F3F6FA] space-y-1">
            <div className="text-xs text-slate-500">Participation Format</div>
            <div className="font-semibold text-[#172B45] uppercase">{event.participation_mode}</div>
            <div className="text-xs text-slate-600">
              Team size: {event.min_team_size} – {event.max_team_size}
            </div>
          </div>
        </div>

        {event.description && (
          <div className="space-y-2">
            <h2 className="text-sm font-bold uppercase tracking-wide text-[#174A80]">Event Brief</h2>
            <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">{event.description}</p>
          </div>
        )}

        {actionError && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
            {actionError}
          </div>
        )}

        {canManage && (
          <div className="pt-4 border-t border-slate-200 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wide text-[#174A80]">Organizer Lifecycle Actions</div>
            <div className="flex flex-wrap gap-2">
              {(event.status === "draft" || event.status === "changes_requested" || event.status === "rejected") && (
                <button
                  type="button"
                  disabled={statusMutation.isPending}
                  onClick={() => statusMutation.mutate("pending_approval")}
                  className="px-4 py-2 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-xs font-semibold cursor-pointer"
                >
                  Submit for Faculty Approval
                </button>
              )}
              {event.status === "approved" && (
                <>
                  <button
                    type="button"
                    disabled={statusMutation.isPending}
                    onClick={() => statusMutation.mutate("registration_open")}
                    className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                  >
                    Open Registration
                  </button>
                  <button
                    type="button"
                    disabled={statusMutation.isPending}
                    onClick={() => statusMutation.mutate("published")}
                    className="px-4 py-2 rounded-lg bg-[#174A80] hover:bg-[#113761] text-white text-xs font-semibold cursor-pointer"
                  >
                    Publish Event
                  </button>
                </>
              )}
              {event.status === "published" && (
                <button
                  type="button"
                  disabled={statusMutation.isPending}
                  onClick={() => statusMutation.mutate("registration_open")}
                  className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                >
                  Open Registration
                </button>
              )}
              {(event.status === "published" || event.status === "registration_open") && (
                <button
                  type="button"
                  disabled={statusMutation.isPending}
                  onClick={() => statusMutation.mutate("completed")}
                  className="px-4 py-2 rounded-lg bg-slate-700 hover:bg-slate-800 text-white text-xs font-semibold cursor-pointer"
                >
                  Mark Completed
                </button>
              )}
              {event.status !== "completed" && event.status !== "cancelled" && (
                <button
                  type="button"
                  disabled={statusMutation.isPending}
                  onClick={() => statusMutation.mutate("cancelled")}
                  className="px-4 py-2 rounded-lg border border-rose-300 text-rose-700 hover:bg-rose-50 text-xs font-semibold cursor-pointer"
                >
                  Cancel Event
                </button>
              )}
            </div>
          </div>
        )}

        {event.approvals && event.approvals.length > 0 && (
          <div className="pt-4 border-t border-slate-200 space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wide text-[#174A80]">Approval &amp; Audit History</h2>
            <div className="space-y-2">
              {event.approvals.map((a) => (
                <div key={a.id} className="p-3 rounded-xl bg-[#F3F6FA] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <span className="font-bold uppercase text-[#172B45]">{a.action.replace(/_/g, " ")}</span>
                    <span className="text-slate-600"> by {a.reviewer_name || "Reviewer"}</span>
                    {a.remarks && <p className="text-slate-700 mt-1">{a.remarks}</p>}
                  </div>
                  <span className="text-slate-500 shrink-0">{formatDateTime(a.created_at)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export function ProposeEventPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.listCategories });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: () => api.listDepartments() });

  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [scope, setScope] = useState<EventScope>("college_wide");
  const [allowedCodes, setAllowedCodes] = useState("");
  const [sacCouncil, setSacCouncil] = useState("");
  const [participationMode, setParticipationMode] = useState<ParticipationMode>("solo");
  const [minTeamSize, setMinTeamSize] = useState(1);
  const [maxTeamSize, setMaxTeamSize] = useState(4);
  const [maxParticipants, setMaxParticipants] = useState(150);
  const [venue, setVenue] = useState("VVITU Main Auditorium");
  const [startAt, setStartAt] = useState("");
  const [endAt, setEndAt] = useState("");
  const [regDeadline, setRegDeadline] = useState("");
  const [error, setError] = useState("");

  const createMutation = useMutation({
    mutationFn: (submitNow: boolean) =>
      api.createEvent({
        title,
        summary,
        description,
        category_id: Number(categoryId),
        department_id: departmentId ? Number(departmentId) : null,
        scope,
        allowed_department_codes: allowedCodes,
        sac_council: sacCouncil,
        participation_mode: participationMode,
        min_team_size: participationMode === "solo" ? 1 : Number(minTeamSize),
        max_team_size: participationMode === "solo" ? 1 : Number(maxTeamSize),
        max_participants: Number(maxParticipants),
        venue,
        start_at: startAt ? new Date(startAt).toISOString() : "",
        end_at: endAt ? new Date(endAt).toISOString() : "",
        registration_deadline: regDeadline ? new Date(regDeadline).toISOString() : "",
        submit: submitNow,
      }),
    onSuccess: (created: CampusEvent) => {
      queryClient.invalidateQueries({ queryKey: ["events"] });
      navigate(`/events/${created.id}`);
    },
    onError: (err: Error) => setError(err.message),
  });

  const handleSubmit = (submitNow: boolean) => {
    setError("");
    if (!title.trim() || !categoryId || !startAt || !endAt) {
      setError("Please fill in title, category, start time, and end time.");
      return;
    }
    createMutation.mutate(submitNow);
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">Propose Campus Event</h1>
        <p className="text-sm text-slate-600">
          Create a draft or submit an event proposal directly to Faculty Coordinators for approval.
        </p>
      </div>

      <div className="bg-white rounded-2xl p-6 sm:p-8 border border-slate-200 shadow-xs space-y-5">
        {error && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Event Title *</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. SPARDHA Cloud Architecture Bootcamp"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Category *</label>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="">Select category</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Participation Scope</label>
            <select
              value={scope}
              onChange={(e) => setScope(e.target.value as EventScope)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              {(Object.keys(SCOPE_LABELS) as EventScope[]).map((s) => (
                <option key={s} value={s}>{SCOPE_LABELS[s]}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Host Department</label>
            <select
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="">University / SAC Wide</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">SAC Council (optional)</label>
            <input
              type="text"
              value={sacCouncil}
              onChange={(e) => setSacCouncil(e.target.value)}
              placeholder="e.g. Technical, Events, Entrepreneurship"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          {scope === "multi_department" && (
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Allowed Department Codes (comma-separated)
              </label>
              <input
                type="text"
                value={allowedCodes}
                onChange={(e) => setAllowedCodes(e.target.value)}
                placeholder="CSE, CSE-AIML, IT"
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Participation Mode</label>
            <select
              value={participationMode}
              onChange={(e) => setParticipationMode(e.target.value as ParticipationMode)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
            >
              <option value="solo">Solo</option>
              <option value="team">Team</option>
              <option value="both">Both Solo &amp; Team</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Max Participants</label>
            <input
              type="number"
              min={1}
              value={maxParticipants}
              onChange={(e) => setMaxParticipants(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          {participationMode !== "solo" && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Min Team Size</label>
                <input
                  type="number"
                  min={1}
                  value={minTeamSize}
                  onChange={(e) => setMinTeamSize(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Max Team Size</label>
                <input
                  type="number"
                  min={1}
                  value={maxTeamSize}
                  onChange={(e) => setMaxTeamSize(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </div>
            </>
          )}

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Venue *</label>
            <input
              type="text"
              value={venue}
              onChange={(e) => setVenue(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Start Date &amp; Time *</label>
            <input
              type="datetime-local"
              value={startAt}
              onChange={(e) => setStartAt(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">End Date &amp; Time *</label>
            <input
              type="datetime-local"
              value={endAt}
              onChange={(e) => setEndAt(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Registration Deadline (optional)</label>
            <input
              type="datetime-local"
              value={regDeadline}
              onChange={(e) => setRegDeadline(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Short Summary</label>
            <input
              type="text"
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="One-line highlight shown on event cards"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Detailed Description</label>
            <textarea
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Agenda, eligibility rules, speakers, and evaluation criteria..."
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <button
            type="button"
            disabled={createMutation.isPending}
            onClick={() => handleSubmit(true)}
            className="px-5 py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-sm font-semibold cursor-pointer"
          >
            Submit for Approval
          </button>
          <button
            type="button"
            disabled={createMutation.isPending}
            onClick={() => handleSubmit(false)}
            className="px-5 py-2.5 rounded-lg bg-[#174A80] hover:bg-[#113761] text-white text-sm font-semibold cursor-pointer"
          >
            Save as Draft
          </button>
        </div>
      </div>
    </div>
  );
}

export function ApprovalsPage() {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("pending_approval");
  const [remarksMap, setRemarksMap] = useState<Record<number, string>>({});
  const [error, setError] = useState("");

  const { data: queue = [], isLoading } = useQuery({
    queryKey: ["approvals", statusFilter],
    queryFn: () => api.listApprovals(statusFilter),
  });

  const reviewMutation = useMutation({
    mutationFn: (vars: {
      eventId: number;
      action: "approved" | "rejected" | "changes_requested";
      publish_immediately?: boolean;
    }) =>
      api.reviewEvent(vars.eventId, {
        action: vars.action,
        remarks: remarksMap[vars.eventId] || "",
        publish_immediately: vars.publish_immediately,
      }),
    onSuccess: () => {
      setError("");
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["events"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B45] flex items-center gap-2">
            <ClipboardCheck className="w-6 h-6 text-[#E87555]" />
            Event Approval Queue
          </h1>
          <p className="text-sm text-slate-600">
            Review event proposals, issue feedback remarks, and approve or publish campus events.
          </p>
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="pending_approval">Pending Approval</option>
          <option value="changes_requested">Changes Requested</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="all">All Proposals</option>
        </select>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
      )}

      {isLoading ? (
        <div className="bg-white rounded-2xl p-10 text-center text-slate-500">Loading approval queue...</div>
      ) : queue.length === 0 ? (
        <div className="bg-white rounded-2xl p-10 text-center text-slate-500 border border-slate-200">
          No events found in this review queue.
        </div>
      ) : (
        <div className="space-y-4">
          {queue.map((ev) => (
            <div key={ev.id} className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusPill status={ev.status} />
                    <span className="text-xs font-semibold text-[#174A80]">{ev.category_name}</span>
                    <span className="text-xs text-slate-500">· {SCOPE_LABELS[ev.scope]}</span>
                  </div>
                  <Link to={`/events/${ev.id}`} className="text-lg font-bold text-[#172B45] hover:text-[#174A80] block">
                    {ev.title}
                  </Link>
                  <p className="text-xs text-slate-600">
                    Proposed by <strong>{ev.created_by_name || "Organizer"}</strong> · {ev.venue} ·{" "}
                    {formatDateTime(ev.start_at)}
                  </p>
                </div>
              </div>

              {ev.summary && <p className="text-sm text-slate-700">{ev.summary}</p>}

              {["pending_approval", "changes_requested", "draft"].includes(ev.status) && (
                <div className="pt-3 border-t border-slate-100 space-y-3">
                  <input
                    type="text"
                    value={remarksMap[ev.id] || ""}
                    onChange={(e) => setRemarksMap({ ...remarksMap, [ev.id]: e.target.value })}
                    placeholder="Enter review remarks (required when requesting changes or rejecting)..."
                    className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs"
                  />
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      disabled={reviewMutation.isPending}
                      onClick={() =>
                        reviewMutation.mutate({ eventId: ev.id, action: "approved", publish_immediately: true })
                      }
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Approve &amp; Open Registration
                    </button>
                    <button
                      type="button"
                      disabled={reviewMutation.isPending}
                      onClick={() => reviewMutation.mutate({ eventId: ev.id, action: "approved" })}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#174A80] hover:bg-[#113761] text-white text-xs font-semibold cursor-pointer"
                    >
                      Approve Only
                    </button>
                    <button
                      type="button"
                      disabled={reviewMutation.isPending}
                      onClick={() => reviewMutation.mutate({ eventId: ev.id, action: "changes_requested" })}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold cursor-pointer"
                    >
                      <Clock className="w-3.5 h-3.5" />
                      Request Changes
                    </button>
                    <button
                      type="button"
                      disabled={reviewMutation.isPending}
                      onClick={() => reviewMutation.mutate({ eventId: ev.id, action: "rejected" })}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      Reject
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
