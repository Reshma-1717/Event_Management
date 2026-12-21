import React, { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "../lib/api";
import type { RoleName, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  googleLogin: (credential: string) => Promise<User>;
  register: (payload: Record<string, unknown>) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  hasRole: (...roles: RoleName[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// Provide authentication state, JWT session lifecycle, and role helpers across the React tree.
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  // Validate the saved JWT with /api/auth/me and hydrate the active user profile.
  const refreshUser = async () => {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await api.me();
      setUser(profile);
    } catch {
      setToken("");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  // Sign in using registered email and password, store JWT, and update user state.
  const login = async (email: string, password: string) => {
    const res = await api.login({ email: email.trim(), password });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  // Sign in using a verified Google Identity Services credential token and store JWT.
  const googleLogin = async (credential: string) => {
    const res = await api.googleLogin(credential);
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  // Create a new user account, store JWT, and update user state.
  const register = async (payload: Record<string, unknown>) => {
    const res = await api.register(payload);
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  // Revoke local JWT session, notify backend audit log, and clear active user state.
  const logout = async () => {
    try {
      if (getToken()) await api.logout();
    } catch {
    }
    setToken("");
    setUser(null);
  };

  // Check whether the authenticated user holds one of the specified roles.
  const hasRole = (...roles: RoleName[]) => {
    if (!user) return false;
    return roles.includes(user.role);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, googleLogin, register, logout, refreshUser, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
}

// Custom hook to access AuthContext safely inside authenticated and public components.
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
