// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { Fragment, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { tx } from "../lib/t";
import MenuEditorPopup from "./MenuEditorPopup";
import NewPagePopup from "./NewPagePopup";
import PageSettingsPanel from "./PageSettingsPanel";
import PageThemePanel from "./PageThemePanel";
import SiteBoxSettings from "./SiteBoxSettings";
import SiteFxSettings from "./SiteFxSettings";
import { useSession } from "./Session";

const I = (d) => <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d}</svg>;
const ICON = {
  plus: I(<path d="M12 5v14M5 12h14" />),
  layers: I(<><path d="M12 3l9 5-9 5-9-5z" /><path d="M3 13l9 5 9-5" /></>),
  gear: I(<><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 01-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 010-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 014 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 010 4h-.1a1.7 1.7 0 00-1.5 1z" /></>),
  eye: I(<><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>),
  sliders: I(<><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0" /><circle cx="16" cy="6" r="2" /><circle cx="10" cy="12" r="2" /><circle cx="18" cy="18" r="2" /></>),
  expand: I(<path d="M9 5l7 7-7 7" />),
  globe: I(<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" /></>),
  ai: I(<><path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z" /><path d="M18 15l.8 2.2L21 18l-2.2.8L18 21l-.8-2.2L15 18l2.2-.8z" /></>),
  menu: I(<path d="M4 6h16M4 12h16M4 18h10" />),
  file: I(<><path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z" /><path d="M14 3v5h5M9 13h6M9 17h6" /></>),
  templates: I(<><rect x="3" y="3" width="8" height="8" rx="1.5" /><rect x="13" y="3" width="8" height="5" rx="1.5" /><rect x="13" y="10" width="8" height="11" rx="1.5" /><rect x="3" y="13" width="8" height="8" rx="1.5" /></>),
  header: I(<><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 9h18" /></>),
  footer: I(<><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 15h18" /></>),
  topbar: I(<><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 7.5h18" /><path d="M6 5.8h3M15 5.8h3" /></>),
  palette: I(<><path d="M12 3a9 9 0 100 18c1.2 0 2-.8 2-1.8 0-.6-.3-1-.6-1.4-.3-.4-.4-.8-.4-1.3 0-1 .8-1.8 1.8-1.8H17a4 4 0 004-4c0-4.4-4-7.7-9-7.7z" /><circle cx="7.5" cy="11" r="1" /><circle cx="10" cy="7" r="1" /><circle cx="14.5" cy="7" r="1" /></>),
  topblock: I(<><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 8h18M3 12h18" /><path d="M6 10h3M15 10h3" /></>),
  panel: I(<><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M9 4v16" /></>),
};

// The editor shell of the page (like a page builder): a bar at the top and a panel at the left with the elements to add, the structure of the page and the settings of
// the block or part that you picked. The page itself stays visible next to it, so every change shows at once.
export const SB_MIN = 280, SB_MAX = 640;
// the divider between the panel and the page: drag it to give the page or the panel more room (the width is remembered)
const setWidth = (w) => document.documentElement.style.setProperty("--pb-sb-w", `${Math.round(Math.min(SB_MAX, Math.max(SB_MIN, w)))}px`);
function startDrag(e) {
  e.preventDefault();
  const root = document.documentElement;
  root.classList.add("pb-resizing");
  const move = (ev) => setWidth(ev.clientX);
  const up = () => {
    root.classList.remove("pb-resizing");
    window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up);
    try { localStorage.setItem("pb-sb-w", String(parseInt(getComputedStyle(root).getPropertyValue("--pb-sb-w"), 10) || 340)); } catch {}
  };
  window.addEventListener("pointermove", move); window.addEventListener("pointerup", up);
}
export default function EditorShell({ open, setOpen, view, setView, title, saving, onExit, setTarget, setPageTarget, elements, structure, hasSettings, actions }) {
  const { user } = useSession();
  useEffect(() => { try { const w = parseInt(localStorage.getItem("pb-sb-w") || "", 10); if (w) setWidth(w); } catch {} }, []);
  useEffect(() => { window.dispatchEvent(new Event("pb-bar-ready")); return () => window.dispatchEvent(new Event("pb-bar-ready")); }, []);  // the tools (save, undo, help, blocks) go in the bar
  const [pgMenu, setPgMenu] = useState(false);
  const [newPage, setNewPage] = useState(false);
  const [menuEd, setMenuEd] = useState(false);
  const [stMenu, setStMenu] = useState(false);  // the pulldown of Instellingen
  const [part, setPart] = useState("block");  // what the Settings show: "block" (the settings of the block or part that you picked) or "global" (the settings of the whole website, like the mouse effects)
  useEffect(() => { if (hasSettings) setPart("block"); }, [hasSettings]);  // a block that is picked shows its own settings
  const openSettings = (what) => {  // what: "" = the settings as they are, "header" / "footer" = their editor in the panel
    setStMenu(false);
    window.dispatchEvent(new Event("pb-close-hf"));
    setPart(what === "global" ? "global" : "block");
    setView("settings"); setOpen(true);
    if (what === "header" || what === "footer" || what === "topbar") setTimeout(() => window.dispatchEvent(new Event(`pb-open-${what}`)), 80);
  };
  const [headerHidden, setHeaderHidden] = useState(() => { try { return localStorage.getItem("editHideHeader") === "1"; } catch { return false; } });
  useEffect(() => {  // the site header can be hidden while editing, so the top of the page (the first block, the hero) can be edited; it is always back when the editor closes
    const root = document.documentElement;
    if (headerHidden) root.setAttribute("data-hide-header", "1"); else root.removeAttribute("data-hide-header");
    try { localStorage.setItem("editHideHeader", headerHidden ? "1" : "0"); } catch { /* ok */ }
    const hdr = document.querySelector(".site-header");
    const measure = () => {  // the real height of the header (it can be higher than the standard one) decides how far the page moves up
      if (!hdr) return;
      root.style.setProperty("--hdr-live", `${hdr.offsetHeight}px`);
    };
    measure();
    const t1 = setTimeout(measure, 120), t2 = setTimeout(measure, 450);  // (again when the slide is ready)
    const ro = typeof ResizeObserver !== "undefined" && hdr ? new ResizeObserver(measure) : null;
    ro?.observe(hdr); window.addEventListener("resize", measure); window.addEventListener("scroll", measure, { passive: true });
    return () => { clearTimeout(t1); clearTimeout(t2); ro?.disconnect(); window.removeEventListener("resize", measure); window.removeEventListener("scroll", measure); root.removeAttribute("data-hide-header"); root.style.removeProperty("--hdr-live"); };
  }, [headerHidden]);
  useEffect(() => { const on = () => { setView("theme"); setOpen(true); }; window.addEventListener("pb-open-theme", on); return () => window.removeEventListener("pb-open-theme", on); }, [setView, setOpen]);  // (Pagina-opzet: "Thema wijzigen")
  if (typeof document === "undefined") return null;
  const views = [["elements", "Elementen", ICON.plus], ["structure", "Structuur", ICON.layers], ["page", "Pagina", ICON.sliders], ["theme", "Thema", ICON.palette], ["settings", "Instellingen", ICON.gear]];
  const pick = (k) => { if (open && view === k) setOpen(false); else { setView(k); setOpen(true); } };
  return createPortal(
    <>
      <div className="pb-topbar" role="toolbar" aria-label={tx("Pagina bewerken")}>
        <div className="pb-tb-left">
          <button type="button" className={`pb-tb-btn${open ? " on" : ""}`} onClick={() => setOpen(!open)} title={open ? tx("Paneel verbergen") : tx("Paneel tonen")} aria-label={tx("Paneel")}>{ICON.panel}</button>
          {views.map(([k, l, ic]) => k === "settings" ? (
            <div key={k} className="pb-tb-drop">
              <button type="button" className={`pb-tb-btn${open && view === k ? " on" : ""}`} onClick={() => setStMenu((v) => !v)} aria-haspopup="menu" aria-expanded={stMenu} title={tx(l)} aria-label={tx(l)}>{ic}<span>{tx(l)}</span><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg></button>
              {stMenu && <>
                <div className="pb-tb-dropbg" onClick={() => setStMenu(false)} />
                <div className="pb-tb-dropmenu" role="menu">
                  <button type="button" role="menuitem" data-hk="st-settings" onClick={() => openSettings("")}>{ICON.gear}<span>{tx("Instellingen")}</span></button>
                  <button type="button" role="menuitem" data-hk="st-global" onClick={() => openSettings("global")}>{ICON.globe}<span>{tx("Global")}</span></button>
                  {typeof document !== "undefined" && document.documentElement.dataset.aiimprove === "1" && <button type="button" role="menuitem" data-hk="st-ai" onClick={() => { setStMenu(false); window.dispatchEvent(new Event("pb-ai-improve")); }}>{ICON.ai}<span>{tx("AI gebruiken")}</span></button>}
                </div>
              </>}
            </div>
          ) : k === "page" ? (
            <Fragment key={k}><div className="pb-tb-drop">
              <button type="button" className={`pb-tb-btn${open && view === k ? " on" : ""}`} onClick={() => setPgMenu((v) => !v)} aria-haspopup="menu" aria-expanded={pgMenu} title={tx(l)} aria-label={tx(l)}>{ic}<span>{tx(l)}</span><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg></button>
              {pgMenu && <>
                <div className="pb-tb-dropbg" onClick={() => setPgMenu(false)} />
                <div className="pb-tb-dropmenu" role="menu">
                  <button type="button" role="menuitem" data-hk="pg-new" onClick={() => { setPgMenu(false); setNewPage(true); }}>{ICON.plus}<span>{tx("Nieuwe pagina")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-settings" onClick={() => { setPgMenu(false); setView("page"); setOpen(true); }}>{ICON.file}<span>{tx("Pagina settings")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-templates" onClick={() => { setPgMenu(false); window.dispatchEvent(new Event("pb-page-templates")); }}>{ICON.templates}<span>{tx("Page templates")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-header" onClick={() => { setPgMenu(false); openSettings("header"); }}>{ICON.header}<span>{tx("Header bewerken")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-footer" onClick={() => { setPgMenu(false); openSettings("footer"); }}>{ICON.footer}<span>{tx("Footer bewerken")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-topblock" onClick={() => { setPgMenu(false); window.__pbPageTab = "topblock"; setView("page"); setOpen(true); setTimeout(() => window.dispatchEvent(new CustomEvent("pb-page-tab", { detail: "topblock" })), 80); }}>{ICON.topblock}<span>{tx("Top block")}</span></button>
                  <button type="button" role="menuitem" data-hk="pg-topbar" onClick={() => { setPgMenu(false); openSettings("topbar"); }}>{ICON.topbar}<span>{tx("Topbalk")}</span></button>
                </div>
              </>}
            </div>
            <button type="button" className="pb-tb-btn" onClick={() => setMenuEd(true)} title={tx("Het menu van de website ontwerpen")} aria-label={tx("Menu")}>{ICON.menu}<span>{tx("Menu")}</span></button></Fragment>
          ) : <button type="button" key={k} className={`pb-tb-btn${open && view === k ? " on" : ""}`} onClick={() => pick(k)} title={tx(l)} aria-label={tx(l)}>{ic}<span>{tx(l)}</span></button>)}
        </div>
        <div className="pb-tb-mid"><strong>{title || tx("Pagina")}</strong></div>
        <div className="pb-tb-right">
          <button type="button" className={`pb-tb-btn${headerHidden ? " on" : ""}`} onClick={() => setHeaderHidden((v) => !v)} aria-pressed={headerHidden} title={headerHidden ? tx("De header weer omlaag halen") : tx("De header omhoog sturen om de bovenste blokken te bewerken")}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{headerHidden ? <path d="M6 9l6 6 6-6" /> : <path d="M6 15l6-6 6 6" />}</svg>
            <span>{headerHidden ? tx("Header omlaag") : tx("Header omhoog")}</span>
          </button>
          <div id="pb-tb-tools" className="pb-tb-tools" />
          <span className="pb-tb-save">{saving === "saving" ? tx("Opslaan…") : saving === "error" ? tx("Opslaan mislukt") : tx("Opgeslagen")}</span>
          <button type="button" className="pb-tb-btn primary" onClick={onExit} title={tx("Bewerken afsluiten en de pagina bekijken")}>{ICON.eye}<span>{tx("Klaar")}</span></button>
        </div>
      </div>
      {!open && (
        <div className="pb-sb-rail" aria-label={tx("Bewerkpaneel")}>
          <button type="button" className="pb-rail-btn" onClick={() => setOpen(true)} title={tx("Paneel uitklappen")} aria-label={tx("Paneel uitklappen")}>{ICON.expand}</button>
          {views.map(([k, l, ic]) => <button type="button" key={k} className="pb-rail-btn" onClick={() => { setView(k); setOpen(true); }} title={tx(l)} aria-label={tx(l)}>{ic}</button>)}
        </div>
      )}
      {open && (
        <aside className="pb-sidebar" aria-label={tx("Bewerkpaneel")}>
          <div className="pb-sb-resize" onPointerDown={startDrag} onDoubleClick={() => { setWidth(340); try { localStorage.removeItem("pb-sb-w"); } catch {} }} role="separator" aria-orientation="vertical" aria-label={tx("Breedte van het paneel: sleep om te verbreden of te versmallen")} title={tx("Sleep om de breedte aan te passen (dubbelklik: standaard)")} />
          <div className="pb-sb-head">
            <strong>{view === "settings" && part === "global" ? tx("Global") : tx(views.find(([k]) => k === view)?.[1] || "Elementen")}</strong>
            <span style={{ flex: 1 }} />
            {view !== "elements" && <button type="button" className="pb-sb-add" onClick={() => setView("elements")} title={tx("Een element toevoegen aan de pagina")}><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>{tx("Elementen toevoegen")}</button>}
            <button type="button" className="pb-sb-x" onClick={() => setOpen(false)} aria-label={tx("Sluiten")}>×</button>
          </div>
          <div className="pb-sb-body">
            <div className="pb-sb-pane" hidden={view !== "elements"}>{elements}</div>
            <div className="pb-sb-pane" hidden={view !== "structure"}>{structure}</div>
            <div className="pb-sb-pane" hidden={view !== "page"}><PageSettingsPanel lead={<div ref={setPageTarget} className="pb-sb-page" />} /></div>
            <div className="pb-sb-pane" hidden={view !== "theme"}>{view === "theme" && <PageThemePanel />}</div>
            <div className="pb-sb-pane" hidden={view !== "settings"}>
              {part === "global" && <SiteBoxSettings />}
              {part === "global" && <SiteFxSettings />}
              {part !== "global" && !hasSettings && <p className="muted pb-sb-hint">{tx("Klik op het tandwiel van een blok of onderdeel op de pagina: de instellingen staan dan hier.")}</p>}
              {actions}
              <div ref={setTarget} className="pb-sb-settings" />
            </div>
          </div>
          <div className="pb-sb-save">
            <button type="button" className="pb-sb-savebtn" onClick={() => window.dispatchEvent(new Event(user?.is_staff ? "pb-save-ask" : "pb-flush"))} disabled={saving === "saving"}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M5 3h11l3 3v13a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z" /><path d="M7 3v6h8V3M7 21v-7h10v7" /></svg>
              {saving === "saving" ? tx("Opslaan…") : tx("Opslaan")}
            </button>
            <small className="pb-sb-savestate">{saving === "saving" ? "" : saving === "error" ? tx("Opslaan mislukt") : tx("Opgeslagen")}</small>
          </div>
          <div className="pb-sb-foot" id="pb-device-host" />
        </aside>
      )}
      {menuEd && <MenuEditorPopup onClose={() => setMenuEd(false)} />}
      {newPage && <NewPagePopup onClose={() => setNewPage(false)} />}
    </>, document.body);
}
