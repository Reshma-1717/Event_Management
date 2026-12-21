import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, CheckCircle2, KeyRound, Lock, Mail, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";
import type { RoleName, User } from "../types";

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (opts: { client_id: string; callback: (resp: { credential?: string }) => void }) => void;
          renderButton: (el: HTMLElement, opts: Record<string, unknown>) => void;
        };
      };
    };
  }
}

// Resolve the default landing route path based on the authenticated user's role.
function roleHome(role: RoleName): string {
  if (role === "super_admin" || role === "college_admin") return "/admin";
  if (role === "faculty_coordinator" || role === "dept_coordinator") return "/faculty";
  if (role === "student_organizer") return "/organizer";
  return "/dashboard";
}

// Render the branded VVITU campus split-layout wrapper shared by Login, Register, and Forgot Password pages.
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

// Render the Google Identity Services Sign-In button when GOOGLE_CLIENT_ID is configured on the server.
function GoogleSignInSection({
  onSuccess,
  onError,
}: {
  onSuccess: (user: User) => void;
  onError: (msg: string) => void;
}) {
  const { googleLogin } = useAuth();
  const btnContainerRef = useRef<HTMLDivElement | null>(null);
  const [gsiReady, setGsiReady] = useState(false);

  const { data: googleCfg, isLoading } = useQuery({
    queryKey: ["google-auth-config"],
    queryFn: () => api.googleConfig(),
  });

  // Load Google Identity Services script and render the official Sign in with Google button.
  useEffect(() => {
    if (!googleCfg?.enabled || !googleCfg.client_id) return;
    let cancelled = false;

    const initButton = () => {
      if (cancelled || !window.google?.accounts?.id || !btnContainerRef.current) return;
      window.google.accounts.id.initialize({
        client_id: googleCfg.client_id,
        callback: async (response: { credential?: string }) => {
          if (!response.credential) {
            onError("Google Sign-In did not return a credential.");
            return;
          }
          try {
            const signedInUser = await googleLogin(response.credential);
            onSuccess(signedInUser);
          } catch (err) {
            onError(err instanceof Error ? err.message : "Google Sign-In failed.");
          }
        },
      });
      btnContainerRef.current.innerHTML = "";
      window.google.accounts.id.renderButton(btnContainerRef.current, {
        theme: "outline",
        size: "large",
        text: "continue_with",
        shape: "rectangular",
        width: 380,
      });
      setGsiReady(true);
    };

    const existingScript = document.querySelector('script[src="https://accounts.google.com/gsi/client"]');
    if (window.google?.accounts?.id) {
      initButton();
    } else if (existingScript) {
      existingScript.addEventListener("load", initButton);
    } else {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.async = true;
      script.defer = true;
      script.onload = initButton;
      document.head.appendChild(script);
    }

    return () => {
      cancelled = true;
    };
  }, [googleCfg?.enabled, googleCfg?.client_id]);

  if (isLoading) {
    return <div className="py-2 text-center text-xs text-slate-500">Checking Google Sign-In...</div>;
  }

  if (!googleCfg?.enabled) {
    return (
      <div className="p-3 rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-600 flex items-start gap-2.5">
        <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-white border border-slate-300 font-bold text-[#174A80] shrink-0">
          G
        </span>
        <div>
          <div className="font-semibold text-[#172B45]">Google Sign-In Ready</div>
          <div>Set <code>GOOGLE_CLIENT_ID</code> in Render Environment Variables to activate one-tap Google login.</div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div ref={btnContainerRef} className="flex justify-center min-h-[44px]" />
      {!gsiReady && <div className="text-center text-xs text-slate-400">Loading Google Sign-In...</div>}
    </div>
  );
}

// Render the Sign In page supporting Google Sign-In and registered email/password login.
export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Submit registered email and password credentials to /api/auth/login.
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

  return (
    <AuthCampusShell>
      <div className="bg-white/95 backdrop-blur rounded-2xl p-6 sm:p-8 shadow-2xl border border-white/60">
        <div className="flex items-center justify-between mb-5 border-b border-slate-200 pb-4">
          <div>
            <h2 className="text-xl font-bold text-[#172B45]">Sign In to VVITU EventHub</h2>
            <p className="text-xs text-slate-500">Sign in with Google or your registered VVITU credentials</p>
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

        <div className="mb-5">
          <GoogleSignInSection
            onSuccess={(signedUser) => navigate(roleHome(signedUser.role))}
            onError={(msg) => setError(msg)}
          />
        </div>

        <div className="relative flex py-2 items-center mb-4">
          <div className="flex-grow border-t border-slate-200" />
          <span className="flex-shrink mx-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            or sign in with email
          </span>
          <div className="flex-grow border-t border-slate-200" />
        </div>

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
      </div>
    </AuthCampusShell>
  );
}

// Render the student/organizer account registration page with Google Sign-In and department selection.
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

  // Submit registration details to /api/auth/register and redirect to the role dashboard.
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

        <div className="mb-4">
          <GoogleSignInSection
            onSuccess={(signedUser) => navigate(roleHome(signedUser.role))}
            onError={(msg) => setError(msg)}
          />
        </div>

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

// Render the complete 2-step Forgot Password & Reset Password workflow with email/token verification and confirmation.
export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [devToken, setDevToken] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [requestBusy, setRequestBusy] = useState(false);
  const [resetBusy, setResetBusy] = useState(false);
  const [resetComplete, setResetComplete] = useState(false);

  // Request a 30-minute password reset token from /api/auth/forgot-password.
  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setResetComplete(false);
    setRequestBusy(true);
    try {
      const res = await api.forgotPassword(email);
      setMessage(res.message);
      if (res.dev_reset_token) {
        setDevToken(res.dev_reset_token);
        setToken(res.dev_reset_token);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to request reset.");
    } finally {
      setRequestBusy(false);
    }
  };

  // Validate matching new passwords and complete password update via /api/auth/reset-password.
  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    if (newPassword !== confirmPassword) {
      setError("New password and confirm password do not match.");
      return;
    }
    setResetBusy(true);
    try {
      const res = await api.resetPassword({ token, new_password: newPassword });
      setMessage(res.message);
      setResetComplete(true);
      setNewPassword("");
      setConfirmPassword("");
      setToken("");
      setDevToken("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    } finally {
      setResetBusy(false);
    }
  };

  return (
    <AuthCampusShell>
      <div className="bg-white/95 rounded-2xl p-6 sm:p-8 shadow-2xl space-y-5">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-[#E87555]" />
            <h2 className="text-lg font-bold text-[#172B45]">Forgot &amp; Reset Password</h2>
          </div>
          <Link to="/login" className="text-xs font-semibold text-[#174A80] hover:underline">
            Back to Sign In
          </Link>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {message && (
          <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-sm flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}
        {devToken && (
          <div className="p-3 rounded-lg bg-blue-50 border border-blue-200 text-[#174A80] text-xs break-all">
            <strong>Reset Token (valid 30 mins):</strong> {devToken}
          </div>
        )}

        {resetComplete ? (
          <div className="pt-2 space-y-3">
            <Link
              to="/login"
              className="w-full inline-flex items-center justify-center py-2.5 rounded-lg bg-[#174A80] hover:bg-[#172B45] text-white text-sm font-semibold transition-colors"
            >
              Sign In with New Password
            </Link>
          </div>
        ) : (
          <>
            <form onSubmit={handleRequest} className="space-y-3">
              <label className="block text-xs font-semibold text-[#172B45]">
                1. Request Reset Token (Enter Registered Email)
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@vvitu.ac.in"
                  className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </label>
              <button
                type="submit"
                disabled={requestBusy}
                className="px-4 py-2 rounded-lg bg-[#174A80] hover:bg-[#172B45] text-white text-xs font-semibold disabled:opacity-60 cursor-pointer"
              >
                {requestBusy ? "Sending Reset Token..." : "Send Reset Token"}
              </button>
            </form>

            <form onSubmit={handleReset} className="space-y-3 pt-4 border-t border-slate-200">
              <label className="block text-xs font-semibold text-[#172B45]">
                2. Verification Reset Token
                <input
                  type="text"
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder="Paste reset token"
                  className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="block text-xs font-semibold text-[#172B45]">
                  New Password (min 6 chars)
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </label>
                <label className="block text-xs font-semibold text-[#172B45]">
                  Confirm New Password
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="mt-1 w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                  />
                </label>
              </div>
              <button
                type="submit"
                disabled={resetBusy}
                className="px-4 py-2 rounded-lg bg-[#E87555] hover:bg-[#D35F3F] text-white text-xs font-semibold disabled:opacity-60 cursor-pointer"
              >
                {resetBusy ? "Updating Password..." : "Set New Password"}
              </button>
            </form>
          </>
        )}
      </div>
    </AuthCampusShell>
  );
}
