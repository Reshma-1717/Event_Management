import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, KeyRound, Lock, Mail, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { RoleName } from "../types";

const DEMO_ACCOUNTS: { label: string; email: string; password: string; role: RoleName }[] = [
  { label: "Student", email: "student@vvitu.ac.in", password: "Student@123", role: "student" },
  { label: "Organizer", email: "organizer@vvitu.ac.in", password: "Organizer@123", role: "student_organizer" },
  { label: "Dept Coord", email: "deptcoord@vvitu.ac.in", password: "DeptCoord@123", role: "dept_coordinator" },
  { label: "Faculty", email: "faculty@vvitu.ac.in", password: "Faculty@123", role: "faculty_coordinator" },
  { label: "Admin", email: "admin@vvitu.ac.in", password: "Admin@123", role: "college_admin" },
  { label: "Super Admin", email: "superadmin@vvitu.ac.in", password: "SuperAdmin@123", role: "super_admin" },
];

function roleHome(role: RoleName): string {
  if (role === "super_admin" || role === "college_admin") return "/admin";
  if (role === "faculty_coordinator" || role === "dept_coordinator") return "/faculty";
  if (role === "student_organizer") return "/organizer";
  return "/dashboard";
}

function AuthCampusShell({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="min-h-screen relative flex items-center py-10 px-4 bg-cover bg-center"
      style={{ backgroundImage: "url('/assets/campus-front.jpg')" }}
    >
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(120deg, rgba(23,43,69,0.88) 0%, rgba(23,74,128,0.72) 55%, rgba(232,117,85,0.45) 100%)",
        }}
      />
      <div className="relative z-10 max-w-6xl mx-auto w-full grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-6 text-white space-y-4">
          <div className="inline-block bg-white px-4 py-3 rounded-2xl shadow-lg">
            <img src="/assets/vvit-logo.png" alt="VVITU Logo" className="h-16 w-auto object-contain" />
          </div>
          <div className="text-xs font-bold uppercase tracking-widest text-[#ffd3c7]">
            Vasireddy Venkatadri International Technological University · Namburu
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold leading-tight">
            VVITU EVENTHUB
          </h1>
          <p className="text-slate-100 text-base max-w-xl">
            One Campus. Every Event. One Platform. Manage college-wide festivals, branch-wise technical symposia, team hackathons, and instant email &amp; site notifications.
          </p>
          <div className="pt-2">
            <Link
              to="/"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-white/15 hover:bg-white/25 border border-white/30 text-sm font-semibold text-white transition-colors"
            >
              <ArrowLeft className="w-4 h-4" /> Explore Public Campus Portal
            </Link>
          </div>
        </div>
        <div className="lg:col-span-6">{children}</div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user = await login(email, password);
      navigate(roleHome(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  };

  const quickLogin = async (acc: (typeof DEMO_ACCOUNTS)[number]) => {
    setEmail(acc.email);
    setPassword(acc.password);
    setError("");
    setBusy(true);
    try {
      const user = await login(acc.email, acc.password);
      navigate(roleHome(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCampusShell>
      <div className="bg-white/95 backdrop-blur rounded-2xl p-6 sm:p-8 shadow-2xl border border-white/60">
        <div className="flex items-center justify-between mb-6 border-b border-slate-200 pb-4">
          <div>
            <h2 className="text-xl font-bold text-[#172B45]">Sign In to VVITU EventHub</h2>
            <p className="text-xs text-slate-500">Access your campus dashboard and passes</p>
          </div>
          <Link to="/register" className="text-xs font-semibold text-[#174A80] hover:underline">
            Create Account
          </Link>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-[#172B45] mb-1">University Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@vvitu.ac.in"
                className="w-full pl-9 pr-3 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#174A80]"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-semibold text-[#172B45]">Password</label>
              <Link to="/forgot-password" className="text-xs font-semibold text-[#E87555] hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="w-full pl-9 pr-3 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#174A80]"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white font-semibold text-sm transition-colors disabled:opacity-60 cursor-pointer"
          >
            {busy ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200">
          <div className="text-xs font-semibold text-slate-500 mb-2.5">One-Click Role Demo Sign In:</div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                disabled={busy}
                onClick={() => quickLogin(acc)}
                className="px-2.5 py-2 rounded-lg border border-slate-200 bg-[#F3F6FA] hover:border-[#E87555] hover:bg-[#fdece7] text-xs font-semibold text-[#172B45] transition-colors cursor-pointer"
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </AuthCampusShell>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const { data: departments = [] } = useQuery({ queryKey: ["departments"], queryFn: () => api.listDepartments() });

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student",
    department_id: "",
    branch_id: "",
    academic_year: "3rd Year",
    section: "A",
    student_id: "",
    phone: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const selectedDept = departments.find((d) => String(d.id) === form.department_id);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user = await register({
        ...form,
        department_id: form.department_id ? Number(form.department_id) : null,
        branch_id: form.branch_id ? Number(form.branch_id) : null,
      });
      navigate(roleHome(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCampusShell>
      <div className="bg-white/95 backdrop-blur rounded-2xl p-6 sm:p-8 shadow-2xl border border-white/60">
        <div className="flex items-center justify-between mb-5 border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <UserPlus className="w-5 h-5 text-[#E87555]" />
            <h2 className="text-xl font-bold text-[#172B45]">Create Campus Account</h2>
          </div>
          <Link to="/login" className="text-xs font-semibold text-[#174A80] hover:underline">
            Already registered? Sign In
          </Link>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-xs font-semibold">
              Full Name
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
            <label className="block text-xs font-semibold">
              University Email
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="name@vvitu.ac.in"
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-xs font-semibold">
              Department
              <select
                value={form.department_id}
                onChange={(e) => setForm({ ...form, department_id: e.target.value, branch_id: "" })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
              >
                <option value="">Select Department</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} — {d.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-xs font-semibold">
              Branch
              <select
                value={form.branch_id}
                onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
              >
                <option value="">Select Branch</option>
                {(selectedDept?.branches || []).map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <label className="block text-xs font-semibold">
              Academic Year
              <select
                value={form.academic_year}
                onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
              >
                <option>1st Year</option>
                <option>2nd Year</option>
                <option>3rd Year</option>
                <option>4th Year</option>
              </select>
            </label>
            <label className="block text-xs font-semibold">
              Section
              <input
                type="text"
                value={form.section}
                onChange={(e) => setForm({ ...form, section: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
            <label className="block text-xs font-semibold">
              Student ID
              <input
                type="text"
                value={form.student_id}
                onChange={(e) => setForm({ ...form, student_id: e.target.value })}
                placeholder="24BQ1A0501"
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-xs font-semibold">
              Account Role
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm bg-white"
              >
                <option value="student">Student / Participant</option>
                <option value="student_organizer">Student Organizer</option>
              </select>
            </label>
            <label className="block text-xs font-semibold">
              Password
              <input
                type="password"
                required
                minLength={6}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </label>
          </div>

          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white font-semibold text-sm cursor-pointer"
          >
            {busy ? "Creating account..." : "Create Account"}
          </button>
        </form>
      </div>
    </AuthCampusShell>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [devToken, setDevToken] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      const res = await api.forgotPassword(email);
      setMessage(res.message);
      if (res.dev_reset_token) {
        setDevToken(res.dev_reset_token);
        setToken(res.dev_reset_token);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to request reset.");
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      const res = await api.resetPassword({ token, new_password: newPassword });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    }
  };

  return (
    <AuthCampusShell>
      <div className="bg-white/95 rounded-2xl p-6 sm:p-8 shadow-2xl space-y-6">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-[#E87555]" />
            <h2 className="text-lg font-bold text-[#172B45]">Forgot &amp; Reset Password</h2>
          </div>
          <Link to="/login" className="text-xs font-semibold text-[#174A80] hover:underline">
            Back to Sign In
          </Link>
        </div>

        {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}
        {message && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{message}</div>}
        {devToken && (
          <div className="p-3 rounded-lg bg-blue-50 text-[#174A80] text-xs break-all">
            <strong>Local Dev Reset Token:</strong> {devToken}
          </div>
        )}

        <form onSubmit={handleRequest} className="space-y-3">
          <label className="block text-xs font-semibold">
            1. Request Reset Token (Enter Registered Email)
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
          <button className="px-4 py-2 rounded-lg bg-[#174A80] text-white text-xs font-semibold cursor-pointer">
            Generate Reset Token
          </button>
        </form>

        <form onSubmit={handleReset} className="space-y-3 pt-4 border-t border-slate-200">
          <label className="block text-xs font-semibold">
            2. Reset Token
            <input
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
          <label className="block text-xs font-semibold">
            New Password
            <input
              type="password"
              required
              minLength={6}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </label>
          <button className="px-4 py-2 rounded-lg bg-[#E87555] text-white text-xs font-semibold cursor-pointer">
            Set New Password
          </button>
        </form>
      </div>
    </AuthCampusShell>
  );
}
