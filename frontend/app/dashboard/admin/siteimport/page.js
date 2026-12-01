// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import ColorInput from "../../../../components/ColorInput";
import { markImported } from "../../../../lib/imported";
import { Busy } from "../../../../components/PageLoader";
import { tx } from "../../../../lib/t";
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "../../../../components/AuthContext";
import Collapsible from "../../../../components/Collapsible";

import { AiCreatorHome, AiCreatorPopup } from "./AiCreator";
import Tabs from "../../../../components/Tabs";
import { createPortal } from "react-dom";
import DesignFrame from "../../../../components/DesignFrame";
import { useBusy } from "../../../../lib/busy";
import { api, apiUpload, errorText, mediaUrl } from "../../../../lib/api";
import { confirmDialog } from "../../../../lib/dialog";
import { lvl } from "../../../../lib/perms";

const ROLES = [["logo", "Logo"], ["logo_dark", "Logo (donker)"], ["favicon", "Favicon"], ["icon", "App-icoon"], ["og_image", "Deelafbeelding"]];
const ROLE_NAME = { logo: "Logo", favicon: "Favicon", icon: "Icoon", og_image: "Deelafbeelding", image: "Afbeelding" };

// Two columns: the pages of the file on the left, the pages of the website on the right. Drag one onto the other (either way) or click one and then the other to link them.
function PageMapper({ sources, targets, map, onChange, freeLabel, multi = false, freeSub }) {
  const [pick, setPick] = useState(null); // {kind: "src" | "tgt", key}: the first click of a pair
  const [over, setOver] = useState("");
  const link = (src, tgt) => {
    const next = Object.fromEntries(Object.entries(map).filter(([k, v]) => k !== src && (multi || !tgt || v !== tgt))); // a page goes to one place and a place takes one page
    if (tgt) next[src] = tgt;
    onChange(next);
  };
  const connect = (a, b) => { // a and b: {kind, key} in any order
    if (a.kind === b.kind) return false;
    const src = a.kind === "src" ? a.key : b.key, tgt = a.kind === "tgt" ? a.key : b.key;
    link(src, tgt === "" ? "" : tgt);
    return true;
  };
  const onDrop = (e, me) => {
    e.preventDefault(); setOver("");
    try { const d = JSON.parse(e.dataTransfer.getData("text/plain") || "{}"); if (d.kind) connect(d, me); } catch { /* not ours */ }
  };
  const onClick = (me) => {
    if (pick && pick.kind !== me.kind) { connect(pick, me); setPick(null); } else setPick(pick && pick.kind === me.kind && pick.key === me.key ? null : me);
  };
  const item = (me, title, sub, note, on, unlink) => {
    const id = `${me.kind}:${me.key}`, picked = pick && pick.kind === me.kind && pick.key === me.key;
    return (
      <div key={id} draggable onDragStart={(e) => { e.dataTransfer.setData("text/plain", JSON.stringify(me)); e.dataTransfer.effectAllowed = "link"; }}
        onDragOver={(e) => { e.preventDefault(); setOver(id); }} onDragLeave={() => setOver((o) => (o === id ? "" : o))} onDrop={(e) => onDrop(e, me)} onClick={() => onClick(me)}
        style={{ padding: ".55rem .75rem", border: `1px ${over === id ? "solid" : "solid"} ${over === id || picked ? "var(--blue)" : "var(--line)"}`, background: over === id ? "color-mix(in srgb, var(--blue) 14%, var(--card))" : on ? "color-mix(in srgb, var(--blue) 8%, var(--card))" : "var(--card)", borderRadius: 10, cursor: "grab", display: "flex", gap: ".5rem", alignItems: "center", boxShadow: picked ? "0 0 0 2px var(--blue)" : "none" }}>
        <span aria-hidden style={{ opacity: .5 }}>⋮⋮</span>
        <span style={{ flex: 1, minWidth: 0 }}><strong>{title}</strong>{sub && <small className="muted" style={{ display: "block", overflowWrap: "anywhere" }}>{sub}</small>}</span>
        {note && <span className="badge ok" style={{ whiteSpace: "nowrap" }}>{note}</span>}
        {unlink && <button type="button" className="btn sm" title={tx("Loskoppelen")} onClick={(e) => { e.stopPropagation(); unlink(); }}>×</button>}
      </div>
    );
  };
  const srcOf = (t) => Object.keys(map).find((k) => map[k] === t);
  const srcAll = (t) => Object.keys(map).filter((k) => map[k] === t);
  return (
    <div>
      <p className="muted" style={{ margin: "0 0 .6rem" }}>{tx("Sleep een pagina uit het bestand (links) op een pagina van je website (rechts), of andersom. Je kunt ook eerst op de ene en dan op de andere klikken. Wat nog niet gekoppeld is, wordt een eigen pagina.")}</p>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.2rem", alignItems: "start" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: ".45rem" }}>
          <strong>{tx("Pagina's uit het bestand")}</strong>
          {sources.map((x) => item({ kind: "src", key: x.key }, x.title, x.sub, map[x.key] ? `→ ${(targets.find((t) => t.key === map[x.key]) || {}).title || map[x.key]}` : tx("eigen pagina"), !!map[x.key], map[x.key] ? () => link(x.key, "") : null))}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: ".45rem", maxHeight: "52vh", overflowY: "auto", paddingRight: ".2rem" }}>
          <strong>{tx("Pagina's van je website")}</strong>
          {item({ kind: "tgt", key: "" }, freeLabel || tx("Eigen pagina maken"), freeSub || tx("Zet een pagina hierop om hem los te koppelen"), "", false, null)}
          {targets.map((t) => { const all = srcAll(t.key); const sk = all[0]; const src = sources.find((x) => x.key === sk); return item({ kind: "tgt", key: t.key }, t.title, multi ? t.key : t.std ? tx("Standaardpagina van het systeem") : tx("Eigen pagina"), all.length > 1 ? `← ${all.length}` : src ? `← ${src.title}` : "", all.length > 0, !multi && sk ? () => link(sk, "") : null); })}
        </div>
      </div>
    </div>
  );
}

// What happens when the pages are built: an extra instruction for Claude, what to do with a page that already has content, and translating.
function ApplyOptions({ opts, setOpts, needMode, canReplace, languages }) {
  const blocks = opts.render === "blocks";
  const set = (patch) => setOpts((o) => ({ ...o, ...patch }));
  return (
    <div className="stack-sm" style={{ display: "flex", flexDirection: "column", gap: ".9rem", marginTop: "1rem" }}>
      <div><strong>{tx("Weergave")}</strong>
        {[["design", tx("Exact: 1 op 1 zoals het bestand"), tx("De pagina ziet er precies uit als het html-bestand. Teksten pas je aan door het bestand opnieuw te importeren.")], ["blocks", tx("Bewerkbaar: opbouwen met blokken"), tx("easy2edit bouwt de pagina na met de blokken van het systeem, zodat je alles in de bewerkmodus kunt aanpassen. Dit is een benadering: kaarten, iconen en bijzondere vormen kunnen afwijken.")]].map(([k, l, h]) => (
          <label key={k} className="check" style={{ display: "flex", gap: ".5rem", marginTop: ".3rem" }}><input type="radio" name="si-render" checked={(opts.render || "design") === k} onChange={() => set({ render: k })} /><span>{l} <small className="muted">{h}</small></span></label>
        ))}
      </div>
      {blocks && <label>{tx("Opdracht voor easy2edit (om de pagina te verbeteren)")} <small className="muted">{tx("Optioneel. Bijvoorbeeld: maak de koppen groter, meer ruimte tussen de blokken, de knoppen in het midden.")}</small>
        <textarea rows={3} value={opts.prompt} maxLength={1500} onChange={(e) => set({ prompt: e.target.value })} placeholder={tx("Wat moet easy2edit anders doen?")} />
      </label>}
      {blocks && needMode && (
        <div><strong>{tx("Er staat al inhoud op de gekozen pagina. Wat moet er gebeuren?")}</strong>
          {[["clear", tx("Eerst helemaal leegmaken en dan opbouwen"), tx("De huidige blokken worden bewaard en komen terug als je de import verwijdert.")], ...(canReplace ? [["replace", tx("Alleen de blokken van deze import vervangen"), tx("De rest van de pagina blijft staan.")]] : []), ["append", tx("Onderaan toevoegen"), tx("Wat er staat blijft, de nieuwe blokken komen eronder.")]].map(([k, l, h]) => (
            <label key={k} className="check" style={{ display: "flex", gap: ".5rem", marginTop: ".3rem" }}><input type="radio" name="si-mode" checked={opts.mode === k} onChange={() => set({ mode: k })} /><span>{l} <small className="muted">{h}</small></span></label>
          ))}
        </div>
      )}
      {blocks && languages?.length > 0 && (
        <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={opts.translate} onChange={(e) => set({ translate: e.target.checked })} /><span /></span><span>{tx("Pagina's en inhoud ook vertalen")} <small className="muted">{languages.map((l) => l.name).join(", ")}</small></span></label>
      )}
    </div>
  );
}

const DEVICES = [["web", "Web", "100%"], ["tablet", "iPad", "820px"], ["mobile", "Mobiel", "390px"]];

