// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { tx } from "../lib/t";
import { useEffect, useRef, useState } from "react";
import { api, errorText, mediaUrl } from "../lib/api";
import { lvl } from "../lib/perms";
import { useSession } from "./Session";
import RightsEditor, { useRightsPeople } from "./RightsEditor";
import { BG_CELLS, BgGrid, MEDIA_DRAG } from "./BgGrid";
import { IconImage, IconPlus, IconSearch, IconSliders, IconUser, IconX } from "./Icons";
import LayoutPresets from "./LayoutPresets";
import MediaPicker from "./MediaPicker";
import Tabs from "./Tabs";
import ThemeFields from "./ThemeFields";
import PageImportTab from "./PageImportTab";
import ColorInput from "./ColorInput";
import TopBlock from "./TopBlock";
import { ICON_PATHS } from "./TopbarIcons";
import { translateName } from "../lib/translate-name";
import { alertDialog, confirmDialog } from "../lib/dialog";

const AUDIENCE = { all: "Iedereen", members: "Alleen ingelogde users", guests: "Alleen bezoekers (niet ingelogd)" };
const BG_MAX = 8;  // up to 8 pictures or videos behind a page
const bgOf = (b) => {  // what the page has -> the state of the editor: {items: [place: {type, media, url, name} | null], cells (0 = one background), overlay, the look}
  const items = Array.isArray(b?.items) && b.items.length ? b.items : (b?.type && b.media ? [{ type: b.type, media: b.media, url: b.url, name: b.name }] : []);
  return { items: items.slice(0, BG_MAX).map((i) => i || null), cells: b?.cells || 0, overlay: b?.overlay ?? 0.35, gap: b?.gap || 0, padding: b?.padding || 0, border_width: b?.border_width || 0, layout: b?.layout || "", border_color: b?.border_color || "#ffffff" };
};
const cellsFor = (n, want) => (BG_CELLS.find(([c]) => c === want && c >= n) || BG_CELLS.find(([c]) => c >= n) || BG_CELLS[3])[0];
// The places of the background: a place that has no picture or video is null and stays empty.
const trim = (a) => { const c = [...a]; while (c.length && !c[c.length - 1]) c.pop(); return c; };
const used = (a) => a.filter(Boolean).length;
const mk = (i) => ({ type: i.kind === "video" ? "video" : "image", media: i.id, url: i.url, name: i.name });
const CORNER_NAMES = [["tl", "Linksboven"], ["tr", "Rechtsboven"], ["bl", "Linksonder"], ["br", "Rechtsonder"]];
// put media in the first empty places; when they are full the grid grows to the next size (2, 4, 6, 8)
function placeMany(bg, list) {
  const items = [...bg.items];
  let cells = bg.cells, cap = cells || 1;
  for (const m of list) {
    let idx = Array.from({ length: cap }, (_, i) => i).find((i) => !items[i]);
    if (idx === undefined) {
      const next = cells ? BG_CELLS.find(([c]) => c > cap)?.[0] : 2;
      if (!next || used(items) >= BG_MAX) break;
      cap = next; cells = next;
      idx = Array.from({ length: cap }, (_, i) => i).find((i) => !items[i]);
    }
    items[idx] = mk(m);
  }
  return { ...bg, items: trim(items), cells };
}
const ICON_LABEL = { truck: "Bezorgwagen", calendar: "Kalender", leaf: "Blad", heart: "Hart", star: "Ster", shield: "Schild", gift: "Cadeau", return: "Retour", lock: "Slot", phone: "Telefoon" };
const emptySeo = { title: "", description: "", og_media: null, og_image: null, noindex: false, canonical: "" };

