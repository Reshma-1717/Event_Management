import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Building2, GraduationCap, ShieldCheck, UserCircle2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

export function HomePage() {
  const { user } = useAuth();
  const { data: overview } = useQuery({ queryKey: ["public-overview"], queryFn: api.publicOverview });

  return (
    <div className="space-y-10 pb-10">
      <section
        className="relative bg-cover bg-center text-white"
        style={{ backgroundImage: "url('/assets/campus-aerial.jpg')" }}
      >
        <div
          className="absolute inset-0"
          style={{
            background: "linear-gradient(120deg, rgba(23,43,69,0.9) 0%, rgba(23,74,128,0.78) 65%, rgba(232,117,85,0.45) 100%)",
          }}
        />
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 py-16 space-y-5">
          <div className="inline-flex items-center gap-2 bg-white/15 px-3 py-1 rounded-full text-xs font-semibold">
            VVITU Campus Portal
          </div>
          <h1 className="text-3xl sm:text-5xl font-extrabold max-w-2xl leading-tight">
            One Campus. Every Event. One Platform.
          </h1>
          <p className="text-slate-100 max-w-2xl text-base">
            Official event portal for Vasireddy Venkatadri International Technological University (VVITU), Namburu.
            Active foundation: student &amp; organizer authentication, profile mapping, and academic departments.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/events"
              className="px-5 py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-sm font-semibold transition-colors"
            >
              Explore Events
            </Link>
            <Link
              to="/departments"
              className="px-5 py-2.5 rounded-lg bg-[#174A80] hover:bg-[#113761] text-white text-sm font-semibold transition-colors"
            >
              View Departments
            </Link>
            {user ? (
              <Link
                to="/profile"
                className="px-5 py-2.5 rounded-lg bg-white text-[#172B45] text-sm font-semibold hover:bg-slate-100 transition-colors"
              >
                Open My Profile
              </Link>
            ) : (
              <Link
                to="/register"
                className="px-5 py-2.5 rounded-lg bg-white text-[#172B45] text-sm font-semibold hover:bg-slate-100 transition-colors"
              >
                Student Registration
              </Link>
            )}
          </div>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-2">
          <Building2 className="w-6 h-6 text-[#E87555]" />
          <div className="text-2xl font-extrabold text-[#172B45]">{overview?.stats.departments ?? 10}</div>
          <div className="text-sm font-semibold text-[#174A80]">Academic Departments</div>
          <p className="text-xs text-slate-600">CSE, AI &amp; ML, AI &amp; DS, IT, CIC, CSO, ECE, EEE, MECH, and CIVIL with HOD records.</p>
        </div>

        <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-2">
          <ShieldCheck className="w-6 h-6 text-[#174A80]" />
          <div className="text-2xl font-extrabold text-[#172B45]">Role-Based Auth</div>
          <div className="text-sm font-semibold text-[#174A80]">JWT Protected Sessions</div>
          <p className="text-xs text-slate-600">Sign up, sign in, password reset flow, and department/branch profile mapping.</p>
        </div>

        <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-2">
          <GraduationCap className="w-6 h-6 text-[#E87555]" />
          <div className="text-2xl font-extrabold text-[#172B45]">{overview?.stats.events ?? 0}</div>
          <div className="text-sm font-semibold text-[#174A80]">Live Campus Events</div>
          <p className="text-xs text-slate-600">
            {overview?.stats.categories ?? 12} categories, 5 participation scopes, and faculty approval workflows ({overview?.stats.students ?? 0} students onboarded).
          </p>
        </div>
      </section>
    </div>
  );
}

export function DepartmentsPage() {
  const { data: departments = [], isLoading } = useQuery({
    queryKey: ["departments"],
    queryFn: () => api.listDepartments(),
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172B45]">VVITU Academic Departments &amp; Branches</h1>
        <p className="text-sm text-slate-600">Official engineering departments, Heads of Department, student chapters, and flagship technical fests.</p>
      </div>

      {isLoading ? (
        <div className="bg-white rounded-2xl p-8 text-center text-slate-500">Loading departments...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {departments.map((dept) => (
            <div key={dept.id} className="bg-white rounded-2xl p-6 border border-slate-200 shadow-xs space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#174A80] text-white">{dept.code}</span>
                {dept.flagship_fest && (
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-[#fdece7] text-[#D35F3F]">
                    {dept.flagship_fest}
                  </span>
                )}
              </div>
              <h2 className="text-lg font-bold text-[#172B45]">{dept.name}</h2>
              <div className="text-xs text-slate-600 space-y-1">
                <div><strong>Head of Department:</strong> {dept.hod_name || "TBD"}</div>
                <div><strong>Student Chapter:</strong> {dept.chapter_name || "Department Association"}</div>
                <div><strong>Branches:</strong> {dept.branches.map((b) => b.name).join(", ")}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ProfilePage() {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10">
      <div className="bg-white rounded-2xl p-6 sm:p-8 border border-slate-200 shadow-xs space-y-5">
        <div className="flex items-center gap-3 border-b border-slate-200 pb-4">
          <UserCircle2 className="w-8 h-8 text-[#174A80]" />
          <div>
            <h1 className="text-xl font-bold text-[#172B45]">{user.full_name}</h1>
            <p className="text-xs text-slate-500">{user.email} · {user.role_label}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-3 rounded-xl bg-[#F3F6FA]">
            <div className="text-xs text-slate-500">Department</div>
            <div className="font-semibold text-[#172B45]">{user.department_name || "Not assigned"}</div>
          </div>
          <div className="p-3 rounded-xl bg-[#F3F6FA]">
            <div className="text-xs text-slate-500">Branch</div>
            <div className="font-semibold text-[#172B45]">{user.branch_name || "Not assigned"}</div>
          </div>
          <div className="p-3 rounded-xl bg-[#F3F6FA]">
            <div className="text-xs text-slate-500">Academic Year &amp; Section</div>
            <div className="font-semibold text-[#172B45]">{user.academic_year || "-"} · Sec {user.section || "-"}</div>
          </div>
          <div className="p-3 rounded-xl bg-[#F3F6FA]">
            <div className="text-xs text-slate-500">Student ID</div>
            <div className="font-semibold text-[#172B45]">{user.student_id || "-"}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
