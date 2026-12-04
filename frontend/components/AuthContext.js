// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { Busy } from "./PageLoader";
import { tx } from "../lib/t";
import { createContext, useContext, useEffect, useRef, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { api, getToken, clearToken, setToken } from "../lib/api";
import IdleGuard from "./IdleGuard";
import TwoFactorGate from "./TwoFactorGate";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const router = useRouter();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {  // a protected address (/dashboard and everything behind it) without a login: the page "Content niet beschikbaar" (with Inloggen, back to this address)
      const here = typeof window !== "undefined" ? window.location.pathname + window.location.search : "/dashboard";
      router.replace(`${here.startsWith("/dashboard") ? "/login" : "/geen-toegang"}?next=${encodeURIComponent(here)}`);  // the dashboard: first the login, then back to this address
      return;
    }
    // Only a refused login (401) logs the person out. A hiccup of the server (restart, slow answer, network) must not: that made people log in twice. Retry a few times first.
    let alive = true;
    let used = getToken();
    const load = (left) => api("/auth/me/")
      .then((u) => alive && (setUser(u), setLoading(false)))
      .catch((e) => {
        if (!alive) return;
        if (getToken() !== used) { used = getToken(); if (used) load(left); return; } // a new login was made meanwhile: leave it alone and ask again for that one
        if (e?.status === 401 || e?.status === 403) { clearToken(); router.replace("/login"); setLoading(false); }
        else if (left > 0) setTimeout(() => load(left - 1), 1500);
        else setLoading(false);
      });
    load(5);
    return () => { alive = false; };
  }, [router]);

  const logout = useCallback(async () => {
    try {
      await api("/auth/logout/", { method: "POST" });
    } catch {}
    clearToken();
    router.replace("/login");
  }, [router]);

  const replaceToken = (t) => setToken(t);

  // a profile that was loaded before a field existed (a page that stayed open over an update) is asked for once more: the new rights (superadmin+) show without logging in again
  const refreshed = useRef(false);
  useEffect(() => {
    if (!user || user.is_superadmin_plus !== undefined || refreshed.current) return;
    refreshed.current = true;
    api("/auth/me/").then(setUser).catch(() => {});
  }, [user]);

  if (loading || !user) return <Busy full />;
  return <AuthContext.Provider value={{ user, setUser, logout, replaceToken }}>{user.twofa?.setup_required ? <TwoFactorGate /> : children}<IdleGuard idle={user.idle} onLogout={logout} /></AuthContext.Provider>;
}
