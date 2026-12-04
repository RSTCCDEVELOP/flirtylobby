// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// The project list of the easy2edit creator: one list of all quotes and orders, with filters on text, status, stage, the people linked to the project
// (the logins of the reseller, the staff) and, for a superadmin+, the reseller. A project gets its people with "Koppelen" (switches per person).
import { useState } from "react";
import { createPortal } from "react-dom";
import { tx } from "../lib/t";
import { IconSearch, IconUsers, IconX } from "./Icons";

export const STATUSES = [
  ["active", "Actief"], ["quote", "Offertes"], ["open", "Openstaand"], ["running", "Lopend"], ["done", "Afgerond"], ["cancelled", "Ingetrokken"], ["all", "Alles"],
];
const isQuote = (o) => o.status === "quote";
const isOpen = (o) => o.status === "open" || o.status === "expired";
const TEST = {
  active: (o) => o.status !== "cancelled" && !o.completed_at,
  quote: isQuote,
  open: isOpen,
  running: (o) => !isQuote(o) && !isOpen(o) && o.status !== "cancelled" && !o.completed_at,
  done: (o) => !!o.completed_at,
  cancelled: (o) => o.status === "cancelled",
  all: () => true,
};

export const EMPTY_FILTER = { q: "", status: "active", stage: "", who: "", reseller: "" };

// The projects that pass the filter (who: "" everyone, "me", "none" nobody linked, or an e-mail address).
export function filterProjects(list, f, me) {
  const q = f.q.trim().toLowerCase();
  return list.filter((o) => {
    if (!(TEST[f.status] || TEST.all)(o)) return false;
    if (f.stage && o.stage !== f.stage) return false;
    if (f.reseller && o.reseller !== f.reseller) return false;
    const team = o.team || [];
    if (f.who === "me" ? !team.includes(me) : f.who === "none" ? team.length : f.who ? !team.includes(f.who) : false) return false;
    if (q && ![o.site_name, o.company_name, o.contact, o.contact_email, o.frontend_url, o.code, o.licence, o.reseller].some((x) => String(x || "").toLowerCase().includes(q))) return false;
    return true;
  });
}

export function countStatus(list, key) {
  return list.filter(TEST[key] || TEST.all).length;
}

// The filter bar above the list.
export function ProjectFilters({ f, onChange, orders, people, stages }) {
  const set = (k, v) => onChange({ ...f, [k]: v });
  const resellers = [...new Set(orders.map((o) => o.reseller).filter(Boolean))].sort();
  const changed = f.q || f.stage || f.who || f.reseller || f.status !== "active";
  return (
    <div style={{ display: "grid", gap: ".6rem", padding: ".8rem", borderRadius: 12, background: "color-mix(in srgb, var(--text) 4%, var(--card))" }}>
      <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>
        {STATUSES.map(([k, label]) => (
          <button key={k} type="button" className={`btn sm${f.status === k ? " primary" : ""}`} onClick={() => set("status", k)}>{tx(label)} ({countStatus(orders, k)})</button>
        ))}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: ".5rem", alignItems: "end" }}>
        <label style={{ margin: 0 }}>{tx("Zoeken")}
          <span style={{ position: "relative", display: "block" }}>
            <span style={{ position: "absolute", left: ".6rem", top: "50%", transform: "translateY(-50%)", display: "inline-flex", opacity: .6 }}><IconSearch width={15} height={15} /></span>
            <input value={f.q} onChange={(e) => set("q", e.target.value)} placeholder={tx("Naam, bedrijf, e-mail, adres of code")} style={{ paddingLeft: "2rem" }} />
          </span>
        </label>
        <label style={{ margin: 0 }}>{tx("Fase")}
          <select value={f.stage} onChange={(e) => set("stage", e.target.value)}>
            <option value="">{tx("Alle fases")}</option>
            {stages.map((x) => <option key={x.key} value={x.key}>{tx(x.label)}</option>)}
          </select>
        </label>
        <label style={{ margin: 0 }}>{tx("Gekoppeld aan")}
          <select value={f.who} onChange={(e) => set("who", e.target.value)}>
            <option value="">{tx("Iedereen")}</option>
            <option value="me">{tx("Mijn projecten")}</option>
            <option value="none">{tx("Niemand gekoppeld")}</option>
            {people.map((p) => <option key={p.email} value={p.email}>{p.name}{p.reseller ? ` (${p.reseller})` : ""}</option>)}
          </select>
        </label>
        {resellers.length > 1 && <label style={{ margin: 0 }}>{tx("Reseller")}
          <select value={f.reseller} onChange={(e) => set("reseller", e.target.value)}>
            <option value="">{tx("Alle resellers")}</option>
            {resellers.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </label>}
      </div>
      {changed && <div><button type="button" className="btn sm" onClick={() => onChange(EMPTY_FILTER)}><IconX width={13} height={13} /> {tx("Filters wissen")}</button></div>}
    </div>
  );
}

