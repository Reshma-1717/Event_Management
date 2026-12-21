import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Building2, CalendarCheck, ExternalLink, Mail, MapPin, Phone, ShieldCheck, Sparkles, Trophy } from "lucide-react";
import { EventCard } from "../components/EventCard";
import { api, getCachedSnap } from "../lib/api";
import type { Department, EventItem, GalleryItem } from "../types";

type PublicOverviewData = Awaited<ReturnType<typeof api.publicOverview>>;
type EventsCatalogData = { items: EventItem[]; total: number; page: number; pages: number };

// Render VVITU EventHub landing page with campus hero stats, featured events, and upcoming highlights.
export function HomePage() {
  const overviewSnap = getCachedSnap<PublicOverviewData>("overview");
  const eventsSnap = getCachedSnap<EventsCatalogData>("events_default");

  const { data: overview } = useQuery({
    queryKey: ["public-overview"],
    queryFn: api.publicOverview,
    initialData: overviewSnap?.data,
    initialDataUpdatedAt: overviewSnap?.ts ?? 0,
  });
  const { data: catalogData } = useQuery({
    queryKey: ["events", "", "", "", "", "", "date_asc"],
    queryFn: () => api.listEvents({ sort: "date_asc", per_page: 50 }),
    initialData: eventsSnap?.data,
    initialDataUpdatedAt: eventsSnap?.ts ?? 0,
  });

  const allItems = catalogData?.items || [];
  const featuredItems = allItems.filter((ev) => ev.is_featured).slice(0, 6);
  const upcomingItems = allItems.slice(0, 6);
  const stats = overview?.stats || {};

  return (
    <div className="space-y-12 pb-8">
      <section
        className="relative overflow-hidden bg-cover bg-center text-white"
        style={{ backgroundImage: "url('/assets/campus-aerial.jpg')" }}
      >
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(115deg, rgba(23,43,69,0.92) 0%, rgba(23,74,128,0.82) 58%, rgba(232,117,85,0.65) 100%)",
          }}
        />
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 py-16 sm:py-20 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 border border-white/25 text-xs font-bold uppercase tracking-wider text-[#ffd3c7]">
              <Sparkles className="w-3.5 h-3.5" /> Vasireddy Venkatadri International Technological University
            </span>
            <h1 className="text-3xl sm:text-5xl font-extrabold leading-tight">
              One Campus. Every Event. One Platform.
            </h1>
            <p className="text-slate-100 text-base sm:text-lg max-w-2xl">
              Discover university-wide fests, department symposiums, hackathons, and cultural celebrations across VVITU Namburu—with free student participation and instant email &amp; site confirmation alerts.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                to="/events"
                className="px-5 py-3 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white font-semibold text-sm shadow-sm transition-colors"
              >
                Explore All Events
              </Link>
              <Link
                to="/departments"
                className="px-5 py-3 rounded-lg bg-white text-[#172B45] hover:bg-slate-100 font-semibold text-sm transition-colors"
              >
                Browse by Department
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 grid grid-cols-2 gap-3">
            {[
              { label: "Published Events", val: stats.total_events ?? "—" },
              { label: "Open Registrations", val: stats.open_events ?? "—" },
              { label: "Departments", val: stats.departments ?? "—" },
              { label: "SAC Councils", val: stats.sac_councils ?? 21 },
            ].map((s) => (
              <div key={s.label} className="bg-white/12 backdrop-blur border border-white/20 rounded-xl p-4">
                <div className="text-2xl sm:text-3xl font-extrabold text-white">{s.val}</div>
                <div className="text-xs text-slate-200 mt-1">{s.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 space-y-6">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-[#172B45]">Featured Campus Flagships</h2>
            <p className="text-sm text-slate-600">Major fests and inter-branch events open for free student registration.</p>
          </div>
          <Link to="/events" className="text-sm font-semibold text-[#E87555] hover:underline">
            View all &rarr;
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {featuredItems.map((ev) => (
            <EventCard key={ev.id} event={ev} />
          ))}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 space-y-6">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-[#172B45]">Upcoming Campus Events</h2>
            <p className="text-sm text-slate-600">Schedule across technical, cultural, and sports tracks.</p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {upcomingItems.map((ev) => (
            <EventCard key={ev.id} event={ev} />
          ))}
        </div>
      </section>
    </div>
  );
}

// Render VVITU history, industry CoE labs, governance highlights, and verified university achievements.
export function AboutPage() {
  const overviewSnap = getCachedSnap<PublicOverviewData>("overview");
  const { data: overview } = useQuery({
    queryKey: ["public-overview"],
    queryFn: api.publicOverview,
    initialData: overviewSnap?.data,
    initialDataUpdatedAt: overviewSnap?.ts ?? 0,
  });
  const about = (overview?.about || {}) as Record<string, string | number>;
  const achievements = (overview?.achievements || []) as {
    title: string;
    metric: string;
    category: string;
    summary: string;
    evidence_label: string;
    evidence_url: string;
  }[];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-10">
      <div
        className="relative rounded-2xl overflow-hidden text-white p-8 sm:p-12 bg-cover bg-center"
        style={{ backgroundImage: "url('/assets/campus-block.png')" }}
      >
        <div className="absolute inset-0 bg-gradient-to-r from-[#172B45]/94 via-[#174A80]/82 to-[#E87555]/55" />
        <div className="relative z-10 max-w-3xl space-y-3">
          <div className="text-xs font-bold uppercase tracking-wider text-[#ffd3c7]">About VVITU · Namburu</div>
          <h1 className="text-3xl font-extrabold">{about.university_name || "Vasireddy Venkatadri International Technological University"}</h1>
          <p className="text-slate-100 text-sm sm:text-base">
            Founded in <strong>{about.founded_year || 2007}</strong> by <strong>{about.founder || "Er. Vasireddy Vidya Sagar"}</strong>, VVITU evolved from an autonomous engineering institute (VVIT) into a full-fledged State Private University in Namburu, Andhra Pradesh Capital Region.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-3">
          <h2 className="text-lg font-bold text-[#172B45]">University Profile &amp; Campus</h2>
          <ul className="text-sm text-slate-700 space-y-2">
            <li><strong>Location:</strong> {about.location || "Namburu, Pedakakani Mandal, Guntur, AP"}</li>
            <li><strong>Region:</strong> {about.region_note || "Andhra Pradesh Capital Region between Guntur and Vijayawada."}</li>
            <li><strong>Accreditations:</strong> {about.accreditation_summary || "NAAC 'A' Grade (3.09 CGPA), NBA, ARIIA Band-A."}</li>
            <li><strong>Programs Offered:</strong> {about.programs || "B.Tech, M.Tech, MBA, and Ph.D. programs."}</li>
            <li><strong>Industry Centers:</strong> {about.industry_labs || "Siemens Centre of Excellence, Google CodeLabs, Dassault Systèmes."}</li>
          </ul>
        </div>

        <div className="grid grid-cols-1 gap-4">
          {[
            {
              icon: CalendarCheck,
              title: "Free Campus Event Participation",
              desc: "All VVITU technical fests, hackathons, workshops, and cultural programs are free for students, with instant site & email confirmation.",
            },
            {
              icon: Building2,
              title: "Department & Branch Event Tracking",
              desc: "Filter college-wide, department-specific, branch-specific, and inter-college events across all 10 VVITU engineering departments.",
            },
            {
              icon: ShieldCheck,
              title: "6-Role Campus Governance",
              desc: "Dedicated portals for Students, Organizers, Department & Faculty Coordinators, College Admins, and Super Admins.",
            },
          ].map((card) => (
            <div key={card.title} className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs flex items-start gap-3">
              <card.icon className="w-6 h-6 text-[#E87555] shrink-0 mt-0.5" />
              <div>
                <h3 className="font-bold text-sm text-[#172B45]">{card.title}</h3>
                <p className="text-xs text-slate-600 mt-0.5">{card.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <div>
          <h2 className="text-2xl font-bold text-[#172B45]">Institutional Achievements &amp; Accreditations</h2>
          <p className="text-sm text-slate-600">Verified recognitions and industry milestones of VVIT / VVITU with official references.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {achievements.map((ach) => (
            <div key={ach.title} className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between gap-3">
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-[#fdece7] text-[#D35F3F] text-xs font-bold">{ach.category}</span>
                  <span className="text-xs font-bold text-[#174A80]">{ach.metric}</span>
                </div>
                <h3 className="font-bold text-base text-[#172B45]">{ach.title}</h3>
                <p className="text-xs text-slate-600 leading-relaxed">{ach.summary}</p>
              </div>
              <a
                href={ach.evidence_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#174A80] hover:text-[#E87555]"
              >
                <ExternalLink className="w-3.5 h-3.5" /> Evidence: {ach.evidence_label}
              </a>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Render all 10 VVITU engineering departments with HOD names, chapters, flagship fests, and branch links.
export function DepartmentsPage() {
  const deptSnap = getCachedSnap<Department[]>("departments");
  const { data: departments = [] } = useQuery({
    queryKey: ["departments"],
    queryFn: () => api.listDepartments(),
    initialData: deptSnap?.data,
    initialDataUpdatedAt: deptSnap?.ts ?? 0,
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU Academic Departments &amp; HODs</h1>
        <p className="text-sm text-slate-600">All 10 engineering departments, Heads of Department, student chapters, and flagship technical fests.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {departments.map((d) => (
          <div key={d.id} className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="inline-block px-2.5 py-0.5 rounded-full bg-[#174A80] text-white text-xs font-bold mb-1.5">
                  {d.code}
                </span>
                <h2 className="text-lg font-bold text-[#172B45]">{d.name}</h2>
              </div>
              {d.flagship_fest && (
                <span className="px-2.5 py-1 rounded-lg bg-[#fdece7] text-[#D35F3F] text-xs font-bold shrink-0">
                  Tech Fest: {d.flagship_fest}
                </span>
              )}
            </div>
            <div className="text-xs text-slate-600 space-y-1">
              <div><strong>Head of Department (HOD):</strong> {d.hod_name || "Department Office"}</div>
              <div><strong>Student Chapter:</strong> {d.chapter_name || "Department Association"}</div>
              <div>
                <strong>Branches:</strong>{" "}
                {d.branches.map((b) => b.name).join(", ") || d.name}
              </div>
            </div>
            <Link
              to={`/events?department_id=${d.id}`}
              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#174A80] hover:text-[#E87555]"
            >
              <Building2 className="w-3.5 h-3.5" /> View {d.code} Events &rarr;
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}

// Render searchable directory of all 21 SAC councils and 9 technical student chapters.
export function ChaptersPage() {
  const overviewSnap = getCachedSnap<PublicOverviewData>("overview");
  const { data } = useQuery({
    queryKey: ["public-overview"],
    queryFn: api.publicOverview,
    initialData: overviewSnap?.data,
    initialDataUpdatedAt: overviewSnap?.ts ?? 0,
  });
  const [search, setSearch] = useState("");
  const [viewMode, setViewMode] = useState<"all" | "councils" | "chapters">("all");

  const councils = (data?.sac_councils || []) as {
    number: number;
    name: string;
    events: string[];
    focus: string;
    image_url: string;
  }[];
  const clubs = (data?.clubs || []) as {
    name: string;
    departments: string;
    flagship: string;
    focus: string;
    image_url?: string;
  }[];

  const q = search.trim().toLowerCase();
  const filteredCouncils = councils.filter(
    (c) =>
      !q ||
      c.name.toLowerCase().includes(q) ||
      c.focus.toLowerCase().includes(q) ||
      c.events.some((ev) => ev.toLowerCase().includes(q))
  );
  const filteredClubs = clubs.filter(
    (c) =>
      !q ||
      c.name.toLowerCase().includes(q) ||
      c.flagship.toLowerCase().includes(q) ||
      c.departments.toLowerCase().includes(q) ||
      c.focus.toLowerCase().includes(q)
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU SAC Councils &amp; Student Chapters</h1>
          <p className="text-sm text-slate-600">
            Explore all 21 Student Activity Council (SAC) councils and technical student chapters powering campus life.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search councils, fests, or events..."
            className="px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-sm w-64"
          />
          <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1 text-xs font-semibold">
            {(
              [
                { id: "all", label: "All" },
                { id: "councils", label: `SAC Councils (${councils.length})` },
                { id: "chapters", label: `Chapters (${clubs.length})` },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setViewMode(tab.id)}
                className={`px-3 py-1.5 rounded-md cursor-pointer transition-colors ${
                  viewMode === tab.id ? "bg-[#174A80] text-white" : "text-slate-600 hover:bg-[#F3F6FA]"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {viewMode !== "chapters" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-[#172B45]">Student Activity Council (21 SAC Councils)</h2>
            <span className="text-xs font-semibold text-slate-500">{filteredCouncils.length} shown</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredCouncils.map((council) => (
              <div key={council.name} className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs flex flex-col">
                <div className="h-44 bg-[#F3F6FA] overflow-hidden border-b border-slate-100 relative">
                  <img
                    src={council.image_url}
                    alt={council.name}
                    loading="lazy"
                    decoding="async"
                    className="w-full h-full object-cover"
                  />
                  <span className="absolute top-3 left-3 px-2.5 py-0.5 rounded-full bg-[#172B45]/90 text-white text-[11px] font-bold">
                    Council #{String(council.number).padStart(2, "0")}
                  </span>
                </div>
                <div className="p-5 space-y-3 flex-1 flex flex-col justify-between">
                  <div className="space-y-1.5">
                    <h3 className="text-lg font-bold text-[#172B45]">{council.name}</h3>
                    <p className="text-xs text-slate-600 leading-relaxed">{council.focus}</p>
                  </div>
                  <div className="pt-2 border-t border-slate-100 space-y-1.5">
                    <div className="text-[11px] font-bold uppercase tracking-wide text-[#174A80]">
                      VVITU Events
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {council.events.map((evName) => (
                        <Link
                          key={evName}
                          to={`/events?q=${encodeURIComponent(evName.split("–")[0].trim())}`}
                          className="px-2 py-0.5 rounded-md bg-[#fdece7] hover:bg-[#E87555] hover:text-white text-[#D35F3F] text-[11px] font-semibold transition-colors"
                        >
                          {evName}
                        </Link>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {viewMode !== "councils" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-[#172B45]">Department Chapters &amp; Innovation Bodies</h2>
            <span className="text-xs font-semibold text-slate-500">{filteredClubs.length} shown</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredClubs.map((c) => (
              <div key={c.name} className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs flex flex-col">
                {c.image_url && (
                  <div className="h-36 bg-[#F3F6FA] flex items-center justify-center p-3 border-b border-slate-100">
                    <img src={c.image_url} alt={c.name} loading="lazy" decoding="async" className="max-h-full max-w-full object-contain rounded" />
                  </div>
                )}
                <div className="p-5 space-y-2 flex-1">
                  <div className="text-xs font-bold text-[#E87555] uppercase">{c.departments}</div>
                  <h3 className="text-lg font-bold text-[#172B45]">{c.name}</h3>
                  <p className="text-sm text-slate-600">{c.focus}</p>
                  <div className="pt-2 text-xs font-semibold text-[#174A80]">
                    Flagship: {c.flagship}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// Render accredited milestones, past event winners, and department festival highlight cards.
export function ArchivePage() {
  const overviewSnap = getCachedSnap<PublicOverviewData>("overview");
  const gallerySnap = getCachedSnap<GalleryItem[]>("gallery");
  const { data: overview } = useQuery({
    queryKey: ["public-overview"],
    queryFn: api.publicOverview,
    initialData: overviewSnap?.data,
    initialDataUpdatedAt: overviewSnap?.ts ?? 0,
  });
  const { data: pastEvents } = useQuery({
    queryKey: ["events", "archive"],
    queryFn: () => api.listEvents({ archive: true, per_page: 24 }),
  });
  const { data: highlights = [] } = useQuery({
    queryKey: ["gallery"],
    queryFn: () => api.listGallery(),
    initialData: gallerySnap?.data,
    initialDataUpdatedAt: gallerySnap?.ts ?? 0,
  });

  const achievements = (overview?.achievements || []) as {
    title: string;
    metric: string;
    category: string;
    summary: string;
    evidence_label: string;
    evidence_url: string;
  }[];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-10">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU Achievements, Milestones &amp; Event Highlights</h1>
        <p className="text-sm text-slate-600">
          Accreditation milestones with official evidence, annual fest winners, and department fest showcases.
        </p>
      </div>

      <div className="space-y-4">
        <h2 className="text-xl font-bold text-[#172B45]">University Achievements &amp; Evidence</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {achievements.map((ach) => (
            <div key={ach.title} className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between gap-3">
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#174A80] text-white">{ach.category}</span>
                  <span className="text-xs font-bold text-[#E87555]">{ach.metric}</span>
                </div>
                <h3 className="font-bold text-base text-[#172B45]">{ach.title}</h3>
                <p className="text-xs text-slate-600">{ach.summary}</p>
              </div>
              <a
                href={ach.evidence_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#174A80] hover:text-[#E87555]"
              >
                <ExternalLink className="w-3.5 h-3.5" /> {ach.evidence_label}
              </a>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <h2 className="text-xl font-bold text-[#172B45]">Annual Event Highlights &amp; Winners</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {(pastEvents?.items || []).map((ev) => (
            <div key={ev.id} className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#174A80] text-white">
                  {ev.department_code}
                </span>
                <span className="text-xs text-slate-500">{ev.event_date}</span>
              </div>
              <h3 className="text-lg font-bold text-[#172B45]">{ev.title}</h3>
              <p className="text-sm text-slate-600">{ev.highlights || ev.description}</p>
              {ev.winners_summary && (
                <div className="p-3 rounded-lg bg-[#F3F6FA] text-xs text-[#172B45] flex items-start gap-2">
                  <Trophy className="w-4 h-4 text-[#E87555] shrink-0 mt-0.5" />
                  <span><strong>Winners &amp; Honors:</strong> {ev.winners_summary}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <h2 className="text-xl font-bold text-[#172B45]">Department Technical Fests &amp; Campus Highlights</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {highlights.map((g) => (
            <div key={g.id} className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
              <div className="h-44 bg-[#F3F6FA] flex items-center justify-center p-3">
                <img src={g.image_url} alt={g.title} loading="lazy" decoding="async" className="max-h-full max-w-full object-contain rounded" />
              </div>
              <div className="p-4 border-t border-slate-100">
                <div className="text-xs font-bold text-[#E87555]">{g.event_title}</div>
                <div className="font-semibold text-sm text-[#172B45] mt-0.5">{g.title}</div>
                {g.caption && <p className="text-xs text-slate-600 mt-1">{g.caption}</p>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Render campus office contact details and inquiry submission form.
export function ContactPage() {
  const [form, setForm] = useState({ name: "", email: "", message: "" });
  const [sent, setSent] = useState("");
  const [err, setErr] = useState("");

  // Submit a campus inquiry message to /api/contact and clear form inputs.
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setSent("");
    try {
      const res = await api.submitContact(form);
      setSent(res.message);
      setForm({ name: "", email: "", message: "" });
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Unable to send message.");
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-2 gap-8">
      <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h1 className="text-2xl font-extrabold text-[#172B45]">Contact VVITU EventHub</h1>
        <p className="text-sm text-slate-600">
          Reach out to the Student Activity Council, Department Event Coordinators, or Campus Admin Office.
        </p>
        <div className="space-y-3 text-sm text-slate-700 pt-2">
          <div className="flex items-center gap-2"><MapPin className="w-4 h-4 text-[#E87555]" /> Namburu, Pedakakani Mandal, Guntur – 522508</div>
          <div className="flex items-center gap-2"><Mail className="w-4 h-4 text-[#174A80]" /> events@vvitu.ac.in</div>
          <div className="flex items-center gap-2"><Phone className="w-4 h-4 text-[#174A80]" /> +91-863-2293336</div>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
        <h2 className="text-lg font-bold text-[#172B45]">Send a Campus Inquiry</h2>
        {sent && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{sent}</div>}
        {err && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{err}</div>}
        <label className="block text-xs font-semibold">
          Name
          <input
            type="text"
            required
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </label>
        <label className="block text-xs font-semibold">
          Email
          <input
            type="email"
            required
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </label>
        <label className="block text-xs font-semibold">
          Message
          <textarea
            rows={4}
            required
            value={form.message}
            onChange={(e) => setForm({ ...form, message: e.target.value })}
            className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </label>
        <button className="px-5 py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-sm font-semibold cursor-pointer">
          Submit Message
        </button>
      </form>
    </div>
  );
}
