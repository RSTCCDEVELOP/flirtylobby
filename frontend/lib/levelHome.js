// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

import { api } from "./api";

// After logging in: on a new installation (or after a reset: the server has a new "epoch" that this browser has not seen yet) everybody goes to the dashboard of their own level:
// a superadmin to Super admin, an admin (edit rights somewhere) to Admin, everybody else to the dashboard. Otherwise the usual /dashboard.
// where the person was when they logged out (or were logged out): kept on the server per user
// pages that are not a place to come back to: the system pages (login, registration, no access, 404, blocked, maintenance ...)
export const NOT_A_PLACE = /^\/(login|registreren|wachtwoord|geen-toegang|logout|uitgelogd|geo-blocked|onderhoud|404|not-found|sandbox|build-id|easy2edit_version)(\/|$|\?|#)/;
async function lastPlace() {
  try {
    const p = (await api("/dashboard/prefs/"))?.prefs?.lastPlace;
    if (typeof p === "string" && /^\/($|\?|[^/\\])/.test(p) && !NOT_A_PLACE.test(p)) return p;  // (the start page "/" is a place too)
  } catch {}
  return null;
}

export async function homeAfterLogin() {
  try {  // came from a protected address (the login page got ?next=): back there (only an address on this site)
    const next = typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("next") || "" : "";
    if (/^\/(?![/\\])/.test(next) && !next.startsWith("/login")) return next;
  } catch {}
  try {
    const st = await api("/sandbox/status/");
    const epoch = String(st?.epoch || "");
    const seen = localStorage.getItem("ui-epoch");
    if (!epoch || seen === epoch) return (await lastPlace()) || "/dashboard";
    const me = await api("/auth/me/");
    const u = me?.user || me;
    if (u?.is_staff) return "/dashboard/superadmin";
    if (Object.values(u?.module_levels || {}).some((v) => v >= 2)) return "/dashboard/admin";
  } catch {}
  return "/dashboard";
}
