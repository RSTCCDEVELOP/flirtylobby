// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { markPlan } from "../lib/planFlag";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, errorText } from "../lib/api";
import { confirmDialog } from "../lib/dialog";
import { tx } from "../lib/t";
import DemoData from "./DemoData";
import RunPopup from "./RunPopup";
import { runDemo, resumeDemo } from "../lib/demoRun";
import { PresetIcon, IconSettings } from "./Icons";
import { sampleUrl } from "./PresetDesign";
import PresetSettings from "./PresetSettings";
import AiFillAsk from "./AiFillAsk";
import InstallationsBase from "./InstallationsBase";
import InfoTip from "./InfoTip";

// Standard installations: a kind of business with its modules, plugins and community theme. One click switches everything (Super admin).
export function usePresets(adminOnly = false) {  // adminOnly: only the ones the superadmin released for the admin (also for a superadmin)
  const [list, setList] = useState(null);
  const [n, setN] = useState(0);
  useEffect(() => { const f = () => setN((v) => v + 1); window.addEventListener("presets-changed", f); return () => window.removeEventListener("presets-changed", f); }, []);
  useEffect(() => { api("/system/presets/").then((l) => setList(adminOnly ? l.filter((x) => x.admin) : l)).catch(() => setList([])); }, [adminOnly, n]);
  return list;
}