// A page in a window: one scroll bar (the page's own), and the width of a computer, an iPad or a phone.
function DevicePopup({ title, sub, link, onClose, scrollHere = false, children }) {
  const [dev, setDev] = useState("web");
  const width = DEVICES.find((d) => d[0] === dev)[2];
  return (
    <div className="pb-objback" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="pb-objpop" role="dialog" aria-label={title} style={{ width: "min(92vw, 1600px)", maxWidth: "none", height: "92vh", maxHeight: "92vh", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div className="pb-objhead"><strong>{title}</strong>{sub && <small className="muted" style={{ marginLeft: ".6rem" }}>{sub}</small>}<span style={{ flex: 1 }} />
          <span className="pb-seg" style={{ marginRight: ".6rem" }}>{DEVICES.map(([k, l]) => <button type="button" key={k} className={dev === k ? "on" : ""} onClick={() => setDev(k)}>{tx(l)}</button>)}</span>
          {link && <a className="btn sm" href={link} target="_blank" rel="noreferrer">{tx("Openen in een nieuw tabblad")}</a>}
          <button type="button" className="pb-panelx" onClick={onClose} aria-label={tx("Sluiten")}>×</button></div>
        <div style={{ flex: 1, minHeight: 0, display: "flex", justifyContent: "center", background: "var(--bg)", overflow: scrollHere ? "auto" : "hidden", borderRadius: 8 }}>
          <div style={{ width, maxWidth: "100%", height: scrollHere ? "auto" : "100%", boxSizing: "border-box", background: "#fff", ...(dev === "web" ? {} : { overflow: "hidden", border: `${dev === "mobile" ? 10 : 12}px solid #1e293b`, borderRadius: dev === "mobile" ? 34 : 24, boxShadow: "0 12px 40px rgba(0,0,0,.35)" }) }}>{children}</div>
        </div>
      </div>
    </div>
  );
}

// Where an import stands, in words: waiting for the approval, approved but the content not processed yet (in treatment), or active (the content is on the website).
function StatusBadge({ imp }) {
  const a = imp.apply || {};
  const [cls, label, hint] = a.state === "running" ? ["badge off", `${tx("Bezig met toepassen")} ${Math.round(a.percent || 0)} %`, tx("De pagina's worden nu opgebouwd.")]
    : a.state === "error" ? ["badge off", tx("Mislukt"), tx("Het toepassen is niet gelukt. Probeer het opnieuw.")]
    : a.state === "done" ? ["badge ok", tx("Actief"), tx("De inhoud is verwerkt en staat op je website.")]
    : a.pending ? ["badge off", tx("In behandeling"), tx("Nog niet verwerkt: kies hieronder waar de pagina's komen en klik op Toepassen.")]
    : ["badge", tx("Ingelezen"), ""];
  return <><span className={cls} title={hint}>{label}</span>{hint && <small className="muted" style={{ marginLeft: ".5rem" }}>{hint}</small>}</>;
}

function Swatches({ colors }) {
  return <span className="si-swatches">{(colors || []).map((c) => <i key={c} style={{ background: c }} title={c} />)}</span>;
}

// The start page of a design (index.html / home.html, else the first page) is put ON the home page of the website (key "home", address /), so that "/" shows the new home page: it takes the place of the old one instead of becoming a page of its own.
const homeTargetIndex = (pages, fromDesign = false) => { const list = pages || []; const k = list.findIndex((p) => p.has_design !== false && /^(index|home|start)$/i.test(String(p.stem || ""))); return k >= 0 ? k : (fromDesign && list.length ? 0 : (list[0]?.has_design ? 0 : -1)); };  // (has_design: a page that is taken over 1 to 1; an older plugin does not tell, so then the name of the file decides; a design of the creator always has a start page)

function Detail({ imp, onChanged, onApply, busy }) {
  const [d, setD] = useState(null);
  const [msg, setMsg] = useState(null);
  const [pick, setPick] = useState({});
  const [info, setInfo] = useState(null); // the files of this import, where they are, the pages they can go to and the languages
  const [map, setMap] = useState({});
  const [skip, setSkip] = useState([]); // the files (pages) that are NOT ticked: they are not made
  const [opts, setOpts] = useState({ prompt: "", mode: "clear", translate: false, render: "design" });
  const [atab, setAtab] = useState("pages");
  const [linkMap, setLinkMap] = useState({});
  const [hdrOn, setHdrOn] = useState(true);
  const [footOn, setFootOn] = useState(true);
  const [thm, setThm] = useState({});
  useEffect(() => { if (imp.apply?.pending) api(`/siteimport/${imp.id}/apply/?info=1`).then((i) => { setInfo(i); setMap(Object.fromEntries(i.sources.filter((x) => !x.own && x.dest).map((x) => [x.key, x.dest]))); setOpts((o) => ({ ...o, prompt: o.prompt || i.prompt || "", translate: i.languages.length > 0 })); setLinkMap({ ...Object.fromEntries((i.links || []).filter((l) => l.suggest).map((l) => [l.key, l.suggest])), ...(i.link_map || {}) }); setHdrOn(i.options?.header !== false); setFootOn(i.options?.site_footer !== false); setThm(i.theme || {}); }).catch(() => setInfo(null)); else setInfo(null); }, [imp.id, imp.apply?.pending, imp.apply?.state]);
  useEffect(() => { api(`/siteimport/${imp.id}/`).then(setD).catch((e) => setMsg({ ok: false, text: errorText(e) })); }, [imp.id, imp.pages, imp.images]);
  const use = async (a) => {
    try { await api(`/siteimport/${imp.id}/asset/`, { method: "POST", body: { media: a.media, role: pick[a.media] || (ROLE_NAME[a.role] && a.role !== "image" ? a.role : "logo") } }); setMsg({ ok: true, text: tx("Ingesteld. Zie Logo's & beeld.") }); onChanged(); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  };
  const savePage = async (key, patch) => {
    try { setD(await api(`/siteimport/${imp.id}/page/`, { method: "POST", body: { key, ...patch } })); } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  };
  if (!d) return <Busy page />;
  return (
    <div className="si-detail">
      {msg && <div className={msg.ok ? "alert ok" : "alert"}>{msg.text}</div>}
      {d.notes?.some((n) => !String(n).startsWith("INFO: ")) && <div className="alert">{d.notes.filter((n) => !String(n).startsWith("INFO: ")).join(" ")}</div>}
      {d.notes?.some((n) => String(n).startsWith("INFO: ")) && <div className="alert ok">{d.notes.filter((n) => String(n).startsWith("INFO: ")).map((n) => String(n).slice(6)).join(" ")}</div>}
      {info && info.sources.length > 0 && (() => {
        const dest = (x) => (x.key in map ? map[x.key] : "");
        const rowsOf = (k) => info.targets.find((t) => t.key === k) || {};
        const needMode = info.sources.some((x) => (rowsOf(dest(x)).rows || 0) > 0);
        const canReplace = info.sources.some((x) => (rowsOf(dest(x)).own_rows || 0) > 0);
        const L = info.links || [];
        const pick = (f) => L.filter(f).map((l) => ({ key: l.key, title: l.label, sub: l.href }));
        const parts = { header: pick((l) => l.where === "header"), footer: pick((l) => l.where === "footer"), links: pick((l) => l.where === "page" && l.kind === "link"), buttons: pick((l) => l.where === "page" && l.kind === "button") };
        const n = (k) => parts[k].filter((l) => linkMap[l.key]).length;
        const linkTab = (k, intro) => (<div>
          <p className="muted" style={{ margin: "0 0 .6rem" }}>{intro}</p>
          {parts[k].length ? <PageMapper multi sources={parts[k]} targets={info.link_targets} map={linkMap} onChange={(m) => setLinkMap((o) => ({ ...Object.fromEntries(Object.entries(o).filter(([key]) => !parts[k].some((l) => l.key === key))), ...m }))} freeLabel={tx("Niet koppelen (het adres blijft zoals het was)")} freeSub={tx("Zet een link hierop om hem los te koppelen")} />
            : <p className="muted">{tx("Geen gevonden in de bestanden.")}</p>}
        </div>);
        const tabsDef = [["pages", "Pagina's"], ["links", "Links", null, n("links")], ["buttons", "Knoppen", null, n("buttons")], ["header", "Header", null, hdrOn ? 1 : 0], ["footer", "Footer", null, n("footer")], ["theme", "Thema"]];
        const set = (k, v) => setThm((o) => ({ ...o, [k]: v }));
        return (
          <div className="card" id={`si-map-${imp.id}`} style={{ borderColor: "var(--blue)" }}>
            <strong>{imp.apply?.state === "done" ? tx("Opnieuw toepassen") : tx("Pagina's koppelen en toepassen")}</strong>
            <p className="muted" style={{ margin: ".3rem 0 .8rem" }}>{tx("De originele html is bewaard: je kunt dit zo vaak herhalen, ook met een nieuwe opdracht voor easy2edit. Kies per tabblad wat er gebeurt en klik onderaan op Toepassen.")}</p>
            <Tabs value={atab} onChange={setAtab} tabs={tabsDef} />
            {atab === "pages" && (<div>
              <div className="card" style={{ marginBottom: ".8rem" }}>
                <div className="row between"><strong>{tx("Welke pagina's maken?")}</strong>
                  <span className="row"><button type="button" className="btn sm" onClick={() => setSkip([])}>{tx("Alles aan")}</button><button type="button" className="btn sm" onClick={() => setSkip(info.sources.map((x) => x.key))}>{tx("Alles uit")}</button></span></div>
                <small className="muted" style={{ display: "block", margin: ".2rem 0 .5rem" }}>{tx("Een pagina die niet is aangevinkt wordt niet gemaakt.")} ({info.sources.length - skip.length} {tx("van")} {info.sources.length})</small>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(230px, 1fr))", gap: ".35rem .9rem" }}>
                  {info.sources.map((x) => <label key={x.key} className="check"><input type="checkbox" checked={!skip.includes(x.key)} onChange={(e) => setSkip((o) => (e.target.checked ? o.filter((k) => k !== x.key) : [...o, x.key]))} /><span>{x.title}{x.path ? <small className="muted"> {x.path}</small> : null}</span></label>)}
                </div>
              </div>
              <PageMapper sources={info.sources.map((x) => ({ key: x.key, title: x.title, sub: x.path }))} targets={info.targets} map={map} onChange={setMap} freeLabel={tx("Eigen pagina van de import")} />
              <ApplyOptions opts={opts} setOpts={setOpts} needMode={needMode} canReplace={canReplace} languages={info.languages} />
            </div>)}
            {atab === "links" && linkTab("links", tx("Links in de tekst van de pagina's. Koppel ze aan een pagina of onderdeel van je website; sleep een link op een onderdeel rechts, of andersom."))}
            {atab === "buttons" && linkTab("buttons", tx("Knoppen op de pagina's (zoals Start uw BV). Koppel ze aan een pagina of onderdeel van je website."))}
            {atab === "header" && (<div className="form">
              <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={hdrOn} onChange={(e) => setHdrOn(e.target.checked)} /><span /></span><span>{tx("De header van het systeem aanpassen aan die van het bestand")} <small className="muted">{tx("Kleuren, hoogte en grotere knoppen. De links en knoppen van de header worden menu-items. Alleen bij Bewerkbaar; bij Exact heeft de pagina zijn eigen header.")}</small></span></label>
              {linkTab("header", tx("Links en knoppen in de header van het bestand: kies waar ze naartoe gaan in je website."))}
            </div>)}
            {atab === "footer" && (<div className="form">
              <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={footOn} onChange={(e) => setFootOn(e.target.checked)} /><span /></span><span>{tx("De footer van het systeem tonen onder de pagina's")} <small className="muted">{tx("Alleen bij Bewerkbaar.")}</small></span></label>
              {linkTab("footer", tx("Links in de footer van het bestand: kies waar ze naartoe gaan in je website."))}
            </div>)}
            {atab === "theme" && (<div className="form">
              <p className="muted" style={{ margin: 0 }}>{tx("De instellingen van het thema dat uit het bestand is gemaakt, zoals bij Thema. Wat je hier wijzigt, geldt voor het thema van deze import.")}</p>
              <div className="grid2">
                {[["primary", "Hoofdkleur"], ["secondary", "Tweede kleur"]].map(([k, l]) => <label key={k}>{tx(l)}<ColorInput value={thm[k] || "#7b2ce0"} onChange={(e) => set(k, e.target.value)} /></label>)}
                <label>{tx("Standaard weergave")}<select value={thm.default_mode || "system"} onChange={(e) => set("default_mode", e.target.value)}><option value="system">{tx("Volgt het apparaat")}</option><option value="light">{tx("Licht")}</option><option value="dark">{tx("Donker")}</option></select></label>
                <label>{tx("Breedte van de inhoud")} (px)<input type="number" min="720" max="1600" step="20" value={thm.content_w || 1100} onChange={(e) => set("content_w", Number(e.target.value))} /></label>
                <label>{tx("Ronde hoeken")} (px)<input type="number" min="0" max="40" value={thm.radius ?? 12} onChange={(e) => set("radius", Number(e.target.value))} /></label>
                <label>{tx("Ronde hoeken van knoppen")} (px)<input type="number" min="0" max="40" value={thm.btn_radius ?? 10} onChange={(e) => set("btn_radius", Number(e.target.value))} /></label>
              </div>
            </div>)}
            <div className="row" style={{ justifyContent: "flex-start", marginTop: ".8rem" }}><button className="btn primary" disabled={busy || (info.sources.length > 0 && skip.length >= info.sources.length)} title={skip.length >= info.sources.length ? tx("Vink minstens één pagina aan") : ""} onClick={() => onApply(imp, Object.fromEntries(info.sources.filter((x) => !skip.includes(x.key)).map((x) => [x.key, map[x.key] || ""])), { ...opts, options: { skip, links: Object.fromEntries(Object.entries(linkMap).filter(([, v]) => v)), header: hdrOn, site_footer: footOn, theme: thm } })}>{imp.apply?.state === "done" ? tx("Opnieuw toepassen") : tx("Toepassen")}</button></div>
          </div>
        );
      })()}
      <div>
        <strong>{tx("Pagina's")} ({d.page_list.length + (d.targets || []).length})</strong>
        <div className="si-pagerows">
          {[...(d.targets || []).map((t) => ({ key: t.key, title: t.page_title || t.title, path: t.path, in_menu: t.in_menu, enabled: t.enabled !== false, note: tx("ontwerp op een bestaande pagina") })), ...d.page_list.map((p) => ({ key: p.key, title: p.title, path: p.path, in_menu: p.in_menu, enabled: p.enabled, note: p.design ? tx("1 op 1 uit het bestand") : tx("bewerkbare blokken") }))].map((p) => (
            <div className="si-pagerow" key={p.key}>
              <input defaultValue={p.title} aria-label={tx("Naam")} onBlur={(e) => { if (e.target.value.trim() && e.target.value.trim() !== p.title) savePage(p.key, { title: e.target.value }); }} />
              <small className="muted">{p.path} · {p.note}</small>
              <label className="check"><span className="switch"><input type="checkbox" checked={!!p.in_menu} onChange={(e) => savePage(p.key, { in_menu: e.target.checked })} /><span /></span><span>{tx("In menu")}</span></label>
              <label className="check"><span className="switch"><input type="checkbox" checked={p.enabled !== false} onChange={(e) => savePage(p.key, { enabled: e.target.checked })} /><span /></span><span>{tx("Zichtbaar")}</span></label>
              <a className="btn sm" href={p.path} target="_blank" rel="noreferrer">{tx("Bekijken")}</a>
            </div>
          ))}
        </div>
        {!d.page_list.length && <p className="muted" style={{ margin: 0 }}>{tx("Geen aparte pagina's gevonden. De startpagina is wel ingelezen.")}</p>}
      </div>
      <div>
        <strong>{tx("Iconen en afbeeldingen")} ({d.assets.length})</strong>
        <div className="si-assets">
          {d.assets.map((a) => (
            <figure key={a.media}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img loading="lazy" decoding="async" src={mediaUrl(a.url)} alt={a.name} />
              <figcaption><span className="badge">{tx(ROLE_NAME[a.role] || "Afbeelding")}</span></figcaption>
              <span className="row" style={{ flexWrap: "nowrap", gap: ".3rem" }}>
                <select value={pick[a.media] || (a.role !== "image" ? a.role : "logo")} onChange={(e) => setPick({ ...pick, [a.media]: e.target.value })}>
                  {ROLES.map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}
                </select>
                <button type="button" className="btn sm" onClick={() => use(a)}>{tx("Gebruik")}</button>
              </span>
            </figure>
          ))}
          {!d.assets.length && <p className="muted" style={{ margin: 0 }}>{tx("Geen afbeeldingen gevonden.")}</p>}
        </div>
        <small className="muted">{tx("De afbeeldingen staan ook in de mediabibliotheek (tag: import).")}</small>
      </div>
    </div>
  );
}

const PROFILE_LABEL = { normal: "Normaal", dating: "Dating", sporters: "Sporters", business: "Business", webshop: "Webshop" };

// The proposal made from the site: check and adjust it, then approve. Nothing is created before the approval.
function Proposal({ imp, onDone, onCancel, onPreview }) {
  const pr = imp.proposal;
  const [tab, setTab] = useState(pr.theme.ai ? "theme" : "profile");
  const [name, setName] = useState(pr.theme.name);
  const [profile, setProfile] = useState(pr.profile.key);
  const [useProfile, setUseProfile] = useState(true);
  const [pages, setPages] = useState(pr.pages.map((p, n) => ({ i: p.i, include: true, title: p.title, in_menu: p.in_menu, target: p.suggest || (n === homeTargetIndex(pr.pages) ? "home" : "") })));
  const [home, setHome] = useState(!!pr.home.title);
  const [assets, setAssets] = useState(pr.assets.map((a) => ({ file: a.file, include: true, role: a.role })));
  const [useTheme, setUseTheme] = useState(true);
  const [mods, setMods] = useState((pr.modules || []).map((m) => ({ key: m.key, include: m.include })));
  const [opts, setOpts] = useState({ prompt: "", mode: "clear", translate: (pr.languages || []).length > 0, render: "design" });
  const [direct, setDirect] = useState(true); // apply (build the pages with blocks) right after the import
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const setP = (i, patch) => setPages((l) => l.map((x) => (x.i === i ? { ...x, ...patch } : x)));
  const setA = (f, patch) => setAssets((l) => l.map((x) => (x.file === f ? { ...x, ...patch } : x)));
  const nPages = pages.filter((p) => p.include).length, nAssets = assets.filter((a) => a.include).length;

  const approve = async () => {
    setBusy(true); setErr("");
    try { const r = await api(`/siteimport/${imp.id}/approve/`, { method: "POST", body: { name, profile: useProfile ? profile : null, pages, home: { include: home }, assets, theme: { include: useTheme }, modules: mods } }); onDone(r, direct && pr.design ? { opts } : null); }
    catch (e) { setErr(errorText(e)); setBusy(false); }
  };

  return (
    <div className="card si-proposal" id="si-proposal">
      <div className="si-head">
        <div className="grow"><strong style={{ fontSize: "1.1rem" }}>{tx("Voorstel voor")} “{imp.name}”</strong><br /><small className="muted">{tx("Bron")}: {imp.source} · {tx("Bestanden in")} <code>{imp.folder}</code></small></div>
      </div>
      <p className="muted" style={{ margin: 0 }}>{tx("Controleer het voorstel. Er is nog niets aan je site veranderd: pas na je akkoord worden de pagina's en afbeeldingen aangemaakt.")}</p>
      {imp.notes?.some((n) => !String(n).startsWith("INFO: ")) && <div className="alert">{imp.notes.filter((n) => !String(n).startsWith("INFO: ")).join(" ")}</div>}
      {imp.notes?.some((n) => String(n).startsWith("INFO: ")) && <div className="alert ok">{imp.notes.filter((n) => String(n).startsWith("INFO: ")).map((n) => String(n).slice(6)).join(" ")}</div>}
      {pr.design && pr.pages.length > 0 && <p className="muted" style={{ margin: 0 }}>{tx("Koppel bij het tabblad Koppelen en verbeteren elke pagina aan een pagina van je website (bijvoorbeeld de startpagina), of laat hem een nieuwe pagina worden. Wat daar stond komt terug als je de import verwijdert.")}</p>}
      {pr.design && <div className="alert ok">{tx("De pagina's worden 1 op 1 overgenomen, met hun eigen opmaak. De header en footer van de site staan op die pagina's uit; zet ze aan bij de instellingen van de pagina.")}</div>}
      <Tabs value={tab} onChange={setTab} tabs={[...(pr.theme.ai ? [["theme", "Thema"]] : []), ["profile", "Profielen"], ["pages", "Pagina's", null, nPages + (home ? 1 : 0)], ...(pr.design && (pr.targets || []).length ? [["link", "Koppelen en verbeteren", null, pages.filter((p) => p.include && p.target).length]] : []), ["assets", "Afbeeldingen", null, nAssets], ...(pr.modules?.length ? [["modules", "Modules", null, mods.filter((m) => m.include).length]] : [])]} />

      {tab === "theme" && (
        <div className="form">
          <p className="muted" style={{ margin: 0 }}>{tx("easy2edit heeft uit de kleuren, lettertypen en vormen van het bestand een thema gemaakt.")} {pr.theme.description}</p>
          <div className="row" style={{ justifyContent: "flex-start", alignItems: "center" }}><strong>{pr.theme.name}</strong><Swatches colors={[pr.theme.values?.primary, pr.theme.values?.secondary, ...(pr.theme.palette || []).slice(0, 5)].filter((c, k, a) => c && a.indexOf(c) === k)} /></div>
          <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={useTheme} onChange={(e) => setUseTheme(e.target.checked)} /><span /></span><span>{tx("Thema maken")} <small className="muted">{tx("Het thema komt in de themabibliotheek en kan hierna met één klik worden gebruikt.")}</small></span></label>
        </div>
      )}

      {tab === "modules" && (
        <div className="form">
          <p className="muted" style={{ margin: 0 }}>{tx("Deze modules heeft de inhoud nodig om te werken. Ze worden aangezet bij je akkoord.")}</p>
          {pr.modules.map((m) => { const c = mods.find((x) => x.key === m.key); return (
            <label key={m.key} className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!!c?.include} onChange={(e) => setMods((l) => l.map((x) => (x.key === m.key ? { ...x, include: e.target.checked } : x)))} /><span /></span><span><strong>{tx(m.label)}</strong> <small className="muted">{m.reason}</small></span></label>); })}
        </div>
      )}

      {tab === "profile" && (
        <div className="form">
          <p className="muted" style={{ margin: 0 }}>{tx("Voorstel voor het type profielen op je site")}: <strong>{tx(PROFILE_LABEL[pr.profile.key])}</strong>. {tx(pr.profile.reason)}</p>
          <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={useProfile} onChange={(e) => setUseProfile(e.target.checked)} /><span /></span><span>{tx("Profieltype meenemen in dit thema")} <small className="muted">{tx("Zet de profielvelden van dit type aan wanneer je het thema gebruikt.")}</small></span></label>
          <div className="popup-presets">
            {imp.proposal.profile_options.map((k) => (
              <button key={k} type="button" disabled={!useProfile} className="card" onClick={() => setProfile(k)} style={{ textAlign: "left", borderColor: useProfile && profile === k ? "var(--blue)" : undefined }}>
                <strong>{tx(PROFILE_LABEL[k])} {k === pr.profile.key && <span className="badge ok">{tx("Voorstel")}</span>}</strong>
              </button>
            ))}
          </div>
        </div>
      )}

      {tab === "pages" && (
        <div className="form">
          {pr.home.title && <label className="check"><input type="checkbox" checked={home} onChange={(e) => setHome(e.target.checked)} /> <span><strong>{tx("Startpagina")}</strong>: {pr.home.title} <small className="muted">— {pr.home.preview}</small></span></label>}
          {pr.design && (
            <div className="si-pagelist">
              {pr.pages.map((p) => { const c = pages.find((x) => x.i === p.i); return (
                <div key={p.i} className="si-pagerow" style={{ opacity: c.include ? 1 : .5 }}>
                  <input type="checkbox" checked={c.include} onChange={(e) => setP(p.i, { include: e.target.checked })} aria-label={tx("Meenemen")} />
                  <div className="grow">
                    <input value={c.title} maxLength={80} onChange={(e) => setP(p.i, { title: e.target.value })} aria-label={tx("Titel")} />
                    <small className="muted"><code>{p.path}</code>{p.preview ? ` · ${p.preview}` : ""}</small>
                  </div>
                  <label className="check" title={c.target ? tx("Een pagina die op een bestaande pagina komt, staat niet in het menu") : ""}><input type="checkbox" checked={c.in_menu && !c.target} disabled={!c.include || !!c.target} onChange={(e) => setP(p.i, { in_menu: e.target.checked })} /> {tx("In menu")}</label>
                  <button type="button" className="btn sm" onClick={() => onPreview(p.i)}>{tx("Voorbeeld bekijken")}</button>
                </div>); })}
            </div>
          )}
          {!pr.design && <div className="table-wrap"><table>
            <thead><tr><th /><th>{tx("Titel")}</th><th>{tx(pr.design ? "Bestand" : "Adres op de oude site")}</th><th>{tx("In menu")}</th></tr></thead>
            <tbody>
              {pr.pages.map((p) => { const c = pages.find((x) => x.i === p.i); return (
                <tr key={p.i}>
                  <td><input type="checkbox" checked={c.include} onChange={(e) => setP(p.i, { include: e.target.checked })} /></td>
                  <td><input value={c.title} maxLength={80} onChange={(e) => setP(p.i, { title: e.target.value })} />{pr.design && <button type="button" className="btn sm" style={{ marginTop: ".3rem" }} onClick={() => onPreview(p.i)}>{tx("Voorbeeld bekijken")}</button>}<small className="muted">{p.preview}</small></td>
                  <td><code>{p.path}</code></td>
                  <td><input type="checkbox" checked={c.in_menu && !c.target} disabled={!c.include || !!c.target} onChange={(e) => setP(p.i, { in_menu: e.target.checked })} /></td>

                </tr>); })}
            </tbody>
          </table></div>}
          {!pr.pages.length && <p className="muted" style={{ margin: 0 }}>{tx("Geen aparte pagina's gevonden.")}</p>}
        </div>
      )}

      {tab === "link" && (
        <div>
        <PageMapper sources={pages.filter((p) => p.include).map((p) => ({ key: String(p.i), title: p.title, sub: pr.pages.find((x) => x.i === p.i)?.path }))} targets={pr.targets || []}
          map={Object.fromEntries(pages.filter((p) => p.include && p.target).map((p) => [String(p.i), p.target]))}
          onChange={(m) => setPages((l) => l.map((x) => ({ ...x, target: m[String(x.i)] || "" })))} freeLabel={tx("Nieuwe pagina maken")} />
        <ApplyOptions opts={opts} setOpts={setOpts} languages={pr.languages}
          needMode={pages.some((p) => p.include && p.target && ((pr.targets || []).find((t) => t.key === p.target) || {}).rows > 0)} canReplace={false} />
        <label className="check sec-toggle" style={{ marginTop: "1rem" }}><span className="switch"><input type="checkbox" checked={direct} onChange={(e) => setDirect(e.target.checked)} /><span /></span><span>{tx("Direct na het importeren toepassen")} <small className="muted">{tx("easy2edit bouwt de pagina's dan meteen op met blokken die je kunt aanpassen. Uit: de pagina's staan eerst als ontwerp en je past ze later toe.")}</small></span></label>
        </div>
      )}

      {tab === "assets" && (
        <div className="si-assets">
          {pr.assets.map((a) => { const c = assets.find((x) => x.file === a.file); return (
            <figure key={a.file} style={{ opacity: c.include ? 1 : .45 }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img loading="lazy" decoding="async" src={mediaUrl(a.url)} alt={a.name} />
              <label className="check"><input type="checkbox" checked={c.include} onChange={(e) => setA(a.file, { include: e.target.checked })} /> {a.name}</label>
              <select value={c.role} disabled={!c.include} onChange={(e) => setA(a.file, { role: e.target.value })}>
                {[["logo", "Logo"], ["logo_dark", "Logo (donker)"], ["favicon", "Favicon"], ["icon", "App-icoon"], ["og_image", "Deelafbeelding"], ["image", "Afbeelding"]].map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}
              </select>
            </figure>); })}
          {!pr.assets.length && <p className="muted" style={{ margin: 0 }}>{tx("Geen afbeeldingen gevonden.")}</p>}
        </div>
      )}

      {err && <div className="alert">{err}</div>}
      <div className="row" style={{ justifyContent: "flex-start" }}>
        <button className="btn primary" disabled={busy || !name.trim()} onClick={approve}>{busy ? tx("Bezig…") : direct && pr.design ? tx("Akkoord: importeren en toepassen") : tx("Akkoord: importeren")}</button>
        <button className="btn danger" disabled={busy} onClick={onCancel}>{tx("Weggooien")}</button>
      </div>
    </div>
  );
}

// The log of a long task (applying, reading): what was done (a check mark per finished step), what is going on now, how long it has been running and how long ago the last message was.
function ProgressLog({ prog }) {
  const [hist, setHist] = useState([]);
  const [now, setNow] = useState(Date.now());
  const started = useRef(Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  useEffect(() => { if (prog.step) setHist((h) => (h[h.length - 1]?.text === prog.step ? h : [...h.slice(-40), { t: Date.now(), text: prog.step }])); }, [prog.step]);
  const server = (prog.log || []).map((l) => ({ t: l.t * 1000, text: l.text }));
  const done = (server.length ? server : hist.slice(0, -1)).slice(-8);  // the finished steps; the step that runs now is the line below them
  const sec = (ms) => `${Math.floor(ms / 60000)}:${String(Math.floor((ms % 60000) / 1000)).padStart(2, "0")}`;
  const last = prog.updated ? now - prog.updated * 1000 : now - (hist[hist.length - 1]?.t || now);
  const running = prog.state === "running" && !prog.error;
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: ".35rem", fontSize: ".86rem" }} aria-live="polite">
      {done.map((l, n) => (
        <div key={n} className="muted" style={{ display: "flex", gap: ".5rem", alignItems: "baseline" }}>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ flex: "none", position: "relative", top: 2 }}><path d="M5 12l5 5 9-10" /></svg>
          <span>{tx(l.text)}</span>
        </div>
      ))}
      {running && prog.step && <div style={{ display: "flex", gap: ".5rem", alignItems: "baseline", fontWeight: 600 }}><span className="pulse-dot" style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--blue)", flex: "none", animation: "pulse-dot 1.1s ease-in-out infinite" }} /><span>{prog.step}</span></div>}
      {running && <small className="muted">{tx("Bezig sinds {0}", sec(now - started.current))} · {last > 8000 ? tx("laatste melding {0} geleden: dit onderdeel kost even tijd", `${Math.round(last / 1000)} s`) : tx("actief")}</small>}
      <style>{"@keyframes pulse-dot{0%,100%{opacity:.25}50%{opacity:1}}"}</style>
    </div>
  );
}

