// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, errorText } from "../lib/api";
import { lvl } from "../lib/perms";
import { tx } from "../lib/t";
import Collapsible from "./Collapsible";
import { IconPalette } from "./Icons";
import Loading from "./Loading";
import PageThemePicker, { ThemeSwatch } from "./PageThemePicker";
import { useSession } from "./Session";
import Tabs from "./Tabs";
import { Field, TextStyles } from "./ThemeLook";
import { PageMock } from "./ThemeLayout";
import { createPortal } from "react-dom";
import ColorInput from "./ColorInput";
import MediaPicker from "./MediaPicker";

// The tabs of the Thema menu: the groups of the theme, ordered the way a designer works (colours, text, shapes, layout, extras). Interface behaviour is not in a theme.
const TABS = [
  ["colors", "Kleuren", ["brand", "light", "dark", "mode"]],
  ["text", "Tekst", ["typography", "textstyles"]],
  ["shape", "Vorm", ["layout", "page_box"]],
  ["layout", "Indeling", ["page_layout"]],
  ["extra", "Extra", ["logo", "loader", "popups", "chat_look", "mouse_fx"]],
];
// the long group Pagina-indeling in parts, by the start of the key
const PARTS = [["header", "Header en menu", /^(header|menu)_/], ["topbar", "Topbalk", /^topbar_/], ["footer", "Footer", /^footer_/], ["side", "Zijbalk", /^side_/], ["other", "Pagina en blokken", /./]];

// The choices that the admin shows as small page pictures (Thema -> Layout): here a picture of the current choice, and a popup with every option as a picture
const SITE_MOCK = ["header_layout", "header_style", "header_sticky", "menu_style", "menu_case", "block_style", "page_header", "page_footer"];
const FOOT_MOCK = ["footer_layout", "footer_tone", "footer_brand", "footer_social", "footer_meta", "footer_size"];
const HEAD_ONLY = ["header_layout", "header_style", "menu_style", "menu_case"];  // these pictures show only the header bar
const BAR_ONLY = [...HEAD_ONLY, ...FOOT_MOCK];  // header and footer pictures: only the header bar or only the footer
const mockOf = (key) => (SITE_MOCK.includes(key) ? "site" : FOOT_MOCK.includes(key) ? "foot" : "");
function Mock({ f, values, value }) {
  return <span className={`lay-frame opt${HEAD_ONLY.includes(f.key) ? " headframe" : FOOT_MOCK.includes(f.key) ? " footframe" : ""}`} aria-hidden="true"><PageMock type={mockOf(f.key)} head={BAR_ONLY.includes(f.key)} words={f.key === "menu_style" || f.key === "menu_case"} scroll={f.key === "header_sticky"} v={{ ...values, [f.key]: value }} /></span>;
}
function PictureChoice({ f, values, onChange }) {  // the current choice as a picture; "Kiezen" opens all the options as pictures (there is no room for them in the panel)
  const [open, setOpen] = useState(false);
  const cur = (f.choices || []).find((c) => c.value === values[f.key]) || (f.choices || [])[0];
  return (
    <div className="theme-field pbt-pick">
      <span>{tx(f.label)}</span>
      <button type="button" className="preset opt active pbt-cur" onClick={() => setOpen(true)} title={tx("Kies een andere indeling")}>
        <Mock f={f} values={values} value={cur?.value} />
        <span style={{ display: "flex", alignItems: "center", gap: ".5rem", width: "100%" }}><strong style={{ flex: 1, fontSize: ".8rem", textAlign: "left" }}>{tx(cur?.label || "")}</strong><span className="btn" style={{ padding: ".2rem .6rem", fontSize: ".75rem" }}>{tx("Kiezen")}</span></span>
      </button>
      {open && typeof document !== "undefined" && createPortal(
        <div className="overlay" onClick={() => setOpen(false)}>
          <div className="card modal picker" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 980, width: "min(980px, 100%)", display: "grid", gap: ".8rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><h2 style={{ margin: 0, flex: 1 }}>{tx(f.label)}</h2><button type="button" className="btn" onClick={() => setOpen(false)} aria-label={tx("Sluiten")}>×</button></div>
            <div className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(210px, 1fr))", maxHeight: "65vh", overflow: "auto", padding: 2 }}>
              {(f.choices || []).map((c) => (
                <button key={c.value} type="button" className={`preset opt ${values[f.key] === c.value ? "active" : ""}`} onClick={() => { onChange(c.value); setOpen(false); }}>
                  <Mock f={f} values={values} value={c.value} />
                  <strong style={{ fontSize: ".85rem" }}>{tx(c.label)}</strong>
                </button>
              ))}
            </div>
          </div>
        </div>, document.body)}
    </div>
  );
}