// The stage of a project: its name and a thin bar of how far it is.
export function StageProgress({ o, label }) {
  const st = o.stages || [];
  const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
  const pct = o.completed_at ? 100 : st.length > 1 ? Math.round((at / (st.length - 1)) * 100) : 0;
  return (
    <div style={{ display: "grid", gap: ".3rem", minWidth: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: ".5rem", fontSize: ".85rem" }}>
        <span style={{ fontWeight: 600 }}>{label}</span><small className="muted">{at + 1}/{st.length || 1}</small>
      </div>
      <div style={{ height: 6, borderRadius: 99, background: "color-mix(in srgb, var(--text) 10%, var(--card))", overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%", borderRadius: 99, background: o.completed_at ? "var(--green, #16a34a)" : "var(--blue)" }} />
      </div>
    </div>
  );
}

const initials = (n) => String(n || "?").split(/[\s@.]+/).filter(Boolean).slice(0, 2).map((x) => x[0]).join("").toUpperCase();

// The people linked to a project, as round initials (the name on hover), with a button to link people.
export function TeamLine({ o, people, onEdit }) {
  const names = (o.team || []).map((e) => people.find((p) => p.email === e)?.name || e);
  return (
    <div style={{ display: "flex", alignItems: "center", gap: ".5rem", minWidth: 0 }}>
      <div style={{ display: "flex" }}>
        {names.slice(0, 4).map((n, i) => (
          <span key={n} title={n} style={{ width: 30, height: 30, borderRadius: "50%", display: "grid", placeItems: "center", fontSize: ".72rem", fontWeight: 700, marginLeft: i ? -8 : 0,
            border: "2px solid var(--card)", color: "var(--text)", background: "color-mix(in srgb, var(--blue) 18%, var(--card))" }}>{initials(n)}</span>
        ))}
        {names.length > 4 && <span title={names.slice(4).join(", ")} style={{ width: 30, height: 30, borderRadius: "50%", display: "grid", placeItems: "center", fontSize: ".72rem", marginLeft: -8, border: "2px solid var(--card)", background: "color-mix(in srgb, var(--text) 10%, var(--card))" }}>+{names.length - 4}</span>}
      </div>
      <small className="muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", minWidth: 0 }}>{names.length === 1 ? names[0] : names.length ? tx("{0} mensen", names.length) : tx("Niemand gekoppeld")}</small>
      {onEdit && <button type="button" className="icon-btn" title={tx("Mensen koppelen")} aria-label={tx("Mensen koppelen")} onClick={onEdit}><IconUsers width={16} height={16} /></button>}
    </div>
  );
}

// Link people to a project: a switch per person of the team of the order.
export function TeamDialog({ o, people, busy, onSave, onClose }) {
  const [team, setTeam] = useState(o.team || []);
  const list = people.filter((p) => !p.reseller || p.reseller === o.reseller);
  if (typeof document === "undefined") return null;
  return createPortal(
    <div className="overlay" onClick={onClose} style={{ zIndex: 3000 }}>
      <div className="card modal" role="dialog" aria-label={tx("Mensen koppelen")} onClick={(e) => e.stopPropagation()} style={{ width: "min(480px, 94vw)", display: "grid", gap: ".8rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: ".6rem" }}>
          <strong style={{ flex: 1 }}>{tx("Mensen koppelen aan {0}", o.site_name || o.company_name)}</strong>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={tx("Sluiten")}><IconX /></button>
        </div>
        <div style={{ display: "grid", gap: ".4rem", maxHeight: "50vh", overflow: "auto", padding: ".6rem", borderRadius: 12, background: "color-mix(in srgb, var(--text) 4%, var(--card))" }}>
          {!list.length && <small className="muted">{tx("Deze reseller heeft nog geen logins.")}</small>}
          {list.map((p) => (
            <label key={p.email} className="check" style={{ display: "flex", alignItems: "center", gap: ".5rem", margin: 0 }}>
              <span className="switch"><input type="checkbox" checked={team.includes(p.email)} onChange={(e) => setTeam((t) => (e.target.checked ? [...t, p.email] : t.filter((x) => x !== p.email)))} /><span /></span>
              <span style={{ display: "grid" }}><strong style={{ fontSize: ".92rem" }}>{p.name}</strong><small className="muted">{p.email}{p.reseller ? ` · ${p.reseller}` : ` · ${tx("Team easy2edit")}`}</small></span>
            </label>
          ))}
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: ".5rem" }}>
          <button type="button" className="btn" onClick={onClose}>{tx("Annuleren")}</button>
          <button type="button" className="btn primary" disabled={busy} onClick={async () => { if (await onSave(team)) onClose(); }}>{tx("Opslaan")}</button>
        </div>
      </div>
    </div>,
    document.body,
  );
}
