import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bell, LogOut, Menu, Shield, UserCheck, Users, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

// Render the shared VVITU header navbar, role-based portal links, notification bell, and campus footer.
export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout, hasRole } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = React.useState(false);

  const { data: notifData } = useQuery({
    queryKey: ["notifications"],
    queryFn: api.notifications,
    enabled: Boolean(user),
    refetchInterval: 30000,
  });

  const unread = notifData?.unread_count || 0;

  const isOrganizer = hasRole(
    "student_organizer",
    "dept_coordinator",
    "faculty_coordinator",
    "college_admin",
    "super_admin"
  );
  const isFaculty = hasRole("faculty_coordinator", "dept_coordinator", "college_admin", "super_admin");
  const isAdmin = hasRole("college_admin", "super_admin");

  // Compute active/inactive Tailwind class names for top navigation links.
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded-lg text-sm font-semibold transition-colors ${
      isActive ? "bg-[#174A80] text-white" : "text-[#172B45] hover:bg-[#F3F6FA]"
    }`;

  // Sign out of the current user session and navigate back to /login.
  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F3F6FA] text-[#172B45]">
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b-2 border-[#E87555]/25 shadow-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-18 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-3 shrink-0">
            <img
              src="/assets/vvit-logo.png"
              alt="VVITU Logo"
              className="h-11 w-auto object-contain"
            />
            <div className="leading-tight hidden sm:block">
              <div className="font-bold text-[#172B45] text-base tracking-tight">VVITU EVENTHUB</div>
              <div className="text-[11px] font-medium text-[#174A80]">One Campus. Every Event. One Platform.</div>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-1">
            <NavLink to="/" end className={linkClass}>Home</NavLink>
            <NavLink to="/events" className={linkClass}>Events</NavLink>
            <NavLink to="/departments" className={linkClass}>Departments</NavLink>
            <NavLink to="/chapters" className={linkClass}>SAC &amp; Chapters</NavLink>
            <NavLink to="/archive" className={linkClass}>Archive</NavLink>
            <NavLink to="/about" className={linkClass}>About</NavLink>
            {user && <NavLink to="/dashboard" className={linkClass}>Student Hub</NavLink>}
            {isOrganizer && <NavLink to="/organizer" className={linkClass}>Organizer</NavLink>}
            {isFaculty && <NavLink to="/faculty" className={linkClass}>Faculty</NavLink>}
            {isAdmin && <NavLink to="/admin" className={linkClass}>Admin</NavLink>}
          </nav>

          <div className="flex items-center gap-2">
            {user ? (
              <>
                <Link
                  to="/notifications"
                  className="relative p-2 rounded-lg text-[#174A80] hover:bg-[#F3F6FA]"
                  title="Notifications"
                >
                  <Bell className="w-5 h-5" />
                  {unread > 0 && (
                    <span className="absolute -top-0.5 -right-0.5 bg-[#E87555] text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full">
                      {unread}
                    </span>
                  )}
                </Link>
                <Link
                  to="/profile"
                  className="hidden sm:flex items-center gap-2 bg-[#F3F6FA] px-3 py-1.5 rounded-full border border-slate-200 text-xs font-semibold"
                >
                  <UserCheck className="w-3.5 h-3.5 text-[#174A80]" />
                  <span>{user.full_name}</span>
                  <span className="bg-[#E87555] text-white px-2 py-0.5 rounded-full text-[10px] uppercase">
                    {user.role.replace("_", " ")}
                  </span>
                </Link>
                <button
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 text-xs font-semibold text-[#172B45] hover:bg-slate-100 cursor-pointer"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Logout</span>
                </button>
              </>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="px-3.5 py-2 rounded-lg text-sm font-semibold text-[#174A80] hover:bg-[#F3F6FA]"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="px-4 py-2 rounded-lg text-sm font-semibold bg-[#E87555] text-white hover:bg-[#D35F3F] transition-colors"
                >
                  Register
                </Link>
              </div>
            )}
            <button
              className="lg:hidden p-2 rounded-lg border border-slate-200"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="lg:hidden border-t border-slate-200 bg-white px-4 py-3 flex flex-col gap-1">
            <NavLink to="/" end className={linkClass} onClick={() => setMobileOpen(false)}>Home</NavLink>
            <NavLink to="/events" className={linkClass} onClick={() => setMobileOpen(false)}>Events</NavLink>
            <NavLink to="/departments" className={linkClass} onClick={() => setMobileOpen(false)}>Departments</NavLink>
            <NavLink to="/chapters" className={linkClass} onClick={() => setMobileOpen(false)}>SAC Councils &amp; Chapters</NavLink>
            <NavLink to="/archive" className={linkClass} onClick={() => setMobileOpen(false)}>Previous Events</NavLink>
            <NavLink to="/about" className={linkClass} onClick={() => setMobileOpen(false)}>About VVITU</NavLink>
            <NavLink to="/contact" className={linkClass} onClick={() => setMobileOpen(false)}>Contact</NavLink>
            {user && <NavLink to="/dashboard" className={linkClass} onClick={() => setMobileOpen(false)}>Student Hub</NavLink>}
            {isOrganizer && <NavLink to="/organizer" className={linkClass} onClick={() => setMobileOpen(false)}>Organizer Dashboard</NavLink>}
            {isFaculty && <NavLink to="/faculty" className={linkClass} onClick={() => setMobileOpen(false)}>Faculty Dashboard</NavLink>}
            {isAdmin && <NavLink to="/admin" className={linkClass} onClick={() => setMobileOpen(false)}>Admin Console</NavLink>}
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="bg-[#172B45] text-slate-200 mt-16 border-t-4 border-[#E87555]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <div className="inline-block bg-white px-3 py-2 rounded-xl mb-3">
              <img src="/assets/vvit-logo.png" alt="VVITU Logo" className="h-10 w-auto object-contain" />
            </div>
            <p className="text-sm text-slate-300">
              Vasireddy Venkatadri International Technological University (VVITU), Namburu, Guntur, Andhra Pradesh.
            </p>
          </div>
          <div className="text-sm space-y-2">
            <div className="font-bold text-white uppercase tracking-wider text-xs">Explore Campus</div>
            <div className="grid grid-cols-2 gap-1.5">
              <Link to="/events" className="hover:text-[#E87555]">Event Discovery</Link>
              <Link to="/departments" className="hover:text-[#E87555]">Departments</Link>
              <Link to="/chapters" className="hover:text-[#E87555]">SAC Councils &amp; Chapters</Link>
              <Link to="/archive" className="hover:text-[#E87555]">Previous Events</Link>
              <Link to="/contact" className="hover:text-[#E87555]">Contact Campus</Link>
            </div>
          </div>
          <div className="text-sm space-y-2">
            <div className="font-bold text-white uppercase tracking-wider text-xs">Portals &amp; Governance</div>
            <div className="flex flex-wrap gap-2">
              <Link to="/dashboard" className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-white/10 hover:bg-white/20 text-xs">
                <Users className="w-3.5 h-3.5" /> Student Portal
              </Link>
              <Link to="/organizer" className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-white/10 hover:bg-white/20 text-xs">
                Organizer Studio
              </Link>
              <Link to="/admin" className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-white/10 hover:bg-white/20 text-xs">
                <Shield className="w-3.5 h-3.5" /> Admin &amp; Faculty
              </Link>
            </div>
            <p className="text-xs text-slate-400 pt-2">
              &copy; Vasireddy Venkatadri International Technological University (VVITU), Namburu.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
