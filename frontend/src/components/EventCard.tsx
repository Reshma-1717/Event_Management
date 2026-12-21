import { Calendar, MapPin, Users } from "lucide-react";
import { Link } from "react-router-dom";
import type { EventItem } from "../types";

const STATUS_BADGE: Record<string, string> = {
  registration_open: "bg-emerald-50 text-emerald-700 border-emerald-200",
  published: "bg-blue-50 text-[#174A80] border-blue-200",
  approved: "bg-sky-50 text-sky-700 border-sky-200",
  pending_approval: "bg-amber-50 text-amber-700 border-amber-200",
  completed: "bg-slate-100 text-slate-700 border-slate-200",
  cancelled: "bg-red-50 text-red-700 border-red-200",
  draft: "bg-slate-100 text-slate-600 border-slate-200",
};

// Render a campus event summary card with category badge, capacity progress bar, and details link.
export function EventCard({ event }: { event: EventItem }) {
  const pct = event.capacity ? Math.min(100, Math.round((event.seats_booked / event.capacity) * 100)) : 0;

  return (
    <article className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs hover:shadow-md transition-shadow flex flex-col">
      <div className="relative h-38 bg-[#172B45] overflow-hidden">
        <img
          src={event.banner_url || "/assets/campus-aerial.jpg"}
          alt={event.title}
          loading="lazy"
          decoding="async"
          className="w-full h-full object-cover opacity-80"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[#172B45]/90 via-[#172B45]/40 to-transparent" />
        <div className="absolute top-3 left-3 flex gap-1.5 flex-wrap">
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#E87555] text-white">
            {event.category_name}
          </span>
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-white/90 text-[#172B45]">
            {event.department_code}
          </span>
        </div>
        <div className="absolute bottom-2.5 left-3 right-3 text-white font-semibold text-xs truncate">
          {event.organizing_club}
        </div>
      </div>

      <div className="p-4 flex-1 flex flex-col gap-2.5">
        <div className="flex items-center justify-between gap-2">
          <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${STATUS_BADGE[event.status] || STATUS_BADGE.draft}`}>
            {event.status.replace("_", " ")}
          </span>
          <span className="text-[11px] font-semibold uppercase tracking-wide text-[#174A80]">
            {event.participation_type === "team" ? `Team (${event.team_min_size}-${event.team_max_size})` : "Solo"}
          </span>
        </div>

        <h3 className="font-bold text-base text-[#172B45] leading-snug line-clamp-2">{event.title}</h3>
        <p className="text-xs text-slate-600 line-clamp-2">{event.description}</p>

        <div className="text-xs text-slate-600 space-y-1 mt-auto pt-1">
          <div className="flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5 text-[#E87555] shrink-0" />
            <span>{event.event_date} · {event.start_time}–{event.end_time}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-[#174A80] shrink-0" />
            <span className="truncate">{event.venue}</span>
          </div>
          <div className="flex items-center justify-between text-[11px] pt-1">
            <span className="inline-flex items-center gap-1">
              <Users className="w-3.5 h-3.5 text-slate-500" />
              {event.seats_remaining} / {event.capacity} seats left
            </span>
            <span>{pct}% full</span>
          </div>
          <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
            <div className="h-full bg-[#174A80] rounded-full" style={{ width: `${pct}%` }} />
          </div>
        </div>
      </div>

      <div className="px-4 py-3 bg-[#F3F6FA]/70 border-t border-slate-200 flex items-center justify-between">
        <span className="font-bold text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
          Free Participation
        </span>
        <Link
          to={`/events/${event.id}`}
          className="px-3.5 py-1.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-xs font-semibold transition-colors"
        >
          View &amp; Register
        </Link>
      </div>
    </article>
  );
}