// Pop-up with the basics of one page: name, audience, SEO per language and a background (picture or video) from the media library.
export default function PageSettingsModal({ ai, page, languages, defaultLang, onClose, onSaved, canSeo, docked = false, lead = null }) {  // docked: in the panel of the editor, not a window; lead: the layout settings of the page (first tab "Indeling")
  const langs = languages.length ? languages : [{ code: "nl", native_name: "Nederlands" }];
  const [dTab, setDTab] = useState("setup");  // the tabs inside Design: Opzet (theme and space) and Contentblok
  const [tab, setTab] = useState(() => { const t = typeof window !== "undefined" && window.__pbPageTab; if (t) window.__pbPageTab = ""; return t || (lead ? "layout" : "general"); });  // (the Page pulldown can open a tab: Top block)
  useEffect(() => { const on = (e) => { setTab(e.detail === "setup" ? "design" : e.detail); window.__pbPageTab = ""; }; window.addEventListener("pb-page-tab", on); return () => window.removeEventListener("pb-page-tab", on); }, []);
  const [imp, setImp] = useState(null); // did this page come from Website ontwerpen? (then it has a tab Import)
  useEffect(() => { api(`/siteimport/page/${page.key}/`).then((i) => setImp(i?.imported ? i : null)).catch(() => {}); }, [page.key]);
  const [form, setForm] = useState({ slugs: { ...(page.slugs || {}) }, title: { ...page.title }, audience: page.audience, new_tab: !!page.new_tab, url: page.url || "" });
  const [setup, setSetup] = useState({ theme: page.setup?.theme || "", header: page.setup?.header || "", footer: page.setup?.footer || "", header_space: page.setup?.header_space || 0, footer_space: page.setup?.footer_space || 0, content: page.setup?.content || {} }); // this page only: its own theme (also for its header and footer), the space around them and the content block (tab Design)
  const [tb, setTb] = useState({ on: !!page.topblock?.on, items: page.topblock?.items || [], align: page.topblock?.align || "between", size: page.topblock?.size || "normal", divider: page.topblock?.divider !== false, bg: page.topblock?.bg || "", fg: page.topblock?.fg || "" });  // the top block of the page
  const [tbLang, setTbLang] = useState(defaultLang || langs[0].code);
  const [mo, setMo] = useState({ devices: { desktop: page.devices?.desktop !== false, tablet: page.devices?.tablet !== false, mobile: page.devices?.mobile !== false }, cta: !!page.cta, label_link: !!page.label_link }); // the item in the header menu
  const [bg, setBg] = useState(bgOf(page.background));
  const [selCell, setSelCell] = useState(-1);  // the picture of the background that is selected for its rounded corners
  const [nameLang, setNameLang] = useState(defaultLang || langs[0].code); // the language tab of the name
  const [seoLang, setSeoLang] = useState(defaultLang || langs[0].code);
  const [seo, setSeo] = useState({}); // lang -> fields
  const [seoIds, setSeoIds] = useState({}); // lang -> id of an existing record
  const [seoStart, setSeoStart] = useState("{}");
  const [seoNote, setSeoNote] = useState("");
  const [picker, setPicker] = useState(null); // "bg-add" (several at once) | "bg-replace" (one tile) | "og"
  const [bgTab, setBgTab] = useState("media");  // the tabs of the background: media, layout, space, border, shade
  const [repl, setRepl] = useState(-1);  // the tile that is being replaced
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const hasPath = page.path?.startsWith("/");
  const canSetup = (page.kind === "content" || page.kind === "system") && page.scope !== "private";
  const [trProg, setTrProg] = useState(null); // {done, total} while Claude translates the name
  const [allProg, setAllProg] = useState(null); // {done, total} while Claude makes every text and the SEO of this page in every language
  async function translateEverything() {
    if (!(await confirmDialog(tx("Claude maakt alle teksten van deze pagina en de SEO-titel en -omschrijving in alle talen (ook de talen die uit staan). Wat er al staat in die talen wordt bijgewerkt. Doorgaan?"), { okLabel: tx("Maken en bijwerken"), cancelLabel: tx("Annuleren") }))) return;
    setBusy(true); setError("");
    const sum = { texts: 0, seo: 0, names: 0, failed: [] };
    try {
      const { languages } = await api(`/pages/${page.id}/translate-all/`, { method: "POST", body: { list: true } });
      setAllProg({ done: 0, total: languages.length });
      let next = 0, done = 0;
      const worker = async () => {
        while (next < languages.length) {
          const l = languages[next++];
          try { const r = await api(`/pages/${page.id}/translate-all/`, { method: "POST", body: { lang: l.code } }); sum.texts += r.texts; sum.seo += r.seo ? 1 : 0; sum.names += r.title ? 1 : 0; } catch (e) { sum.failed.push(`${l.code}: ${errorText(e)}`); }
          setAllProg({ done: ++done, total: languages.length });
        }
      };
      await Promise.all([worker(), worker()]);
      setAllProg(null); setBusy(false);
      await alertDialog(`${tx("Klaar")}\n${tx("{0} teksten, {1} namen en {2} SEO-items gemaakt of bijgewerkt.", sum.texts, sum.names, sum.seo)}${sum.failed.length ? `\n\n${tx("Mislukt")}:\n${sum.failed.slice(0, 8).join("\n")}` : ""}`);
      onSaved();
    } catch (err) { setError(errorText(err)); setAllProg(null); setBusy(false); }
  }
  async function translateAll() { // the name in EVERY language (also the ones that are off) from the default one
    const text = (form.title?.[defaultLang] || "").trim();
    if (!text) return;
    setBusy(true); setError("");
    try {
      const { titles, failed } = await translateName(text, defaultLang, setTrProg);
      setForm((f) => ({ ...f, title: { ...f.title, ...titles } }));
      if (failed) setError(tx("{0} talen konden niet worden vertaald; die nemen de hoofdtaal over.", failed));
    } catch (err) { setError(errorText(err)); }
    setTrProg(null); setBusy(false);
  }
  const { user: me } = useSession();
  const canRights = !!me && (me.is_staff || lvl(me, "pages") >= 3);  // the rights of a page are set by administrators and by those who manage the pages
  const [rows, setRows] = useState(page.rights || []);  // who may view, edit and delete the page (see components/RightsEditor.js)
  const people = useRightsPeople(canRights);

  useEffect(() => {
    if (!canSeo || !hasPath) return;
    api("/seo/pages/").then((rows) => {
      const s = {}, ids = {};
      rows.filter((r) => r.path === page.path).forEach((r) => { s[r.lang] = { title: r.title, description: r.description, og_media: r.og_media, og_image: r.og_image, noindex: r.noindex, canonical: r.canonical }; ids[r.lang] = r.id; });
      setSeo(s); setSeoIds(ids); setSeoStart(JSON.stringify(s));
    }).catch(() => setSeoNote(tx("SEO-instellingen zijn niet beschikbaar (module uit of geen rechten).")));
  }, [canSeo, hasPath, page.path]);

  const cur = { ...emptySeo, ...(seo[seoLang] || {}) };
  const setCur = (patch) => setSeo({ ...seo, [seoLang]: { ...cur, ...patch } });
  const isEmpty = (s) => !s || (!s.title && !s.description && !s.og_media && !s.noindex && !s.canonical);

  // in the panel of the editor: a changed page setting is saved by itself (the background after a moment) and by the Opslaan of the panel, so nothing is lost
  const dirty = useRef(false);
  const mounted = useRef(false);
  // live: the sliders of the space above the header and below the footer show their result on the page at once (the page listens to "page-space"); closing without saving puts the saved values back
  const tbLive = { ...tb, on: (tb.items || []).some((it) => Object.values(it.text || {}).some((t) => String(t || "").trim())) };  // the top block shows as soon as it has a text (no switch)
  useEffect(() => { window.dispatchEvent(new CustomEvent("page-topblock", { detail: tbLive })); }, [tb]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const on = (e) => setSetup((x) => ({ ...x, theme: e.detail || "" })); window.addEventListener("page-theme-set", on); return () => window.removeEventListener("page-theme-set", on); }, []);  // the Thema menu chose a theme for this page
  const contentSaved = useRef(page.setup?.content || {});
  useEffect(() => { window.dispatchEvent(new CustomEvent("page-content", { detail: setup.content || {} })); }, [JSON.stringify(setup.content || {})]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { if (!docked) window.dispatchEvent(new CustomEvent("page-content", { detail: contentSaved.current })); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const spaceSaved = useRef({ header: page.setup?.header_space || 0, footer: page.setup?.footer_space || 0 });
  useEffect(() => { window.dispatchEvent(new CustomEvent("page-space", { detail: { header: setup.header_space || 0, footer: setup.footer_space || 0 } })); }, [setup.header_space, setup.footer_space]);
  useEffect(() => () => { if (!docked) window.dispatchEvent(new CustomEvent("page-space", { detail: spaceSaved.current })); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const bgKey = JSON.stringify([tb, bg.items.map((i) => (i ? [i.type, i.media] : null)), bg.cells, bg.overlay, bg.gap, bg.padding, bg.border_width, bg.border_color, bg.layout, bg.items.map((i) => (i ? JSON.stringify(i.r || {}) : "")).join("|"), setup.header_space, setup.footer_space]);  // (the space above the header and below the footer is saved by itself too)
  useEffect(() => {
    if (!mounted.current) { mounted.current = true; return undefined; }
    if (!docked) return undefined;
    dirty.current = true;
    const t = setTimeout(() => { if (!busy) save(); }, 700);
    return () => clearTimeout(t);
  }, [bgKey]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!docked) return undefined;
    const mark = () => { dirty.current = true; };
    const flush = () => { if (dirty.current && !busy) save(); };
    window.addEventListener("pb-flush", flush);
    return () => window.removeEventListener("pb-flush", flush);
  }, [docked, busy, form, setup, mo, bg, seo, rows]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (docked && mounted.current) dirty.current = true; }, [form, setup, mo, seo, rows]); // eslint-disable-line react-hooks/exhaustive-deps

  const bgBody = () => used(bg.items) ? { items: trim(bg.items).map((i) => (i ? { type: i.type, media: i.media, ...(i.r && Object.keys(i.r).length ? { r: i.r } : {}) } : null)), ...(bg.cells ? { cells: cellsFor(bg.items.length, bg.cells) } : {}), overlay: bg.overlay, gap: bg.gap || 0, padding: bg.padding || 0, border_width: bg.border_width || 0, ...(bg.border_width ? { border_color: bg.border_color } : {}), ...(bg.layout === "sides" && bg.cells === 4 ? { layout: "sides" } : {}) } : {};
  async function save(e) {
    e?.preventDefault?.();
    setBusy(true); setError("");
    try {
      const body = { title: form.title, background: bgBody() };
      if (canSetup) { body.setup = setup; body.topblock = tbLive; }
      if (page.kind !== "system") { body.audience = form.audience; body.new_tab = form.new_tab; }
      if (canRights) body.rights = rows;
      body.devices = mo.devices; body.cta = mo.cta; if (page.kind === "menu") body.label_link = mo.label_link;
      if (page.kind === "link") body.url = form.url;
      if (page.has_slugs) body.slugs = Object.fromEntries(langs.map((l) => [l.code, form.slugs?.[l.code] || ""])); // only the languages that are on are shown; the others get an address by themselves
      await api(`/pages/${page.id}/`, { method: "PATCH", body });
      contentSaved.current = setup.content || {};
      spaceSaved.current = { header: setup.header_space || 0, footer: setup.footer_space || 0 };
      if (canSeo && hasPath && !seoNote) {
        const start = JSON.parse(seoStart);
        for (const l of langs) {
          const now = seo[l.code], before = start[l.code];
          if (JSON.stringify(now || null) === JSON.stringify(before || null)) continue;
          if (isEmpty(now)) { if (seoIds[l.code]) await api(`/seo/pages/?id=${seoIds[l.code]}`, { method: "DELETE" }); continue; }
          await api("/seo/pages/", { method: "PUT", body: { path: page.path, lang: l.code, title: now.title, description: now.description, noindex: now.noindex, canonical: now.canonical, og_media: now.og_media } });
        }
      }
      dirty.current = false;
      if (docked) setBusy(false);
      onSaved();
    } catch (err) { setError(errorText(err)); setBusy(false); }
  }

  const tabs = [...(lead ? [["layout", "Indeling", <IconSliders key="l" />]] : []), ["general", "Algemeen", <IconSliders key="g" />], ...(imp ? [["import", "Import", <IconSliders key="i" />]] : []), ...(page.has_slugs ? [["slugs", "Adres", <IconSearch key="a" />]] : []), ["menu", "Menu", <IconSliders key="m" />], ["footer", "Footer", <IconSliders key="f" />], ...(canSetup ? [["design", "Design", <IconImage key="d" />], ...(tab === "topblock" ? [["topblock", "Top block", <IconSliders key="tb" />]] : [])] : []), ...(page.kind !== "system" ? [["security", "Beveiliging", <IconUser key="u" />]] : []), ["rights", "Rechten", <IconUser key="r" />], ["seo", "SEO", <IconSearch key="s" />], ["background", "Achtergrond", <IconImage key="b" />], ...(page.kind === "content" ? [["layout", "Opmaak", <IconSliders key="l" />]] : [])];
  return (
    <div className={docked ? "pgs-dockwrap" : "overlay"} onClick={docked ? undefined : onClose}>
      <form className={docked ? "pgs form docked" : "card modal pgs form"} onClick={(e) => e.stopPropagation()} onSubmit={save}>
        {docked ? <strong>{form.title[defaultLang] || page.key}</strong> : <h2 style={{ margin: 0 }}>{tx("Pagina-instellingen")}: {form.title[defaultLang] || page.key}</h2>}
        <Tabs tabs={tabs} value={tab} onChange={setTab} />

        {lead && <div hidden={tab !== "layout"}>{lead}</div>}
        <div className="pgs-body" hidden={tab === "layout"}>
          {tab === "import" && imp && <PageImportTab pageKey={page.key} path={page.key === "home" ? "/" : page.path || `/p/${page.key}`} info={imp} onInfo={setImp} />}
          {tab === "general" && (
            <>
              <strong style={{ fontSize: ".85rem" }}>{tx("Naam")}</strong>
              {ai && (
                <>
                  <button type="button" className="btn sm" style={{ justifySelf: "start" }} disabled={busy || !form.title?.[defaultLang]?.trim()} onClick={translateAll}>{tx("Vertaal naar alle talen")}</button>
                  {trProg && (
                    <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={trProg.total} aria-valuenow={trProg.done}>
                      <div className="progress-top"><span>{tx("Vertalen…")}</span><strong>{trProg.done} / {trProg.total}</strong></div>
                      <div className="progress-track"><i style={{ width: `${Math.round((trProg.done / Math.max(1, trProg.total)) * 100)}%` }} /></div>
                    </div>
                  )}
                </>
              )}
              <Tabs className="lang-tabs" value={nameLang} onChange={setNameLang} tabs={langs.map((l) => [l.code, l.native_name, null, form.title?.[l.code] ? "✓" : null])} />
              {langs.filter((l) => l.code === nameLang).map((l) => (
                <label key={l.code}>{l.native_name}
                  <input value={form.title?.[l.code] || ""} maxLength={80} required={l.code === defaultLang} onChange={(e) => setForm({ ...form, title: { ...form.title, [l.code]: e.target.value } })} />
                </label>
              ))}
              {page.kind === "link" && <label>{tx("Link")}<input value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} placeholder="https://… of /pad" required /></label>}
              {page.kind !== "system" && (
                <div className="theme-grid">
                  <label className="check sec-toggle">
                    <span className="switch"><input type="checkbox" checked={form.new_tab} onChange={(e) => setForm({ ...form, new_tab: e.target.checked })} /><span /></span>
                    <span>{tx("Opent in een nieuw tabblad")}</span>
                  </label>
                </div>
              )}
              <small className="muted">{tx("Adres")}: <code>{page.path}</code></small>
              {ai && (page.kind === "content" || page.kind === "system") && (
                <div className="card" style={{ display: "grid", gap: ".4rem" }}>
                  <strong style={{ fontSize: ".85rem" }}>{tx("Alle talen")}</strong>
                  <small className="muted">{tx("Maak alle teksten van deze pagina, de naam en de SEO-titel en -omschrijving in alle talen met Claude, of werk ze bij.")}</small>
                  <div><button type="button" className="btn primary sm" disabled={busy} onClick={translateEverything}>{tx("Teksten en SEO in alle talen maken of bijwerken")}</button></div>
                  {allProg && (
                    <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={allProg.total} aria-valuenow={allProg.done}>
                      <div className="progress-top"><span>{tx("Bezig…")}</span><strong>{allProg.done} / {allProg.total}</strong></div>
                      <div className="progress-track"><i style={{ width: `${Math.round((allProg.done / Math.max(1, allProg.total)) * 100)}%` }} /></div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}

          {tab === "design" && canSetup && <Tabs className="tabs-one-row" value={dTab} onChange={setDTab} tabs={[["setup", "Opzet"], ["content", "Contentblok"]]} />}
          {tab === "design" && dTab === "setup" && canSetup && (
            <>
              <p className="muted" style={{ margin: 0 }}>{tx("De opzet van alleen deze pagina: een eigen thema en de ruimte boven de header en onder de footer. De header en de footer volgen het thema van deze pagina. Zonder eigen thema volgt de pagina het thema van de website.")}</p>
              <div className="pgs-card" style={{ display: "flex", alignItems: "center", gap: ".6rem", flexWrap: "wrap" }}>
                <span style={{ flex: "1 1 12rem" }}>{tx("Thema van deze pagina")}: <strong>{setup.theme ? setup.theme : tx("Zoals de website")}</strong></span>
                <button type="button" className="btn primary" onClick={() => window.dispatchEvent(new Event("pb-open-theme"))}>{tx("Thema wijzigen")}</button>
              </div>
              <section className="pgs-card">
                <label className="pgs-slide">
                  <span className="pgs-slide-top"><span>{tx("Ruimte boven de header")}</span><strong>{setup.header_space || 0} px</strong></span>
                  <input type="range" min={0} max={200} step={4} value={setup.header_space || 0} onChange={(e) => setSetup({ ...setup, header_space: Number(e.target.value) })} />
                  <small className="muted">{tx("De ruimte van de bovenkant van de pagina tot de header (het menu).")}</small>
                </label>
                <label className="pgs-slide">
                  <span className="pgs-slide-top"><span>{tx("Ruimte onder de footer")}</span><strong>{setup.footer_space || 0} px</strong></span>
                  <input type="range" min={0} max={200} step={4} value={setup.footer_space || 0} onChange={(e) => setSetup({ ...setup, footer_space: Number(e.target.value) })} />
                  <small className="muted">{tx("De ruimte onder de footer, aan de onderkant van de pagina.")}</small>
                </label>
              </section>
              <small className="muted">{tx("Het thema van de pagina bepaalt de kleuren, lettertypen en vormen, ook van de header en de footer.")}</small>
            </>
          )}
          {tab === "design" && dTab === "content" && canSetup && (() => {
            const c = setup.content || {};
            const setC = (patch) => setSetup((x) => ({ ...x, content: { width: "header", ...(x.content || {}), ...patch } }));
            const slide = (key, label, max, step, unit, hint) => (
              <label className="pgs-slide">
                <span className="pgs-slide-top"><span>{label}</span><strong>{unit === "%" ? Math.round((c[key] || 0) * 100) : c[key] || 0} {unit}</strong></span>
                <input type="range" min={0} max={max} step={step} value={c[key] || 0} onChange={(e) => setC({ [key]: Number(e.target.value) })} />
                {hint && <small className="muted">{hint}</small>}
              </label>
            );
            return (
              <>
                <p className="muted" style={{ margin: 0 }}>{tx("Het contentblok is één achtergrond achter alle blokken van deze pagina: een kleur, een afbeelding of allebei. Kies hoe breed het is; zonder kleur en afbeelding is er geen contentblok.")}</p>
                <section className="pgs-card">
                  <strong>{tx("Contentblok")}</strong>
                  <label>{tx("Breedte")}
                    <select value={c.width || "header"} onChange={(e) => setC({ width: e.target.value })}>
                      <option value="header">{tx("Zoals de header")}</option>
                      <option value="column">{tx("Breedte van de inhoud")}</option>
                      <option value="full">{tx("Volle breedte van de pagina")}</option>
                    </select>
                  </label>
                  <div style={{ display: "flex", alignItems: "center", gap: ".6rem" }}>
                    <span>{tx("Achtergrondkleur")}</span>
                    <ColorInput value={c.bg || ""} tokens allowNone onValue={(x) => setC({ bg: x || "" })} style={{ width: 44, height: 34 }} />
                    {c.bg && <button type="button" className="btn" style={{ padding: ".25rem .55rem" }} title={tx("Kleur verwijderen")} aria-label={tx("Kleur verwijderen")} onClick={() => setC({ bg: "" })}><IconX width={14} height={14} /></button>}
                  </div>
                </section>
                <section className="pgs-card">
                  <strong>{tx("Achtergrondafbeelding")}</strong>
                  {c.image ? (
                    <div style={{ display: "grid", gap: ".5rem" }}>
                      <div style={{ height: 120, borderRadius: 10, backgroundImage: `url("${c.image}")`, backgroundSize: "cover", backgroundPosition: "center", backgroundColor: c.bg || "transparent", border: "1px solid var(--line)" }} />
                      <div className="row" style={{ justifyContent: "flex-start", gap: ".5rem" }}>
                        <button type="button" className="btn" onClick={() => setPicker("content")}>{tx("Vervangen")}</button>
                        <button type="button" className="btn" onClick={() => setC({ image: "", media: 0, shade: 0 })}><IconX width={14} height={14} /> {tx("Verwijderen")}</button>
                      </div>
                    </div>
                  ) : <button type="button" className="btn" style={{ justifySelf: "start" }} onClick={() => setPicker("content")}><IconPlus width={14} height={14} /> {tx("Afbeelding kiezen")}</button>}
                  {c.image && slide("shade", tx("Donkerte over de afbeelding"), 0.9, 0.05, "%", tx("Maakt de afbeelding donkerder, zodat de tekst erop goed leesbaar blijft."))}
                </section>
                <section className="pgs-card">
                  {slide("padding", tx("Binnenruimte"), 160, 4, "px", tx("De ruimte boven en onder de blokken, binnen het contentblok."))}
                  {slide("radius", tx("Ronde hoeken"), 60, 2, "px")}
                </section>
                {(c.bg || c.image) && <button type="button" className="btn danger" style={{ justifySelf: "start" }} onClick={() => setSetup((x) => ({ ...x, content: {} }))}><IconX width={14} height={14} /> {tx("Achtergrond verwijderen")}</button>}
                {(c.bg || c.image) && <small className="muted">{tx("Haalt de kleur en de afbeelding van het contentblok weg; de pagina is dan weer zonder contentblok.")}</small>}
              </>
            );
          })()}


          {tab === "topblock" && canSetup && (() => {
            const setItem = (i, patch) => setTb({ ...tb, items: tb.items.map((x, n) => (n === i ? { ...x, ...patch } : x)) });
            return (
              <>
                <div className="pgs-card"><TopBlock data={{ ...tb, on: true }} key={JSON.stringify(tb)} /></div>
                <Tabs className="tabs-one-row" value={tbLang} onChange={setTbLang} tabs={langs.map((l) => [l.code, l.native_name || l.code])} />
                <section className="pgs-card">
                  {tb.items.map((it, i) => (
                    <div key={i} className="row" style={{ gap: ".4rem", alignItems: "center", flexWrap: "wrap" }}>
                      <select value={it.icon} style={{ width: "auto" }} onChange={(e) => setItem(i, { icon: e.target.value })} aria-label={tx("Icoon")}>
                        {[...Object.keys(ICON_PATHS), "none"].map((k) => <option key={k} value={k}>{k === "none" ? tx("Geen icoon") : tx(ICON_LABEL[k] || k)}</option>)}
                      </select>
                      <input style={{ flex: "1 1 140px" }} value={it.text?.[tbLang] || ""} maxLength={90} placeholder={tx("Tekst")} onChange={(e) => setItem(i, { text: { ...(it.text || {}), [tbLang]: e.target.value } })} />
                      <button type="button" className="btn sm" onClick={() => setTb({ ...tb, items: tb.items.filter((_, n) => n !== i) })} aria-label={tx("Verwijderen")} title={tx("Verwijderen")}><IconX /></button>
                    </div>
                  ))}
                  {tb.items.length < 4 && <div><button type="button" className="btn sm" onClick={() => setTb({ ...tb, items: [...tb.items, { icon: "truck", text: {} }] })}><IconPlus /> {tx("Tekst toevoegen")}</button></div>}
                  <small className="muted">{tx("Elke taal heeft zijn eigen tekst: kies hierboven de taal.")}</small>
                </section>
                <div className="theme-grid">
                  <label>{tx("Uitlijning")}<select value={tb.align} onChange={(e) => setTb({ ...tb, align: e.target.value })}><option value="between">{tx("Verdeeld over de breedte")}</option><option value="center">{tx("Gecentreerd")}</option><option value="left">{tx("Links")}</option></select></label>
                  <label>{tx("Hoogte")}<select value={tb.size} onChange={(e) => setTb({ ...tb, size: e.target.value })}><option value="compact">{tx("Compact")}</option><option value="normal">{tx("Normaal")}</option><option value="roomy">{tx("Ruim")}</option></select></label>
                  <label>{tx("Achtergrond")}<ColorInput value={tb.bg} tokens allowNone onValue={(x) => setTb({ ...tb, bg: x })} style={{ width: 44, height: 34 }} /></label>
                  <label>{tx("Tekstkleur")}<ColorInput value={tb.fg} tokens allowNone onValue={(x) => setTb({ ...tb, fg: x })} style={{ width: 44, height: 34 }} /></label>
                </div>
                <label className="hed-sw" style={{ display: "flex", gap: ".6rem", alignItems: "center" }}><span className="switch"><input type="checkbox" checked={tb.divider} onChange={(e) => setTb({ ...tb, divider: e.target.checked })} /><span /></span><span>{tx("Streepjes tussen de teksten")}</span></label>
              </>
            );
          })()}

          {tab === "security" && page.kind !== "system" && (
            <>
              <p className="muted" style={{ margin: 0 }}>{tx("Wie de pagina mag openen. Standaard is de pagina openbaar: iedereen mag hem openen.")}</p>
              <label>{tx("Voor wie")}
                    <select value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })}>{Object.entries(AUDIENCE).map(([k, v]) => <option key={k} value={k}>{tx(v)}</option>)}</select>
                  </label>
            </>
          )}

          {tab === "rights" && (
            canRights
              ? <RightsEditor entries={rows} onChange={setRows} people={people} emptyText="Geen beperkingen: iedereen met het recht van de module Pagina's."
                  hint="Elk recht heeft een eigen lijst. Een recht zonder lijst heeft geen beperking. Staat er wel een lijst, dan mogen alleen zij het (en wie het hogere recht heeft): zonder lijst bij Bekijken mag iedereen de pagina openen. Beheerders en wie de pagina's beheert mogen altijd." />
              : <p className="muted" style={{ margin: 0 }}>{tx("Alleen beheerders en wie de pagina's beheert kunnen de rechten van een pagina wijzigen.")}</p>
          )}

          {tab === "footer" && (
            <>
              <p className="muted" style={{ margin: 0 }}>{tx("De footer van de hele website (onderaan elke pagina). Wijzigingen zie je meteen. De teksten en het logo bewerk je met de knop Bewerken in de footer zelf.")}</p>
              <ThemeFields fields={[["footer_width", "Breedte van de footer", "width"], ["page_footer", "Footer tonen op pagina's", "toggle"], ["footer_layout", "Indeling"], ["footer_tone", "Kleur"], ["footer_brand", "Logo en naam"], ["footer_social", "Sociale media"], ["footer_meta", "Bedrijfsgegevens"], ["footer_size", "Ruimte"]]} />
            </>
          )}

          {tab === "menu" && (
            <>
              <p className="muted" style={{ margin: 0 }}>{tx("Hoe dit item in het menu van de header staat. De vorm van het menu zelf stel je in bij Pagina's → Menu-editor → Instellingen.")}</p>
              <ThemeFields fields={[["header_width", "Breedte van het menu (de header)", "width"]]} />
              <strong style={{ fontSize: ".85rem" }}>{tx("Zichtbaar op")}</strong>
              <div className="theme-grid">
                {[["desktop", "Computer"], ["tablet", "Tablet"], ["mobile", "Telefoon"]].map(([k, l]) => (
                  <label key={k} className="check sec-toggle">
                    <span className="switch"><input type="checkbox" checked={mo.devices[k]} onChange={(e) => setMo({ ...mo, devices: { ...mo.devices, [k]: e.target.checked } })} /><span /></span><span>{tx(l)}</span>
                  </label>
                ))}
              </div>
              <label className="check sec-toggle">
                <span className="switch"><input type="checkbox" checked={mo.cta} onChange={(e) => setMo({ ...mo, cta: e.target.checked })} /><span /></span>
                <span>{tx("Opvallend tonen als knop")} <small className="muted">{tx("bijvoorbeeld Aanmelden of Winkel")}</small></span>
              </label>
              {page.kind === "menu" && (
                <label className="check sec-toggle">
                  <span className="switch"><input type="checkbox" checked={mo.label_link} onChange={(e) => setMo({ ...mo, label_link: e.target.checked })} /><span /></span>
                  <span>{tx("De naam opent ook de overzichtspagina van dit item")} <small className="muted">{tx("anders is het alleen tekst met een submenu")}</small></span>
                </label>
              )}
            </>
          )}

          {tab === "slugs" && (
            <>
              <p className="muted" style={{ margin: 0 }}>{tx("Het adres van deze pagina in elke taal. Een bezoeker komt met elk adres op dezelfde pagina. Talen die uit staan krijgen vanzelf ook een adres, zodat het klaarstaat als je ze aanzet.")}</p>
              <div className="theme-grid">
                {langs.map((l) => (
                  <label key={l.code}>{l.native_name}
                    <span className="row" style={{ flexWrap: "nowrap", gap: ".3rem", justifyContent: "flex-start" }}>
                      <span className="muted">/</span>
                      <input value={form.slugs?.[l.code] || ""} maxLength={60} placeholder={form.title?.[l.code] ? form.title[l.code].toLowerCase().normalize("NFD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") : ""} onChange={(e) => setForm({ ...form, slugs: { ...form.slugs, [l.code]: e.target.value.toLowerCase().replace(/[^a-z0-9-]+/g, "-") } })} />
                    </span>
                  </label>
                ))}
              </div>
              <small className="muted">{tx("Alleen a-z, 0-9 en -. Leeg laten = het adres wordt gemaakt uit de naam van de pagina.")}</small>
            </>
          )}

          {tab === "seo" && (
            !hasPath ? <p className="muted">{tx("Een externe link heeft geen eigen SEO-instellingen.")}</p>
            : seoNote ? <p className="muted">{seoNote}</p>
            : (
              <>
                <div className="tabs tabset" style={{ marginTop: 0 }}>
                  {langs.map((l) => <button key={l.code} type="button" className={`btn sm ${seoLang === l.code ? "primary" : ""}`} onClick={() => setSeoLang(l.code)}>{l.native_name}</button>)}
                </div>
                <label>{tx("SEO-titel")} <small className="muted">{cur.title.length}/60</small>
                  <input value={cur.title} maxLength={200} onChange={(e) => setCur({ title: e.target.value })} placeholder={form.title?.[seoLang] || ""} />
                </label>
                <label>{tx("Omschrijving voor zoekmachines")} <small className="muted">{cur.description.length}/160</small>
                  <textarea rows={3} value={cur.description} maxLength={400} onChange={(e) => setCur({ description: e.target.value })} />
                </label>
                <div>
                  <strong style={{ fontSize: ".85rem" }}>{tx("Afbeelding bij delen (social media)")}</strong>
                  <div className="row" style={{ justifyContent: "flex-start", flexWrap: "nowrap", marginTop: ".4rem" }}>
                    {cur.og_image && /* eslint-disable-next-line @next/next/no-img-element */ <img loading="lazy" decoding="async" src={mediaUrl(cur.og_image)} alt="" style={{ height: 64, borderRadius: 8 }} />}
                    <button type="button" className="btn" onClick={() => setPicker("og")}>{tx("Media")}</button>
                    {cur.og_media && <button type="button" className="btn danger" onClick={() => setCur({ og_media: null, og_image: null })}>{tx("Verwijderen")}</button>}
                  </div>
                </div>
                <div className="theme-grid">
                  <label>{tx("Canonical-adres")}<input value={cur.canonical} onChange={(e) => setCur({ canonical: e.target.value })} placeholder="https://…" /></label>
                  <label className="check sec-toggle">
                    <span className="switch"><input type="checkbox" checked={cur.noindex} onChange={(e) => setCur({ noindex: e.target.checked })} /><span /></span>
                    <span>{tx("Niet in zoekmachines tonen (noindex)")}</span>
                  </label>
                </div>
              </>
            )
          )}

          {tab === "layout" && page.kind === "content" && (
            <div className="form">
              <p className="muted" style={{ margin: 0, fontSize: ".85rem" }}>{tx("Kies de indeling van de blokken op deze pagina. Teksten en afbeeldingen blijven staan; alleen het raster verandert. Je past losse blokken daarna aan in de bewerkmodus.")}</p>
              <LayoutPresets pageKey={page.key} standard={["community", "search", "payment", "members", "products", "product", "cart", "checkout", "subscriptions", "donations", "games"].includes(page.key)} />
            </div>
          )}
          {tab === "background" && (() => {
            const n = used(bg.items), slots = bg.items.length, grid = bg.cells || 0;
            const shown = grid || 1;  // the places that are shown (one for a plain background)
            const look = { gap: bg.gap, padding: bg.padding, border_width: bg.border_width, border_color: bg.border_color };
            const setItems = (fn) => setBg((x) => { const items = trim(fn([...x.items])); return { ...x, items, ...(items.length === 0 ? { cells: 0 } : {}) }; });
            const swap = (i, j) => setItems((a) => { while (a.length <= Math.max(i, j)) a.push(null); [a[i], a[j]] = [a[j], a[i]]; return a; });
            const putAt = (i, m) => setItems((a) => { while (a.length <= i) a.push(null); a[i] = mk(m); return a; });
            const dropAt = (i, d) => { if (d?.kind === "media" && d.item) putAt(i, d.item); else if (d?.kind === "slot" && Number.isInteger(d.from) && d.from !== i) swap(d.from, i); };
            const slider = (key, label, min, max, unit = "px") => (
              <label className="pgs-slide">
                <span className="pgs-slide-top"><span>{label}</span><strong>{bg[key] || 0} {unit}</strong></span>
                <input type="range" min={min} max={max} step={1} value={bg[key] || 0} onChange={(e) => setBg({ ...bg, [key]: Number(e.target.value) })} />
              </label>
            );
            return (
              <>
                <p className="muted" style={{ margin: 0 }}>{tx("Een afbeelding of video uit de mediabibliotheek als achtergrond van deze pagina. Je kunt er tot 8 kiezen en over 2, 4, 6 of 8 vakken verdelen. Een vak dat over is blijft leeg. Je kunt een afbeelding ook uit het kiesvenster op een vak slepen.")}</p>
                <div className="pgs-bgprev" data-help={tx("Zo ziet de achtergrond eruit, met de ruimte, de rand en de donkerte. Sleep een afbeelding of video uit het kiesvenster op een vak.")}>
                  <BgGrid items={bg.items} cells={shown} look={look} layout={bg.layout} preview editor onDropAt={dropAt} selected={selCell} onSelect={(i) => setSelCell(i === selCell ? -1 : i)} />
                  {n > 0 && <div className="page-bg-shade" style={{ opacity: bg.overlay }} />}
                </div>
                <Tabs className="tabs-one-row" value={bgTab} onChange={setBgTab} tabs={[["media", tx("Media")], ["layout", tx("Indeling")], ["space", tx("Tussenruimte")], ["border", tx("Rand")], ["shade", tx("Donkerte")]]} />
                {bgTab === "media" && (
                  <div className="pgs-pane">
                    <div className="pgs-slots" data-help={tx("De vakken van de achtergrond. Een leeg vak blijft leeg. Verwijder een tegel met het kruisje, vervang hem, of sleep hem op een ander vak om te wisselen.")}>
                      {Array.from({ length: shown }, (_, i) => {
                        const it = bg.items[i] || null;
                        const over = (e) => { e.preventDefault(); e.currentTarget.classList.add("over"); };
                        const out = (e) => e.currentTarget.classList.remove("over");
                        const drop = (e) => { e.preventDefault(); e.currentTarget.classList.remove("over"); try { dropAt(i, JSON.parse(e.dataTransfer.getData(MEDIA_DRAG))); } catch { /* not ours */ } };
                        return it ? (
                          <div key={i} className="pgs-bgitem pgs-slot" draggable onDragStart={(e) => { e.dataTransfer.setData(MEDIA_DRAG, JSON.stringify({ kind: "slot", from: i })); e.dataTransfer.effectAllowed = "move"; }} onDragOver={over} onDragLeave={out} onDrop={drop}>
                            {it.type === "video" ? <video src={mediaUrl(it.url)} muted playsInline preload="metadata" /> : /* eslint-disable-next-line @next/next/no-img-element */ <img loading="lazy" decoding="async" src={mediaUrl(it.url)} alt={it.name || ""} />}
                            <span className="pgs-bgnum">{i + 1}</span>
                            <button type="button" className="pgs-bgdel" onClick={() => setItems((a) => { a[i] = null; return a; })} aria-label={tx("Verwijderen")} title={tx("Verwijderen")}><IconX /></button>
                            <div className="pgs-bgtools">
                              <button type="button" className="icon-btn" disabled={i === 0} onClick={() => swap(i, i - 1)} aria-label={tx("Naar voren")} title={tx("Naar voren")}>‹</button>
                              <button type="button" className="icon-btn txt" onClick={() => { setRepl(i); setPicker("bg-replace"); }} aria-label={tx("Vervangen")} title={tx("Vervangen")}>{tx("Vervang")}</button>
                              <button type="button" className="icon-btn" disabled={i >= shown - 1} onClick={() => swap(i, i + 1)} aria-label={tx("Naar achteren")} title={tx("Naar achteren")}>›</button>
                            </div>
                          </div>
                        ) : (
                          <button key={i} type="button" className="pgs-bgitem pgs-slot empty" onClick={() => { setRepl(i); setPicker("bg-replace"); }} onDragOver={over} onDragLeave={out} onDrop={drop} aria-label={`${tx("Leeg vak")} ${i + 1}`}>
                            <span className="pgs-bgnum">{i + 1}</span><IconPlus /><small>{tx("Leeg")}</small>
                          </button>
                        );
                      })}
                    </div>
                    {bg.items[selCell] ? (() => {
                      const it = bg.items[selCell], r = it.r || {}, size = Math.max(0, ...Object.values(r), 0) || 24;
                      const setR = (next) => setItems((a) => { a[selCell] = { ...a[selCell], r: Object.fromEntries(Object.entries(next).filter(([, v]) => v > 0)) }; return a; });
                      return (
                        <div className="pgs-corners" role="group" aria-label={tx("Afgeronde hoeken van deze afbeelding")}>
                          <strong style={{ fontSize: ".9rem" }}>{tx("Afgeronde hoeken van vak")} {selCell + 1}</strong>
                          <div className="pgs-cgrid">{CORNER_NAMES.map(([k, l]) => <button type="button" key={k} className={`btn${r[k] ? " on" : ""}`} aria-pressed={!!r[k]} onClick={() => setR({ ...r, [k]: r[k] ? 0 : size })}>{tx(l)}</button>)}</div>
                          <label className="pgs-slide"><span className="pgs-slide-top"><span>{tx("Ronding")}</span><strong>{Math.max(0, ...Object.values(r), 0)} px</strong></span>
                            <input type="range" min={0} max={80} step={2} value={Math.max(0, ...Object.values(r), 0)} onChange={(e) => { const v = Number(e.target.value); setR(Object.fromEntries(Object.keys(r).filter((k) => r[k]).map((k) => [k, v]))); }} /></label>
                          <small className="muted">{tx("Kies de hoek of hoeken die rond moeten zijn. De ronding geldt voor de gekozen hoeken van deze afbeelding.")}</small>
                        </div>); })() : <small className="muted">{tx("Klik op een afbeelding in het voorbeeld om de hoeken af te ronden.")}</small>}
                    {shown === 4 && <label className="check sec-toggle" data-help={tx("Zet de 4 vakken aan de zijkanten van de pagina: twee links en twee rechts. De inhoud van de pagina staat in het midden, voor de achtergrond.")}><span className="switch"><input type="checkbox" checked={bg.layout === "sides"} onChange={(e) => setBg((x) => ({ ...x, layout: e.target.checked ? "sides" : "" }))} /><span /></span><span>{tx("Aan de zijkanten (links en rechts van de inhoud)")}</span></label>}
                    <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap", alignItems: "center", gap: ".5rem" }}>
                      <button type="button" className="btn primary" disabled={n >= BG_MAX} onClick={() => setPicker("bg-add")} data-help={tx("Kies meerdere afbeeldingen of video's tegelijk en voeg ze met één klik toe, of sleep ze op een vak.")}><IconPlus /> {tx("Media toevoegen")}</button>
                      <small className="muted">{n} / {BG_MAX}</small>
                      {n > 0 && <button type="button" className="btn danger" style={{ marginLeft: "auto" }} onClick={() => setBg((x) => ({ ...x, items: [], cells: 0 }))}>{tx("Alles verwijderen")}</button>}
                    </div>
                  </div>
                )}
                {bgTab === "layout" && (
                  <div className="pgs-pane">
                    <div className="pgs-cells" role="radiogroup" aria-label={tx("Indeling van de vakken")} data-help={tx("In hoeveel vakken de achtergrond wordt verdeeld. Een vak zonder afbeelding of video blijft leeg.")}>
                      <span style={{ fontWeight: 600 }}>{tx("Indeling in vakken")}</span>
                      <div className="pgs-cellopts">
                        {[[0, 1, 1], ...BG_CELLS].map(([c, cols, rows]) => {
                          const disabled = c === 0 ? slots > 1 : c < slots, on = grid === c;
                          return (
                            <button key={c} type="button" role="radio" aria-checked={on} disabled={disabled} className={`pgs-cellopt${on ? " on" : ""}`} onClick={() => setBg((x) => ({ ...x, cells: c }))} title={disabled ? tx("Een vak dat in gebruik is, zou wegvallen") : c === 0 ? tx("Eén achtergrond") : `${c} ${tx("vakken")}`}>
                              <span className="cell-diagram" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)`, gridTemplateRows: `repeat(${rows}, 1fr)` }}>{Array.from({ length: c || 1 }, (_, i) => <i key={i} />)}</span>
                              <small>{c === 0 ? tx("Eén") : `${c} ${tx("vakken")}`}</small>
                            </button>
                          );
                        })}
                      </div>
                      <small className="muted">{tx("Een vak dat over is blijft leeg: er wordt niets herhaald.")}</small>
                    </div>
                  </div>
                )}
                {bgTab === "space" && (
                  <div className="pgs-pane">
                    <section className="pgs-card">
                      {slider("gap", tx("Tussenruimte tussen de vakken"), 0, 48)}
                      {slider("padding", tx("Ruimte rondom (padding)"), 0, 96)}
                    </section>
                    <small className="muted">{tx("De tussenruimte werkt bij meer dan één vak. De ruimte rondom laat een rand vrij langs de rand van het scherm.")}</small>
                  </div>
                )}
                {bgTab === "border" && (
                  <div className="pgs-pane">
                    <section className="pgs-card">
                      {slider("border_width", tx("Dikte van de rand"), 0, 16)}
                      <label className="pgs-slide" style={{ opacity: bg.border_width ? 1 : .5 }}>
                        <span className="pgs-slide-top"><span>{tx("Kleur van de rand")}</span><strong>{bg.border_color}</strong></span>
                        <span className="pgs-color">
                          <input type="color" value={/^#[0-9a-f]{6}$/i.test(bg.border_color) ? bg.border_color : "#ffffff"} disabled={!bg.border_width} onChange={(e) => setBg({ ...bg, border_color: e.target.value })} aria-label={tx("Kleur van de rand")} />
                          <input type="text" maxLength={7} value={bg.border_color} disabled={!bg.border_width} onChange={(e) => setBg({ ...bg, border_color: e.target.value })} />
                          {["#ffffff", "#000000", "#e8803f", "#2f7de1", "#7cc59a"].map((c) => <button key={c} type="button" className="pgs-swatch" style={{ background: c }} disabled={!bg.border_width} onClick={() => setBg({ ...bg, border_color: c })} aria-label={c} title={c} />)}
                        </span>
                      </label>
                    </section>
                    <small className="muted">{tx("De rand komt alleen tussen de afbeeldingen of video's, niet langs de bovenkant, de zijkanten en de onderkant van de pagina. Dikte 0 = geen rand.")}</small>
                  </div>
                )}
                {bgTab === "shade" && (
                  <div className="pgs-pane">
                    <section className="pgs-card">
                      <label className="pgs-slide">
                        <span className="pgs-slide-top"><span>{tx("Donkerte over de achtergrond")}</span><strong>{Math.round((bg.overlay ?? 0.35) * 100)}%</strong></span>
                        <input type="range" min={0} max={0.9} step={0.05} value={bg.overlay ?? 0.35} onChange={(e) => setBg({ ...bg, overlay: Number(e.target.value) })} />
                      </label>
                    </section>
                  </div>
                )}
              </>
            );
          })()}
        </div>

        {error && <div className="alert">{error}</div>}
        <div className="row" hidden={tab === "layout" || tab === "footer"}>{!docked && <button type="button" className="btn" onClick={onClose}>{tx("Annuleren")}</button>}<button className="btn primary" disabled={busy}>{busy ? tx("Bezig…") : tx("Opslaan")}</button></div>
      </form>
      {picker && (
        <div onClick={(e) => e.stopPropagation()}>
          {picker === "bg-add" ? (
            <MediaPicker kind="all" dock multiple max={BG_MAX - used(bg.items)} onClose={() => setPicker(null)}
              onPickMany={(list) => { setBg((x) => placeMany(x, list)); setPicker(null); }} />
          ) : picker === "bg-replace" ? (
            <MediaPicker kind="all" dock title={tx("Kies een andere afbeelding of video")} onClose={() => setPicker(null)}
              onPick={(i) => { setBg((x) => { const items = [...x.items]; while (items.length <= repl) items.push(null); items[repl] = mk(i); return { ...x, items: trim(items) }; }); setPicker(null); }} />
          ) : picker === "content" ? (
            <MediaPicker kind="image" title={tx("Kies de achtergrondafbeelding van het contentblok")} onClose={() => setPicker(null)}
              onPick={(i) => { setSetup((x) => ({ ...x, content: { width: "header", ...(x.content || {}), image: i.url, media: i.id } })); setPicker(null); }} />
          ) : (
            <MediaPicker kind="image" onClose={() => setPicker(null)} onPick={(i) => { setCur({ og_media: i.id, og_image: i.url }); setPicker(null); }} />
          )}
        </div>
      )}
    </div>
  );
}
