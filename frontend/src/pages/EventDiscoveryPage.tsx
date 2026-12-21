import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { RotateCcw, Search } from "lucide-react";
import { EventCard } from "../components/EventCard";
import { api, getCachedSnap } from "../lib/api";
import type { Department, EventCategory, EventItem } from "../types";

type EventsCatalogData = { items: EventItem[]; total: number; page: number; pages: number };

// Render the public event discovery catalog with search, department, category, scope, and sort filters.
export function EventDiscoveryPage() {
  const [searchParams] = useSearchParams();
  const [q, setQ] = useState("");
  const [departmentId, setDepartmentId] = useState(searchParams.get("department_id") || "");
  const [categoryId, setCategoryId] = useState("");
  const [scope, setScope] = useState("");
  const [participationType, setParticipationType] = useState("");
  const [sort, setSort] = useState("date_asc");

  const isDefaultView = !q && !departmentId && !categoryId && !scope && !participationType && sort === "date_asc";
  const deptSnap = getCachedSnap<Department[]>("departments");
  const catSnap = getCachedSnap<EventCategory[]>("categories");
  const eventsSnap = isDefaultView ? getCachedSnap<EventsCatalogData>("events_default") : undefined;

  const { data: departments = [] } = useQuery({
    queryKey: ["departments"],
    queryFn: () => api.listDepartments(),
    initialData: deptSnap?.data,
    initialDataUpdatedAt: deptSnap?.ts ?? 0,
  });
  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: api.listCategories,
    initialData: catSnap?.data,
    initialDataUpdatedAt: catSnap?.ts ?? 0,
  });
  const { data, isLoading } = useQuery({
    queryKey: ["events", q, departmentId, categoryId, scope, participationType, sort],
    queryFn: () =>
      api.listEvents({
        q,
        department_id: departmentId,
        category_id: categoryId,
        scope,
        participation_type: participationType,
        sort,
        per_page: 50,
      }),
    initialData: eventsSnap?.data,
    initialDataUpdatedAt: eventsSnap?.ts ?? 0,
    placeholderData: keepPreviousData,
  });

  // Clear all active event discovery filters back to the default upcoming view.
  const resetFilters = () => {
    setQ("");
    setDepartmentId("");
    setCategoryId("");
    setScope("");
    setParticipationType("");
    setSort("date_asc");
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU Event Discovery</h1>
          <p className="text-sm text-slate-600">
            Filter campus-wide, department-specific, branch-specific, multi-department, and inter-college events. Free entry for all students.
          </p>
        </div>
        {(q || departmentId || categoryId || scope || participationType || sort !== "date_asc") && (
          <button
            onClick={resetFilters}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-[#174A80] hover:bg-slate-50 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset Filters
          </button>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="lg:col-span-2 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search SPARDHA, AIKYA, AMEYA, Prayukti, EXOUSIA..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-sm"
          />
        </div>
        <select
          value={departmentId}
          onChange={(e) => setDepartmentId(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.code} — {d.name}
            </option>
          ))}
        </select>
        <select
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          value={scope}
          onChange={(e) => setScope(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
        >
          <option value="">All Scopes</option>
          <option value="college_wide">College-Wide</option>
          <option value="department">Department-Specific</option>
          <option value="branch">Branch-Specific</option>
          <option value="multi_department">Multi-Department</option>
          <option value="inter_college">Inter-College</option>
        </select>
        <div className="flex gap-2">
          <select
            value={participationType}
            onChange={(e) => setParticipationType(e.target.value)}
            className="flex-1 px-2.5 py-2 rounded-lg border border-slate-300 text-sm bg-white"
          >
            <option value="">Solo / Team</option>
            <option value="individual">Solo (Individual)</option>
            <option value="team">Team Event</option>
          </select>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="flex-1 px-2.5 py-2 rounded-lg border border-slate-300 text-sm bg-white"
          >
            <option value="date_asc">Upcoming</option>
            <option value="trending">Trending</option>
            <option value="recent">Recent</option>
          </select>
        </div>
      </div>

      {isLoading && !data ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <div key={n} className="bg-white rounded-xl border border-slate-200 overflow-hidden animate-pulse h-80">
              <div className="h-38 bg-slate-200" />
              <div className="p-4 space-y-3">
                <div className="h-4 bg-slate-200 rounded w-3/4" />
                <div className="h-3 bg-slate-200 rounded w-full" />
                <div className="h-3 bg-slate-200 rounded w-2/3" />
              </div>
            </div>
          ))}
        </div>
      ) : data?.items.length ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {data.items.map((ev) => (
            <EventCard key={ev.id} event={ev} />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-dashed border-slate-300 p-10 text-center space-y-3">
          <div className="text-slate-600 text-sm">No events match your selected combination of filters.</div>
          <button
            onClick={resetFilters}
            className="px-4 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold cursor-pointer"
          >
            Show All VVITU Events
          </button>
        </div>
      )}
    </div>
  );
}
