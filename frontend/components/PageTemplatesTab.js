// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { tx } from "../lib/t";
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, downloadFile, errorText } from "../lib/api";
import { confirmDialog, promptDialog } from "../lib/dialog";
import { IconX } from "./Icons";

const nameOf = (p, lang) => p.title?.[lang] || Object.values(p.title || {}).find(Boolean) || p.key;

// Pop-up: choose the pages (select all or none) and apply. `onApply(ids)` does the work.
function PagePicker({ title, text, pages, lang, onApply, onClose }) {
  const [sel, setSel] = useState(new Set());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const toggle = (id) => setSel((s) => { const n = new Set(s); n.has(id) ? n.delete(id) : n.add(id); return n; });
  async function go() {
    setBusy(true); setErr("");
    try { await onApply([...sel]); onClose(); } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  return createPortal(
    <div className="overlay" style={{ zIndex: 3100 }} role="dialog" aria-modal="true" aria-label={title} onClick={() => !busy && onClose()}>
      <div className="card modal form pgs" onClick={(e) => e.stopPropagation()} data-easy2edit-tag="ui-page-picker">
        <div className="row between"><h2 style={{ margin: 0 }}>{title}</h2><button type="button" className="btn sm" onClick={onClose} aria-label={tx("Sluiten")}><IconX /></button></div>
        <p className="muted" style={{ margin: 0 }}>{text}</p>
        <div className="row" style={{ gap: ".5rem" }}>
          <button type="button" className="btn sm" onClick={() => setSel(new Set(pages.map((p) => p.id)))}>{tx("Alles selecteren")}</button>
          <button type="button" className="btn sm" onClick={() => setSel(new Set())}>{tx("Niets selecteren")}</button>
          <span className="muted" style={{ marginLeft: "auto" }}>{sel.size} / {pages.length}</span>
        </div>
        <div className="pgs-card" style={{ maxHeight: "50vh", overflow: "auto" }}>
          {pages.length === 0 && <span className="muted">{tx("Geen andere pagina's.")}</span>}
          {pages.map((p) => (
            <label key={p.id} className="en-row" style={{ cursor: "pointer" }}>
              <span className="en-text"><strong>{nameOf(p, lang)}</strong><small className="muted">{p.path || p.key}</small></span>
              <span className="switch"><input type="checkbox" checked={sel.has(p.id)} onChange={() => toggle(p.id)} /><span /></span>
            </label>
          ))}
        </div>
        {err && <div className="alert">{err}</div>}
        <div className="row" style={{ justifyContent: "flex-end", gap: ".5rem" }}>
          <button type="button" className="btn" disabled={busy} onClick={onClose}>{tx("Annuleren")}</button>
          <button type="button" className="btn primary" disabled={busy || !sel.size} onClick={go}>{tx("Toepassen")}</button>
        </div>
      </div>
    </div>, document.body);
}

// Tab "Templates" of the page settings: pass the settings of this page on to other pages, and save / load / export / import design templates.
export default function PageTemplatesTab({ page, lang, getSettings, onLoaded }) {
  const [pages, setPages] = useState([]);
  const [list, setList] = useState([]);
  const [name, setName] = useState(nameOf(page, lang));
  const [pick, setPick] = useState(null); // {kind: "settings"} | {kind: "template", t}
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const file = useRef(null);
  const reload = () => api("/pages/templates/").then(setList).catch((e) => setErr(errorText(e)));
  useEffect(() => {
    reload();
    api("/pages/").then((r) => setPages((Array.isArray(r) ? r : r.results || []).filter((p) => p.scope !== "private" && (p.kind === "content" || p.kind === "system")))).catch(() => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const done = (m) => { setMsg(m); setErr(""); };

  async function applySettings(ids) {
    const r = await api(`/pages/${page.id}/apply-settings/`, { method: "POST", body: { pages: ids, ...(getSettings ? { settings: getSettings() } : {}) } });
    done(tx("De pagina-instellingen zijn doorgevoerd naar {n} pagina's.").replace("{n}", r.count));
  }
  async function applyTemplate(t, ids) {
    const r = await api(`/pages/templates/${t.id}/apply/`, { method: "POST", body: { pages: ids } });
    const me = r.pages.find((p) => p.id === page.id);
    if (me) onLoaded?.(me);
    done(tx("De template \"{name}\" is toegepast op {n} pagina's.").replace("{name}", t.name).replace("{n}", r.count));
  }
  async function save() {
    setErr("");
    try { await api("/pages/templates/", { method: "POST", body: { page: page.id, name: name.trim(), ...(getSettings ? { settings: getSettings() } : {}) } }); done(tx("De template is opgeslagen.")); reload(); } catch (e) { setErr(errorText(e)); }
  }
  async function rename(t) {
    const n = await promptDialog(tx("Naam van de template"), t.name);
    if (!n || !n.trim()) return;
    try { await api(`/pages/templates/${t.id}/`, { method: "PATCH", body: { name: n.trim() } }); reload(); } catch (e) { setErr(errorText(e)); }
  }
  async function remove(t) {
    if (!(await confirmDialog(tx("Template \"{name}\" verwijderen?").replace("{name}", t.name)))) return;
    try { await api(`/pages/templates/${t.id}/`, { method: "DELETE" }); reload(); } catch (e) { setErr(errorText(e)); }
  }
  async function exportJson(t) {
    try { await downloadFile(`/pages/templates/${t.id}/export/`, `page-template-${t.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || t.id}.json`); } catch (e) { setErr(errorText(e)); }
  }
  async function importJson(f) {
    if (!f) return;
    try {
      const body = JSON.parse(await f.text());
      await api("/pages/templates/import/", { method: "POST", body });
      done(tx("De template is geladen.")); reload();
    } catch (e) { setErr(e instanceof SyntaxError ? tx("Dit is geen geldig json-bestand.") : errorText(e)); }
    if (file.current) file.current.value = "";
  }

  const others = pages.filter((p) => p.id !== page.id);
  return (
    <>
      <section className="pgs-card" data-easy2edit-tag="ui-page-settings-spread">
        <strong>{tx("Instellingen doorvoeren")}</strong>
        <small className="muted">{tx("Geef andere pagina's dezelfde pagina-opzet, achtergrond en top block als deze pagina. Wat is opgeslagen wordt gebruikt.")}</small>
        <div><button type="button" className="btn primary" onClick={() => setPick({ kind: "settings" })}>{tx("Doorvoeren naar andere pagina's…")}</button></div>
      </section>

      <section className="pgs-card" data-easy2edit-tag="ui-page-templates">
        <strong>{tx("Design templates")}</strong>
        <small className="muted">{tx("Bewaar de pagina-opzet en de achtergrond van deze pagina als template. Je kunt hem later op andere pagina's laden en toepassen, en als json exporteren of weer inlezen.")}</small>
        <label>{tx("Naam van de template")}<input value={name} maxLength={120} onChange={(e) => setName(e.target.value)} /></label>
        <div className="row" style={{ gap: ".5rem", flexWrap: "wrap" }}>
          <button type="button" className="btn primary" onClick={save}>{tx("Template opslaan")}</button>
          <button type="button" className="btn" onClick={() => file.current?.click()}>{tx("Template laden (json)")}</button>
          <input ref={file} type="file" accept="application/json,.json" hidden onChange={(e) => importJson(e.target.files?.[0])} />
        </div>
        {list.length === 0 && <small className="muted">{tx("Nog geen templates.")}</small>}
        {list.map((t) => (
          <div key={t.id} className="row between" style={{ gap: ".5rem", flexWrap: "wrap", padding: ".4rem 0", borderTop: "1px solid var(--line)" }}>
            <strong>{t.name}</strong>
            <span className="row" style={{ gap: ".35rem", flexWrap: "wrap" }}>
              <button type="button" className="btn sm primary" onClick={() => setPick({ kind: "template", t })}>{tx("Toepassen")}</button>
              <button type="button" className="btn sm" onClick={() => rename(t)}>{tx("Naam wijzigen")}</button>
              <button type="button" className="btn sm" onClick={() => exportJson(t)}>{tx("Exporteren (json)")}</button>
              <button type="button" className="btn sm" onClick={() => remove(t)}>{tx("Verwijderen")}</button>
            </span>
          </div>
        ))}
      </section>
      {msg && <div className="notice">{msg}</div>}
      {err && <div className="alert">{err}</div>}

      {pick?.kind === "settings" && <PagePicker title={tx("Doorvoeren naar andere pagina's")} text={tx("Kies de pagina's die de pagina-opzet en achtergrond van deze pagina krijgen. Hun eigen instellingen worden vervangen.")} pages={others} lang={lang} onApply={applySettings} onClose={() => setPick(null)} />}
      {pick?.kind === "template" && <PagePicker title={`${tx("Template toepassen")}: ${pick.t.name}`} text={tx("Kies de pagina's die deze template krijgen. Hun pagina-opzet en achtergrond worden vervangen.")} pages={pages} lang={lang} onApply={(ids) => applyTemplate(pick.t, ids)} onClose={() => setPick(null)} />}
    </>
  );
}
