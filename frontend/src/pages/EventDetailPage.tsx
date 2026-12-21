import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Calendar, CheckCircle2, Mail, MapPin, Plus, Trash2, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { Registration } from "../types";

// Render full event overview, rules, eligibility, highlights gallery, and solo/team registration form.
export function EventDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const qc = useQueryClient();

  const { data: ev, isLoading } = useQuery({
    queryKey: ["event", id],
    queryFn: () => api.getEvent(id!),
    enabled: Boolean(id),
  });

  const [participantCount, setParticipantCount] = useState<string>("");
  const [confirmationEmail, setConfirmationEmail] = useState<string>("");
  const [teamName, setTeamName] = useState("");
  const [members, setMembers] = useState<{ member_name: string; member_email: string; student_id: string }[]>([]);
  const [notes, setNotes] = useState("");
  const [createdReg, setCreatedReg] = useState<(Registration & { confirmation_message?: string }) | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user?.email && !confirmationEmail) {
      setConfirmationEmail(user.email);
    }
  }, [user, confirmationEmail]);

  if (isLoading || !ev) {
    return <div className="max-w-5xl mx-auto px-4 py-12 text-center text-slate-500">Loading event details...</div>;
  }

  // Append an empty team member input row up to the event's allowed team capacity.
  const addMemberRow = () => {
    const maxCap = Math.min(ev.team_max_size, Number(participantCount) || ev.team_max_size);
    if (members.length + 1 >= maxCap) return;
    setMembers([...members, { member_name: "", member_email: "", student_id: "" }]);
  };

  // Validate solo/team participant counts and submit an event registration to /api/registrations.
  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    const countNum = Number(participantCount);
    if (ev.participation_type === "individual") {
      if (!participantCount || Number.isNaN(countNum) || countNum < 1 || countNum > 5) {
        setError("Please enter the number of participants (1 to 5) before registering.");
        return;
      }
    } else {
      if (!teamName.trim()) {
        setError("Please enter your Team Name.");
        return;
      }
      if (!participantCount || Number.isNaN(countNum) || countNum < ev.team_min_size || countNum > ev.team_max_size) {
        setError(`Please enter your total team participants (${ev.team_min_size} to ${ev.team_max_size}, including leader).`);
        return;
      }
      if (1 + members.length > countNum) {
        setError(`Added member rows (${1 + members.length}) exceed total team participants (${countNum}).`);
        return;
      }
    }

    setBusy(true);
    try {
      const reg = await api.registerForEvent({
        event_id: ev.id,
        participant_count: countNum,
        confirmation_email: confirmationEmail || user?.email,
        team_name: ev.participation_type === "team" ? teamName.trim() : undefined,
        members: ev.participation_type === "team" ? members : undefined,
        notes,
      });
      setCreatedReg(reg as Registration & { confirmation_message?: string });
      qc.invalidateQueries({ queryKey: ["event", id] });
      qc.invalidateQueries({ queryKey: ["my-registrations"] });
      qc.invalidateQueries({ queryKey: ["notifications"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-xs">
        <div className="relative h-56 bg-[#172B45]">
          <img src={ev.banner_url || "/assets/campus-aerial.jpg"} alt={ev.title} className="w-full h-full object-cover opacity-80" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#172B45] via-[#172B45]/45 to-transparent" />
          <div className="absolute bottom-5 left-6 right-6 text-white space-y-2">
            <div className="flex flex-wrap gap-2">
              <span className="px-2.5 py-0.5 rounded-full bg-[#E87555] text-xs font-bold">{ev.category_name}</span>
              <span className="px-2.5 py-0.5 rounded-full bg-white text-[#172B45] text-xs font-bold">{ev.department_name}</span>
              <span className="px-2.5 py-0.5 rounded-full bg-white/20 text-xs font-semibold uppercase">{ev.scope.replace("_", " ")}</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold">{ev.title}</h1>
          </div>
        </div>

        <div className="p-6 sm:p-8 grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-5">
            <div>
              <h2 className="text-lg font-bold text-[#172B45] mb-1">Overview</h2>
              <p className="text-sm text-slate-700 leading-relaxed">{ev.description}</p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm bg-[#F3F6FA] p-4 rounded-xl">
              <div className="flex items-start gap-2"><Calendar className="w-4 h-4 text-[#E87555] mt-0.5" /> <div><strong>Schedule:</strong><br />{ev.event_date} · {ev.start_time}–{ev.end_time}</div></div>
              <div className="flex items-start gap-2"><MapPin className="w-4 h-4 text-[#174A80] mt-0.5" /> <div><strong>Venue:</strong><br />{ev.venue}</div></div>
              <div className="flex items-start gap-2"><Users className="w-4 h-4 text-[#174A80] mt-0.5" /> <div><strong>Capacity:</strong><br />{ev.seats_remaining} of {ev.capacity} seats left</div></div>
              <div><strong>Organizing Club:</strong><br />{ev.organizing_club}</div>
            </div>

            <div className="space-y-2 text-sm">
              <div><strong>Participating Branches:</strong> {ev.participating_branches}</div>
              <div><strong>Eligibility:</strong> {ev.eligibility}</div>
              {ev.rules && <div><strong>Event Rules:</strong> {ev.rules}</div>}
              <div><strong>Contact:</strong> {ev.contact_info}</div>
              {ev.faculty_coordinators.length > 0 && (
                <div><strong>Faculty Coordinators:</strong> {ev.faculty_coordinators.map((f) => f.full_name).join(", ")}</div>
              )}
              {ev.organizers.length > 0 && (
                <div><strong>Student Organizers:</strong> {ev.organizers.map((o) => `${o.full_name} (${o.designation})`).join(", ")}</div>
              )}
            </div>
          </div>

          <div className="bg-[#F3F6FA] rounded-xl p-5 border border-slate-200 h-fit space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase text-slate-500">Registration</span>
              <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                Free Participation (No Fee)
              </span>
            </div>

            {createdReg ? (
              <div className="bg-white rounded-xl p-4 border border-emerald-200 space-y-3 text-left">
                <div className="flex items-center gap-1.5 text-emerald-700 font-bold text-sm">
                  <CheckCircle2 className="w-4 h-4" /> Registration Confirmed!
                </div>
                <div className="text-xs font-mono bg-[#172B45] text-white py-1.5 px-2.5 rounded text-center">
                  {createdReg.registration_code}
                </div>
                <div className="text-xs text-slate-700 space-y-1">
                  <div><strong>Participants Registered:</strong> {createdReg.participant_count}</div>
                  {createdReg.team_name && <div><strong>Team:</strong> {createdReg.team_name}</div>}
                </div>
                <div className="p-2.5 rounded-lg bg-blue-50 text-[#174A80] text-xs flex items-start gap-2">
                  <Bell className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{createdReg.confirmation_message || "Confirmation saved to your site Notifications and email."}</span>
                </div>
                <div className="flex justify-between text-xs font-semibold pt-1">
                  <Link to="/notifications" className="text-[#E87555] hover:underline">Open Notifications</Link>
                  <Link to="/my-registrations" className="text-[#174A80] hover:underline">My Registrations &rarr;</Link>
                </div>
              </div>
            ) : !user ? (
              <div className="space-y-3 text-sm">
                <p className="text-slate-600">Sign in with your VVITU account to register and receive confirmation via site notifications &amp; email.</p>
                <Link to="/login" className="block text-center py-2.5 rounded-lg bg-[#E87555] text-white font-semibold">
                  Sign In to Register
                </Link>
              </div>
            ) : !["published", "registration_open"].includes(ev.status) || ev.seats_remaining <= 0 ? (
              <div className="p-3 rounded-lg bg-white border border-slate-200 text-xs text-slate-600 text-center">
                Registrations are currently closed ({ev.status.replace("_", " ")}).
              </div>
            ) : (
              <form onSubmit={handleRegister} className="space-y-3">
                {error && <div className="p-2.5 rounded-lg bg-red-50 text-red-700 text-xs">{error}</div>}

                {ev.participation_type === "individual" ? (
                  <label className="block text-xs font-semibold">
                    Number of Participants (Required: 1–{Math.min(5, ev.seats_remaining)})
                    <input
                      type="number"
                      required
                      min={1}
                      max={Math.min(5, ev.seats_remaining)}
                      placeholder="Enter participant count (e.g. 1)"
                      value={participantCount}
                      onChange={(e) => setParticipantCount(e.target.value)}
                      className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                    />
                  </label>
                ) : (
                  <div className="space-y-2.5">
                    <label className="block text-xs font-semibold">
                      Team Name (You are Team Leader)
                      <input
                        type="text"
                        required
                        placeholder="e.g., VVITU Innovators"
                        value={teamName}
                        onChange={(e) => setTeamName(e.target.value)}
                        className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                      />
                    </label>
                    <label className="block text-xs font-semibold">
                      Number of Team Participants (Required: {ev.team_min_size}–{Math.min(ev.team_max_size, ev.seats_remaining)})
                      <input
                        type="number"
                        required
                        min={ev.team_min_size}
                        max={Math.min(ev.team_max_size, ev.seats_remaining)}
                        placeholder={`Enter team count (${ev.team_min_size}–${Math.min(ev.team_max_size, ev.seats_remaining)})`}
                        value={participantCount}
                        onChange={(e) => setParticipantCount(e.target.value)}
                        className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                      />
                    </label>
                    <div className="text-[11px] font-medium text-slate-600">
                      Teammate details (optional now — you can add teammates in My Teams). Added: {1 + members.length} of {participantCount || ev.team_min_size}.
                    </div>
                    {members.map((m, idx) => (
                      <div key={idx} className="p-2.5 bg-white rounded-lg border border-slate-200 space-y-1.5">
                        <div className="flex items-center justify-between text-[11px] font-bold">
                          <span>Member {idx + 2}</span>
                          <button type="button" onClick={() => setMembers(members.filter((_, i) => i !== idx))} className="text-red-600">
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                        <input
                          type="text"
                          required
                          placeholder="Name"
                          value={m.member_name}
                          onChange={(e) => {
                            const next = [...members];
                            next[idx].member_name = e.target.value;
                            setMembers(next);
                          }}
                          className="w-full px-2.5 py-1.5 rounded border border-slate-300 text-xs"
                        />
                        <input
                          type="email"
                          required
                          placeholder="Email"
                          value={m.member_email}
                          onChange={(e) => {
                            const next = [...members];
                            next[idx].member_email = e.target.value;
                            setMembers(next);
                          }}
                          className="w-full px-2.5 py-1.5 rounded border border-slate-300 text-xs"
                        />
                        <input
                          type="text"
                          placeholder="Student ID"
                          value={m.student_id}
                          onChange={(e) => {
                            const next = [...members];
                            next[idx].student_id = e.target.value;
                            setMembers(next);
                          }}
                          className="w-full px-2.5 py-1.5 rounded border border-slate-300 text-xs"
                        />
                      </div>
                    ))}
                    {members.length + 1 < Math.min(ev.team_max_size, Number(participantCount) || ev.team_max_size) && (
                      <button
                        type="button"
                        onClick={addMemberRow}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-[#174A80] hover:underline"
                      >
                        <Plus className="w-3.5 h-3.5" /> Add Team Member (Optional)
                      </button>
                    )}
                  </div>
                )}

                <label className="block text-xs font-semibold">
                  <span className="inline-flex items-center gap-1"><Mail className="w-3 h-3" /> Email for Confirmation Notice</span>
                  <input
                    type="email"
                    required
                    value={confirmationEmail}
                    onChange={(e) => setConfirmationEmail(e.target.value)}
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                  />
                </label>

                <label className="block text-xs font-semibold">
                  Notes (Track / Roll No)
                  <input
                    type="text"
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
                  />
                </label>

                <button
                  type="submit"
                  disabled={busy}
                  className="w-full py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-sm font-semibold cursor-pointer"
                >
                  {busy ? "Confirming..." : "Confirm Registration"}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
