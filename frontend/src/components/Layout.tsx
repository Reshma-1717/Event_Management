import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { LogOut, Menu, UserCheck, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = React.useState(false);

  const isFacultyOrAdmin = Boolean(
    user && ["super_admin", "college_admin", "faculty_coordinator", "dept_coordinator"].includes(user.role)
  );
  const isOrganizerOrUp = Boolean(user && (isFacultyOrAdmin || user.role === "student_organizer"));

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded-lg text-sm font-semibold transition-colors ${
      isActive ? "bg-[#174A80] text-white" : "text-[#172B45] hover:bg-[#F3F6FA]"
    }`;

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

          <nav className="hidden md:flex items-center gap-1">
            <NavLink to="/" end className={linkClass}>Home</NavLink>
            <NavLink to="/events" className={linkClass}>Events</NavLink>
            <NavLink to="/departments" className={linkClass}>Departments</NavLink>
            {isOrganizerOrUp && <NavLink to="/events/new" className={linkClass}>Propose Event</NavLink>}
            {isFacultyOrAdmin && <NavLink to="/approvals" className={linkClass}>Approvals</NavLink>}
            {user && <NavLink to="/profile" className={linkClass}>My Profile</NavLink>}
          </nav>

          <div className="flex items-center gap-2">
            {user ? (
              <>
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
              className="md:hidden p-2 rounded-lg border border-slate-200"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="md:hidden border-t border-slate-200 bg-white px-4 py-3 flex flex-col gap-1">
            <NavLink to="/" end className={linkClass} onClick={() => setMobileOpen(false)}>Home</NavLink>
            <NavLink to="/events" className={linkClass} onClick={() => setMobileOpen(false)}>Events</NavLink>
            <NavLink to="/departments" className={linkClass} onClick={() => setMobileOpen(false)}>Departments</NavLink>
            {isOrganizerOrUp && (
              <NavLink to="/events/new" className={linkClass} onClick={() => setMobileOpen(false)}>Propose Event</NavLink>
            )}
            {isFacultyOrAdmin && (
              <NavLink to="/approvals" className={linkClass} onClick={() => setMobileOpen(false)}>Approvals</NavLink>
            )}
            {user && <NavLink to="/profile" className={linkClass} onClick={() => setMobileOpen(false)}>My Profile</NavLink>}
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="bg-[#172B45] text-slate-200 mt-16 border-t-4 border-[#E87555]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="bg-white px-3 py-2 rounded-xl shrink-0">
              <img src="/assets/vvit-logo.png" alt="VVITU Logo" className="h-9 w-auto object-contain" />
            </div>
            <p className="text-sm text-slate-300">
              Vasireddy Venkatadri International Technological University (VVITU), Namburu, Guntur, Andhra Pradesh.
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs text-slate-300">
            <Link to="/events" className="hover:text-[#E87555]">Events</Link>
            <Link to="/departments" className="hover:text-[#E87555]">Departments</Link>
            <Link to="/login" className="hover:text-[#E87555]">Sign In</Link>
            <Link to="/register" className="hover:text-[#E87555]">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
