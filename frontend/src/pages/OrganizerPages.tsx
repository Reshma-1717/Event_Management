import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, CalendarPlus, Download, ImagePlus, QrCode, Users } from "lucide-react";
import { api } from "../lib/api";

// Render secondary navigation bar shared across Student Organizer workspace pages.
function OrganizerNav() {
  return (
    <div className="flex flex-wrap gap-2 bg-white p-3 rounded-xl border border-slate-200 shadow-xs">
      <Link to="/organizer" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold">Dashboard</Link>
      <Link to="/organizer/create-event" className="px-3 py-1.5 rounded-lg bg-[#E87555] text-white text-xs font-semibold inline-flex items-center gap-1"><CalendarPlus className="w-3.5 h-3.5" /> Create Proposal</Link>
      <Link to="/organizer/events" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold">Manage Events</Link>
      <Link to="/organizer/participants" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold inline-flex items-center gap-1"><Users className="w-3.5 h-3.5" /> Participants</Link>
      <Link to="/organizer/scanner" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold inline-flex items-center gap-1"><QrCode className="w-3.5 h-3.5" /> Attendance Check-In</Link>
      <Link to="/organizer/reports" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold inline-flex items-center gap-1"><BarChart3 className="w-3.5 h-3.5" /> Reports</Link>
      <Link to="/organizer/gallery" className="px-3 py-1.5 rounded-lg bg-[#F3F6FA] hover:bg-[#174A80] hover:text-white text-xs font-semibold inline-flex items-center gap-1"><ImagePlus className="w-3.5 h-3.5" /> Event Highlights</Link>
    </div>
  );
}