// The css of a theme limited to this page (like the server does for a page with its own theme): on .page-scope instead of :root.
const scoped = (css) => String(css || "").replace(/html:root,html:root\[data-theme="light"\]/g, ".page-scope").replace(/html:root\[data-theme="dark"\]/g, 'html[data-theme="dark"] .page-scope').replace(/html:root/g, ".page-scope");
function showLive({ css, fonts_url }) {  // the page shows the theme at once, before the page is loaded again
  let st = document.getElementById("pb-page-theme-live");
  if (!st) { st = document.createElement("style"); st.id = "pb-page-theme-live"; document.head.appendChild(st); }
  st.textContent = scoped(css);
  document.querySelector(".site")?.classList.add("page-scope");
  if (fonts_url && !document.querySelector(`link[href="${fonts_url}"]`)) { const l = document.createElement("link"); l.rel = "stylesheet"; l.href = fonts_url; document.head.appendChild(l); }
}

// The Thema menu of the page editor: the theme of THIS page, chosen in a popup, and every setting of it in tabs. The first change makes an own theme (a copy of the chosen one,
// or of the theme of the website), kept with the website (its folder in /site and Admin → Thema → Thema's) and set as the theme of this page.
export default function PageThemePanel() {
  const { user, editing } = useSession();
  const path = usePathname() || "/";
  const [page, setPage] = useState(null);
  const [d, setD] = useState(null);  // {key, name, builtin, values, schema}
  const [tab, setTab] = useState("colors");
  const [msg, setMsg] = useState("");
  const [state, setState] = useState("");  // "", "saving", "saved"
  const [mediaFor, setMediaFor] = useState("");  // the media field whose picture is being chosen
  const [mediaUrls, setMediaUrls] = useState({});  // field key -> url of the picture chosen here (for the small preview)
  const own = useRef(null);  // the promise of the own theme while it is made
  const timer = useRef(null);
  const pending = useRef({});
  const allowed = editing && user && lvl(user, "pages") >= 2 && lvl(user, "theme") >= 1;

  useEffect(() => {
    if (!allowed) return;
    const clean = path.length > 1 ? path.replace(/\/$/, "") : path;
    api("/pages/").then(({ pages }) => { const p = pages.find((x) => x.path === clean); if (p) setPage(p); else setMsg(tx("Deze pagina staat niet in Admin → Pagina's, dus ze kan geen eigen thema hebben.")); }).catch((e) => setMsg(errorText(e)));
  }, [allowed, path]);
  const themeKey = page?.setup?.theme || "";
  const load = (key) => (key ? api(`/theme/packs/${encodeURIComponent(key)}/values/`) : api("/theme/").then((t) => ({ ...t, key: "", name: tx("Zoals de website"), builtin: true })));
  useEffect(() => { if (page) load(themeKey).then(setD).catch((e) => setMsg(errorText(e))); }, [page?.id, themeKey]); // eslint-disable-line react-hooks/exhaustive-deps

  async function setPageTheme(key) {  // the theme of this page (also tells the Page panel, so it does not save an old one)
    const setup = { ...(page.setup || {}), theme: key };
    const r = await api(`/pages/${page.id}/`, { method: "PATCH", body: { setup } });
    setPage((p) => ({ ...p, ...(r && r.id ? r : {}), setup: r?.setup || setup }));
    window.dispatchEvent(new CustomEvent("page-theme-set", { detail: key }));
  }
  async function ownTheme() {  // the key of an own theme of this page, made at the first change
    if (d.key && !d.builtin) return d.key;
    if (!own.current) {
      own.current = (async () => {
        const title = typeof page.title === "object" && page.title ? Object.values(page.title).find(Boolean) : page.title;
        const name = `${title || page.key} (${tx("eigen thema")})`.slice(0, 60);
        const r = await api("/theme/packs/create/", { method: "POST", body: d.key ? { name, copy_of: d.key } : { name, from_current: true } });
        await setPageTheme(r.key);
        setD((x) => ({ ...x, key: r.key, name, builtin: false }));
        return r.key;
      })().finally(() => { setTimeout(() => { own.current = null; }, 0); });
    }
    return own.current;
  }
  function change(key, v) {
    const values = { ...d.values, [key]: v };
    setD((x) => ({ ...x, values }));
    pending.current[key] = v;
    clearTimeout(timer.current);
    setState("saving");
    timer.current = setTimeout(async () => {
      const send = pending.current; pending.current = {};
      try {
        api("/theme/preview/", { method: "POST", body: { values } }).then(showLive).catch(() => {});
        const k = await ownTheme();
        await api(`/theme/packs/${encodeURIComponent(k)}/`, { method: "PATCH", body: { values: send } });
        setState("saved"); setMsg("");
      } catch (e) { setState(""); setMsg(errorText(e)); }
    }, 350);
  }
  async function choose(key) {
    setMsg("");
    try { await setPageTheme(key); const nd = await load(key); setD(nd); if (key) showLive(nd); else { document.getElementById("pb-page-theme-live")?.remove(); document.querySelector(".site")?.classList.remove("page-scope"); } }
    catch (e) { setMsg(errorText(e)); }
  }

  if (!allowed) return <p className="muted pb-sb-hint">{tx("Je hebt geen rechten om het thema van deze pagina te wijzigen.")}</p>;
  if (msg && !page) return <p className="muted pb-sb-hint">{msg}</p>;
  if (!page || !d) return <p className="muted pb-sb-hint"><Loading /></p>;
  const groups = Object.fromEntries((d.schema || []).map((g) => [g.key, g]));
  // one control per field type; a key that is in a group twice (site_header_h) is shown once
  const one = (f) => {
    const v = d.values[f.key];
    if (f.type === "colorref") return (
      <label key={f.key} className="theme-field"><span title={f.label}>{f.label}</span>
        <ColorInput value={v || ""} tokens allowNone onValue={(c) => change(f.key, c || "")} /></label>);
    if (f.type === "media") return (
      <div key={f.key} className="theme-field"><span title={f.label}>{f.label}</span>
        <span style={{ display: "flex", gap: ".4rem", alignItems: "center", flexWrap: "wrap" }}>
          {v && mediaUrls[f.key] ? /* eslint-disable-next-line @next/next/no-img-element */ <img src={mediaUrls[f.key]} alt="" style={{ height: 40, borderRadius: 8, border: "1px solid var(--line)" }} /> : null}
          <button type="button" className="btn sm" onClick={() => setMediaFor(f.key)}>{v ? tx("Vervangen") : tx("Afbeelding kiezen")}</button>
          {v ? <button type="button" className="btn sm" onClick={() => change(f.key, 0)}>{tx("Verwijderen")}</button> : null}
        </span></div>);
    if (mockOf(f.key) && f.choices?.length) return <PictureChoice key={f.key} f={f} values={d.values} onChange={(x) => change(f.key, x)} />;
    if (f.type === "choice" && !f.choices?.length) return null;
    return <Field key={f.key} f={f} value={v} onChange={(x) => change(f.key, x)} />;
  };
  const fields = (list) => { const seen = new Set(); return <div className="theme-grid">{list.filter((f) => !seen.has(f.key) && seen.add(f.key)).map(one)}</div>; };
  const group = (g) => g && (g.key === "textstyles" ? <TextStyles g={g} values={d.values} change={change} /> : fields(g.fields));
  const cur = TABS.find((t) => t[0] === tab) || TABS[0];
  return (
    <div className="pb-theme" style={{ display: "grid", gap: ".9rem" }}>
      <section className="pgs-card" style={{ display: "grid", gap: ".6rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: ".5rem" }}>
          <IconPalette />
          <strong style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{d.name}</strong>
          <span className="badge">{!d.key ? tx("Website") : d.builtin ? tx("Standaard thema") : tx("Eigen thema")}</span>
        </div>
        <PageThemePicker value={themeKey} onChange={choose} compact />
        <small className="muted">{!d.key || d.builtin ? tx("Pas hieronder iets aan: er wordt dan een eigen thema voor deze pagina gemaakt en bij de website bewaard. Het standaard thema blijft zoals het is.") : tx("Dit eigen thema is van deze pagina; wijzigingen worden meteen bewaard en getoond.")}</small>
        {state && <small className="muted" aria-live="polite">{state === "saving" ? tx("Opslaan…") : tx("Opgeslagen")}</small>}
        {msg && <div className="alert">{msg}</div>}
      </section>
      <Tabs className="tabs-one-row" value={tab} onChange={setTab} tabs={TABS.map(([k, l]) => [k, tx(l)])} />
      {cur[0] === "layout" && groups.page_layout ? PARTS.map(([k, l, re], i) => {
        const taken = PARTS.slice(0, i).map((p) => p[2]);
        const list = groups.page_layout.fields.filter((f) => re.test(f.key) && !taken.some((t) => t.test(f.key)));
        return list.length ? <Collapsible key={k} id={`pbt-${k}`} title={tx(l)} className="theme-group">{fields(list)}</Collapsible> : null;
      }) : cur[2].filter((k) => groups[k]).map((k, i) => (
        <Collapsible key={k} id={`pbt-${k}`} title={groups[k].label} className="theme-group" defaultOpen={i === 0}>{group(groups[k])}</Collapsible>
      ))}
      {mediaFor && <MediaPicker kind="image" dock title={tx("Kies een afbeelding")} onClose={() => setMediaFor("")}
        onPick={(item) => { const k = mediaFor; setMediaFor(""); if (!item) return; setMediaUrls((u) => ({ ...u, [k]: item.url })); change(k, item.id); }} />}
    </div>
  );
}
