// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api, errorText } from "../lib/api";
import { tx } from "../lib/t";
import { IconCheck, IconPalette, IconEdit, IconX } from "./Icons";
import ThemePackEdit from "./ThemePackEdit";

// A small picture of a theme: its page colour, a card with a heading in its heading font, a line of text and a button in the main colour.
export function ThemeSwatch({ pack, height = 92 }) {
  const c = pack?.colors || {};
  const [fh, fb] = pack?.fonts || [];
  return (
    <div aria-hidden="true" style={{ height, borderRadius: 10, background: c.light_bg || "var(--page)", padding: 10, display: "grid", alignContent: "center", border: "1px solid var(--line, rgba(0,0,0,.12))", overflow: "hidden" }}>
      <div style={{ background: c.light_card || "var(--card)", borderRadius: 8, padding: "8px 10px", display: "grid", gap: 5, boxShadow: "0 2px 8px rgba(0,0,0,.08)" }}>
        <span style={{ fontFamily: fh || "inherit", fontWeight: 700, fontSize: 14, color: c.light_text || "var(--text)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>Aa {pack?.name || ""}</span>
        <span style={{ display: "flex", gap: 6, alignItems: "center" }}>
          <span style={{ flex: 1, height: 5, borderRadius: 3, background: c.light_text || "var(--text)", opacity: .25, fontFamily: fb }} />
          <span style={{ width: 34, height: 12, borderRadius: 6, background: c.primary || "var(--blue)" }} />
          <span style={{ width: 12, height: 12, borderRadius: 6, background: c.secondary || c.primary || "var(--blue)" }} />
        </span>
      </div>
    </div>
  );
}

// The theme of one page (Page -> Page set-up): a card with the chosen theme and a popup with all themes as small pictures. "Bewerken" on a built-in theme first makes
// an own copy (a theme package of this site: in the folder of the site and in the settings), chooses it for this page and opens it in the theme editor.
export default function PageThemePicker({ value, onChange, compact = false }) {  // compact: only the button (the Thema menu shows the theme and edits it itself)
  const [packs, setPacks] = useState(null);
  const [open, setOpen] = useState(false);
  const [edit, setEdit] = useState(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const keep = (list) => (list || []).filter((x) => x.builtin || x.enabled);
  const [site, setSite] = useState(null);  // the theme of the website as a "pack" for the picture: Zoals de website shows like every other theme
  const load = () => api("/theme/packs/").then((d) => setPacks(keep(d.packs))).catch(() => setPacks([]));
  useEffect(() => {
    load();
    api("/theme/").then((t) => { const v = t.values || {}; setSite({ key: "", site: true, name: tx("Zoals de website"), fonts: [v.font_heading, v.font_body], colors: Object.fromEntries(["primary", "secondary", "light_bg", "light_card", "light_text"].map((k) => [k, v[k]])) }); }).catch(() => {});
  }, []);
  const cur = (packs || []).find((p) => p.key === value) || (!value ? site : null);

  async function editTheme(p) {
    setErr("");
    if (!p.site && !p.builtin) { setEdit(p.key); return; }
    setBusy(p.key || "site");
    try {  // a built-in theme (or the theme of the website) stays as it is: the changes go into an own copy
      const r = await api("/theme/packs/create/", { method: "POST", body: p.site ? { name: `${tx("Website")} (${tx("eigen")})`, from_current: true } : { name: `${p.name} (${tx("eigen")})`, copy_of: p.key } });
      setPacks(keep(r.packs));
      onChange(r.key);
      setEdit(r.key);
    } catch (x) { setErr(errorText(x)); }
    setBusy("");
  }
  const tile = (key, name, sub, pack) => {
    const on = (value || "") === key;
    return (
      <div key={key || "site"} role="button" tabIndex={0} aria-pressed={on} onClick={() => { onChange(key); setOpen(false); }} onKeyDown={(e) => { if (e.key === "Enter") { onChange(key); setOpen(false); } }}
        style={{ display: "grid", gap: ".5rem", padding: ".65rem", borderRadius: 12, cursor: "pointer", border: `2px solid ${on ? "var(--blue, #2f7de1)" : "var(--line, rgba(0,0,0,.12))"}`, background: on ? "color-mix(in srgb, var(--blue, #2f7de1) 8%, var(--card))" : "var(--card)" }}>
        {pack ? <ThemeSwatch pack={pack} /> : <div style={{ height: 92, borderRadius: 10, display: "grid", placeItems: "center", border: "1px dashed var(--line, rgba(0,0,0,.2))", color: "var(--muted)" }}><IconPalette /></div>}
        <div style={{ display: "flex", alignItems: "center", gap: ".5rem" }}>
          <span style={{ flex: 1, minWidth: 0 }}><strong style={{ display: "block", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{name}</strong><small className="muted">{sub}</small></span>
          {on && <IconCheck width={16} height={16} />}
          {pack && <button type="button" className="btn" style={{ padding: ".25rem .55rem" }} disabled={!!busy} title={pack.site || pack.builtin ? tx("Maak een eigen kopie van dit thema en pas die aan") : tx("Dit eigen thema aanpassen")}
            onClick={(e) => { e.stopPropagation(); editTheme(pack); }}><IconEdit width={14} height={14} /> {busy === (pack.key || "site") ? tx("Bezig…") : tx("Bewerken")}</button>}
        </div>
      </div>
    );
  };
  const editing = edit && (packs || []).find((p) => p.key === edit);
  return (
    <div style={{ display: "grid", gap: ".5rem" }}>
      {compact ? <button type="button" className="btn primary" style={{ justifySelf: "start" }} onClick={() => { setErr(""); setOpen(true); }}><IconPalette width={14} height={14} /> {tx("Thema wijzigen")}</button> : <>
      <span>{tx("Thema van deze pagina")}</span>
      <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) auto", gap: ".6rem", alignItems: "center" }}>
        {cur ? <ThemeSwatch pack={cur} height={74} /> : <div style={{ height: 74, borderRadius: 10, display: "grid", placeItems: "center", border: "1px dashed var(--line, rgba(0,0,0,.2))", color: "var(--muted)", padding: ".5rem", textAlign: "center" }}><small>{tx("Zoals de website")}</small></div>}
        <div style={{ display: "grid", gap: ".4rem" }}>
          <button type="button" className="btn primary" onClick={() => { setErr(""); setOpen(true); }}><IconPalette width={14} height={14} /> {tx("Thema kiezen")}</button>
          {cur && <button type="button" className="btn" disabled={!!busy} onClick={() => editTheme(cur)}><IconEdit width={14} height={14} /> {busy ? tx("Bezig…") : tx("Bewerken")}</button>}
        </div>
      </div></>}
      {err && !open && <div className="alert">{err}</div>}
      {open && typeof document !== "undefined" && createPortal(
        <div className="overlay" onClick={() => setOpen(false)}>
          <div className="card modal picker" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 980, width: "min(980px, 100%)", display: "grid", gap: ".9rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: ".5rem" }}>
              <h2 style={{ margin: 0, flex: 1, display: "flex", alignItems: "center", gap: ".5rem" }}><IconPalette />{tx("Kies een thema voor deze pagina")}</h2>
              <button type="button" className="btn" aria-label={tx("Sluiten")} onClick={() => setOpen(false)}><IconX width={14} height={14} /></button>
            </div>
            <p className="muted" style={{ margin: 0 }}>{tx("Het thema bepaalt de kleuren, lettertypen en vormen van deze pagina, ook van de header en de footer. Bewerken van een standaard thema maakt eerst een eigen kopie; die wordt bij de website bewaard.")}</p>
            {err && <div className="alert">{err}</div>}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: ".8rem", maxHeight: "62vh", overflow: "auto", padding: 2 }}>
              {tile("", tx("Zoals de website"), tx("Het thema van de hele website"), site)}
              {packs === null ? <p className="muted">{tx("Bezig…")}</p> : packs.map((p) => tile(p.key, p.name, p.builtin ? tx("Standaard thema") : tx("Eigen thema"), p))}
            </div>
          </div>
        </div>, document.body)}
      {editing && typeof document !== "undefined" && createPortal(<ThemePackEdit pack={editing} onClose={() => { setEdit(null); load(); }} onChanged={(list) => setPacks(keep(list))} />, document.body)}
    </div>
  );
}