export default function PresetPicker({ manage = false, adminOnly = false, demo = manage }) {  // demo: the buttons for demo data (superadmins)  // manage: the superadmin; administrators only see the released ones
  const fetched = usePresets(adminOnly);
  const [released, setReleased] = useState({});
  const list = fetched && fetched.map((p) => ({ ...p, admin: released[p.key] ?? p.admin }));
  const router = useRouter();
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState(null);
  useEffect(() => { try { const m = sessionStorage.getItem("preset-msg"); if (m) { sessionStorage.removeItem("preset-msg"); setMsg(JSON.parse(m)); } } catch {} }, []);
  // the menus and modules come from the server when the page loads: after a change the whole page is loaded again (the message is kept for it)
  const reloadWith = (m) => { try { sessionStorage.setItem("preset-msg", JSON.stringify(m)); } catch {} window.location.reload(); };
  const [open, setOpen] = useState("");
  const [aiLinked, setAiLinked] = useState(true); // is an AI link installed?
  const [fillAsk, setFillAsk] = useState(false); // after setting an installation: fill the website with AI?
  const [shots, setShots] = useState(null); // the installation whose sample pictures are shown big
  const [cfgKey, setCfgKey] = useState(""); // the installation whose settings are open (pop-up with tabs)
  const [run, setRun] = useState(null); // the status pop-up with the progress
  const [ask, setAsk] = useState(null); // {p, needs, demo}: the question before an installation is set
  if (!list || (!manage && !list.length)) return null;
  // several can be ticked as "offered when nothing is installed yet" (at least one stays ticked); the question after logging in picks one of them
  const makeDefault = async (p, on) => {
    try { await api("/system/presets/default/", { method: "POST", body: { key: p.key, on } }); window.dispatchEvent(new Event("presets-changed")); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  };
  const release = async (p, on) => {
    const next = { ...Object.fromEntries(list.map((x) => [x.key, x.admin])), [p.key]: on };
    setReleased(next);
    try { await api("/system/presets/admin/", { method: "POST", body: { keys: Object.keys(next).filter((k) => next[k]) } }); } catch (e) { setReleased({ ...next, [p.key]: !on }); setMsg({ ok: false, text: errorText(e) }); }
  };
  // setting an installation: one question with the option to make the demo data right away (superadmins, when it is not all there yet)
  const apply = async (p) => {
    let needs = false;
    if (demo) {
      try { const d = await api("/system/demo/"); needs = !(d.presets || []).includes(p.key) || (d.incomplete || []).includes(p.key); } catch {}
    }
    let packs = [];
    try { packs = ((await api("/theme/packs/")).packs || []).filter((t) => t.enabled !== false && !t.key.startsWith("inst-")); } catch {}
    setAsk({ p, needs, demo: needs, shops: "clothing", packs, themeChoice: "standard", access: !!p.access?.auto });
  };
  // Pages that already have content are never replaced without asking: the answer "Nee, behouden" keeps every page as it is
  const askOverwrite = async (key) => {
    try {
      const c = await api(`/system/presets/${key}/apply/`, { method: "POST", body: { check: true } });
      if (!c.conflicts?.length) return false;
      return await confirmDialog(tx("Deze pagina's hebben al inhoud: {0}. Overschrijven met de standaard van deze installatie? Kies \"Nee, behouden\" om je pagina's en teksten te laten zoals ze zijn.", c.conflicts.map((x) => x.title).join(", ")), { danger: true, okLabel: tx("Ja, overschrijven"), cancelLabel: tx("Nee, behouden") });
    } catch { return false; }
  };
  // an installation in use: its modules and plugins are checked and everything that was switched off goes on; then the pages and the demo data are compared with the standard
  // and the person is asked before anything is put back (pages and texts are never changed without asking)
  const updateActive = async (p) => {
    setRun({ title: tx("Installatie \"{0}\" bijwerken", p.name), steps: [{ key: "_u", label: tx("Modules en plugins controleren en aanzetten"), status: "busy" }], error: "", done: false });
    try {
      const r = await api(`/system/presets/${p.key}/update/`, { method: "POST", body: {} });
      const parts = [];
      if (r.installed?.length) parts.push(tx("Opnieuw geïnstalleerd: {0}.", r.installed.join(", ")));
      if (r.plugins_on?.length) parts.push(tx("Plugins aangezet: {0}.", r.plugins_on.join(", ")));
      if (r.modules_on?.length) parts.push(tx("Modules aangezet: {0}.", r.modules_on.length));
      const notes = [];
      let pagesNote = tx("Je pagina's en teksten zijn niet gewijzigd.");
      const pages = r.pages || [];
      let demoMissing = false;
      if (demo) {
        try { const d = await api("/system/demo/"); demoMissing = (d.incomplete || []).includes(p.key); } catch {}
      }
      setRun((x) => ({ ...x, steps: [...x.steps.map((st) => ({ ...st, status: "ok" })), { key: "_pages", label: tx("Pagina's vergelijken met de standaard"), status: "ok" }, ...(demo ? [{ key: "_demo", label: tx("Demo-gegevens controleren"), status: "ok" }] : [])], notes: [] }));
      if (pages.length && await confirmDialog(tx("Deze pagina's kloppen niet meer met de standaard van deze installatie: {0}. Aanpassen aan de nieuwe standaard? Wat je zelf op deze pagina's hebt gemaakt, wordt dan vervangen.", pages.map((x) => x.title + (x.missing ? ` (${tx("ontbreekt")})` : "")).join(", ")), { danger: true, okLabel: tx("Ja, aanpassen"), cancelLabel: tx("Nee, behouden") })) {
        setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.key === "_pages" ? { ...st, status: "busy" } : st)) }));
        const u = await api(`/system/presets/${p.key}/update/`, { method: "POST", body: { pages: pages.map((x) => x.key) } });
        setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.key === "_pages" ? { ...st, status: "ok" } : st)) }));
        pagesNote = tx("Pagina's aangepast aan de standaard: {0}.", u.pages.length);
      }
      notes.push(pagesNote);
      let ok = true;
      if (demoMissing && await confirmDialog(tx("De demo-gegevens van deze installatie zijn niet meer (helemaal) aanwezig. Opnieuw toevoegen? Wat er nog is, wordt niet dubbel gemaakt."), { okLabel: tx("Ja, toevoegen"), cancelLabel: tx("Nee") })) {
        ok = await runDemo(p.key, { shops: (p.plugins || []).some((x) => x.name === "webshop") ? ["clothing"] : undefined }, setRun);
        if (ok) notes.push(tx("De demo-gegevens zijn opnieuw toegevoegd."));
      }
      setRun((x) => ({ ...x, done: ok, note: parts.length ? parts.join(" ") : tx("Alles stond al aan en werkt."), notes: [...(x.notes || []), ...notes] }));
    } catch (e) { setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.status === "busy" ? { ...st, status: "error" } : st)), error: errorText(e) })); }
  };
  const doApply = async () => {
    const { p, demo: withDemo, shops } = ask;
    const design = ask.design !== false, theme = ask.themeChoice || "standard";
    setAsk(null); setMsg(null);
    const overwrite = design ? await askOverwrite(p.key) : false;
    setRun({ title: tx("Installatie \"{0}\" instellen", p.name), steps: [{ key: "_apply", label: tx("Modules, plugins en thema instellen"), status: "busy" }], error: "", done: false, undo: p.key });
    try {
      const r = await api(`/system/presets/${p.key}/apply/`, { method: "POST", body: { overwrite_pages: overwrite, design, theme, ...(p.access?.available ? { access: ask.access === true } : {}) } });
      let note = tx("{0} is ingesteld: {1} modules en {2} plugins staan aan.", p.name, r.modules_on.length, r.plugins_on.length) + (r.payments_warning ? ` ${tx(r.payments_warning)}` : "") + (r.plugins_installed?.length ? ` ${tx("Uit de bibliotheek geïnstalleerd:")} ${r.plugins_installed.join(", ")}.` : "") + (r.plugins_missing.length ? ` ${tx("Niet geïnstalleerd:")} ${r.plugins_missing.join(", ")}.` : "");
      setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.key === "_apply" ? { ...st, status: "ok" } : st)) }));
      let ok = true;
      if (withDemo) {
        ok = await runDemo(p.key, { shops: (p.plugins || []).some((x) => x.name === "webshop") ? (shops === "all" ? [] : [shops]) : undefined }, setRun);
        if (ok) note += ` ${tx("De demo-gegevens zijn gemaakt.")}`;
      }
      setRun((x) => ({ ...x, done: ok, note }));
    } catch (e) { setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.status === "busy" ? { ...st, status: "error" } : st)), error: errorText(e) })); }
  };
  // an installation that did not go well: take the demo data made so far and the installation away again, so nothing half-finished stays behind
  const undoRun = async () => {
    const key = run?.undo, p = list.find((x) => x.key === key);
    if (!p) return;
    setRun((x) => ({ ...x, undoing: true, error: "", fix: undefined }));
    try {
      await api("/system/demo/", { method: "POST", body: { remove: true, preset: key } });
      await api(`/system/presets/${key}/remove/`, { method: "POST", body: {} });
      setRun((x) => ({ ...x, undoing: false, undo: undefined, done: true, note: tx("De installatie {0} is ongedaan gemaakt.", p.name) }));
    } catch (e) { setRun((x) => ({ ...x, undoing: false, error: errorText(e) })); }
  };
  const unapply = async (p) => {
    if (!(await confirmDialog(tx("De installatie \"{0}\" verwijderen? De modules en plugins van deze installatie gaan uit en de pagina's van de webshop e.d. verdwijnen uit het menu. Je gegevens (teksten, gebruikers, producten, bestellingen) blijven bestaan.", p.name), { okLabel: tx("Installatie verwijderen"), cancelLabel: tx("Annuleren"), danger: true }))) return;
    setMsg(null);
    let withDemo = false;  // demo data of this installation (with the demo users): asked, because "Installatie verwijderen" itself leaves the data
    try { const d = await api("/system/demo/"); if ((d.presets || []).includes(p.key)) withDemo = await confirmDialog(tx("Er zijn demo-gegevens van deze installatie (ook de demo-gebruikers). Die ook verwijderen?"), { okLabel: tx("Demo-gegevens ook verwijderen"), cancelLabel: tx("Behouden"), danger: true }); } catch {}
    setRun({ title: tx("Installatie \"{0}\" verwijderen", p.name), steps: [...(withDemo ? [{ key: "_demo", label: tx("Demo-gegevens en demo-gebruikers verwijderen"), status: "busy" }] : []), { key: "_rm", label: tx("Modules en plugins uitzetten"), status: withDemo ? "wait" : "busy" }], error: "", done: false });
    try {
      if (withDemo) {
        await api("/system/demo/", { method: "POST", body: { remove: true, preset: p.key } });
        setRun((x) => ({ ...x, steps: x.steps.map((st) => (st.key === "_demo" ? { ...st, status: "ok" } : st.key === "_rm" ? { ...st, status: "busy" } : st)) }));
      }
      await api(`/system/presets/${p.key}/remove/`, { method: "POST", body: {} });
      setRun((x) => ({ ...x, steps: x.steps.map((st) => ({ ...st, status: "ok" })), done: true, note: tx("De installatie {0} is verwijderd.", p.name) }));
    } catch (e) { setRun((x) => ({ ...x, steps: x.steps.map((st) => ({ ...st, status: "error" })), error: errorText(e) })); }
  };
  return (
    <div style={{ display: "grid", gap: ".7rem" }}>
      <p className="muted" style={{ margin: 0 }}>{tx("Kies een standaard installatie en alles wordt voor je ingesteld: welke modules en plugins aan staan en het thema van de community. Teksten, gebruikers en andere gegevens blijven zoals ze zijn.")}{manage && ` ${tx("Met de schakelaar bepaal je welke installaties ook voor beheerders (admin) zichtbaar zijn.")}`}</p>
      {manage && <InstallationsBase />}
      {msg && <div className={msg.ok ? "alert ok" : "alert"}>{msg.text}</div>}
      <RunPopup run={run} onFix={() => resumeDemo(run, setRun)} onUndo={run?.undo ? undoRun : null} onClose={async () => { const ok = run?.undo && run?.done && !run?.error; setRun(null); let ai = false; if (ok) { try { ai = !!(await api("/ai/me/")).module; } catch {} setAiLinked(ai); } if (ok) setFillAsk(true); else window.location.reload(); }} />  {/* the menus and modules come from the server: after the job the page is loaded again */}
      {fillAsk && <AiFillAsk linked={aiLinked} onNo={() => { markPlan(); window.location.href = "/dashboard/admin/siteimport"; }} />}
      {ask && (
        <div className="overlay" onClick={() => setAsk(null)}>
          <div className="card modal" role="dialog" style={{ maxWidth: 460 }} onClick={(e) => e.stopPropagation()}>
            <h2 style={{ marginTop: 0 }}>{tx("Bevestigen")}</h2>
            <p style={{ marginTop: 0 }}>{tx("De installatie \"{0}\" instellen? Alle modules, plugins en het community-thema worden zoals bij deze installatie aan of uit gezet. Je gegevens blijven bestaan.", ask.p.name)}</p>
            <p className="muted" style={{ marginTop: 0 }}>{tx("De huidige startpagina wordt vervangen door de startpagina van deze installatie (niet gecombineerd). Verwijder je de installatie, dan komt je oude startpagina terug.")}</p>
            {(
              <label className="check sec-toggle">
                <span className="switch"><input type="checkbox" checked={ask.design !== false} onChange={(e) => setAsk({ ...ask, design: e.target.checked })} /><span /></span>
                <span>{tx("De pagina's van deze installatie aanmaken (pagina-design)")}<InfoTip text="De startpagina en de andere pagina's van de installatie worden aangemaakt, precies zo en met hun afbeeldingen. Zet uit om je eigen pagina's te laten zoals ze zijn." /></span>
              </label>
            )}
            <label><span>{tx("Kleurenthema")}<InfoTip text="Kies met welke kleuren, lettertypen en vormen de website wordt ingesteld." /></span>
              <select value={ask.themeChoice || "standard"} onChange={(e) => setAsk({ ...ask, themeChoice: e.target.value })}>
                <option value="standard">{ask.p.theme_pack ? `${tx("Het thema van deze installatie")}: ${ask.p.theme_pack.name}` : tx("Het standaard thema van deze installatie")}</option>
                {(ask.packs || []).length > 0 && <optgroup label={tx("Een ander kleurenthema")}>{ask.packs.map((t) => <option key={t.key} value={t.key}>{t.name}</option>)}</optgroup>}
                <option value="keep">{tx("Mijn huidige kleuren behouden")}</option>
              </select>
            </label>
            {ask.p.access?.available && (
              <label className="check sec-toggle">
                <span className="switch"><input type="checkbox" checked={ask.access === true} onChange={(e) => setAsk({ ...ask, access: e.target.checked })} /><span /></span>
                <span>{tx("Rollen, groepen en rechten meemaken")}<InfoTip text="Een gebruiksklaar profiel van rollen, user groups met toegang tot modules en demo-gebruikers voor deze installatie. Er wordt alleen iets toegevoegd: wat al bestaat blijft zoals het is." /> <small className="muted">{ask.p.access.groups} {tx("groepen")} · {ask.p.access.roles} {tx("rollen")} · {ask.p.access.people} {tx("gebruikers")}</small></span>
              </label>
            )}
            {demo && (
              <label className="check sec-toggle">
                <span className="switch"><input type="checkbox" checked={ask.demo} onChange={(e) => setAsk({ ...ask, demo: e.target.checked })} /><span /></span>
                <span>{tx("Demo-gegevens direct installeren")}<InfoTip text="Voorbeeldplaatjes, gebruikers, inhoud, systeemobjecten en bestellingen om alles te testen. Wat al aanwezig is, wordt niet dubbel gemaakt." />{!ask.needs && <> <small className="muted">{tx("De demo-gegevens van deze installatie zijn al aanwezig: je kunt hier nog een andere demowinkel toevoegen.")}</small></>}</span>
              </label>
            )}
            {demo && ask.demo && (ask.p.plugins || []).some((x) => x.name === "webshop") && (
              <label style={{ marginTop: ".6rem" }}>{tx("Welke shopindeling wil je als demo?")}
                <select value={ask.shops} onChange={(e) => setAsk({ ...ask, shops: e.target.value })}>
                  <option value="clothing">{tx("Kleding (dames, heren, kinderen)")}</option>
                  <option value="furniture">{tx("Meubels (woonkamer, slaapkamer, kantoor)")}</option>
                  <option value="grocery">{tx("Supermarkt (boodschappen)")}</option>
                  <option value="standard">{tx("Standaard producten")}</option>
                  <option value="all">{tx("Alle vier de winkels")}</option>
                </select>
              </label>
            )}
            <div className="row" style={{ marginTop: "1rem", gap: ".5rem" }}>
              <button type="button" className="btn" onClick={() => setAsk(null)}>{tx("Annuleren")}</button>
              <button type="button" className="btn primary" onClick={doApply}>{tx("Instellen")}</button>
            </div>
          </div>
        </div>
      )}
      <div className="preset-grid">
        {list.map((p) => (
          <div key={p.key} className={`card preset-card preset-mini${p.active ? " preset-active" : ""}`}>
            <div className="preset-head"><span className="preset-ico"><PresetIcon name={p.icon} /></span><strong>{tx(p.name)}</strong></div>
            {(p.active || (manage && !adminOnly && p.edited)) && <div className="preset-state">{p.active && <span className="badge ok">{tx("In gebruik")}</span>}{manage && !adminOnly && p.edited && <span className="badge">{tx("Aangepast")}</span>}</div>}
            {p.samples?.length > 0 && <button type="button" className="preset-shot" onClick={() => setShots(p)} aria-label={tx("Voorbeelden bekijken")} title={tx("Voorbeelden bekijken")}><img src={sampleUrl(p.key, p.samples[0].key)} alt={tx(p.name)} loading="lazy" /></button>}
            <p className="muted preset-desc">{tx(p.desc)}</p>
            <div className="chips">
              {manage && !adminOnly && p.system_api?.stripe && <span className="badge">{tx("Stripe (systeem)")}</span>}
              {manage && !adminOnly && p.ai?.on && p.ai?.configured && <span className="badge">{p.ai.credit_required ? tx("AI met tegoed") : tx("AI")}</span>}
              <span className="badge">{tx("{0} modules", p.modules.length)}</span>
              {p.theme !== "normal" && <span className="badge">{tx("Thema")}: {p.theme}</span>}
            </div>
            <div className="preset-actions">
              {p.active
                ? <button type="button" className="btn primary" disabled={!!busy} onClick={() => updateActive(p)} title={tx("Controleert de modules en plugins van deze installatie en zet aan wat uit staat. Je pagina's en teksten blijven zoals ze zijn.")}>{tx("Update")}</button>
                : <button type="button" className="btn primary" disabled={!!busy} onClick={() => apply(p)}>{busy === p.key ? tx("Bezig…") : tx("Instellen")}</button>}
              <button type="button" className="btn icon" onClick={() => setCfgKey(p.key)} title={tx("Instellingen")} aria-label={`${tx("Instellingen")}: ${tx(p.name)}`}><IconSettings /></button>
            </div>
          </div>
        ))}
      </div>
      {shots && (
        <div className="overlay" onClick={() => setShots(null)}>
          <div className="card modal pdz-big" onClick={(e) => e.stopPropagation()}>
            <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}><h2 style={{ margin: 0 }}>{tx(shots.name)}</h2><button type="button" className="btn sm" onClick={() => setShots(null)}>{tx("Sluiten")}</button></div>
            <div className="pdz-bigimg">{shots.samples.map((x) => <figure key={x.key} style={{ margin: "0 0 1rem" }}><figcaption><strong>{x.title}</strong></figcaption><img src={sampleUrl(shots.key, x.key)} alt={x.title} loading="lazy" /></figure>)}</div>
          </div>
        </div>
      )}
      {cfgKey && list.find((x) => x.key === cfgKey) && <PresetSettings p={list.find((x) => x.key === cfgKey)} manage={manage} adminOnly={adminOnly} demo={demo} onRelease={release} onDefault={makeDefault} onUnapply={unapply} busy={busy} onClose={() => setCfgKey("")} />}
    </div>
  );
}