// Render Organizer Studio summary cards and assigned campus events table.
export function OrganizerDashboardPage() {
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const { data: reports = [] } = useQuery({ queryKey: ["organizer-reports"], queryFn: api.organizerReports });

  const totalRegs = reports.reduce((acc, r) => acc + r.confirmed_registrations, 0);
  const totalAtt = reports.reduce((acc, r) => acc + r.attendance_count, 0);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">Student Organizer Dashboard</h1>
        <p className="text-sm text-slate-600">Manage your assigned VVITU events, QR attendance, participants, and galleries.</p>
      </div>
      <OrganizerNav />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Assigned Events</div><div className="text-2xl font-extrabold text-[#172B45] mt-1">{events.length}</div></div>
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Confirmed Participants</div><div className="text-2xl font-extrabold text-[#174A80] mt-1">{totalRegs}</div></div>
        <div className="bg-white p-5 rounded-xl border border-slate-200"><div className="text-xs text-slate-500">Verified Attendance</div><div className="text-2xl font-extrabold text-[#E87555] mt-1">{totalAtt}</div></div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 overflow-x-auto">
        <h2 className="font-bold text-base mb-3">Assigned Events Overview</h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500 border-b">
              <th className="py-2">Event</th><th>Date</th><th>Dept</th><th>Seats Booked</th><th>Status</th>
            </tr>
          </thead>
          <tbody>
            {events.map((ev) => (
              <tr key={ev.id} className="border-b border-slate-100">
                <td className="py-2.5 font-semibold">{ev.title}</td>
                <td>{ev.event_date}</td>
                <td>{ev.department_code}</td>
                <td>{ev.seats_booked} / {ev.capacity}</td>
                <td><span className="px-2 py-0.5 rounded-full bg-slate-100 text-xs font-semibold">{ev.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Render the event proposal creation form for organizers and coordinators.
export function CreateEventPage() {
  const qc = useQueryClient();
  const { data: categories = [] } = useQuery({ queryKey: ["categories"], queryFn: api.listCategories });
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: () => api.listDepartments() });

  const [form, setForm] = useState({
    title: "",
    description: "",
    category_id: "1",
    organizing_department_id: "",
    participating_branches: "All Branches",
    scope: "college_wide",
    organizing_club: "ACM Student Chapter",
    event_date: "2026-07-15",
    start_time: "09:30",
    end_time: "16:30",
    venue: "VVITU Main Auditorium",
    capacity: 150,
    participation_type: "individual",
    team_min_size: 2,
    team_max_size: 4,
    fee: 0,
    rules: "",
    eligibility: "Open to VVITU students",
    status: "pending_approval",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  // Submit a new event proposal to /api/events and reset form status.
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const created = await api.createEvent({
        ...form,
        category_id: Number(form.category_id),
        organizing_department_id: form.organizing_department_id ? Number(form.organizing_department_id) : null,
      });
      setMsg(`Proposal created: '${created.title}' (${created.status}).`);
      qc.invalidateQueries({ queryKey: ["organizer-events"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Creation failed.");
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4 shadow-xs">
        <h1 className="text-xl font-extrabold text-[#172B45]">Propose / Create Campus Event</h1>
        {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
        {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}

        <label className="block text-xs font-semibold">
          Event Title
          <input type="text" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
        </label>
        <label className="block text-xs font-semibold">
          Description
          <textarea rows={3} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
        </label>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className="block text-xs font-semibold">
            Category
            <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label className="block text-xs font-semibold">
            Organizing Department
            <select value={form.organizing_department_id} onChange={(e) => setForm({ ...form, organizing_department_id: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
              <option value="">College-Wide</option>
              {departments.map((d) => <option key={d.id} value={d.id}>{d.code} — {d.name}</option>)}
            </select>
          </label>
          <label className="block text-xs font-semibold">
            Scope
            <select value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
              <option value="college_wide">College-Wide</option>
              <option value="department">Department-Specific</option>
              <option value="branch">Branch-Specific</option>
              <option value="multi_department">Multi-Department</option>
              <option value="inter_college">Inter-College</option>
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className="block text-xs font-semibold">
            Date
            <input type="date" required value={form.event_date} onChange={(e) => setForm({ ...form, event_date: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          </label>
          <label className="block text-xs font-semibold">
            Start Time
            <input type="time" required value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          </label>
          <label className="block text-xs font-semibold">
            End Time
            <input type="time" required value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          </label>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className="block text-xs font-semibold">
            Venue
            <input type="text" required value={form.venue} onChange={(e) => setForm({ ...form, venue: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          </label>
          <label className="block text-xs font-semibold">
            Capacity
            <input type="number" min={1} required value={form.capacity} onChange={(e) => setForm({ ...form, capacity: Number(e.target.value) })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          </label>
          <label className="block text-xs font-semibold">
            Participation Type
            <select value={form.participation_type} onChange={(e) => setForm({ ...form, participation_type: e.target.value })} className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
              <option value="individual">Individual</option>
              <option value="team">Team</option>
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label className="block text-xs font-semibold">
            Organizing SAC Council / Chapter
            <input
              type="text"
              list="sac-councils-list"
              value={form.organizing_club}
              onChange={(e) => setForm({ ...form, organizing_club: e.target.value })}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
            <datalist id="sac-councils-list">
              <option value="Presidential Council" />
              <option value="Academics Council" />
              <option value="Alumni Council" />
              <option value="Clubs Council" />
              <option value="CR's Council" />
              <option value="Discipline Council" />
              <option value="Entrepreneurship Council" />
              <option value="Events Council" />
              <option value="Examination Council" />
              <option value="Food & Transport Council" />
              <option value="Finance Council" />
              <option value="Grievance Council" />
              <option value="Hospitality Council" />
              <option value="Hostel Council" />
              <option value="Human Resources Council" />
              <option value="Lab Monitoring Council" />
              <option value="Social Media Council" />
              <option value="Social Welfare Council" />
              <option value="Sports Council" />
              <option value="Technical Council" />
              <option value="Training & Placement Council" />
              <option value="ACM & ACM-W Student Chapter" />
              <option value="IETE Student Forum" />
              <option value="IEI Student Chapter" />
              <option value="IEEE Student Branch" />
            </datalist>
          </label>
          <div className="flex items-end">
            <div className="w-full px-3 py-2 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-semibold">
              Free Entry — No fee is collected for VVITU campus events.
            </div>
          </div>
        </div>

        <button className="px-5 py-2.5 rounded-lg bg-[#E87555] text-white text-sm font-semibold cursor-pointer">
          Submit Event Proposal
        </button>
      </form>
    </div>
  );
}

// Render assigned events management table with approval submission and lifecycle status controls.
export function ManageEventsPage() {
  const qc = useQueryClient();
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  // Update an event status (open, closed, completed) via /api/events/:id/status.
  const changeStatus = async (id: number, status: string) => {
    setMsg("");
    setErr("");
    try {
      await api.changeEventStatus(id, status);
      setMsg(`Updated event status to ${status}.`);
      qc.invalidateQueries({ queryKey: ["organizer-events"] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Status update failed.");
    }
  };

  // Submit an assigned draft event for Faculty Coordinator approval.
  const requestApproval = async (id: number) => {
    await api.submitApproval(id);
    setMsg("Submitted for Faculty Coordinator approval.");
    qc.invalidateQueries({ queryKey: ["organizer-events"] });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}
      <div className="bg-white rounded-xl border border-slate-200 p-5 overflow-x-auto">
        <h1 className="text-xl font-extrabold text-[#172B45] mb-4">Manage Assigned Events</h1>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500 border-b">
              <th className="py-2">Event</th><th>Date</th><th>Booked</th><th>Status</th><th>Workflow Actions</th>
            </tr>
          </thead>
          <tbody>
            {events.map((ev) => (
              <tr key={ev.id} className="border-b border-slate-100">
                <td className="py-3 font-semibold">{ev.title}</td>
                <td>{ev.event_date}</td>
                <td>{ev.seats_booked} / {ev.capacity}</td>
                <td><span className="px-2 py-0.5 rounded-full bg-slate-100 text-xs font-semibold">{ev.status}</span></td>
                <td className="flex flex-wrap gap-1.5 py-2">
                  {ev.status === "draft" && (
                    <button onClick={() => requestApproval(ev.id)} className="px-2.5 py-1 rounded bg-[#174A80] text-white text-xs cursor-pointer">Request Approval</button>
                  )}
                  {["approved", "published", "registration_closed"].includes(ev.status) && (
                    <button onClick={() => changeStatus(ev.id, "registration_open")} className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs cursor-pointer">Open Reg</button>
                  )}
                  {ev.status === "registration_open" && (
                    <button onClick={() => changeStatus(ev.id, "registration_closed")} className="px-2.5 py-1 rounded bg-amber-600 text-white text-xs cursor-pointer">Close Reg</button>
                  )}
                  {ev.status !== "completed" && (
                    <button onClick={() => changeStatus(ev.id, "completed")} className="px-2.5 py-1 rounded bg-slate-700 text-white text-xs cursor-pointer">Mark Completed</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Render participant roster table and CSV export button for organizer-managed events.
export function ParticipantsPage() {
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const [selectedId, setSelectedId] = useState<number>(1);
  const { data } = useQuery({
    queryKey: ["event-participants", selectedId],
    queryFn: () => api.eventParticipants(selectedId),
    enabled: Boolean(selectedId),
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <h1 className="text-lg font-extrabold text-[#172B45]">Registered Participants</h1>
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="px-3 py-1.5 rounded-lg border border-slate-300 text-sm bg-white"
            >
              {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
            </select>
          </div>
          <button
            onClick={() => api.exportParticipantsCsv(selectedId)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold cursor-pointer"
          >
            <Download className="w-4 h-4" /> Export CSV
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase text-slate-500 border-b">
                <th className="py-2">Code</th><th>Student</th><th>Dept</th><th>Team</th><th>Attended</th>
              </tr>
            </thead>
            <tbody>
              {(data?.participants || []).map((p) => (
                <tr key={p.id} className="border-b border-slate-100">
                  <td className="py-2.5 font-mono text-xs">{p.registration_code}</td>
                  <td><strong>{p.user_name}</strong><br /><span className="text-xs text-slate-500">{p.user_email}</span></td>
                  <td>{p.user_department}</td>
                  <td>{p.team_name || "Solo"}</td>
                  <td>{p.attended ? "Yes" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// Render attendance check-in scanner to verify registration codes and view attendance logs.
export function AttendanceScannerPage() {
  const qc = useQueryClient();
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const [eventId, setEventId] = useState<number>(1);
  const [qrInput, setQrInput] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const { data: attendance = [] } = useQuery({
    queryKey: ["attendance", eventId],
    queryFn: () => api.eventAttendance(eventId),
    enabled: Boolean(eventId),
  });

  // Verify a submitted registration confirmation ID or QR payload against /api/attendance/scan.
  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const res = await api.scanAttendance({ qr_payload: qrInput, event_id: eventId });
      setMsg(`${res.message} (${res.registration.user_name})`);
      setQrInput("");
      qc.invalidateQueries({ queryKey: ["attendance", eventId] });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Scan failed.");
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h1 className="text-xl font-extrabold text-[#172B45]">Attendance Check-In (By Registration ID)</h1>
        <form onSubmit={handleScan} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select value={eventId} onChange={(e) => setEventId(Number(e.target.value))} className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
            {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
          </select>
          <input
            type="text"
            required
            value={qrInput}
            onChange={(e) => setQrInput(e.target.value)}
            placeholder="Enter Registration ID (e.g. VVITU-REG-1001)"
            className="px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
          <button className="px-4 py-2 rounded-lg bg-[#E87555] text-white text-sm font-semibold cursor-pointer">
            Verify &amp; Check In
          </button>
        </form>
        {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
        {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}

        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500 border-b">
              <th className="py-2">Registration</th><th>Student</th><th>Student ID</th><th>Marked At</th>
            </tr>
          </thead>
          <tbody>
            {attendance.map((a) => (
              <tr key={a.id} className="border-b border-slate-100">
                <td className="py-2 font-mono text-xs">{a.registration_code}</td>
                <td>{a.user_name}</td>
                <td>{a.student_id}</td>
                <td className="text-xs text-slate-500">{a.marked_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Render registration vs attendance turnout reports across assigned events.
export function OrganizerReportsPage() {
  const { data: reports = [] } = useQuery({ queryKey: ["organizer-reports"], queryFn: api.organizerReports });
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      <div className="bg-white rounded-xl border border-slate-200 p-6 overflow-x-auto">
        <h1 className="text-xl font-extrabold text-[#172B45] mb-4">Event Participation &amp; Attendance Reports</h1>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase text-slate-500 border-b">
              <th className="py-2">Event</th><th>Dept</th><th>Date</th><th>Confirmed</th><th>Attended</th><th>Rate</th>
            </tr>
          </thead>
          <tbody>
            {reports.map((r) => (
              <tr key={r.event_id} className="border-b border-slate-100">
                <td className="py-2.5 font-semibold">{r.title}</td>
                <td>{r.department_code}</td>
                <td>{r.date}</td>
                <td>{r.confirmed_registrations} / {r.capacity}</td>
                <td>{r.attendance_count}</td>
                <td className="font-bold text-[#174A80]">{r.attendance_rate}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Render event highlights gallery upload form and existing uploaded photos manager.
export function GalleryManagePage() {
  const qc = useQueryClient();
  const { data: events = [] } = useQuery({ queryKey: ["organizer-events"], queryFn: api.organizerEvents });
  const { data: gallery = [] } = useQuery({ queryKey: ["gallery"], queryFn: () => api.listGallery() });
  const [eventId, setEventId] = useState<number>(1);
  const [title, setTitle] = useState("");
  const [caption, setCaption] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");

  // Upload a validated image file to /api/events/:id/gallery and refresh gallery list.
  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    const fd = new FormData();
    fd.append("title", title || "VVITU Event Highlight");
    fd.append("caption", caption);
    fd.append("image", file);
    await api.uploadGalleryImage(eventId, fd);
    setTitle("");
    setCaption("");
    setFile(null);
    setMsg("Photo uploaded to event gallery.");
    qc.invalidateQueries({ queryKey: ["gallery"] });
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <OrganizerNav />
      <form onSubmit={handleUpload} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h1 className="text-xl font-extrabold text-[#172B45]">Upload Campus Event Highlight</h1>
        {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <select value={eventId} onChange={(e) => setEventId(Number(e.target.value))} className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white">
            {events.map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
          </select>
          <input type="text" placeholder="Photo Title" value={title} onChange={(e) => setTitle(e.target.value)} className="px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          <input type="text" placeholder="Caption" value={caption} onChange={(e) => setCaption(e.target.value)} className="px-3 py-2 rounded-lg border border-slate-300 text-sm" />
          <input type="file" accept="image/png,image/jpeg,image/webp" required onChange={(e) => setFile(e.target.files?.[0] || null)} className="px-3 py-2 rounded-lg border border-slate-300 text-sm" />
        </div>
        <button className="px-4 py-2 rounded-lg bg-[#E87555] text-white text-xs font-semibold cursor-pointer">Upload Photo</button>
      </form>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {gallery.map((g) => (
          <div key={g.id} className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <img src={g.image_url} alt={g.title} loading="lazy" decoding="async" className="w-full h-40 object-cover" />
            <div className="p-3 flex items-center justify-between gap-2">
              <div className="text-xs"><strong>{g.title}</strong><br /><span className="text-slate-500">{g.event_title}</span></div>
              <button
                onClick={async () => {
                  await api.deleteGalleryItem(g.id);
                  qc.invalidateQueries({ queryKey: ["gallery"] });
                }}
                className="text-xs text-red-600 font-semibold cursor-pointer"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