export default function SiteImport() {
  const { user } = useAuth();
  const L = lvl(user, "siteimport");
  const [tab, setTab] = useState("ai");  // the AI-creator comes first
  const pickWay = (a) => {  // the step plan (popup at "Nieuw ontwerp") chose another way: its tab opens
    setTab(a.tab || "ai");
    setTimeout(() => document.getElementById("si-new")?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
  };
  const [list, setList] = useState(null);
  const [folders, setFolders] = useState([]);
  const [url, setUrl] = useState("");
  const [themeName, setThemeName] = useState("");
  const [proposal, setProposal] = useState(null); // imp (with .proposal) being checked
  const [folder, setFolder] = useState("");
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState(null);
  const [open, setOpen] = useState(null);
  const [designId, setDesignId] = useState(""); // the website that the AI-creator is making or has made
  const [designOpen, setDesignOpen] = useState(false);
  useEffect(() => { // the link of a notification ("het ontwerp is klaar") opens that design
    try { const id = new URLSearchParams(window.location.search).get("design"); if (id && /^[0-9a-f-]{36}$/i.test(id)) { setDesignId(id); setDesignOpen(true); setTab("ai"); } } catch {}
  }, []);
  const zip = useRef(null);
  const htmlFile = useRef(null);

  const load = useCallback(() => api("/siteimport/").then((d) => { markImported(d.imports.length > 0); setList(d.imports); setOpen((o) => o ?? (d.imports.find((x) => x.apply?.pending) || {}).id ?? null); setFolders(d.folders); setFolder((f) => f || d.folders[0] || ""); }).catch((e) => setMsg({ ok: false, text: errorText(e) })), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { // an import that is being analysed in the background: the list refreshes by itself (also after a reload of the page)
    if (!(list || []).some((i) => i.status === "analysing" && !i.analyse?.error)) return undefined;
    const t = setInterval(load, 2500);
    return () => clearInterval(t);
  }, [list, load]);

  const run = async (label, fn, okText) => {
    setBusy(label); setMsg(null);
    try { const r = await fn(); await load(); setMsg({ ok: true, text: okText ? okText(r) : tx("Klaar.") }); return r; }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    finally { setBusy(""); }
  };
  const done = (r) => tx("\"{0}\" is ingelezen. Controleer hieronder het voorstel; pas na je akkoord wordt er iets aangemaakt.", r.name);
  // An import with this name already exists (it was done before): ask whether to overwrite it. true = go on, false = stop.
  const askOverwrite = async (name, auto = false) => { // auto: a live redesign of the same concept replaces its earlier import without asking
    const nm = String(name || "").trim().toLowerCase();
    if (!nm) return true;
    let old = [];
    try { old = ((await api("/siteimport/")).imports || []).filter((x) => String(x.name || "").trim().toLowerCase() === nm); } catch { return true; }
    if (!old.length) return true;
    const what = auto ? "overwrite" : await confirmDialog(tx("Er is al een import met de naam \"{0}\". Wil je die overschrijven?", String(name).trim()), {
      title: tx("Bestaande import"), okLabel: tx("Doorgaan"), cancelLabel: tx("Annuleren"),
      choices: [{ value: "overwrite", label: tx("Overschrijven"), hint: tx("De oude import wordt verwijderd en wat hij had veranderd wordt teruggezet. Daarna wordt de nieuwe gemaakt.") },
        { value: "both", label: tx("Allebei bewaren"), hint: tx("De oude import blijft staan; de nieuwe komt ernaast.") }],
    });
    if (!what) return false;
    if (what === "overwrite") {
      try { for (const o of old) await api(`/siteimport/${o.id}/`, { method: "DELETE" }); await load(); if (!auto) setMsg({ ok: true, text: tx("De oude import \"{0}\" is verwijderd.", String(name).trim()) }); }
      catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; }
    }
    return true;
  };
  const start = async (body) => {
    if (!(await askOverwrite(body instanceof FormData ? body.get("name") : body?.name))) return;
    if (body instanceof FormData && body.get("kind") === "html") return startHtml(body); // the analysis by easy2edit runs in the background: with a progress bar
    return run("import", () => api("/siteimport/", { method: "POST", body }), done).then((r) => { if (r) { setProposal(r); showProposal(); } });
  };
  // Waits until the analysis of an import is ready, and shows how far it is (the part from..to of the bar).
  const waitForProposal = async (id, from = 8, to = 100) => {
    const t0 = Date.now();
    let fails = 0;
    for (;;) {
      if (cancelRef.current.requested) throw new Error("Geannuleerd");
      let d = null;
      try { d = await api(`/siteimport/${id}/`); fails = 0; } catch (e) { if (++fails > 6) throw e; } // a broken connection for a moment is not the end
      if (d) {
        const a = d.analyse || {};
        if (a.error) throw new Error(a.error);
        if (d.status === "proposal" && d.proposal?.theme) return d;
        setProg((p) => ({ ...(p || {}), percent: from + ((to - from) * (a.percent || 0)) / 100, step: a.step ? tx(a.step) : p?.step }));
      }
      if (Date.now() - t0 > 20 * 60 * 1000) throw new Error(tx("Het analyseren duurt te lang. Probeer het straks nog eens."));
      await new Promise((r) => setTimeout(r, 1500));
    }
  };
  const startHtml = async (fd) => {
    setBusy(""); setMsg(null);
    cancelRef.current = { requested: false, importId: null, phase: "upload", abort: null, drop: true };
    setProg({ title: tx("Inlezen"), name: String(fd.get("name") || "") || tx("Ontwerp"), percent: 0, step: tx("Uploaden…"), error: "", built: [], state: "running" });
    try {
      const r = await apiUpload("/siteimport/", fd, (pct) => setProg((p) => ({ ...(p || {}), percent: pct * 0.08, step: `${tx("Uploaden…")} ${pct}%` })), cancelRef.current);
      cancelRef.current.importId = r.id; cancelRef.current.phase = "analyse";
      const d = await waitForProposal(r.id, 8, 100);
      setProg(null); await load(); setProposal(d); showProposal();
      setMsg({ ok: true, text: tx("\"{0}\" is ingelezen. Controleer hieronder het voorstel; pas na je akkoord wordt er iets aangemaakt.", d.name) });
    } catch (e) { if (cancelRef.current.requested) return; setProg((p) => ({ ...(p || {}), error: errorText(e), state: "error" })); await load(); }
  };
  const importZip = (e) => { const f = e.target.files[0]; e.target.value = ""; if (!f) return; const fd = new FormData(); fd.append("kind", "zip"); fd.append("file", f); fd.append("name", themeName); start(fd); };
  const importHtml = (e) => { const fl = Array.from(e.target.files || []); e.target.value = ""; if (!fl.length) return; const fd = new FormData(); fd.append("kind", "html"); fl.forEach((f) => fd.append("file", f)); fd.append("name", themeName); start(fd); };
  const showProposal = () => setTimeout(() => document.getElementById("si-proposal")?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);  // the proposal stands above the list: bring it into view
  const cancelRef = useRef({ requested: false, importId: null, phase: "", abort: null, drop: false }); // Annuleren: what is going on, so it can be stopped and (for a new import) removed again
  const resumeProg = () => { const id = cancelRef.current.importId; if (id) runApply({ id, name: prog?.name }, null, { resume: true }); }; // go on where the work stopped: the results that were ready are used again
  const [prog, setProg] = useState(null); // {name, percent, step, error, built}: the progress of an application (Toepassen)
  useBusy("import", !!prog && !prog.error && !prog.built && prog.percent < 100); // an import or an application is running: no automatic logout
  const applyImport = (i) => { // the columns to link the pages are in the details of the import
    setOpen(i.id);
    setTimeout(() => document.getElementById(`si-map-${i.id}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 250);
  };
  const runApply = async (i, map, opts = {}, range = [0, 100]) => { // range: the part of the bar that this step has (a design that is applied also has the reading and the proposal)
    if (cancelRef.current.importId !== i.id) cancelRef.current = { requested: false, importId: i.id, phase: "apply", abort: null, drop: false }; // an application of an existing import: Annuleren only stops it
    cancelRef.current.phase = "apply";
    const mix = (st) => (p) => ({ ...p, ...st, percent: range[0] + ((st.percent || 0) * (range[1] - range[0])) / 100 });
    setProg((p) => ({ title: p?.title, name: i.name, percent: range[0] + 1, step: tx("Starten…"), error: "", built: [], state: "running" }));
    try {
      let st = await api(`/siteimport/${i.id}/apply/`, { method: "POST", body: { ...(opts.resume ? { resume: true } : {}), ...(map ? { map } : {}), mode: opts.mode || "clear", prompt: opts.prompt || "", translate: !!opts.translate, render: opts.render || "design", options: opts.options || {} } });
      setProg(mix(st));
      while (st.state === "running" && !st.stale) {
        await new Promise((r) => setTimeout(r, 1500));
        if (cancelRef.current.requested) return;
        st = await api(`/siteimport/${i.id}/apply/`);
        if (cancelRef.current.requested) return;
        setProg(mix(st));
      }
      if (st.state === "running") setProg((p) => ({ ...p, error: st.resumable ? tx("De server reageert niet meer. Wat al klaar was is bewaard: je kunt verdergaan waar je gebleven was.") : tx("De server reageert niet meer. Probeer het straks nog eens.") }));
    } catch (e) { if (cancelRef.current.requested) return; setProg((p) => ({ ...p, error: errorText(e), state: "error" })); }
    await load();
  };
  // The files of a design as the form of the html import: the pages, the css, the svg's and the photos that the pages use.
  const buildImportForm = async (job) => {
    const fd = new FormData(); fd.append("kind", "html"); fd.append("name", job.name);
    const made = new Set((job.pages || []).map((p) => p.file)); // the pages that are ticked in the menu of the wizard: the others are not imported
    Object.entries(job.files).filter(([n]) => !n.endsWith(".html") || !made.size || made.has(n)).forEach(([n, c]) => fd.append("file", new File([c], n.split("/").pop(), { type: n.endsWith(".svg") ? "image/svg+xml" : n.endsWith(".css") ? "text/css" : "text/html" })));
    Object.entries(job.translation_files || {}).forEach(([code, d]) => fd.append("file", new File([JSON.stringify(d)], `vertalingen-${code}.json`, { type: "application/json" }))); // the supplied translations of the ZIP
    for (const [stem, s] of Object.entries(job.brief?.shots || {})) { // how the AI that made the design saw each page: the reference for the import
      try { const blob = await (await fetch(mediaUrl(s.url))).blob(); fd.append("file", new File([blob], `shot--${stem}.jpg`, { type: "image/jpeg" })); } catch { /* the design is imported without it */ }
    }
    const all = Object.values(job.files).join("\n");
    for (const p of job.brief?.photos || []) { // only the photos that the pages use
      if (!all.includes(p.file)) continue;
      try { const blob = await (await fetch(mediaUrl(p.url))).blob(); fd.append("file", new File([blob], p.file, { type: blob.type })); } catch { /* the photo stays in the media library */ }
    }
    return fd;
  };
  // Toepassen: the design becomes the pages of the website at once: read in, the proposal is approved as it was made, and the pages are built with their content (progress in the window).
  const applyDesign = async (job, o = {}) => {
    const wname = String(job.brief?.name || "").trim();
    if (!wname) { setDesignOpen(true); setMsg({ ok: false, text: tx("Geef de website een naam. De naam van de website is verplicht.") }); return; }
    if (!(await askOverwrite(wname, !!o.live))) return;
    if (!o.live) setDesignOpen(false); // a live redesign keeps the concept open: you go on adjusting it
    setTab("html");
    cancelRef.current = { requested: false, importId: null, phase: "upload", abort: null, drop: true };
    setProg({ title: tx("Toepassen"), name: wname, percent: 1, step: tx("Het ontwerp klaarzetten…"), error: "", built: [], state: "running" });
    try {
      const fd = await buildImportForm(job);
      const r = await apiUpload("/siteimport/", fd, (pct) => setProg((p) => ({ ...(p || {}), percent: pct * 0.05, step: `${tx("Uploaden…")} ${pct}%` })), cancelRef.current);
      cancelRef.current.importId = r.id; cancelRef.current.phase = "analyse";
      const got = await waitForProposal(r.id, 5, 40); // easy2edit reads the design and makes the proposal: 5 - 40 %
      const pr = got.proposal;
      if (!pr) throw new Error(tx("Het ontwerp kon niet worden ingelezen."));
      setProg((p) => ({ ...p, percent: 42, step: tx("Pagina's, afbeeldingen en modules vastleggen…") }));
      let installNote = "";
      if (o.installation) { // the standard installation: its modules, plugins and demo data (pages that have content are not replaced)
        setProg((p) => ({ ...p, percent: 43, step: tx("De standaard installatie uitvoeren…") }));
        try { await api(`/system/presets/${o.installation}/apply/`, { method: "POST", body: { overwrite_pages: false } }); installNote = tx("Standaard installatie uitgevoerd"); }
        catch (e) { installNote = `${tx("De standaard installatie kon niet worden uitgevoerd")}: ${errorText(e)}`; }
      }
      let photoNote = "";
      const wantKinds = Object.entries(o.demoPhotos || {}).filter(([, v]) => v).map(([k]) => k);
      for (const kind of wantKinds) { // the drawn demo pictures (articles, media, users) become free photos of the web, one batch at a time
        let guard = 0, done = 0, last = null;
        try {
          for (;;) {
            setProg((p) => ({ ...p, percent: 43.5, step: `${tx("Foto's van de demo-gegevens vervangen")}: ${tx(kind === "products" ? "artikelen" : kind === "users" ? "gebruikers" : "media")} (${done})…` }));
            last = await api(`/sitecreator/${job.id}/demo-photos/`, { method: "POST", body: { kind } });
            done += last.done || 0;
            if (!last.left || !last.done || ++guard > 30) break;
          }
          photoNote = [photoNote, `${tx(kind === "products" ? "artikelen" : kind === "users" ? "gebruikers" : "media")}: ${done} ${tx("foto's vervangen")}`].filter(Boolean).join(", ");
        } catch (e) { photoNote = [photoNote, `${tx("Foto's vervangen mislukt")}: ${errorText(e)}`].filter(Boolean).join(", "); break; }
      }
      if (photoNote) installNote = [installNote, photoNote].filter(Boolean).join(" · ");
      const off = o.off || [];
      const ap = await api(`/siteimport/${r.id}/approve/`, { method: "POST", body: {
        name: wname, profile: pr.profile?.key || null,
        pages: (pr.pages || []).map((p, i) => ({ i: p.i ?? i, include: true, title: p.title, in_menu: p.in_menu, target: p.suggest || (i === homeTargetIndex(pr.pages, true) ? "home" : "") })),
        home: { include: !!pr.home?.title }, assets: (pr.assets || []).map((a) => ({ file: a.file, include: true, role: a.role })), theme: { include: false }, // (the theme of an own style is made from the choices of the step plan, below)
        modules: (pr.modules || []).map((m) => ({ key: m.key, include: o.modules !== false && !!m.include && !off.includes(m.key) })) } });
      let themeNote = "";
      if (o.theme !== false && !job.brief?.theme) { // an own style: a theme with that style, named after the website
        setProg((p) => ({ ...p, percent: 44, step: tx("Het thema met jouw stijl maken…") }));
        try { const t = await api(`/sitecreator/${job.id}/theme/`, { method: "POST", body: { use: o.useTheme !== false } }); themeNote = `${tx("Thema gemaakt")}: ${t.name}${t.used ? ` (${tx("in gebruik")})` : ""}`; }
        catch (e) { themeNote = `${tx("Het thema kon niet worden gemaakt")}: ${errorText(e)}`; }
      }
      await load(); setOpen(ap.id);
      await runApply(ap, null, { render: o.render || "blocks", mode: "clear", prompt: "", translate: !!o.translate }, [45, 100]); // the pages are built: 45 - 100 %
      if (!cancelRef.current.requested) api(`/sitecreator/${job.id}/identity/`, { method: "POST", body: {} }).catch(() => {}); // the footer and the details of the website follow the design (name, text, address, phone, e-mail)
      if (themeNote || installNote) setProg((p) => (p ? { ...p, themeNote: [themeNote, installNote].filter(Boolean).join(" · ") } : p));
      if (!cancelRef.current.requested) api(`/sitecreator/${job.id}/`, { method: "PATCH", body: { live: true } }).catch(() => {}); // from now on the concept is adjusted "live"
    } catch (e) { if (cancelRef.current.requested) return; setProg((p) => ({ ...(p || { name: job.name, percent: 0, built: [] }), error: errorText(e), state: "error" })); }
  };
  // Annuleren: stops the reading or the building. Something that was made new by this run is taken away again (nothing stays behind); an application of an existing import only stops.
  const cancelProg = async () => {
    const c = cancelRef.current;
    if (c.requested) return;
    // Annuleren: the work stops where it is. What was ready is kept to go on later, or everything is thrown away.
    let what;
    if (c.phase !== "apply") { // uploading or reading: nothing to go on from; Annuleren as it was
      if (!(await confirmDialog(c.drop && c.importId ? tx("Annuleren? Alles wat al is gemaakt wordt weer weggehaald.") : tx("Annuleren? Het inlezen stopt."), { title: tx("Annuleren"), okLabel: tx("Ja, annuleren") }))) return;
      what = c.drop && c.importId ? "delete" : "keep";
    } else what = await confirmDialog(tx("Het toepassen stopt. Wil je later verdergaan waar je gebleven was?"), {
      title: tx("Annuleren"), okLabel: tx("Annuleren"), cancelLabel: tx("Doorgaan met toepassen"),
      choices: [{ value: "keep", label: tx("Ja, later verdergaan"), hint: tx("Wat al klaar is wordt bewaard. Je gaat verder met de knop Verder gaan bij de import.") },
        { value: "delete", label: tx("Nee, alles verwijderen"), hint: c.drop && c.importId ? tx("Alles wat al is gemaakt wordt weer weggehaald.") : tx("De bewaarde voortgang wordt weggegooid. Wat al op de pagina's staat blijft; verwijder de import om dat terug te zetten.") }],
    });
    if (!what) return;
    const drop = what === "delete" && !!(c.drop && c.importId);
    c.requested = true;
    setProg((p) => ({ ...(p || {}), step: tx("Bezig met annuleren…"), cancelling: true }));
    try {
      c.abort?.();
      if (c.phase === "apply" && c.importId) {
        await api(`/siteimport/${c.importId}/apply/`, { method: "POST", body: { cancel: true } });
        for (let n = 0; n < 100; n += 1) { const st = await api(`/siteimport/${c.importId}/apply/`); if (st.state !== "running") break; await new Promise((r) => setTimeout(r, 1500)); }
      }
      if (drop) await api(`/siteimport/${c.importId}/`, { method: "DELETE" });
      else if (what === "delete" && c.importId) await api(`/siteimport/${c.importId}/apply/`, { method: "POST", body: { discard: true } });
      setMsg({ ok: true, text: drop ? tx("Geannuleerd. Er is niets achtergebleven.") : what === "keep" ? tx("Gestopt. Je voortgang is bewaard: ga verder met de knop Verder gaan bij de import.") : tx("Geannuleerd. De bewaarde voortgang is weggegooid.") });
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setProg(null); setProposal(null); await load();
  };
  const [shown, setShown] = useState(null); // {title, path}: a page of the site in a window
  const [view, setView] = useState(null); // the design of one page, to look at
  const openPreview = async (id, n) => { try { setView(await api(`/siteimport/${id}/preview/${n}/`)); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } };
  const review = async (i) => { try { setProposal(await api(`/siteimport/${i.id}/`)); showProposal(); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } };
  const cancelProposal = async (i) => {
    if (!(await confirmDialog(tx("Dit voorstel weggooien? De ingelezen bestanden worden verwijderd."), { danger: true, title: tx("Voorstel weggooien"), okLabel: tx("Weggooien") }))) return;
    await run("cancel", () => api(`/siteimport/${i.id}/`, { method: "DELETE" }), () => tx("Weggegooid."));
    setProposal(null);
  };
  const approved = async (r, req) => { setProposal(null); await load(); setOpen(r.id); if (req) { runApply(r, null, req.opts); return; } const where = [...(r.targets || []).map((t) => `${t.title} (${t.path})`), ...(r.page_list || []).map((p) => `${p.title} (${p.path})`)]; setMsg({ ok: true, text: tx("Import \"{0}\" is aangemaakt in de map {1}.", r.name, r.folder) + (where.length ? " " + tx("Je vindt de pagina's hier:") + " " + where.join(", ") : "") }); };
  const toggle = (i, what, on) => run(what + i.id, () => api(`/siteimport/${i.id}/${what}/`, { method: "POST", body: { apply: on } }), () => (on ? tx("Gebruikt.") : tx("Teruggezet.")));
  const remove = async (i) => {
    if (!(await confirmDialog(tx("\"{0}\" verwijderen? De {1} pagina's en de {2} afbeeldingen die hiervan zijn ingelezen worden ook verwijderd. Het profieltype en de startpagina gaan terug naar hoe ze waren.", i.name, i.pages, i.images), { danger: true, title: tx("Import verwijderen"), okLabel: tx("Verwijderen") }))) return;
    await run("del" + i.id, () => api(`/siteimport/${i.id}/`, { method: "DELETE" }), (r) => [tx("Verwijderd, met alles wat ervan was ingelezen."), ...(r?.done || []).map((x) => tx(x)), ...(r?.leftovers || []).map((x) => tx(x)), ...(r?.problems || []).map((x) => tx(x)), r?.advice ? tx(r.advice) : ""].filter(Boolean).join(" "));
    if (open === i.id) setOpen(null);
  };

  if (L < 1) return <p className="muted">{tx("Geen toegang.")}</p>;
  const canManage = L >= 3;
  return (
    <>
      <div className="page-head">
        <div>
          <h1>{tx("Website ontwerpen")}</h1>
          <p className="muted" style={{ margin: 0 }}>{tx("Ontwerp je website in een gesprek met de AI. Een bestaande website, een ontwerp, een ZIP, een map of een voorbeeldadres neem je mee via de wizard. Niets verandert op je site totdat je het zelf aanzet, en alles is weer te verwijderen.")}</p>
        </div>
      </div>
      {msg && <div className={msg.ok ? "alert ok" : "alert"} style={{ marginBottom: "1rem" }}>{msg.text}</div>}

      {canManage && (
        <Collapsible id="si-new" title={tx("AI chat build")} defaultOpen>
          {tab !== "ai" && <div style={{ display: "flex", flexDirection: "column", gap: ".6rem", marginBottom: ".4rem" }}>
            <div><button type="button" className="btn sm" onClick={() => setTab("ai")}>← {tx("Terug naar de AI chat build")}</button></div>
            <label style={{ maxWidth: 420, marginBottom: ".75rem" }}>{tx("Naam van de import")} <small className="muted">{tx("ook de naam van de map met alle bestanden")}</small><input value={themeName} maxLength={120} onChange={(e) => setThemeName(e.target.value)} placeholder={tx("bv. Bakkerij De Zon")} /></label>
          </div>}
          {tab === "url" && (
            <form className="row" style={{ flexWrap: "nowrap", alignItems: "end", marginTop: ".75rem" }} onSubmit={(e) => { e.preventDefault(); start({ kind: "url", url, name: themeName }); }}>
              <label style={{ flex: 1 }}>{tx("Adres van de website")}<input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.voorbeeld.nl" required /></label>
              <button className="btn primary" disabled={!!busy}>{busy === "import" ? tx("Bezig met inlezen…") : tx("Analyseren")}</button>
            </form>
          )}
          {tab === "folder" && (
            <div className="row" style={{ flexWrap: "nowrap", alignItems: "end", marginTop: ".75rem" }}>
              <label style={{ flex: 1 }}>{tx("Map")}
                <select value={folder} onChange={(e) => setFolder(e.target.value)} disabled={!folders.length}>{folders.length ? folders.map((f) => <option key={f} value={f}>{f}</option>) : <option>{tx("Geen mappen gevonden")}</option>}</select>
              </label>
              <button className="btn" type="button" onClick={load}>{tx("Verversen")}</button>
              <button className="btn primary" disabled={!!busy || !folder} onClick={() => start({ kind: "folder", folder, name: themeName })}>{busy === "import" ? tx("Bezig met inlezen…") : tx("Analyseren")}</button>
            </div>
          )}
          {tab === "zip" && (
            <div style={{ marginTop: ".75rem" }}>
              <div className="dropzone" role="button" tabIndex={0} onClick={() => zip.current.click()} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && zip.current.click()}
                onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); importZip({ target: { files: e.dataTransfer.files, value: "" } }); }}>
                <span>{busy === "import" ? tx("Bezig met inlezen…") : tx("Sleep het ZIP-bestand van de site hierheen of klik om te kiezen")}</span>
                <input ref={zip} type="file" accept=".zip,application/zip" hidden onChange={importZip} />
              </div>
            </div>
          )}
          {tab === "html" && (
            <div style={{ marginTop: ".75rem" }}>
              <div className="dropzone" role="button" tabIndex={0} onClick={() => htmlFile.current.click()} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && htmlFile.current.click()}
                onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); importHtml({ target: { files: e.dataTransfer.files, value: "" } }); }}>
                <span>{busy === "import" ? tx("easy2edit leest de bestanden en maakt het voorstel… dit duurt even.") : tx("Sleep één of meer html-bestanden hierheen (met eventueel de css en de afbeeldingen) of klik om te kiezen")}</span>
                <input ref={htmlFile} type="file" multiple accept=".html,.htm,.css,image/*,text/html" hidden onChange={importHtml} />
              </div>
            </div>
          )}
          {tab === "ai" && <AiCreatorHome onWay={pickWay} importsEmpty={list ? list.length === 0 : null} refreshKey={designOpen} onOpen={(id) => { setDesignId(id); setDesignOpen(true); }} />}
          <small className="muted" style={{ display: "block", marginTop: ".6rem" }}>
            {tab === "ai" ? tx("easy2edit ontwerpt de pagina's met illustraties; foto's voeg je daarna zelf toe in de mediabibliotheek. Het ontwerpen kost AI-tegoed. Er is pas iets aangemaakt na je akkoord bij het importeren.") : tab === "html" ? tx("Eén of meer html-bestanden, elk bestand wordt een pagina met precies dezelfde opmaak. Sleep de css en de afbeeldingen er ook bij. easy2edit maakt het thema met de kleuren, geeft de pagina's een naam en zet de modules aan die nodig zijn. Eerst zie je het voorstel; er is pas iets aangemaakt na je akkoord.") : tab === "folder" ? tx("Zet de map van de andere site in de map \"imports\" naast de backend (bijvoorbeeld backend/imports/mijnsite). Er moet een index.html in staan.") : tab === "zip" ? tx("Een ZIP met de html-, css- en afbeeldingsbestanden van de site, met een index.html.") : tx("Alleen openbare websites. Er worden maximaal 12 pagina's en 40 afbeeldingen ingelezen.")}
          </small>
        </Collapsible>
      )}

      {designOpen && designId && typeof document !== "undefined" && <AiCreatorPopup jobId={designId} onClose={() => setDesignOpen(false)} onImport={async (job) => { // the files of the design (and the photos that it uses) go through the normal html import: first a proposal that you check
        const fd = await buildImportForm(job);
        setDesignOpen(false); setTab("html"); start(fd);
      }} onApply={applyDesign} />}
      {prog && typeof document !== "undefined" && createPortal(
        <div className="pb-objback">
          <div className="pb-objpop" role="dialog" aria-label={tx("Toepassen")} style={{ width: "min(620px, 94vw)" }}>
            <div className="pb-objhead"><strong>{prog.title || tx("Toepassen")}: {prog.name}</strong><span style={{ flex: 1 }} />{prog.state !== "running" && <button type="button" className="pb-panelx" onClick={() => setProg(null)} aria-label={tx("Sluiten")}>×</button>}</div>
            <div style={{ padding: "1rem 1.2rem 1.4rem", display: "flex", flexDirection: "column", gap: ".8rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between" }}><span>{prog.error ? tx("Mislukt") : prog.step}</span><strong>{Math.round(prog.percent || 0)} %</strong></div>
              <div style={{ height: 10, borderRadius: 999, background: "var(--line)", overflow: "hidden" }}><div style={{ width: `${Math.max(2, Math.min(100, prog.percent || 0))}%`, height: "100%", background: prog.error ? "var(--danger)" : "var(--blue)", transition: "width .4s" }} /></div>
              <ProgressLog prog={prog} />
              {prog.error && <div className="alert">{prog.error}</div>}
              {prog.state === "done" && prog.warning && <div className="alert">{prog.warning}</div>}
              {prog.state === "done" && prog.themeNote && <div className="alert ok">{prog.themeNote}</div>}
              {prog.state === "done" && <div className="alert ok">{tx("Klaar. De pagina's zijn opgebouwd:")} {(prog.built || []).map((b) => <a key={b.path} href={b.path} target="_blank" rel="noreferrer" style={{ marginLeft: ".4rem" }}>{b.title}</a>)}</div>}
              {prog.state !== "running" && prog.state !== "done" && prog.resumable && <div className="alert ok" role="status">{tx("Je voortgang is bewaard: {0} pagina's geanalyseerd en {1} blokken opgebouwd. Bij verdergaan worden die niet opnieuw gedaan.", prog.resumable.pages, prog.resumable.blocks)} <button type="button" className="btn primary" style={{ marginLeft: ".6rem" }} onClick={resumeProg}>{tx("Verder gaan waar je gebleven was")}</button></div>}
              {prog.state === "running" && <div className="row" style={{ justifyContent: "flex-end" }}><button type="button" className="btn danger" disabled={!!prog.cancelling} onClick={cancelProg}>{prog.cancelling ? tx("Bezig met annuleren…") : tx("Annuleren")}</button></div>}
              {prog.state !== "running" && <div className="row" style={{ justifyContent: "flex-start" }}>
                {prog.state === "done" && !prog.error && (prog.built || []).map((b, n, all) => <a key={b.path} className={`btn${n === 0 ? " primary" : ""}`} href={b.path}>{all.length > 1 ? `${tx("Ga naar")} ${b.title}` : tx("Ga naar pagina")}</a>)}
                <button className="btn" onClick={() => setProg(null)}>{tx("Sluiten")}</button>
              </div>}
            </div>
          </div>
        </div>, document.body)}
      {shown && typeof document !== "undefined" && createPortal(
        <DevicePopup title={`${tx("Pagina")}: ${shown.title}`} sub={shown.path} link={shown.path} onClose={() => setShown(null)}>
          <iframe title={shown.title} src={shown.path} style={{ display: "block", width: "100%", height: "100%", border: 0, background: "#fff" }} />
        </DevicePopup>, document.body)}
      {view && typeof document !== "undefined" && createPortal(
        <DevicePopup title={`${tx("Voorbeeld")}: ${view.title}`} onClose={() => setView(null)} scrollHere>
          <DesignFrame html={view.design} title={view.title} />
        </DevicePopup>, document.body)}
      {proposal && proposal.status === "proposal" && proposal.proposal?.theme && <Proposal key={proposal.id} imp={proposal} onDone={approved} onCancel={() => cancelProposal(proposal)} onPreview={(n) => openPreview(proposal.id, n)} />}

      <Collapsible id="si-list" title={`${tx("Geïmporteerde sites")} (${list?.length ?? 0})`} defaultOpen>
        {!list && <Busy />}
        {list && !list.length && <p className="muted" style={{ margin: 0 }}>{tx("Nog niets geïmporteerd.")}</p>}
        {(list || []).filter((i) => i.status === "analysing").map((i) => (
          <div key={i.id} className="card si-card">
            <div className="si-head"><div className="grow"><strong style={{ fontSize: "1.05rem" }}>{i.name}</strong> <span className={i.analyse?.error ? "badge off" : "badge"}>{i.analyse?.error ? tx("Mislukt") : tx("Bezig met analyseren…")}</span><br /><small className="muted">{i.source}</small></div></div>
            {i.analyse && !i.analyse.error && (
              <div className="progress" role="progressbar" aria-valuenow={Math.round(i.analyse.percent || 0)} aria-valuemin={0} aria-valuemax={100}>
                <div className="progress-top"><span>{tx(i.analyse.step || "Bezig…")}</span><strong>{Math.round(i.analyse.percent || 0)}%</strong></div>
                <div className="progress-track"><i style={{ width: `${Math.max(2, i.analyse.percent || 0)}%` }} /></div>
              </div>
            )}
            {i.analyse?.error && <div className="alert">{i.analyse.error}</div>}
            <div className="row" style={{ justifyContent: "flex-start" }}><button className="btn" onClick={load}>{tx("Verversen")}</button><button className="btn danger" onClick={() => cancelProposal(i)}>{tx("Weggooien")}</button></div>
          </div>
        ))}
        {(list || []).filter((i) => i.status === "proposal").map((i) => (
          <div key={i.id} className="card si-card">
            <div className="si-head"><div className="grow"><strong style={{ fontSize: "1.05rem" }}>{i.name}</strong> <span className="badge off">{tx("Wacht op controle")}</span><br /><small className="muted">{i.source} · <code>{i.folder}</code></small></div></div>
            <div className="row" style={{ justifyContent: "flex-start" }}><button className="btn primary" onClick={() => review(i)}>{tx("Voorstel bekijken")}</button><button className="btn danger" onClick={() => cancelProposal(i)}>{tx("Weggooien")}</button></div>
          </div>
        ))}
        {(list || []).filter((i) => i.status !== "proposal" && i.status !== "analysing").map((i) => (
          <div key={i.id} className="card si-card">
            <div className="si-head">
              <div className="grow">
                <strong style={{ fontSize: "1.05rem" }}>{i.name}</strong> <span className="badge">{tx(i.kind === "url" ? "Website" : i.kind === "zip" ? "ZIP" : i.kind === "html" ? "HTML" : "Map")}</span> <StatusBadge imp={i} />
                <br /><small className="muted">{i.source} · {tx("map")} <code>{i.folder}</code> · {new Date(i.created_at).toLocaleString()}</small>
              </div>
              <Swatches colors={[i.theme.primary, i.theme.secondary, ...(i.theme.palette || []).slice(0, 4)].filter((c, k, a) => c && a.indexOf(c) === k)} />
            </div>
            <div className="si-stats">
              <span><strong>{i.pages}</strong> {tx("pagina's")}</span><span><strong>{i.images}</strong> {tx("afbeeldingen")}</span>
              {i.theme.profile && <span className="badge">{tx("Profielen")}: {tx(PROFILE_LABEL[i.theme.profile])}</span>}
              {i.theme.modules?.length > 0 && <span className="badge ok">{tx("Modules aangezet")}: {i.theme.modules.join(", ")}</span>}
            </div>
            <div className="row" style={{ justifyContent: "flex-start" }}>
              {canManage && (i.theme.profile || i.theme.has_values) && (i.theme.applied
                ? <button className="btn" disabled={!!busy} onClick={() => toggle(i, "theme", false)}>{tx(i.theme.has_values ? "Thema terugzetten" : "Profieltype terugzetten")}</button>
                : <button className="btn primary" disabled={!!busy} onClick={() => toggle(i, "theme", true)}>{tx(i.theme.has_values ? "Thema gebruiken" : "Profieltype gebruiken")}</button>)}
              {canManage && i.home.exists && (i.home.applied
                ? <button className="btn" disabled={!!busy} onClick={() => toggle(i, "home", false)}>{tx("Startpagina terugzetten")}</button>
                : <button className="btn" disabled={!!busy} onClick={() => toggle(i, "home", true)}>{tx("Startpagina overnemen")}</button>)}
              <button className="btn" onClick={() => setOpen(open === i.id ? null : i.id)}>{open === i.id ? tx("Sluiten") : tx("Pagina's en afbeeldingen")}</button>
              {canManage && i.apply?.resumable && i.apply?.state !== "done" && <button className="btn primary" disabled={!!busy || !!prog} title={`${i.apply.resumable.pages} ${tx("pagina's geanalyseerd")}, ${i.apply.resumable.blocks} ${tx("blokken opgebouwd")}`} onClick={() => { cancelRef.current = { requested: false, importId: i.id, phase: "apply", abort: null, drop: false }; runApply(i, null, { resume: true }); }}>{tx("Verder gaan waar je gebleven was")}</button>}
              {canManage && i.apply?.pending && <button className="btn primary" disabled={!!busy || !!prog} onClick={() => applyImport(i)}>{i.apply?.state === "done" ? tx("Opnieuw toepassen") : tx("Toepassen")}</button>}
              {(i.paths || []).map((x, k) => <button key={`${x.path}-${k}`} className="btn" onClick={() => setShown(x)}>{tx("Pagina bekijken")}: {x.title}</button>)}
              {canManage && <button className="btn danger" disabled={!!busy} onClick={() => remove(i)}>{tx("Verwijderen")}</button>}
            </div>
            {open === i.id && <Detail imp={i} onChanged={load} onApply={runApply} busy={!!busy || !!prog} />}
          </div>
        ))}
      </Collapsible>
    </>
  );
}
