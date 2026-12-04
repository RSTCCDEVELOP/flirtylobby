// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { softRefresh } from "../lib/softrefresh";
import { holdLoader } from "../lib/loading";
import BlockMotion, { fxVars } from "./BlockMotion";
import Link from "next/link";
import { tx } from "../lib/t";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { api, errorText } from "../lib/api";
import { alertDialog, confirmDialog } from "../lib/dialog";
import { EditableImage, EditableText, ImageStyleSide, MediaThumb, useSetBlock } from "./EditMode";
import PositionTab, { FontTab, TextAlignTab } from "./PositionTab";
import { useModule } from "./Modules";
import { Logo } from "./BrandingContext";
import { useSession } from "./Session";
import { dragFixed, setMoved } from "../lib/moved";
import { panelDrag, setPanelDrag } from "../lib/panel-drag";
import { pushUndo } from "../lib/undo";
import { SysObjectBySlug } from "./SysObjects";
import FitChrome from "./FitChrome";
import ColorInput from "./ColorInput";
import WidgetOptions from "./WidgetOptions";
import LayoutPresets from "./LayoutPresets";
import { BgControls, BgLayer } from "./SectionBg";
import Tabs from "./Tabs";
import PageButtonPopup from "./PageButtonPopup";
import PageAddMenu from "./PageAddMenu";
import { gridPreset, GRID_PRESETS, GridPreview } from "./GridPresets";
import { anchorFromEvent, anchorStyle } from "../lib/anchor";
import ComponentPicker from "./ComponentPicker";
import EditorShell from "./EditorShell";
import MediaPicker from "./MediaPicker";
import { PbWidget, WidgetPopup, WIDGET_DEFAULTS, WIDGET_NAMES } from "./PageWidget";
import { getLanguage } from "../lib/t";
import PluginFrame from "./PluginFrame";
import MediaViewEditor from "./MediaViewEditor";
import BlockNav from "./BlockNav";
import { IconEdit, IconLock, IconTrash, IconUnlock } from "./Icons";
import { linkProps } from "../lib/linkopen";
import { createPortal } from "react-dom";
import SiteBack from "./SiteBack";
import InfoTip from "./InfoTip";

const uid = () => Math.random().toString(16).slice(2, 10).padEnd(8, "0");
const newCell = () => ({ id: uid(), width: "auto", halign: "left", valign: "top", items: [] });
const TOKEN_VAR = { primary: "var(--blue)", secondary: "var(--orange)", card: "var(--card)", page: "var(--page, var(--bg))", text: "var(--text)", muted: "var(--muted)", ok: "var(--ok)", danger: "var(--danger)", white: "#ffffff", black: "#000000" };
const PALETTE = [["primary", "Primair"], ["secondary", "Secundair"], ["card", "Kaart"], ["page", "Pagina"], ["text", "Tekst"], ["muted", "Gedempt"], ["ok", "Succes"], ["danger", "Gevaar"], ["white", "Wit"], ["black", "Zwart"]];
const FONT_VAR = { body: "var(--font-body)", heading: "var(--font-heading)", serif: "Georgia, 'Times New Roman', serif", mono: "ui-monospace, Menlo, Consolas, monospace" };
const colorOf = (v) => (TOKEN_VAR[v] || v || "");
// the look of a block or hero as CSS
// a block with a solid background and no text colour of its own: white text on a dark colour, the theme text on a light one (black or white, or a hex colour; other colours are left to the theme)
const autoFg = (st) => {
  if (!st || st.color || !st.bg || (st.bg_a ?? 100) < 60) return "";
  const hex = st.bg === "black" ? "#000000" : st.bg === "white" ? "#ffffff" : /^#[0-9a-f]{6}$/i.test(st.bg) ? st.bg : "";
  if (!hex) return "";
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.18 ? "#ffffff" : "";
};
const styleCss = (st) => {
  if (!st) return {};
  const out = {};
  if (st.bg) out.background = st.bg2 ? `linear-gradient(${st.bg_angle ?? 180}deg, color-mix(in srgb, ${colorOf(st.bg)} ${st.bg_a ?? 100}%, transparent), color-mix(in srgb, ${colorOf(st.bg2)} ${st.bg_a ?? 100}%, transparent))` : `color-mix(in srgb, ${colorOf(st.bg)} ${st.bg_a ?? 100}%, transparent)`;
  const fg = autoFg(st);
  if (fg) { out.color = fg; out["--text"] = fg; }
  if (st.color) { out.color = colorOf(st.color); out["--text"] = colorOf(st.color); }
  if (st.font) out.fontFamily = FONT_VAR[st.font];
  if (st.radius !== undefined && st.radius !== "") out.borderRadius = `${st.radius}px`;
  return out;
};
// the colour field of the page editor: the swatch and its popup (the colours of the active theme, your own saved colours, an own colour); a theme colour is kept by its name, "" = like the theme
function ColorPick({ value, onChange }) {
  return <ColorInput value={value || ""} tokens allowNone onValue={onChange} />;
}
// column layouts: the widths of the columns in % ("auto" = equal share)
const COLUMN_LAYOUTS = [["1", ["auto"]], ["50 / 50", ["50", "50"]], ["66 / 33", ["66", "33"]], ["33 / 66", ["33", "66"]], ["75 / 25", ["75", "25"]], ["25 / 75", ["25", "75"]], ["33 / 33 / 33", ["33", "33", "33"]], ["25 / 50 / 25", ["25", "50", "25"]], ["25 × 4", ["25", "25", "25", "25"]]];
const PAD_OPTS = [["none", "Geen"], ["sm", "Klein"], ["md", "Normaal"], ["lg", "Groot"], ["xl", "Extra groot"]];
const ROW_WIDTHS = ["default", "100", "90", "80", "70", "60", "50"];
const CELL_WIDTHS = ["auto", "20", "25", "30", "33", "40", "50", "60", "66", "70", "75", "80", "100"];

// grid columns from the cell widths: a percentage is that share of the row, "auto" cells share what is left
function columns(r) {
  const fixed = r.cells.reduce((s, c) => s + (c.width && c.width !== "auto" ? Number(c.width) : 0), 0);
  const autos = r.cells.filter((c) => !c.width || c.width === "auto").length;
  const share = autos ? Math.max(100 - fixed, 10 * autos) / autos : 0;
  return r.cells.map((c) => `minmax(0, ${c.width && c.width !== "auto" ? Number(c.width) : share}fr)`).join(" ");
}
// a grid part (type "grid") holds its own rows of columns with parts in a column of a block (for example in a hero); one level deep
const subCells = (it) => (it.type === "grid" ? (it.rows || []).flatMap((sr) => sr.cells || []) : []);
const cellsOf = (l) => l.rows.flatMap((r) => r.cells.flatMap((c) => [c, ...c.items.flatMap(subCells)]));  // every column of the page, also those inside a grid part
const rowHas = (r, cid) => r.cells.some((c) => c.id === cid || c.items.some((x) => subCells(x).some((s) => s.id === cid)));
const parentCell = (l, cid) => cellsOf(l).find((c) => c.items.some((x) => subCells(x).some((s) => s.id === cid)));  // the column of the block that holds this column of a grid part
const AL_H = { left: "flex-start", center: "center", right: "flex-end" };
const AL_V = { top: "flex-start", center: "center", bottom: "flex-end" };

// Blocks of a page: rows (a grid of 1-4 columns) with text, pictures and system objects in the cells.
// In edit mode: add rows, drag items between cells, set how items sit in a cell (left/centre/right, top/centre/bottom).
// the space inside a text: {t, r, b, l} in px (10 on every side when nothing was set)
const padOf = (p) => ({ t: p?.t ?? 10, r: p?.r ?? 10, b: p?.b ?? 10, l: p?.l ?? 10 });
const padCss = (p) => { const v = padOf(p); return `${v.t}px ${v.r}px ${v.b}px ${v.l}px`; };

// A button on a page: the text in the language of the visitor, a link to a page or to any address
function PbButton({ it, c, editing }) {
  const b = it.btn || {};
  const lang = getLanguage();
  const text = b.labels?.[lang] || b.labels?.nl || Object.values(b.labels || {})[0] || "";
  const url = b.urls?.[lang] || b.url || "";
  const cls = `btn pb-btn ${b.style === "outline" ? "" : b.style === "ghost" ? "ghost" : "primary"}`.trim();
  const scale = b.scale ?? (b.size === "sm" ? 80 : b.size === "lg" ? 140 : 100); // percent; an older button had small / large
  const wrap = { display: "flex", justifyContent: { left: "flex-start", center: "center", right: "flex-end" }[c.halign] || "flex-start", padding: padCss(it.style?.pad) };
  const external = /^(https?:|mailto:|tel:)/.test(url);
  const look = { fontSize: `${scale / 100 * 0.92}rem`, padding: ".6em 1.25em", ...(b.radius != null ? { borderRadius: `${b.radius}px` } : {}), ...(b.bg ? { background: b.bg } : {}), ...(b.color ? { color: b.color } : {}), ...(b.border ? { border: `1px solid ${b.border}` } : {}), ...(b.full ? { width: "100%", justifyContent: "center" } : {}) };
  return (
    <div className="pb-btnrow" style={wrap}>
      {editing || !url ? <span className={cls} style={look} role={editing ? "button" : undefined}>{text || tx("Knop")}</span>
        : external ? <a className={cls} style={look} href={url} {...linkProps(b)}>{text}</a>
          : <Link className={cls} style={look} href={url} {...linkProps(b)}>{text}</Link>}
    </div>
  );
}

export default function PageBlocks({ pageKey, title = "" }) {
  const { editing: editingSession, setEditMode } = useSession();
  const objOn = useModule("sysobjects");
  const mediaOn = useModule("media");  // (a hook: it stays above the early returns)
  const [layout, setLayout] = useState(null);
  const editing = editingSession && layout?.can_edit !== false;  // the rights of this page: somebody who may not edit this page does not get the editor on it
  const [menu, setMenu] = useState(null); // cell id with the add-menu open
  const [objects, setObjects] = useState([]);
  const [saving, setSaving] = useState("");
  const root = useRef(null);
  const [h1, setH1] = useState("");
  const [dragging, setDragging] = useState(false); // while dragging, pictures and plugin frames must not catch the drop themselves
  const [over, setOver] = useState(null); // where a dragged item would land: {id, pos: before | after}
  const [dragOn, setDragOn] = useState(null); // the item whose handle is held: only then it can be dragged (text stays selectable)
  const drag = useRef(null);
  const [widgetEdit, setWidgetEdit] = useState(null); // the ready-made part whose settings are open
  const setWidgetData = (iid, data) => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === iid) x.data = data; })); return l; });
  const [btnEdit, setBtnEdit] = useState(null); // the item whose button settings are open
  const setBtn = (iid, btn) => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === iid) x.btn = btn; })); return l; });
  const [insAt, setInsAt] = useState(); // where the menu "new block" is open between two blocks
  const [padLock, setPadLock] = useState({}); // texts whose four paddings are changed together (the default while all four are equal)
  const itPad = (it) => (it.type === "object" || it.type === "grid" ? { t: 0, r: 0, b: 0, l: 0, ...(it.style?.pad || {}) } : padOf(it.style?.pad));  // a system object has no space inside it by default
  const padLocked = (it) => padLock[it.id] ?? (() => { const v = itPad(it); return v.t === v.r && v.r === v.b && v.b === v.l; })();
  const setPad = (it, k, n) => setItem(it.id, { pad: padLocked(it) ? { t: n, r: n, b: n, l: n } : { ...itPad(it), [k]: n } });
  const padControls = (it) => (
    <div className="pb-padbox">
              <div className="pb-stylerow"><span>{tx("Ruimte binnen (padding)")}</span>
                <button type="button" className={`btn sm pb-padlock${padLocked(it) ? " on" : ""}`} aria-pressed={padLocked(it)} title={padLocked(it) ? tx("Vergrendeld: alle vier de kanten samen") : tx("Ontgrendeld: elke kant apart")} onClick={() => setPadLock((s) => ({ ...s, [it.id]: !padLocked(it) }))}>{padLocked(it) ? <IconLock /> : <IconUnlock />}<span>{padLocked(it) ? tx("Alle kanten samen") : tx("Elke kant apart")}</span></button></div>
              {[["t", "Boven"], ["r", "Rechts"], ["b", "Onder"], ["l", "Links"]].map(([k, l]) => (
                <div className="pb-stylerow" key={k}><span>{tx(l)}</span>
                  <input type="range" min={0} max={100} step={2} value={itPad(it)[k]} aria-label={tx(l)} onChange={(e) => setPad(it, k, Number(e.target.value))} style={{ width: 160 }} /><small className="muted">{itPad(it)[k]} px</small></div>
              ))}
            </div>
  );
  const [itemTab, setItemTab] = useState({}); // the tab of the settings of a text (text, colour, space)
  const [itemOpen, setItemOpen] = useState({}); // texts whose settings (text style, size, colour, font) are open
  const [pgTab, setPgTab] = useState("layout"); // tab of the page settings: layout | banner | back
  const [pageOpen, setPageOpen] = useState(false); // the page settings (space, items per page, width, hero, layout) are folded away until the gear is clicked
  // The editor shell (top bar and left panel): one per page (the first block of the page that is in edit mode owns it)
  const [sbOpen, setSbOpen] = useState(true);
  const [sbView, setSbView] = useState("elements"); // elements | structure | settings
  const [pageTarget, setPageTarget] = useState(null); // the place in the panel for the settings of the whole page
  const [sbTarget, setSbTarget] = useState(null);   // the place in the panel where the settings of the picked block or part are drawn
  const [curCell, setCurCell] = useState(null);     // the column that gets what you add in the panel
  const [owner, setOwner] = useState(false);
  useEffect(() => {
    if (!editing || typeof window === "undefined") return undefined;
    const me = `${pageKey}`;
    if (!window.__pbOwner) { window.__pbOwner = me; setOwner(true); }
    return () => { if (window.__pbOwner === me) delete window.__pbOwner; setOwner(false); };
  }, [editing, pageKey]);
  useEffect(() => { if (editing) { setSbOpen(true); setSbView("elements"); } }, [editing]);  // edit mode on: the panel is there at once
  const shell = editing && owner;
  useEffect(() => {
    const root = document.documentElement;
    if (shell) { root.dataset.pbbar = "1"; root.dataset.pbsb = sbOpen ? "1" : "rail"; }  // open: the panel; closed: only a narrow strip stays, to open it again else { delete root.dataset.pbbar; delete root.dataset.pbsb; }
    return () => { delete root.dataset.pbbar; delete root.dataset.pbsb; };
  }, [shell, sbOpen]);
  const sbPage = (node) => (shell && pageTarget ? createPortal(node, pageTarget) : node);  // the settings of the whole page go in the panel (tab Pagina)
  // (React lets a click in a portal bubble to the parents of the portal: without the stop, a click in the panel on a label, in the content field or on empty space selected the block again, and the panel jumped from the part to the block)
  const sbHost = (node) => (shell && sbTarget ? createPortal(<div className="pb-sbhost" style={{ display: "contents" }} onClick={(e) => e.stopPropagation()}>{node}</div>, sbTarget) : node);  // the settings of a block or part go in the panel (when there is one)
  const setContent = useSetBlock();
  // point a picture (or video) of the page at a library item or clear it: it shows at once, the page is not asked again
  const putMedia = async (key, m) => {
    await api("/media/replace/", { method: "POST", body: { target: `block:${key}`, media_id: m ? m.id : null } });
    if (!m || m.url) setContent(key, "*", m ? m.url : ""); else softRefresh();
  };
  const [imgPick, setImgPick] = useState(null);  // the content key of the picture whose picture is being chosen (from the panel): the same key as the picture on the page uses (a fixed element has its own key)
  const [compPop, setCompPop] = useState(null); // {cell: id} while the component picker (UI-kit) is open
  const [objPop, setObjPop] = useState(null); // {cell: id} while the system objects popup is open
  const [objQ, setObjQ] = useState("");
  const [objTab, setObjTab] = useState("");
  const [mediaEdit, setMediaEdit] = useState(null); // a media system object (photo book, carousel ...) being edited in a popup
  const [objEdit, setObjEdit] = useState(null); // the system object that is being edited in a popup
  const objDirty = useRef(false);
  const closeObjEdit = () => { setObjEdit(null); if (objDirty.current) { objDirty.current = false; softRefresh(); } }; // something changed: the page shows the new version
  const [panelTab, setPanelTab] = useState({}); // the tab of the settings panel per row
  const [barOpen, setBarOpen] = useState({}); // rows whose settings panel is open (the gear in the corner): {rowId: true}
  const [anchor, setAnchor] = useState(null); // the button that was clicked last: every pop-up of the editor opens there
  useEffect(() => {
    if (!editing) return undefined;
    const on = (e) => { if (e.target?.closest?.(".pb-anchored, .pb-objpop, .pb-dockwrap, .pb-addpanel, [role='dialog']")) return; const a = anchorFromEvent(e); if (a) setAnchor(a); };
    document.addEventListener("click", on, true);
    return () => document.removeEventListener("click", on, true);
  }, [editing]);
  const [dock, setDock] = useState("anchor"); // where the settings window of a block stands: in the space at the left or right (the page stays visible, so changes show at once) or in the middle
  useEffect(() => { try { const d = localStorage.getItem("pb-dock"); if (["anchor", "left", "right", "center"].includes(d)) setDock(d); } catch {} }, []);
  const chooseDock = (k) => { setDock(k); try { localStorage.setItem("pb-dock", k); } catch {} };
  const [barPos, setBarPos] = useState({}); // where the gear of a block was (the window opens there in the mode "at the gear")
  const gearClick = (id, e) => {
    const b = e?.currentTarget?.getBoundingClientRect?.();
    if (b && typeof window !== "undefined") setBarPos((m) => ({ ...m, [id]: { top: Math.max(8, Math.min(b.bottom + 8, window.innerHeight - 340)), left: Math.max(8, Math.min(b.left, window.innerWidth - 620)) } }));
    toggleBar(id);
  };
  const toggleBar = (id) => {
    if (shell && sbTarget) { setItemOpen({}); setBarOpen((m) => ({ [id]: !m[id] })); setSbView("settings"); setSbOpen(true); return; }  // with the panel: one block at a time
    setBarOpen((m) => ({ ...m, [id]: !m[id] }));
  };
  const toggleItem = (id) => {
    if (shell && sbTarget) { setBarOpen({}); setItemOpen((m) => ({ [id]: !m[id] })); setSbView("settings"); setSbOpen(true); return; }
    setItemOpen((m) => ({ ...m, [id]: !m[id] }));
  };
  // Click to select (like a page builder): a click on a part or on a block shows its settings in the panel; the header does the same (HeaderEdit listens for pb-edit-header)
  const openIn = (f) => { if (shell && sbTarget) { setBarOpen({}); setItemOpen({}); setSbView("settings"); setSbOpen(true); setTimeout(f, 60); } else f(); };  // a window of settings goes into the panel: first show it, then fill it
  const showSettings = () => { setSbView("settings"); setSbOpen(true); };
  const selectItem = (it, c, e) => {
    if (!shell || !sbTarget || e.target.closest?.("button, a, select, input, textarea, [data-sysobject]")) return;
    if (it.type === "grid" && e.currentTarget && e.target.closest?.(".pb-item") !== e.currentTarget) return;
    if (it.type !== "grid") setCurCell(c.id);
    if (it.type === "button") { setBarOpen({}); setItemOpen({}); showSettings(); setTimeout(() => setBtnEdit(it.id), 60); return; }
    if (it.type === "widget") { if (it.widget === "code") { setWidgetEdit(it.id); return; } setBarOpen({}); setItemOpen({}); showSettings(); setTimeout(() => setWidgetEdit(it.id), 60); return; }
    if (it.type === "object" && objects.find((x) => x.slug === it.ref)?.kind === "widget") { setBarOpen({}); setItemOpen({ [it.id]: true }); showSettings(); return; }  // a widget of the library: its options in the panel
    if (e.currentTarget && e.target.closest?.(".pb-item") !== e.currentTarget) return;  // a click on a part inside a grid part: that part, not the grid
    if (!["text", "heading", "spacer", "line", "image", "object", "grid"].includes(it.type)) return;  // a system object: width, space and alignment in the panel
    setBarOpen({}); setItemOpen({ [it.id]: true }); showSettings();
  };
  const selectRow = (r, e) => {
    if (!shell || !sbTarget || e.target.closest?.(".pb-item, button, a, select, input, textarea, .pb-cellbar, .pb-corner")) return;
    setItemOpen({}); setBarOpen({ [r.id]: true }); showSettings();
  };
  useEffect(() => {
    if (!shell) return undefined;
    const on = () => { setBarOpen({}); setItemOpen({}); showSettings(); };
    window.addEventListener("pb-show-settings", on);
    return () => window.removeEventListener("pb-show-settings", on);
  }, [shell]); // eslint-disable-line react-hooks/exhaustive-deps
  const shopTimer = useRef(null); // the page behind the webshop settings loads again a moment after the last change
  const rowDrag = useRef(null); // a whole row (block, hero) that is being dragged
  const [overRow, setOverRow] = useState(null); // {id, pos: before | after}
  const timer = useRef(null);

  useEffect(() => { const ready = holdLoader(); api(`/pages/layout/${encodeURIComponent(pageKey)}/`).then(setLayout).catch(() => setLayout({ rows: [] })).finally(() => setTimeout(ready, 0)); return ready; }, [pageKey]); // the loader over the page waits for the design of the page
  useEffect(() => { const f = () => api(`/pages/layout/${encodeURIComponent(pageKey)}/`).then(setLayout).catch(() => {}); window.addEventListener("pb-layout-reload", f); return () => window.removeEventListener("pb-layout-reload", f); }, [pageKey]); // the AI of the editor changed the layout
  const pageWide = layout?.page_width === "full";
  const colWidth = !pageWide && Number(layout?.col_width) >= 600 ? Math.min(1800, Number(layout.col_width)) : 0;  // the width of the column of this page (slider), 0 = the content width of the website
  useEffect(() => { // the column width of this page: the blocks of the page follow it at once while the slider moves
    const par = root.current?.parentElement;
    if (!par) return undefined;
    if (colWidth) par.style.setProperty("--content-w", `${colWidth}px`); else par.style.removeProperty("--content-w");
    return () => par.style.removeProperty("--content-w");
  }, [colWidth]);
  const pageSize = ["5", "10", "25", "100"].includes(String(layout?.page_size)) ? String(layout.page_size) : "all";
  const listView = layout?.list?.view === "rows" ? "rows" : "grid", listCenter = !!layout?.list?.center;
  useEffect(() => { // how the lists of the page (games, products, plans ...) are shown: the page and the plugin frames read it from these attributes
    const par = root.current?.parentElement;
    if (!par) return undefined;
    par.dataset.list = listView; par.dataset.center = listCenter ? "1" : "0"; par.dataset.width = pageWide ? "full" : "column"; par.dataset.pagesize = pageSize; document.documentElement.dataset.pagesize = pageSize;
    document.documentElement.dataset.list = listView; document.documentElement.dataset.center = listCenter ? "1" : "0";
    return () => { delete par.dataset.list; delete par.dataset.center; delete par.dataset.width; delete par.dataset.pagesize; delete document.documentElement.dataset.pagesize; delete document.documentElement.dataset.list; delete document.documentElement.dataset.center; };
  }, [layout, listView, listCenter, pageWide, pageSize]);
  useEffect(() => { // header and footer of this page on or off (page editor -> Pagina -> Indeling)
    const r = document.documentElement;
    if (layout?.header_off) r.dataset.pbNohead = "1"; else delete r.dataset.pbNohead;
    if (layout?.footer_off) r.dataset.pbNofoot = "1"; else delete r.dataset.pbNofoot;
    return () => { delete r.dataset.pbNohead; delete r.dataset.pbNofoot; };
  }, [layout?.header_off, layout?.footer_off]);
  const NO_HERO = ["home", "hero-games", "notfound", "forbidden"];
  useEffect(() => { if (layout) setMoved(pageKey, layout.moved || []); }, [layout, pageKey]);
  useEffect(() => { // a setting of the webshop (Hero tonen) changed the banner of this page: only that flag is read again
    if (!["product", "products"].includes(pageKey)) return undefined;
    const f = () => api(`/pages/layout/${encodeURIComponent(pageKey)}/`).then((l) => setLayout((cur) => (cur ? { ...cur, hero_off: l.hero_off } : cur))).catch(() => {});
    window.addEventListener("soft-refresh", f);
    return () => window.removeEventListener("soft-refresh", f);
  }, [pageKey]);
  const titleOff = !!layout?.title_off; // an imported page: its own design has the headings, the title of the page and its banner are not shown
  const heroOff = !!layout?.hero_off || titleOff || NO_HERO.includes(pageKey);
  const own = (r) => r.hero && r.hero !== "custom" && r.hero !== "plain"; // the banner of the page itself; "custom" (a hero) and "plain" (a grid with a height, without the hero look) are blocks like any other
  const heroRow = layout?.rows?.find(own); // the banner of the page itself; extra heroes ("custom") are blocks like any other
  const heroTheme = heroOff ? "" : heroRow?.hero || (layout ? layout.theme || "normal" : ""); // every page has a hero unless it is switched off; a page without a hero row gets the title in a banner
  useEffect(() => { // with a hero the title is in the banner: the title of the page itself above it is hidden and its text is used
    const par = root.current?.parentElement;
    if ((!heroTheme && !titleOff) || !par) return undefined;
    if (titleOff) { par.dataset.hero = "1"; par.dataset.bare = "1"; return () => { delete par.dataset.hero; delete par.dataset.bare; }; }  // only the title of the page itself is hidden
    const h = [...par.children].find((e) => e.tagName === "H1");
    if (h) setH1(h.textContent || "");
    par.dataset.hero = "1";
    document.documentElement.dataset.hero = "1";
    return () => { delete par.dataset.hero; delete document.documentElement.dataset.hero; };
  }, [heroTheme, titleOff, layout, title]);
  useEffect(() => { // a link with #anchor goes to that block (also when the blocks arrive a moment after the page)
    if (!layout || typeof window === "undefined" || !window.location.hash) return;
    const h = decodeURIComponent(window.location.hash.slice(1));
    const t = setTimeout(() => document.getElementById(h)?.scrollIntoView({ behavior: "smooth", block: "start" }), 250);
    return () => clearTimeout(t);
  }, [layout?.rows?.length]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (editing && objOn) api("/sysobjects/").then(setObjects).catch(() => {}); }, [editing, objOn]);

  // every change is saved a moment later
  const layoutRef = useRef(null);
  layoutRef.current = layout;
  const saveNow = async (data) => { try { await api(`/pages/layout/${encodeURIComponent(pageKey)}/`, { method: "PUT", body: data }); } catch (e) { alertDialog(errorText(e)); } };
  const change = useCallback((fn) => {
    const before = layoutRef.current ? JSON.parse(JSON.stringify(layoutRef.current)) : null;
    if (before) pushUndo(tx("Wijziging aan de pagina"), async () => { clearTimeout(timer.current); setLayout(before); await saveNow(before); }, { key: `layout:${pageKey}`, merge: 1500 });
    setLayout((cur) => {
      const next = fn(JSON.parse(JSON.stringify(cur || { rows: [] })));
      clearTimeout(timer.current);
      setSaving("saving");
      timer.current = setTimeout(async () => {
        try { await api(`/pages/layout/${encodeURIComponent(pageKey)}/`, { method: "PUT", body: next }); setSaving("saved"); window.dispatchEvent(new Event("pb-saved")); setTimeout(() => setSaving(""), 1500); }
        catch (e) { setSaving(""); alertDialog(errorText(e)); }
      }, 600);
      return next;
    });
  }, [pageKey]);

  // the save button of the edit mode asks for the page to be saved now ("pb-flush"): what waits in the delay goes out at once; the answer comes back through detail.done(ok)
  useEffect(() => {
    const flush = async (e) => {
      clearTimeout(timer.current);
      let ok = true;
      if (layoutRef.current) {
        try { setSaving("saving"); await api(`/pages/layout/${encodeURIComponent(pageKey)}/`, { method: "PUT", body: layoutRef.current }); setSaving("saved"); window.dispatchEvent(new Event("pb-saved")); setTimeout(() => setSaving(""), 1500); }
        catch (err) { ok = false; setSaving(""); }
      }
      e.detail?.done?.(ok);
    };
    window.addEventListener("pb-flush", flush);
    return () => window.removeEventListener("pb-flush", flush);
  }, [pageKey]);

  const rowOf = (l, id) => l.rows.find((r) => rowHas(r, id));
  const move = (itemId, toCell, before) => change((l) => {
    const moving = cellsOf(l).flatMap((c) => c.items).find((x) => x.id === itemId);
    if (moving?.type === "grid" && parentCell(l, toCell)) return l;  // a grid part is not put inside a grid part (nor inside itself)
    let item = null;
    cellsOf(l).forEach((c) => { const i = c.items.findIndex((x) => x.id === itemId); if (i >= 0) item = c.items.splice(i, 1)[0]; });
    if (!item) return l;
    const cell = cellsOf(l).find((c) => c.id === toCell);
    if (!cell) return l;
    const at = before ? cell.items.findIndex((x) => x.id === before) : -1;
    cell.items.splice(at < 0 ? cell.items.length : at, 0, item);
    return l;
  });
  // a new block between two others (after the block with id `after`; null = at the top)
  // A new block like in a page builder: first choose its structure (columns), or a hero. Blocks sit flush against each other; the space is set per block.
  const themeHex = (v, d) => { try { const c = getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return /^#[0-9a-f]{6}$/i.test(c) ? c : d; } catch { return d; } };
  // a new hero starts with a background (the primary colour of the theme, or dark) and light text, like in a page builder; picture and overlay are set in the settings of the block
  const HERO_PRESETS = [["Hero gecentreerd", ["auto"], { halign: "center", bg: "primary" }], ["Hero 50 / 50", ["50", "50"], { halign: "left", bg: "primary" }], ["Hero donker", ["auto"], { halign: "center", bg: "dark" }]];
  const makeRow = (widths, hero) => {
    const n = widths.length;
    const cells = Array.from({ length: n }, (_, i) => ({ ...newCell(), width: widths[i], ...(hero ? { halign: hero.halign, valign: "center" } : {}) }));
    if (!hero) return { id: uid(), cols: n, gap: "md", cells };
    cells[0].items.push({ id: uid(), type: "heading", ref: "", style: { tag: "k1" } }, { id: uid(), type: "text", ref: "" });
    return { id: uid(), cols: n, gap: "lg", hero: "custom", screen: true, inner: true, top: "touch", h_mode: "pct", h: 10, padding: { t: 96, b: 96 }, style: { bg: hero.bg === "dark" ? "#111827" : themeHex("--blue", "#1b97d3"), bg_a: 100, color: "#ffffff", radius: 0 }, cells };
  };
  // a ready-made grid (GridPresets): one or more blocks with columns, empty or with example parts; added after the block `after` (null = at the top, undefined = at the end)
  const gridRows = (key) => (gridPreset(key)?.rows || []).map((pr) => {
    const row = makeRow(pr.w);
    row.cells.forEach((c, i) => {
      if (pr.al) c.halign = pr.al;
      if (pr.va) c.valign = pr.va;
      c.items = (pr.c[i] || []).map((t) => { const it = makeItem(t); if (it.style) { delete it.style.w; if (t === "heading" && pr.w.length > 2) it.style.tag = "k3"; if (!Object.keys(it.style).length) delete it.style; } return it; });
    });
    return row;
  });
  const gridItem = (key) => { const rows = gridRows(key); return rows.length ? { id: uid(), type: "grid", ref: "", gap: "md", rows: rows.map((r) => ({ id: uid(), cells: r.cells })) } : null; };
  // a grid part goes into a column (a column of a grid part: into the column of the block around it), before the part `beforeId` or at the end
  const addGridIn = (key, cid, beforeId = null) => {
    const gi = gridItem(key);
    if (!gi) return;
    change((l) => {
      let cell = cid ? cellsOf(l).find((c) => c.id === cid) : targetCell(l);
      if (cell && parentCell(l, cell.id)) { const pc = parentCell(l, cell.id); beforeId = pc.items.find((x) => subCells(x).some((s) => s.id === cell.id))?.id || null; beforeId = pc.items[pc.items.findIndex((x) => x.id === beforeId) + 1]?.id || null; cell = pc; }
      if (!cell) { const row = { id: uid(), cols: 1, gap: "md", cells: [newCell()] }; l.rows.push(row); cell = row.cells[0]; }
      const at = beforeId ? cell.items.findIndex((x) => x.id === beforeId) : -1;
      cell.items.splice(at < 0 ? cell.items.length : at, 0, gi);
      return l;
    });
    setCurCell(gi.rows[0].cells[0].id);
  };
  const addGridAt = (key, after) => {
    const rows = gridRows(key);
    if (!rows.length) return;
    setInsAt(undefined);
    change((l) => { const i = after ? l.rows.findIndex((x) => x.id === after) : -1; const at = after === undefined || (after && i < 0) ? l.rows.length : after ? i + 1 : 0; l.rows.splice(at, 0, ...rows); return l; });
    setCurCell(rows[rows.length - 1].cells[0].id);
  };
  const addRowAt = (widths, after, hero) => { setInsAt(undefined); change((l) => { const at = after ? l.rows.findIndex((x) => x.id === after) + 1 : 0; l.rows.splice(at, 0, makeRow(Array.isArray(widths) ? widths : Array.from({ length: widths }, () => "auto"), hero)); return l; }); };
  const insertBar = (after) => {
    const key = after || "top", open = insAt === key;
    const vis = layout.rows.filter((x) => !(heroOff && own(x)));
    const target = after ? vis.find((x) => x.id === after) : vis[0];  // the block whose handles are on this line: the one above it (the first block for the top line)
    return (
      <div className={`pb-insert${open ? " open" : ""}`} key={`ins-${key}`} onMouseDown={(e) => e.stopPropagation()}
        onDragOver={(e) => { if (panelDrag()) { e.preventDefault(); e.currentTarget.classList.add("drop-on"); } }} onDragLeave={(e) => e.currentTarget.classList.remove("drop-on")}
        onDrop={(e) => { if (panelDrag()) { e.preventDefault(); e.stopPropagation(); e.currentTarget.classList.remove("drop-on"); dropPanelRow(after || null); } }}>
        <span className="pb-insline" aria-hidden="true" />
        <span className="pb-inshandle">
          <button type="button" className="pb-inbtn add" aria-expanded={open} title={tx("Hier een nieuw blok toevoegen")} aria-label={tx("Nieuw blok")} onClick={() => setInsAt(open ? undefined : key)}>+</button>
          {target && <button type="button" className="pb-inbtn" title={tx("Dit blok bewerken")} aria-label={tx("Dit blok bewerken")} onClick={() => toggleBar(target.id)}>✎</button>}
          {target && <button type="button" className="pb-inbtn del" title={tx("Dit blok verwijderen")} aria-label={tx("Dit blok verwijderen")} onClick={() => removeRow(target)}>×</button>}
        </span>
        {open && (
          <div className="pb-insmenu pb-structpick">
            <strong>{tx("Kies de opbouw van het nieuwe blok")}</strong>
            <span className="pb-coltiles">
              {COLUMN_LAYOUTS.map(([name, widths]) => (
                <button key={name} type="button" className="pb-coltile" onClick={() => addRowAt(widths, after)} title={`${widths.length} ${tx("kolommen")}: ${name}`}>
                  <span>{widths.map((w, i) => <i key={i} style={{ flex: w === "auto" ? 1 : Number(w) }} />)}</span><small>{name}</small>
                </button>
              ))}
            </span>
            {[["rasters", "Rasters"], ["voorbeelden", "Voorbeelden"]].map(([g, l]) => (
              <span key={g} style={{ display: "contents" }}>
                <strong>{tx(l)}</strong>
                <span className="pb-gridtiles">
                  {GRID_PRESETS.filter((p) => p.group === g).map((p) => (
                    <button key={p.key} type="button" className="pb-gridtile" onClick={() => addGridAt(p.key, after || null)} title={p.desc ? tx(p.desc) : tx(p.name)}>
                      <GridPreview preset={p} /><small>{tx(p.name)}</small>
                    </button>
                  ))}
                </span>
              </span>
            ))}
            <strong>{tx("Hero")}</strong>
            <span className="pb-coltiles">
              {HERO_PRESETS.map(([name, widths, hero]) => (
                <button key={name} type="button" className="pb-coltile hero" onClick={() => addRowAt(widths, after, hero)}>
                  <span>{widths.map((w, i) => <i key={i} style={{ flex: w === "auto" ? 1 : Number(w) }} />)}</span><small>{tx(name)}</small>
                </button>
              ))}
            </span>
            {clip?.kind === "row" && <button type="button" className="btn sm primary" onClick={() => { setInsAt(undefined); pasteRow(after || "top"); }}>{PasteIcon} {tx("Blok plakken")}</button>}
          </div>
        )}
      </div>
    );
  };
  const addRow = (cols) => change((l) => { l.rows.push({ id: uid(), cols, gap: "md", cells: Array.from({ length: cols }, newCell) }); return l; });
  const addHero = () => change((l) => { l.rows.push({ id: uid(), cols: 1, gap: "md", hero: "custom", h_mode: "pct", h: 50, cells: [{ ...newCell(), halign: "center", valign: "center", items: [{ id: uid(), type: "text", ref: "" }] }] }); return l; });
  const addGrid = () => change((l) => { l.rows.push({ id: uid(), cols: 3, gap: "md", hero: "plain", h_mode: "pct", h: 50, cells: Array.from({ length: 3 }, newCell) }); return l; });
  const setColumns = (rid, widths) => change((l) => {
    const r = l.rows.find((x) => x.id === rid);
    r.cols = widths.length;
    while (r.cells.length < r.cols) r.cells.push(newCell());
    while (r.cells.length > r.cols) { const gone = r.cells.pop(); r.cells[r.cells.length - 1].items.push(...gone.items); }
    r.cells.forEach((c, i) => { c.width = widths[i] === "auto" ? "auto" : widths[i]; });
    return l;
  });
  const heroNo = useRef({}); // the number of each hero on the page: a hero without a name of its own is "hero", "hero-2" ...
  const anchorOf = (r) => r.anchor || (r.hero ? (heroNo.current[r.id] > 1 ? `hero-${heroNo.current[r.id]}` : "hero") : "");
  const rowNavId = (r, i) => anchorOf(r) || `blok-${i + 1}`; // every block can be reached: its own anchor, else blok-1, blok-2 ...
  const titleOf = (r) => r.title || (r.hero ? (heroNo.current[r.id] > 1 ? `Hero ${heroNo.current[r.id]}` : "Hero") : "");
  const setRow = (rid, patch) => change((l) => {
    const r = l.rows.find((x) => x.id === rid);
    Object.assign(r, patch);
    if (patch.cols) { while (r.cells.length < r.cols) r.cells.push(newCell()); while (r.cells.length > r.cols) { const gone = r.cells.pop(); r.cells[r.cells.length - 1].items.push(...gone.items); } }
    return l;
  });
  // split a block (a column) at one of its edges: left or right an empty column next to it; above or below an empty block in it (a column that is alone in its row: an empty row above or below)
  const splitCell = (rid, cid, side) => change((l) => {
    const i = l.rows.findIndex((x) => x.id === rid), r = l.rows[i], ci = r ? r.cells.findIndex((c) => c.id === cid) : -1;
    if (ci < 0) return l;
    if (side === "left" || side === "right") { if (r.cols < 4) { r.cells.splice(side === "left" ? ci : ci + 1, 0, newCell()); r.cols = r.cells.length; } }
    else if (r.cells.length === 1) l.rows.splice(side === "top" ? i : i + 1, 0, makeRow(["auto"]));
    else { const it = r.cells[ci].items; if (side === "top") it.unshift(makeItem("text")); else it.push(makeItem("text")); }
    return l;
  });
  const moveRow = (rid, d) => change((l) => { const i = l.rows.findIndex((x) => x.id === rid), j = i + d; if (j >= 0 && j < l.rows.length) [l.rows[i], l.rows[j]] = [l.rows[j], l.rows[i]]; return l; });
  const dropRow = (toId, pos) => { const from = rowDrag.current; if (from && from !== toId) moveRowTo(from, toId, pos); };
  const moveRowTo = (from, toId, pos) => change((l) => {
    const i = l.rows.findIndex((x) => x.id === from);
    if (i < 0) return l;
    const [row] = l.rows.splice(i, 1);
    const j = l.rows.findIndex((x) => x.id === toId);
    l.rows.splice(j < 0 ? l.rows.length : pos === "after" ? j + 1 : j, 0, row);
    return l;
  });
  // removing a hero: an extra hero is deleted; the banner of the page itself is switched off (it can be switched on again with "Hero tonen")
  const removeRow = async (r) => {
    if (!(await confirmDialog(r.hero === "plain" ? tx("Dit raster verwijderen?") : r.hero ? tx("Deze hero verwijderen?") : tx("Deze rij verwijderen?"), { danger: true }))) return;
    if (own(r)) change((l) => { l.hero_off = true; l.rows = l.rows.filter((x) => x.id !== r.id); return l; });
    else delRow(r.id);
  };
  // a column (placeholder) has its own pencil and cross: the cross empties it, or removes the column when it is empty already
  const delCell = async (r, c) => {
    if (c.items.length) { if (!(await confirmDialog(tx("Alles in deze kolom verwijderen?"), { danger: true }))) return; change((l) => { l.rows.flatMap((x) => x.cells).find((x) => x.id === c.id).items = []; return l; }); return; }
    if (r.cells.length > 1) { change((l) => { const row = l.rows.find((x) => x.id === r.id); row.cells = row.cells.filter((x) => x.id !== c.id); row.cols = row.cells.length; return l; }); return; }
    removeRow(r);
  };
  const delRow = (rid) => change((l) => { l.rows = l.rows.filter((x) => x.id !== rid); return l; });
  const setAllCells = (rid, patch) => change((l) => { const row = l.rows.find((x) => x.id === rid); if (row) row.cells.forEach((c) => Object.assign(c, patch)); return l; });
  const setCell = (cid, patch) => change((l) => { Object.assign(cellsOf(l).find((c) => c.id === cid), patch); return l; });
  const compItem = (comp) => ({ id: uid(), type: "widget", ref: "", widget: "code", data: { html: comp.html, css: "", kit: true, tag: comp.easy2edit_tag, name: comp.name, ...(comp.set ? { set: comp.set } : {}) } });
  const addComponent = (cid, comp) => { setCompPop(null); if (!cid) { addToPage(compItem(comp)); return; } change((l) => { cellsOf(l).find((c) => c.id === cid).items.push(compItem(comp)); return l; }); };
  const makeItem = (type, ref = "", widget = "") => ({ id: uid(), type, ref, ...(type === "widget" ? { widget, data: JSON.parse(JSON.stringify(WIDGET_DEFAULTS[widget] || {})) } : {}), ...(type === "heading" ? { style: { tag: "k2", w: "50%" } } : type === "text" || (type === "widget" && widget !== "code") ? { style: { w: "50%" } } : type === "button" ? { btn: { labels: { nl: "Knop" } } } : type === "spacer" ? { style: { h: 40 } } : type === "line" ? { style: { lw: 100, th: 1 } } : {}) });
  const addItem = (cid, type, ref = "", widget = "") => { setMenu(null); change((l) => { cellsOf(l).find((c) => c.id === cid).items.push(makeItem(type, ref, widget)); return l; }); };
  // from the panel: into the picked column, or the last column of the page, or a new block when the page is empty
  const targetCell = (l) => cellsOf(l).find((c) => c.id === curCell) || l.rows.filter((r) => !(heroOff && own(r))).slice(-1)[0]?.cells.slice(-1)[0];
  // a part dragged from the panel is dropped in a column (before a part), or on the line between two blocks (a new block)
  const itemFromPanel = (pd) => (pd.kind === "component" ? compItem(pd.comp) : pd.kind === "object" ? makeItem("object", pd.slug) : pd.kind === "media" ? makeItem("image") : makeItem(pd.type, "", pd.widget));
  const afterPanelDrop = async (pd, it) => { if (pd.kind === "media") { try { await putMedia(it.ref && it.type !== "object" ? it.ref : `layout.${pageKey}.${it.id}`, pd.media); } catch (e) { alertDialog(errorText(e)); } } };
  const dropPanel = (cid, beforeId) => {
    const pd = panelDrag(); setPanelDrag(null);
    if (!pd) return;
    if (pd.kind === "grid") { addGridIn(pd.grid, cid, beforeId); return; }  // a grid dropped on a column: a grid part in that column (for example in a hero)
    const it = itemFromPanel(pd);
    change((l) => { const cell = cellsOf(l).find((c) => c.id === cid); if (!cell) return l; const at = beforeId ? cell.items.findIndex((x) => x.id === beforeId) : -1; cell.items.splice(at < 0 ? cell.items.length : at, 0, it); return l; });
    setCurCell(cid); afterPanelDrop(pd, it);
  };
  const dropPanelRow = (after) => {
    const pd = panelDrag(); setPanelDrag(null);
    if (!pd) return;
    if (pd.kind === "grid") { addGridAt(pd.grid, after || null); return; }
    const it = itemFromPanel(pd), row = makeRow(["auto"]);
    row.cells[0].items.push(it);
    change((l) => { const at = after ? l.rows.findIndex((x) => x.id === after) + 1 : 0; l.rows.splice(at, 0, row); return l; });
    setCurCell(row.cells[0].id); afterPanelDrop(pd, it);
  };
  const addToPage = (item) => change((l) => { let cell = targetCell(l); if (!cell) { const row = { id: uid(), cols: 1, gap: "md", cells: [newCell()] }; l.rows.push(row); cell = row.cells[0]; } cell.items.push(item); return l; });
  const setObjLayout = (iid, n) => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === iid) { if (n === "1") delete x.layout; else x.layout = n; } })); return l; });
  const setItem = (iid, patch) => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === iid) { x.style = { ...(x.style || {}), ...patch }; Object.keys(x.style).forEach((k) => { if (x.style[k] === "" || x.style[k] == null) delete x.style[k]; }); if (!Object.keys(x.style).length) delete x.style; } })); return l; });
  const dropFixed = (cid, before) => { // a fixed element of the page (logo, title, intro) is dropped in a cell
    const f = dragFixed();
    if (!f || f.page !== pageKey) return false;
    dragFixed(null); document.documentElement.classList.remove("fixed-dragging");
    change((l) => {
      const cell = cellsOf(l).find((c) => c.id === cid);
      if (!cell) return l;
      const item = { id: uid(), type: f.type, ref: f.id };
      const at = before ? cell.items.findIndex((x) => x.id === before) : -1;
      cell.items.splice(at < 0 ? cell.items.length : at, 0, item);
      l.moved = [...new Set([...(l.moved || []), f.id])];
      return l;
    });
    return true;
  };
  const delItem = (iid) => change((l) => { cellsOf(l).forEach(((c) => { const gone = c.items.find((x) => x.id === iid); if (gone?.ref && gone.type !== "object") l.moved = (l.moved || []).filter((k) => k !== gone.ref); c.items = c.items.filter((x) => x.id !== iid); })); if (!(l.moved || []).length) delete l.moved; return l; });

  // copy, duplicate and paste of a part of the page (an item or a whole block): the copy goes to the clipboard (and is remembered here, so Paste shows up on other places and pages)
  const CLIP = "e2e-page-clip";
  const readClip = () => { try { const c = JSON.parse(localStorage.getItem(CLIP) || "null"); return c && c.e2e === 1 && (c.kind === "item" || c.kind === "row") ? c : null; } catch { return null; } };
  const [clip, setClip] = useState(readClip);
  const [note, setNote] = useState("");
  useEffect(() => { const f = () => setClip(readClip()); window.addEventListener("storage", f); return () => window.removeEventListener("storage", f); }, []);
  const tell = (m) => { setNote(m); setTimeout(() => setNote((n) => (n === m ? "" : n)), 2500); };
  const storeClip = (kind, data) => {
    const c = { e2e: 1, kind, page: pageKey, data };
    try { localStorage.setItem(CLIP, JSON.stringify(c)); } catch { /* private window: it still works until the page is closed */ }
    setClip(c);
    try { navigator.clipboard?.writeText(JSON.stringify(c)).catch(() => {}); } catch { /* no clipboard right: the copy stays in the editor */ }
  };
  const COPYTYPES = ["text", "heading", "image"];
  // a copy of an item with a new id; its texts and image choice move to the new content key (pairs)
  const cloneItem = (it, srcPage, pairs) => {
    const n = JSON.parse(JSON.stringify(it)); n.id = uid();
    if (it.type === "grid") n.rows = (it.rows || []).map((sr) => ({ id: uid(), cells: sr.cells.map((sc) => ({ ...JSON.parse(JSON.stringify(sc)), id: uid(), items: sc.items.map((x) => cloneItem(x, srcPage, pairs)) })) }));
    if (COPYTYPES.includes(it.type)) { pairs.push({ from: it.ref && it.type !== "object" ? it.ref : `layout.${srcPage}.${it.id}`, to: `layout.${pageKey}.${n.id}` }); delete n.ref; }
    return n;
  };
  const cloneRow = (r, srcPage, pairs) => {
    const n = JSON.parse(JSON.stringify(r)); n.id = uid(); delete n.anchor; delete n.title;
    n.cells = r.cells.map((c) => ({ ...JSON.parse(JSON.stringify(c)), id: uid(), items: c.items.map((x) => cloneItem(x, srcPage, pairs)) }));
    return n;
  };
  const sendPairs = async (pairs) => { if (pairs.length) { try { await api("/content/copy/", { method: "POST", body: { pairs } }); } catch (e) { alertDialog(errorText(e)); } } };
  const copyItem = (it) => { storeClip("item", it); tell(tx("Gekopieerd naar het klembord. Je kunt het op een andere plek plakken.")); };
  const copyRow = (r) => { storeClip("row", r); tell(tx("Blok gekopieerd naar het klembord. Je kunt het op een andere plek plakken.")); };
  const putItem = async (it, srcPage, cid, afterId) => {
    const pairs = [], n = cloneItem(it, srcPage, pairs);
    await sendPairs(pairs);
    change((l) => { const cell = cellsOf(l).find((c) => c.id === cid); if (!cell) return l; const at = afterId ? cell.items.findIndex((x) => x.id === afterId) + 1 : cell.items.length; cell.items.splice(at, 0, n); return l; });
    if (pairs.length) softRefresh(); // the texts of the new part are asked again, the page stays
  };
  const putRow = async (r, srcPage, afterId) => {
    const pairs = [], n = cloneRow(r, srcPage, pairs);
    await sendPairs(pairs);
    change((l) => { const at = afterId === "top" ? 0 : afterId ? l.rows.findIndex((x) => x.id === afterId) + 1 : l.rows.length; l.rows.splice(at, 0, n); return l; });
    if (pairs.length) softRefresh();
  };
  const dupItem = (it, cid) => putItem(it, pageKey, cid, it.id).then(() => tell(tx("Gedupliceerd.")));
  const dupRow = (r) => putRow(r, pageKey, r.id).then(() => tell(tx("Blok gedupliceerd.")));
  const pasteItem = (cid, afterId) => { if (clip?.kind === "item") { putItem(clip.data, clip.page, cid, afterId); tell(tx("Geplakt.")); } };
  const pasteRow = (afterId) => { if (clip?.kind === "row") { putRow(clip.data, clip.page, afterId); tell(tx("Blok geplakt.")); } };
  const CopyIcon = <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2" /><path d="M5 15V5a2 2 0 012-2h10" /></svg>;
  const DupIcon = <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="3" width="14" height="14" rx="2" /><path d="M21 8v11a2 2 0 01-2 2H8M10 10v4M8 12h4" /></svg>;
  const PasteIcon = <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4V3h6v1M9 11h6M9 15h6" /></svg>;

  if (!layout) return null;
  if (!editing && !layout.rows.some((r) => r.cells.some((c) => c.items.length))) return layout.back?.on ? <SiteBack cfg={layout.back} /> : null;  // no blocks: still the back button

  // a column of a grid part: parts can be dropped in it and added to it, like in a column of a block
  const renderSubCell = (c) => (
    <div className={`pb-cell pb-subcell${editing ? " edit" : ""}${shell && curCell === c.id ? " sel" : ""}`} key={c.id} data-cid={c.id}
      onClickCapture={() => { if (shell) setCurCell(c.id); }} onMouseDown={editing ? (e) => { e.stopPropagation(); setCurCell(c.id); } : undefined}
      style={{ "--ha": AL_H[c.halign], "--jv": AL_V[c.valign], textAlign: c.halign }}
      {...(editing ? {
        onDragOver: (e) => { if (drag.current || dragFixed() || panelDrag()) { e.preventDefault(); e.stopPropagation(); e.currentTarget.classList.add("drop-over"); } },
        onDragLeave: (e) => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.classList.remove("drop-over"); },
        onDrop: (e) => { e.preventDefault(); e.stopPropagation(); e.currentTarget.classList.remove("drop-over"); if (panelDrag() && !drag.current) { dropPanel(c.id, null); return; } if (dragFixed() && !drag.current) { dropFixed(c.id, null); return; } if (drag.current) move(drag.current, c.id, null); drag.current = null; setOver(null); setDragOn(null); setDragging(false); },
      } : {})}>
      {editing && !shell && (
        <div className="pb-cellbar pb-subbar" onClick={(e) => e.stopPropagation()}>
          <span className="pb-add">
            <button type="button" className="btn sm primary pb-addbtn" onClick={() => setMenu(menu === c.id ? null : c.id)}>+ {tx("Toevoegen")}</button>
            {menu === c.id && <PageAddMenu cols={1} objectCount={objOn ? objects.length : undefined} onAdd={(type, widget) => addItem(c.id, type, "", widget)} onCols={() => setMenu(null)} onObjects={() => { setMenu(null); setObjQ(""); setObjPop({ cell: c.id, row: rowOf(layout, c.id)?.id }); }} onComponents={() => { setMenu(null); setCompPop({ cell: c.id }); }} onComponent={(comp) => { setMenu(null); addComponent(c.id, comp); }} onClose={() => setMenu(null)} />}
          </span>
        </div>
      )}
      {c.items.map((it) => renderItem(c, it))}
      {editing && !c.items.length && <div className="pb-empty">{tx("Leeg: sleep hier iets naartoe of voeg iets toe")}</div>}
    </div>
  );
  const setGrid = (iid, fn) => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === iid && x.type === "grid") fn(x); })); return l; });
  // the columns of one row of a grid part: the widths, and fewer columns put their parts in the last column that stays
  const setGridCols = (iid, ri, widths) => setGrid(iid, (g) => {
    const sr = g.rows[ri]; if (!sr) return;
    while (sr.cells.length > widths.length) { const gone = sr.cells.pop(); sr.cells[sr.cells.length - 1].items.push(...gone.items); }
    while (sr.cells.length < widths.length) sr.cells.push(newCell());
    sr.cells.forEach((c, i) => { c.width = widths[i]; });
  });
  const renderItem = (c, it) => {
    const key = it.ref && it.type !== "object" ? it.ref : `layout.${pageKey}.${it.id}`; // a fixed element that was dragged in keeps its own content key
    const ha = it.style?.align || c.halign;  // the Position tab: sideways (an empty choice follows the cell)
    const va = it.style?.valign;  // and up and down
    const posStyle = { ...(it.style?.align && it.type !== "image" ? { alignSelf: { left: "flex-start", center: "center", right: "flex-end" }[it.style.align] } : {}), ...(va === "top" ? { marginBottom: "auto" } : va === "middle" ? { marginTop: "auto", marginBottom: "auto" } : va === "bottom" ? { marginTop: "auto" } : {}) };
    const body = it.type === "text" ? <div className={`pb-tstyle${it.style?.tag ? ` ts-${it.style.tag}` : ""}${it.style?.size ? " ts-size" : ""}${it.style?.color ? " ts-color" : ""}${it.style?.font ? " ts-font" : ""}${it.style?.italic ? " ts-italic" : ""}`} style={{ padding: padCss(it.style?.pad), ...(it.style?.bg || it.style?.border ? { ...(it.style.bg ? { background: it.style.bg } : {}), ...(it.style.border ? { border: `1px solid ${it.style.border}` } : {}), borderRadius: `${it.style.radius ?? 999}px`, width: "fit-content", maxWidth: "100%", ...(it.style.minw ? { minWidth: it.style.minw, boxSizing: "border-box", textAlign: "center" } : {}) } : {}), ...(it.style?.size ? { "--ti-size": `${it.style.size}rem` } : {}), ...(it.style?.color ? { "--ti-color": colorOf(it.style.color) } : {}), ...(it.style?.font ? { "--ti-font": FONT_VAR[it.style.font] } : {}) }}><EditableText id={key} removable={false} as="div" rich fallback={editing ? tx("Klik om tekst te typen") : ""} className="pb-text" /></div>
      : it.type === "heading" ? <div className={`pb-tstyle ts-${it.style?.tag || "k2"}${it.style?.size ? " ts-size" : ""}${it.style?.color ? " ts-color" : ""}${it.style?.font ? " ts-font" : ""}${it.style?.weight ? " ts-weight" : ""}${it.style?.italic ? " ts-italic" : ""}`} style={{ padding: padCss(it.style?.pad), ...(it.style?.size ? { "--ti-size": `${it.style.size}rem` } : {}), ...(it.style?.color ? { "--ti-color": colorOf(it.style.color) } : {}), ...(it.style?.font ? { "--ti-font": FONT_VAR[it.style.font] } : {}), ...(it.style?.weight ? { "--ti-weight": it.style.weight } : {}), ...(it.style?.accent ? { "--ti-accent": it.style.accent } : {}), textAlign: it.style?.align || c.halign, ...(it.style?.mb !== undefined ? { marginBottom: `${it.style.mb}rem` } : {}) }}><EditableText id={key} removable={false} rich={!!it.style?.accent} as={{ k1: "h2", k2: "h3", k3: "h4", k4: "h5" }[it.style?.tag || "k2"] || "h3"} fallback={editing ? tx("Klik om een kop te typen") : ""} className="pb-text pb-heading" /></div>
      : it.type === "button" ? <PbButton it={it} c={{ ...c, halign: ha }} editing={editing} />
      : it.type === "widget" ? <PbWidget it={it} editing={editing} />
      : it.type === "spacer" ? <div className="pb-spacer" style={{ height: it.style?.hu === "pct" ? `${it.style?.h ?? 10}vh` : (it.style?.h ?? 40) }} aria-hidden="true">{editing && <small className="muted">{it.style?.h ?? (it.style?.hu === "pct" ? 10 : 40)} {it.style?.hu === "pct" ? "%" : "px"}</small>}</div>
      : it.type === "line" ? <div className="pb-line" style={{ padding: padCss(it.style?.pad), justifyContent: { left: "flex-start", center: "center", right: "flex-end" }[ha] || "flex-start" }}><hr style={{ width: `${it.style?.lw ?? 100}%`, borderTopWidth: it.style?.th ?? 1, ...(it.style?.color ? { borderColor: colorOf(it.style.color) } : {}) }} /></div>
      : it.type === "image" ? <div className={`pb-imgstyle${it.style?.w ? " has-w" : ""}`} style={{ ...(it.style?.align ? { justifyContent: { left: "flex-start", center: "center", right: "flex-end" }[it.style.align] } : {}), "--ii-w": it.style?.w || "auto", "--ii-o": (it.style?.opacity ?? 100) / 100, "--ii-r": it.style?.radius !== undefined ? `${it.style.radius}px` : "inherit" }}><EditableImage id={key} removable={false} video className="pb-img" fallback={it.ref === "home.hero" ? <Logo /> : <div className="pb-ph pb-ph-img" role="img" aria-label={tx("Afbeelding")}><svg viewBox="0 0 64 48" width="64" height="48" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="4" y="4" width="56" height="40" rx="5" /><circle cx="21" cy="18" r="5" /><path d="M4 36l15-13 11 10 9-8 21 17" /></svg>{editing && <span>{tx("Klik om een afbeelding te kiezen")}</span>}</div>} /></div>
      : it.type === "grid" ? <div className="pb-subgrid" style={{ ...(it.style?.pad ? { padding: padCss(it.style.pad) } : {}) }}>{(it.rows || []).map((sr) => <div key={sr.id} className={`pb-row pb-subrow gap-${it.gap || "md"}`} style={{ "--cols": sr.cells.length, "--tpl": columns(sr) }}>{sr.cells.map((sc) => renderSubCell(sc))}</div>)}</div>
      : it.style?.pad ? <div className="pb-objpad" style={{ padding: padCss(it.style.pad) }}><SysObjectBySlug slug={it.ref} layout={it.layout} /></div> : <SysObjectBySlug slug={it.ref} layout={it.layout} />;
    const gapStyle = { ...(it.style?.mt ? { marginTop: `${it.style.mt}rem` } : {}), ...(it.style?.mb !== undefined && it.type !== "heading" ? { marginBottom: `${it.style.mb}rem` } : {}) }; // exact space above and below (an imported design)
    const tight = it.style?.mb !== undefined ? " pb-tight" : "";
    const selected = !!(itemOpen[it.id] || btnEdit === it.id || widgetEdit === it.id);  // the part whose settings are open in the panel: its outline, bar and buttons stay visible
    const sized = (it.type === "text" || it.type === "heading" || it.type === "object" || it.type === "grid" || (it.type === "widget" && it.widget !== "code")) && it.style?.w ? " sized" : "";  // a size in % or px (the Position tab)
    const imgItem = it.type === "image" && !it.style?.align ? " img-item" : "";  // a picture without its own alignment: the block is as big as the picture (also the outline and the buttons)
    const wFont = it.type === "widget" && it.style?.font ? " w-font" : "", wSize = it.type === "widget" && it.style?.size ? " w-size" : "";  // a ready-made part (a quote ...): its own font and size, else the theme
    const wColor = it.type === "widget" && it.style?.color ? " w-color" : "";
    const wItalic = it.type === "widget" && it.style?.italic ? " w-italic" : "";
    const imgVars = it.type === "image" ? { "--ii-w": it.style?.w || "auto" } : { ...(sized ? { "--iw": it.style.w } : {}), ...(wSize ? { "--ti-size": `${it.style.size}rem` } : {}), ...(wFont ? { "--ti-font": FONT_VAR[it.style.font] } : {}), ...(wColor ? { "--ti-color": colorOf(it.style.color) } : {}), ...(it.type === "widget" && it.style?.qcolor ? { "--qm": colorOf(it.style.qcolor) } : {}) };
    if (!editing) return <div className={`pb-item${it.type === "object" ? " obj" : ""}${it.type === "button" ? " btnitem" : ""}${tight}${imgItem}${sized}${wFont}${wSize}${wColor}${wItalic}`} key={it.id} style={{ textAlign: it.style?.talign || ha, ...gapStyle, ...posStyle, ...imgVars }}>{body}</div>;
    const label = it.type === "grid" ? tx("Raster") : it.type === "widget" ? tx(WIDGET_NAMES[it.widget] || "Onderdeel") : it.type === "button" ? tx("Knop") : it.type === "spacer" ? tx("Tussenruimte") : it.type === "line" ? tx("Lijn") : it.type === "heading" ? tx("Kop") : it.type === "text" ? tx("Tekst") : it.type === "image" ? tx("Afbeelding") : (objects.find((o) => o.slug === it.ref)?.data?.name || it.ref);
    const shown = over?.id === it.id ? ` drop-${over.pos}` : "";
    const hover = (e) => { // above the middle of the item = before it, below = after it
      if ((!drag.current && !dragFixed() && !panelDrag()) || drag.current === it.id) return;
      e.preventDefault(); e.stopPropagation();
      const r = e.currentTarget.getBoundingClientRect();
      const pos = e.clientY < r.top + r.height / 2 ? "before" : "after";
      if (over?.id !== it.id || over.pos !== pos) setOver({ id: it.id, pos });
    };
    const drop = (e) => {
      e.preventDefault(); e.stopPropagation();
      const from = drag.current, pos = over?.id === it.id ? over.pos : "before";
      if (!from && panelDrag()) { const nx = pos === "before" ? it.id : c.items[c.items.findIndex((x) => x.id === it.id) + 1]?.id; dropPanel(c.id, nx || null); setOver(null); return; }
      if (!from && dragFixed()) { const nx = pos === "before" ? it.id : c.items[c.items.findIndex((x) => x.id === it.id) + 1]?.id; dropFixed(c.id, nx || null); setOver(null); return; }
      drag.current = null; setOver(null); setDragOn(null); setDragging(false);
      if (!from || from === it.id) return;
      const next = pos === "before" ? it.id : c.items[c.items.findIndex((x) => x.id === it.id) + 1]?.id;
      move(from, c.id, next === from ? null : next || null);
    };
    return (
      <div data-iid={it.id} onClick={(e) => selectItem(it, c, e)} className={`pb-item edit${it.type === "object" ? " obj" : ""}${it.type === "button" ? " btnitem" : ""}${shown}${dragOn === it.id ? " dragging" : ""}${imgItem}${sized}${wFont}${wSize}${wColor}${wItalic}${selected ? " selected" : ""}`} key={it.id} style={{ textAlign: it.style?.talign || ha, ...(it.type === "object" || it.type === "grid" ? gapStyle : {}), ...posStyle, ...imgVars }}
        onDragOver={hover} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOver((o) => (o?.id === it.id ? null : o)); }} onDrop={drop}>
        {shell && <button type="button" className="pb-pencil" title={tx("Bewerken in het paneel")} aria-label={tx("Bewerken in het paneel")} onClick={(e) => { e.stopPropagation(); selectItem(it, c, { target: document.body }); }}>✎</button>}
        {shell && <span className="pb-pencil hand" role="button" tabIndex={-1} draggable title={tx("Sleep om te verplaatsen")} aria-label={tx("Sleep om te verplaatsen")} onClick={(e) => e.stopPropagation()}
          onDragStart={(e) => { e.stopPropagation(); drag.current = it.id; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", it.id); const box = e.currentTarget.closest(".pb-item"); if (box) e.dataTransfer.setDragImage(box, 16, 16); setTimeout(() => { setDragOn(it.id); setDragging(true); }, 0); }}
          onDragEnd={() => { drag.current = null; setOver(null); setDragOn(null); setDragging(false); }}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M18 11V6a2 2 0 00-4 0v5M14 10V4a2 2 0 00-4 0v6M10 10.5V6a2 2 0 00-4 0v8" /><path d="M18 8a2 2 0 014 0v6a8 8 0 01-8 8h-2c-2.8 0-4.5-.9-6-2.4l-3.6-3.6a2 2 0 012.8-2.8L7 15" /></svg>
        </span>}
        {shell && <button type="button" className="pb-pencil del" title={tx("Verwijderen")} aria-label={tx("Verwijderen")} onClick={(e) => { e.stopPropagation(); delItem(it.id); }}>×</button>}
        <div className="pb-itembar">
          <span className="pb-itemleft">
          <span className="pb-grip" title={tx("Sleep om te verplaatsen")} draggable
            onDragStart={(e) => { drag.current = it.id; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", it.id); const box = e.currentTarget.closest(".pb-item"); if (box) e.dataTransfer.setDragImage(box, 16, 16); setTimeout(() => { setDragOn(it.id); setDragging(true); }, 0); }}
            onDragEnd={() => { drag.current = null; setOver(null); setDragOn(null); setDragging(false); }}>⋮⋮ <small>{label}</small></span>
          {(it.type === "text" || it.type === "heading" || it.type === "spacer" || it.type === "line" || it.type === "button" || it.type === "widget") && <button type="button" className={`pb-gear sm${itemOpen[it.id] ? " on" : ""}`} onClick={() => (it.type === "button" ? openIn(() => setBtnEdit(it.id)) : it.type === "widget" ? (it.widget === "code" ? setWidgetEdit(it.id) : openIn(() => setWidgetEdit(it.id))) : toggleItem(it.id))} aria-expanded={!!itemOpen[it.id]} title={tx("Tekstinstellingen")} aria-label={tx("Tekstinstellingen")}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 110-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 114 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 110 4h-.1a1.7 1.7 0 00-1.5 1z" /></svg>
          </button>}
          {it.type === "object" && (() => { // a system object (product overview, donation, subscription ...): its settings, in a popup (a donation or subscription: its own admin page)
            const o = objects.find((x) => x.slug === it.ref);
            if (!o) return null;
            if (o.kind === "widget") return <button type="button" className={`btn sm pb-edit${itemOpen[it.id] ? " on" : ""}`} title={tx("Instellingen van dit widget")} aria-label={tx("Instellingen van dit widget")} onClick={(e) => { e.stopPropagation(); setBarOpen({}); setItemOpen({ [it.id]: true }); showSettings(); }}><IconEdit width={13} height={13} /></button>;
            const plug = o.kind === "plugin" || o.kind === "plugin_item" || o.kind === "plugin_part";
            const href = o.kind === "donation" ? "/dashboard/admin/donations" : o.kind === "plan" ? "/dashboard/admin/subscriptions" : "";
            if (o.kind === "media") return <button type="button" className="btn sm pb-edit" title={tx("Dit systeemobject bewerken")} aria-label={tx("Dit systeemobject bewerken")} onClick={() => api("/mediaviews/").then((vs) => { const v = vs.find((x) => x.name === o.data?.name); if (v) setMediaEdit(v); })}><IconEdit width={13} height={13} /></button>;
            if (plug && o.data?.admin_web) return <button type="button" className="btn sm pb-edit" title={tx("Dit systeemobject bewerken")} aria-label={tx("Dit systeemobject bewerken")} onClick={() => setObjEdit(o)}><IconEdit width={13} height={13} /></button>;
            return href ? <a className="btn sm pb-edit" href={href} target="_blank" rel="noreferrer" title={tx("Dit systeemobject bewerken")} aria-label={tx("Dit systeemobject bewerken")}><IconEdit width={13} height={13} /></a> : null;
          })()}
          <button type="button" className="btn sm pb-edit" title={tx("Kopiëren naar het klembord")} aria-label={tx("Kopiëren naar het klembord")} onClick={() => copyItem(it)}>{CopyIcon}</button>
          <button type="button" className="btn sm pb-edit" title={tx("Dupliceren")} aria-label={tx("Dupliceren")} onClick={() => dupItem(it, c.id)}>{DupIcon}</button>
          </span>
          <button type="button" className="btn sm danger pb-x pb-trash" title={tx("Dit onderdeel van de pagina verwijderen")} aria-label={tx("Dit onderdeel van de pagina verwijderen")} onClick={() => delItem(it.id)}><IconTrash width={22} height={22} /></button>
        </div>
        {it.type === "object" && itemOpen[it.id] && objects.find((x) => x.slug === it.ref)?.kind === "widget" && sbHost(<WidgetOptions slug={it.ref} />)}
        {it.type === "grid" && itemOpen[it.id] && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()} data-easy2edit-tag="ui-grid-settings">
            <strong>{tx("Raster")}<InfoTip text="Een raster in deze kolom: rijen met eigen kolommen. Sleep onderdelen in de vakken of klik een vak aan en voeg toe via Elementen." /></strong>
            <Tabs tabs={[["layout", "Indeling"], ["size", "Breedte"], ["space", "Ruimte"]]} value={itemTab[it.id] || "layout"} onChange={(k) => setItemTab((s) => ({ ...s, [it.id]: k }))} />
            {(itemTab[it.id] || "layout") === "layout" && (
              <div className="pb-cols">
                {(it.rows || []).map((sr, ri) => (
                  <div key={sr.id} className="pb-colchooser" role="group" aria-label={`${tx("Rij")} ${ri + 1}`}>
                    <span className="pb-stylerow"><strong>{tx("Rij")} {ri + 1}</strong>
                      {it.rows.length > 1 && <button type="button" className="btn sm danger" onClick={async () => { if (sr.cells.some((x) => x.items.length) && !(await confirmDialog(tx("Deze rij met de onderdelen erin verwijderen?"), { okLabel: tx("Verwijderen"), cancelLabel: tx("Annuleren") }))) return; setGrid(it.id, (g) => { g.rows = g.rows.filter((x) => x.id !== sr.id); }); }}>{tx("Rij verwijderen")}</button>}</span>
                    <span className="pb-coltiles">
                      {COLUMN_LAYOUTS.map(([name, widths]) => {
                        const on = sr.cells.length === widths.length && sr.cells.every((x, i) => (x.width || "auto") === widths[i]);
                        return <button key={name} type="button" className={`pb-coltile${on ? " on" : ""}`} onClick={() => setGridCols(it.id, ri, widths)} title={`${widths.length} ${tx("kolommen")}: ${name}`}><span>{widths.map((w, i) => <i key={i} style={{ flex: w === "auto" ? 1 : Number(w) }} />)}</span><small>{name}</small></button>;
                      })}
                    </span>
                  </div>
                ))}
                <div className="pb-stylerow">
                  {(it.rows || []).length < 6 && <button type="button" className="btn sm" onClick={() => setGrid(it.id, (g) => { g.rows.push({ id: uid(), cells: [newCell(), newCell()] }); })}>+ {tx("Rij toevoegen")}</button>}
                  <span>{tx("Ruimte tussen de vakken")}</span>
                  <select value={it.gap || "md"} onChange={(e) => setGrid(it.id, (g) => { g.gap = e.target.value; })} style={{ width: "auto" }}><option value="sm">{tx("Klein")}</option><option value="md">{tx("Normaal")}</option><option value="lg">{tx("Groot")}</option></select>
                </div>
              </div>
            )}
            {itemTab[it.id] === "size" && <PositionTab withSize value={it.style} onChange={(p) => setItem(it.id, p)} />}
            {itemTab[it.id] === "space" && (
              <div className="pb-cols">
                {padControls(it)}
                {[["mt", "Ruimte erboven"], ["mb", "Ruimte eronder"]].map(([k, l]) => (
                  <div className="pb-stylerow" key={k}><span>{tx(l)}</span>
                    <input type="range" min={0} max={6} step={0.25} value={it.style?.[k] ?? 0} onChange={(e) => setItem(it.id, { [k]: Number(e.target.value) })} style={{ width: 160 }} aria-label={tx(l)} /><small className="muted">{it.style?.[k] ?? 0} rem</small></div>
                ))}
              </div>
            )}
          </div>
        )}
        {it.type === "object" && itemOpen[it.id] && objects.find((x) => x.slug === it.ref)?.kind !== "widget" && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()} data-easy2edit-tag="ui-object-settings">
            <strong>{label}</strong>
            <Tabs tabs={[["look", "Opmaak"], ["size", "Breedte"], ["space", "Ruimte"], ["align", "Uitlijnen"]]} value={itemTab[it.id] || "look"} onChange={(k) => setItemTab((s) => ({ ...s, [it.id]: k }))} />
            {(itemTab[it.id] || "look") === "look" && (
              <div className="pb-cols">
                <div className="pb-stylerow"><span>{tx("Opmaak")}</span>
                  <span className="pb-seg">{["1", "2", "3", "4"].map((n) => <button key={n} type="button" className={(it.layout || "1") === n ? "on" : ""} aria-pressed={(it.layout || "1") === n} onClick={() => setObjLayout(it.id, n)}>{[tx("Standaard"), tx("Kaart"), tx("Banner"), tx("Compact")][Number(n) - 1]}</button>)}</span></div>
              </div>
            )}
            {itemTab[it.id] === "size" && <PositionTab withSize withAlign={false} value={it.style} onChange={(p) => setItem(it.id, p)} />}
            {itemTab[it.id] === "space" && (
              <div className="pb-cols">
                {padControls(it)}
                {[["mt", "Ruimte erboven"], ["mb", "Ruimte eronder"]].map(([k, l]) => (
                  <div className="pb-stylerow" key={k}><span>{tx(l)}</span>
                    <input type="range" min={0} max={6} step={0.25} value={it.style?.[k] ?? 0} onChange={(e) => setItem(it.id, { [k]: Number(e.target.value) })} style={{ width: 160 }} aria-label={tx(l)} /><small className="muted">{it.style?.[k] ?? 0} rem</small></div>
                ))}
              </div>
            )}
            {itemTab[it.id] === "align" && <PositionTab value={it.style} onChange={(p) => setItem(it.id, p)} />}
            <div className="pb-stylerow">
              <button type="button" className="btn sm" disabled={!it.style} onClick={() => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === it.id) delete x.style; })); return l; })}>{tx("Terug naar standaard")}</button></div>
          </div>
        )}
        {it.type === "image" && itemOpen[it.id] && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()}>
            {shell && <MediaThumb id={key} onPick={() => setImgPick(key)} />}
            {shell && <div className="pb-stylerow pb-quick"><button type="button" className="btn sm primary" onClick={() => setImgPick(key)}>{tx("Media kiezen")}</button>
              <button type="button" className="btn sm danger" onClick={async () => { if (!(await confirmDialog(tx("De afbeelding of video uit dit blok halen?"), { okLabel: tx("Wissen"), cancelLabel: tx("Annuleren") }))) return; try { await putMedia(key, null); } catch (e) { alertDialog(errorText(e)); } }}>{tx("Media wissen")}</button></div>}
            <ImageStyleSide id={key} position={<PositionTab value={it.style} onChange={(p) => setItem(it.id, p)} />} />
          </div>
        )}
        {it.type === "spacer" && itemOpen[it.id] && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()}>
            <strong>{tx("Tussenruimte")}</strong>
            <Tabs tabs={[["size", "Hoogte"], ["pos", "Position"]]} value={itemTab[it.id] || "size"} onChange={(k) => setItemTab((s) => ({ ...s, [it.id]: k }))} />
            {itemTab[it.id] === "pos" ? <PositionTab value={it.style} onChange={(p) => setItem(it.id, p)} /> : (<>
            {(() => { const pct = it.style?.hu === "pct", cur = it.style?.h ?? (pct ? 10 : 40), top = pct ? 100 : 800; return (
            <div style={{ display: "grid", gap: ".5rem" }}>
              <div className="pb-stylerow"><span>{tx("Hoogte")}</span>
                <input type="number" min={0} max={top} value={cur} onChange={(e) => setItem(it.id, { h: Math.min(top, Math.max(0, Number(e.target.value) || 0)) })} style={{ width: "5rem" }} />
                <select value={pct ? "pct" : "px"} onChange={(e) => setItem(it.id, e.target.value === "pct" ? { hu: "pct", h: 10 } : { hu: "", h: 40 })} aria-label={tx("Eenheid")} style={{ width: "auto", minWidth: "4.5rem" }}><option value="px">px</option><option value="pct">{tx("% van het scherm")}</option></select></div>
              <input type="range" min={0} max={top} step={pct ? 1 : 4} value={Math.min(cur, top)} onChange={(e) => setItem(it.id, { h: Number(e.target.value) })} style={{ width: "100%", minWidth: 0 }} aria-label={tx("Hoogte")} />
            </div>); })()}
            </>)}
          </div>
        )}
        {it.type === "line" && itemOpen[it.id] && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()}>
            <strong>{tx("Lijn")}</strong>
            <Tabs tabs={[["line", "Lijn"], ["space", "Ruimte"], ["pos", "Position"]]} value={itemTab[it.id] || "line"} onChange={(k) => setItemTab((s) => ({ ...s, [it.id]: k }))} />
            {(itemTab[it.id] || "line") === "line" && (
              <div className="pb-cols">
                <div className="pb-stylerow"><span>{tx("Breedte")}</span>
                  <input type="range" min={5} max={100} step={5} value={it.style?.lw ?? 100} onChange={(e) => setItem(it.id, { lw: Number(e.target.value) })} style={{ width: 160 }} aria-label={tx("Breedte")} /><small className="muted">{it.style?.lw ?? 100} %</small></div>
                <div className="pb-stylerow"><span>{tx("Dikte")}</span>
                  <input type="range" min={1} max={20} step={1} value={it.style?.th ?? 1} onChange={(e) => setItem(it.id, { th: Number(e.target.value) })} style={{ width: 160 }} aria-label={tx("Dikte")} /><small className="muted">{it.style?.th ?? 1} px</small></div>
                <div className="pb-stylerow"><span>{tx("Kleur")}</span><ColorPick value={it.style?.color || ""} onChange={(v) => setItem(it.id, { color: v })} /></div>
              </div>
            )}
            {itemTab[it.id] === "space" && <div className="pb-cols">{padControls(it)}</div>}
            {itemTab[it.id] === "pos" && <PositionTab value={it.style} onChange={(p) => setItem(it.id, p)} />}
          </div>
        )}
        {(it.type === "text" || it.type === "heading") && itemOpen[it.id] && sbHost(
          <div className="pb-stylebox" onMouseDown={(e) => e.stopPropagation()}>
            <strong>{it.type === "heading" ? tx("Titel setup") : tx("Tekstinstellingen")}</strong>
            {shell && <div className="pb-sb-content"><small className="muted">{tx("Inhoud")}</small>
              <EditableText id={key} removable={false} as="div" rich={it.type === "text" || !!it.style?.accent} fallback={tx("Klik om te typen")} className="pb-text pb-sb-text" /></div>}
            <Tabs tabs={[["text", "Tekst"], ["color", "Kleur"], ["space", "Ruimte"], ["pos", "Position"], ["align", "Uitlijnen"], ["font", "Lettertype"]]} value={itemTab[it.id] || "text"} onChange={(k) => setItemTab((s) => ({ ...s, [it.id]: k }))} />
            {(itemTab[it.id] || "text") === "text" && (
              <div className="pb-cols">
            <div className="pb-stylerow"><span>{it.type === "heading" ? tx("Niveau") : tx("Opmaak")}</span>
              <select value={it.type === "heading" ? it.style?.tag || "k2" : it.style?.tag || ""} onChange={(e) => setItem(it.id, { tag: e.target.value })}>
                {it.type !== "heading" && <option value="">{tx("Zoals in de tekst")}</option>}<option value="k1">{tx("Kop 1")}</option><option value="k2">{tx("Kop 2")}</option><option value="k3">{tx("Kop 3")}</option><option value="k4">{tx("Kop 4")}</option>{it.type !== "heading" && <option value="p">{tx("Alinea")}</option>}
              </select></div>
              </div>
            )}
            {itemTab[it.id] === "color" && (
              <div className="pb-cols">
            <div className="pb-stylerow"><span>{tx("Kleur")}</span><ColorPick value={it.style?.color || ""} onChange={(v) => setItem(it.id, { color: v })} /></div>
              </div>
            )}
            {itemTab[it.id] === "space" && (
              <div className="pb-cols">
            {padControls(it)}
                {it.type === "heading" && (
                <div className="pb-stylerow"><span>{tx("Ruimte eronder")}</span>
                  <input type="range" min={0} max={4} step={0.25} value={it.style?.mb ?? 0.5} onChange={(e) => setItem(it.id, { mb: Number(e.target.value) })} style={{ width: 160 }} /><small className="muted">{it.style?.mb ?? 0.5} rem</small></div>
                )}
              </div>
            )}
            {itemTab[it.id] === "pos" && <PositionTab withSize value={it.style} onChange={(p) => setItem(it.id, p)} />}
            {itemTab[it.id] === "align" && <TextAlignTab value={it.style} onChange={(p) => setItem(it.id, p)} />}
            {itemTab[it.id] === "font" && <FontTab withWeight={it.type === "heading"} value={it.style} onChange={(p) => setItem(it.id, p)} />}
            <div className="pb-stylerow">
              <button type="button" className="btn sm" disabled={!it.style} onClick={() => change((l) => { cellsOf(l).forEach((c) => c.items.forEach((x) => { if (x.id === it.id) delete x.style; })); return l; })}>{tx("Terug naar thema")}</button></div>
          </div>
        )}
        {it.type === "object" && objects.some((o) => o.slug === it.ref) && (
          <div className="so-picker" onMouseDown={(e) => e.stopPropagation()} role="group" aria-label={tx("Opmaak van dit systeemobject")}>
            <span>{tx("Opmaak")}</span>
            {["1", "2", "3", "4"].map((n) => (
              <button key={n} type="button" className={(it.layout || "1") === n ? "on" : ""} title={`${tx("Opmaak")} ${n}: ${[tx("Standaard"), tx("Kaart"), tx("Banner"), tx("Compact")][Number(n) - 1]}`} aria-pressed={(it.layout || "1") === n} onClick={() => setObjLayout(it.id, n)}>
                <i className={`so-ico so-ico-${n}`} aria-hidden="true"><b /><b /><b /></i>{n}
              </button>
            ))}
          </div>
        )}
        {it.type === "object" ? <FitChrome>{body}</FitChrome> : body}
        {it.type === "object" && !objects.some((o) => o.slug === it.ref) && <small className="muted">{tx("Dit systeemobject bestaat niet meer of staat uit.")}</small>}
      </div>
    );
  };

  // "Klaar" in the settings of a part (button, ready-made part, code): the settings close and the panel shows the Elements again
  const finishSettings = () => { setWidgetEdit(null); setBtnEdit(null); setItemOpen({}); setBarOpen({}); if (shell) { setSbView("elements"); setSbOpen(true); } };
  const itemLabel = (it) => (it.type === "widget" ? tx(WIDGET_NAMES[it.widget] || "Onderdeel") : it.type === "button" ? tx("Knop") : it.type === "spacer" ? tx("Tussenruimte") : it.type === "line" ? tx("Lijn") : it.type === "heading" ? tx("Kop") : it.type === "text" ? tx("Tekst") : it.type === "image" ? tx("Afbeelding") : (objects.find((o) => o.slug === it.ref)?.data?.name || it.ref));
  const goTo = (sel) => document.querySelector(sel)?.scrollIntoView({ behavior: "smooth", block: "center" });
  const shownRows = layout.rows.filter((r) => !(heroOff && own(r)));
  const targetRow = shownRows.find((r) => rowHas(r, curCell)) || shownRows[shownRows.length - 1];
  // the system objects of the website by module or plugin (for the panel)
  const objGroupKey = (o) => ((o.kind === "plugin" || o.kind === "plugin_item" || o.kind === "plugin_part") ? `plugin:${o.data?.name || "plugin"}` : o.kind);
  const objGroupLabel = (o) => (o.kind === "widget" ? "Widgets" : o.kind === "donation" ? "Donaties" : o.kind === "plan" ? "Abonnementen" : o.kind === "marketing" ? "Marketing" : o.kind === "installation" ? "Standaardinstallaties" : o.kind === "pricelist" ? "Prijslijst" : o.kind === "ai" ? "AI" : o.kind === "calculator" ? "Prijsberekening" : o.kind === "orderform" ? "Easy2edit orderform" : o.kind === "media" ? "Media" : (o.data?.plugin_title || o.data?.title || o.data?.name || "Plugin"));
  const objGroups = [];
  objects.forEach((o) => { const k = objGroupKey(o); let g = objGroups.find((x) => x.key === k); if (!g) { g = { key: k, label: objGroupLabel(o), items: [] }; objGroups.push(g); } g.items.push({ slug: o.slug, kind: o.kind, doc: o.kind === "widget" ? o.data?.example_doc : "", desc: o.kind === "widget" ? o.data?.description : "", cat: o.kind === "widget" ? o.data?.category : "", sub: o.kind === "widget" ? o.data?.subcategory : "", height: o.data?.height, typeLabel: o.data?.type_label || "", mtype: o.data?.type || "", name: `${o.names?.[Object.keys(o.names || {})[0]] || o.data?.name || o.slug}` }); });
  objGroups.sort((a, b) => a.label.localeCompare(b.label));
  const addMediaKind = async (kind, label) => {  // a kind of media object that was not made yet (carousel, coverflow, mosaic ...): it is made now, with the pictures (or videos) of the library, and put on the page
    try {
      const v = await api("/mediaviews/", { method: "POST", body: { name: label, type: kind, source: { mode: "all", ids: [], tags: [], limit: 12 } } });
      setObjects(await api("/sysobjects/"));
      addToPage(makeItem("object", `media-${v.slug}`));
    } catch (e) { alertDialog(errorText(e)); }
  };
  const addMedia = async (m) => {  // a picture of the media library on the page: an image part that shows it
    const it = makeItem("image");
    addToPage(it);
    try { await putMedia(it.ref && it.type !== "object" ? it.ref : `layout.${pageKey}.${it.id}`, m); } catch (e) { alertDialog(errorText(e)); }
  };
  // what you can do with the picked block or part (the icons on the page are gone: everything is here, in the panel)
  const pickedId = Object.keys(itemOpen).find((k) => itemOpen[k]) || btnEdit || widgetEdit;
  const pickedItem = pickedId ? cellsOf(layout).map((c) => ({ c, it: c.items.find((x) => x.id === pickedId) })).find((x) => x.it) : null;
  const pickedRowId = Object.keys(barOpen).find((k) => barOpen[k]);
  const pickedRow = !pickedItem && pickedRowId ? layout.rows.find((r) => r.id === pickedRowId) : null;
  const closeAll = () => { setItemOpen({}); setBarOpen({}); setBtnEdit(null); setWidgetEdit(null); };
  const sbActions = shell && (pickedItem || pickedRow) ? (
    <div className="pb-sb-actions">
      <strong>{pickedItem ? itemLabel(pickedItem.it) : (pickedRow.hero ? tx("Hero") : tx("Blok"))}</strong>
      <span>
        {pickedItem && <button type="button" className="btn sm" onClick={() => copyItem(pickedItem.it)}>{tx("Kopiëren")}</button>}
        {pickedItem && <button type="button" className="btn sm" onClick={() => dupItem(pickedItem.it, pickedItem.c.id)}>{tx("Dupliceren")}</button>}
        {pickedRow && <button type="button" className="btn sm" onClick={() => moveRow(pickedRow.id, -1)}>{tx("Omhoog")}</button>}
        {pickedRow && <button type="button" className="btn sm" onClick={() => moveRow(pickedRow.id, 1)}>{tx("Omlaag")}</button>}
        {pickedRow && <button type="button" className="btn sm" onClick={() => dupRow(pickedRow)}>{tx("Dupliceren")}</button>}
        <button type="button" className="btn sm danger" onClick={() => { if (pickedItem) delItem(pickedItem.it.id); else removeRow(pickedRow); closeAll(); }}>{tx("Verwijderen")}</button>
      </span>
    </div>
  ) : null;
  const sbElements = shell ? (
    <PageAddMenu cols={targetRow?.cols || 1} objectCount={objOn ? objects.length : undefined}
      onAdd={(type, widget) => addToPage(makeItem(type, "", widget))}
      onCols={(n) => targetRow && setRow(targetRow.id, { cols: n })}
      onObjects={() => { if (targetRow) { setObjQ(""); setObjPop({ cell: curCell && targetRow.cells.some((c) => c.id === curCell) ? curCell : targetRow.cells[targetRow.cells.length - 1].id, row: targetRow.id }); } }}
      onComponents={() => setCompPop({ cell: "" })}
      onComponent={(comp) => addToPage(compItem(comp))}
      objectGroups={objOn ? objGroups : null} onObject={(slug) => addToPage(makeItem("object", slug))}
      mediaOn={mediaOn} onMedia={addMedia} onMediaKind={addMediaKind}
      onGrid={(key) => addGridIn(key, curCell && cellsOf(layout).some((c) => c.id === curCell) ? curCell : null)}
      onClose={() => {}} />
  ) : null;
  const sbStructure = shell ? (
    <div className="pb-tree">
      {!shownRows.length && <p className="muted">{tx("Deze pagina heeft nog geen blokken. Kies links bij Elementen wat je wilt toevoegen.")}</p>}
      {shownRows.map((r, ri) => (
        <div key={r.id} className="pb-tree-row">
          <div className="pb-tree-line">
            <button type="button" className="pb-tree-name" onClick={() => goTo(`#${CSS.escape(rowNavId(r, ri))}`)}><b>{titleOf(r) || (r.hero === "plain" ? tx("Raster") : r.hero ? tx("Hero") : `${tx("Blok")} ${ri + 1}`)}</b></button>
            <button type="button" className="pb-tree-act" onClick={() => toggleBar(r.id)} title={tx("Instellingen")} aria-label={tx("Instellingen")}>⚙</button>
            <button type="button" className="pb-tree-act" onClick={() => dupRow(r)} title={tx("Dupliceren")} aria-label={tx("Dupliceren")}>⧉</button>
            <button type="button" className="pb-tree-act danger" onClick={() => removeRow(r)} title={tx("Verwijderen")} aria-label={tx("Verwijderen")}>×</button>
          </div>
          {r.cells.map((c, ci) => (
            <div key={c.id} className="pb-tree-cell">
              <button type="button" className={`pb-tree-name cell${curCell === c.id ? " on" : ""}`} onClick={() => setCurCell(c.id)}>{tx("Kolom")} {ci + 1}</button>
              {c.items.map((it) => (
                <div key={it.id} className="pb-tree-line item">
                  <button type="button" className="pb-tree-name" onClick={() => { setCurCell(c.id); goTo(`[data-iid="${it.id}"]`); }}>{itemLabel(it)}</button>
                  {["text", "heading", "spacer", "line", "image"].includes(it.type) && <button type="button" className="pb-tree-act" onClick={() => toggleItem(it.id)} title={tx("Instellingen")} aria-label={tx("Instellingen")}>⚙</button>}
                  {it.type === "button" && <button type="button" className="pb-tree-act" onClick={() => openIn(() => setBtnEdit(it.id))} title={tx("Instellingen")} aria-label={tx("Instellingen")}>⚙</button>}
                  {it.type === "widget" && <button type="button" className="pb-tree-act" onClick={() => (it.widget === "code" ? setWidgetEdit(it.id) : openIn(() => setWidgetEdit(it.id)))} title={tx("Instellingen")} aria-label={tx("Instellingen")}>⚙</button>}
                  <button type="button" className="pb-tree-act danger" onClick={() => delItem(it.id)} title={tx("Verwijderen")} aria-label={tx("Verwijderen")}>×</button>
                </div>
              ))}
            </div>
          ))}
        </div>
      ))}
    </div>
  ) : null;

  return (
    <section ref={root} data-pad={layout.pad || undefined} data-t={layout.auto || heroTheme || undefined} className={`pb${editing ? " editing" : ""}${dragging ? " is-dragging" : ""}`}>
      {shell && imgPick && <MediaPicker kind="all" onClose={() => setImgPick(null)} onPick={async (m) => { const id = imgPick; setImgPick(null); try { await putMedia(id, m); } catch (e) { alertDialog(errorText(e)); } }} />}
      {shell && <EditorShell open={sbOpen} setOpen={setSbOpen} view={sbView} setView={setSbView} title={title || h1 || pageKey} saving={saving} onExit={() => setEditMode(false)} setTarget={setSbTarget} setPageTarget={setPageTarget} actions={sbActions} elements={sbElements} structure={sbStructure} hasSettings={Object.values(barOpen).some(Boolean) || Object.values(itemOpen).some(Boolean)} />}
      {editing && compPop && <ComponentPicker onPick={(comp) => addComponent(compPop.cell, comp)} onClose={() => setCompPop(null)} />}
      {editing && widgetEdit && (() => { const it = cellsOf(layout).flatMap((c) => c.items).find((x) => x.id === widgetEdit); return it ? <WidgetPopup anchor={anchor} widget={it.widget} data={it.data || {}} onChange={(d) => setWidgetData(it.id, d)} position={it.style} onPosition={(p) => setItem(it.id, p)} renderColor={(k) => <ColorPick value={it.style?.[k] || ""} onChange={(v) => setItem(it.id, { [k]: v })} />} onClose={finishSettings} /> : null; })()}
      {editing && btnEdit && (() => { const it = cellsOf(layout).flatMap((c) => c.items).find((x) => x.id === btnEdit); return it ? <PageButtonPopup anchor={anchor} btn={it.btn || {}} onChange={(b) => setBtn(it.id, b)} position={it.style} onPosition={(p) => setItem(it.id, p)} onClose={finishSettings} /> : null; })()}
      {editing && !shell && (
        <button type="button" className={`pb-pagegear${pageOpen ? " on" : ""}`} onClick={() => setPageOpen(!pageOpen)} aria-expanded={pageOpen} title={pageOpen ? tx("Pagina-instellingen verbergen") : tx("Pagina-instellingen tonen")} aria-label={tx("Pagina-instellingen")}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><line x1="4" y1="6" x2="20" y2="6" /><line x1="4" y1="12" x2="20" y2="12" /><line x1="4" y1="18" x2="20" y2="18" /><circle cx="9" cy="6" r="2" fill="var(--card)" /><circle cx="15" cy="12" r="2" fill="var(--card)" /><circle cx="8" cy="18" r="2" fill="var(--card)" /></svg>
        </button>
      )}
      {editing && (pageOpen || (shell && pageTarget)) && sbPage(
        <div className="pb-layout pb-pgset">
          <div className="pb-pgtabs" role="tablist">{[["layout", "Indeling"], ["banner", "Banner en opmaak"], ["back", "Terug-knop"]].map(([k, l]) => <button type="button" role="tab" aria-selected={pgTab === k} key={k} className={pgTab === k ? "on" : ""} onClick={() => setPgTab(k)}>{tx(l)}{k === "back" && layout.back?.on ? <i className="pb-dot" aria-hidden="true" /> : null}</button>)}</div>
          {pgTab === "layout" && <>
          <section className="pb-pgsec"><h4>{tx("Ruimte en breedte")}</h4><div className="pb-listopts"><span className="muted">{tx("Ruimte (padding)")}:</span><select value={layout.pad || "md"} aria-label={tx("Ruimte (padding)")} onChange={(e) => change((x) => { if (e.target.value === "md") delete x.pad; else x.pad = e.target.value; return x; })}>{PAD_OPTS.map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}</select>
<span className="muted">{tx("Items per pagina")}:</span><select value={pageSize} aria-label={tx("Items per pagina")} onChange={(e) => change((x) => { if (e.target.value === "all") delete x.page_size; else x.page_size = e.target.value; return x; })}>{["5", "10", "25", "100", "all"].map((v) => <option key={v} value={v}>{v === "all" ? tx("Alles") : v}</option>)}</select>
<span className="muted">{tx("Breedte van de pagina")}:</span><span className="pb-seg">{[["column", "In de kolom"], ["full", "Paginabreed"]].map(([k, l]) => <button type="button" key={k} className={(pageWide ? "full" : "column") === k ? "on" : ""} onClick={() => change((x) => { if (k === "full") { x.page_width = "full"; delete x.col_width; } else delete x.page_width; return x; })}>{tx(l)}</button>)}</span>
{!pageWide && (() => { const siteW = parseInt(typeof window !== "undefined" ? getComputedStyle(document.documentElement).getPropertyValue("--content-w") : "", 10) || 1100; const w = colWidth || siteW; return <>
<span className="muted">{tx("Breedte van de kolom")}:</span><span style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><input type="range" min={600} max={1800} step={10} value={w} aria-label={tx("Breedte van de kolom")} style={{ flex: 1, minWidth: 0 }} onChange={(e) => { const v = Number(e.target.value); change((x) => { x.col_width = v; return x; }); }} /><strong style={{ whiteSpace: "nowrap", fontSize: ".8rem" }}>{w} px</strong>{colWidth ? <button type="button" className="btn" style={{ padding: ".2rem .5rem", fontSize: ".75rem" }} title={tx("Terug naar de breedte van de website")} onClick={() => change((x) => { delete x.col_width; return x; })}>{tx("Standaard")}</button> : null}</span></>; })()}
</div></section>
          <section className="pb-pgsec"><h4>{tx("Header en footer")}</h4>
            <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!layout.header_off} onChange={(e) => change((x) => { if (e.target.checked) delete x.header_off; else x.header_off = true; return x; })} /><span /></span><span>{tx("Header tonen")}<InfoTip text="Het menu bovenaan de pagina." /></span></label>
            <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!layout.footer_off} onChange={(e) => change((x) => { if (e.target.checked) delete x.footer_off; else x.footer_off = true; return x; })} /><span /></span><span>{tx("Footer tonen")}<InfoTip text="De voet onderaan de pagina." /></span></label>
          </section>
          <section className="pb-pgsec"><h4>{tx("Lijsten")}</h4><div className="pb-listopts"><span className="muted">{tx("Items zoals spelletjes en producten")}:</span>
          <span className="pb-seg">{[["grid", "Raster"], ["rows", "Rijen"]].map(([k, l]) => <button type="button" key={k} className={listView === k ? "on" : ""} onClick={() => change((x) => { x.list = { view: k, center: !!x.list?.center }; return x; })}>{tx(l)}</button>)}</span>
<label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={listCenter} onChange={(e) => change((x) => { x.list = { view: x.list?.view || "grid", center: e.target.checked }; return x; })} /><span /></span><span>{tx("Centreren")}</span></label></div></section>
          </>}
          {pgTab === "back" && <>
          <section className="pb-pgsec"><h4>{tx("Terug-knop")}</h4>
            <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!!layout.back?.on} onChange={(e) => change((x) => { if (e.target.checked) x.back = { on: true, pos: x.back?.pos || "left", place: x.back?.place || "page", size: x.back?.size || "md" }; else delete x.back; return x; })} /><span /></span><span>{tx("Terug-knop tonen")} <small className="muted">{tx("Een knop naar de vorige pagina. Standaard staat hij uit.")}</small></span></label>
            {layout.back?.on && <div className="pb-listopts">
              <span className="muted">{tx("Plek")}:</span><span className="pb-seg">{[["page", "In de pagina"], ["float", "Zwevend onder de header"]].map(([k, l]) => <button type="button" key={k} className={(layout.back.place || "page") === k ? "on" : ""} onClick={() => change((x) => { x.back = { ...x.back, place: k }; return x; })}>{tx(l)}</button>)}</span>
              <span className="muted">{tx("Uitlijning")}:</span><span className="pb-seg">{[["left", "Links"], ["center", "Midden"], ["right", "Rechts"]].map(([k, l]) => <button type="button" key={k} className={(layout.back.pos || "left") === k ? "on" : ""} onClick={() => change((x) => { x.back = { ...x.back, pos: k }; return x; })}>{tx(l)}</button>)}</span>
              <span className="muted">{tx("Maximale grootte")}:</span><span className="pb-seg">{[["sm", "Klein"], ["md", "Normaal"], ["lg", "Groot"]].map(([k, l]) => <button type="button" key={k} className={(layout.back.size || "md") === k ? "on" : ""} onClick={() => change((x) => { x.back = { ...x.back, size: k }; return x; })}>{tx(l)}</button>)}</span>
            </div>}
          </section>
          </>}
          {pgTab === "banner" && <>
          <section className="pb-pgsec"><h4>{tx("Banner")}</h4><label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!layout.hero_off} disabled={NO_HERO.includes(pageKey)} onChange={(e) => change((l) => { if (e.target.checked) delete l.hero_off; else l.hero_off = true; return l; })} /><span /></span><span>{tx("Hero tonen")}<InfoTip text="De banner met de titel bovenaan de pagina." /></span></label></section>
          <section className="pb-pgsec"><h4>{tx("Opmaak")}</h4><LayoutPresets pageKey={pageKey} current={layout.preset || (layout.auto ? "auto" : "")} standard={!!layout.auto || ["community", "search", "payment", "members", "products", "product", "cart", "checkout", "subscriptions", "donations", "games"].includes(pageKey)} onApplied={(d) => setLayout(d)} /></section>
          {["product", "products"].includes(pageKey) && ( // the layout of the webshop for this page: the same options as Webshop > Layout, here at the page
            <div className="pb-shoplayout"><strong>{pageKey === "product" ? tx("Webshop: productpagina") : tx("Webshop: productoverzicht")}</strong>
              <PluginFrame name="webshop" file="web/admin.html" bare keep route={{ params: {}, query: { layout: pageKey === "product" ? "page" : "list" } }} onWrite={() => { clearTimeout(shopTimer.current); shopTimer.current = setTimeout(softRefresh, 700); }} />
            </div>
          )}</>}</div>
      )}
      {layout?.back?.on && <SiteBack cfg={layout.back} />}
      {heroTheme && !heroRow && (title || h1) && (
        <div className="pb-rowwrap hero" data-t={heroTheme}><h1 className="pb-hero-title">{title || h1}</h1></div>
      )}
      {(() => { // number the heroes; the blocks that have a name or an anchor go in the list at the top left
        heroNo.current = {}; let n = 0; layout.rows.forEach((x) => { if (x.hero) heroNo.current[x.id] = ++n; });
        const shown = layout.rows.filter((r) => !(heroOff && own(r)) && (editing || r.hero || r.bg?.url || r.cells.some((c) => c.items.length)));
        return <BlockNav items={shown.map((r) => ({ id: layout.rows.filter((x) => !(heroOff && own(x))).indexOf(r) >= 0 ? rowNavId(r, layout.rows.filter((x) => !(heroOff && own(x))).indexOf(r)) : "", title: titleOf(r) || `${tx("Blok")} ${layout.rows.filter((x) => !(heroOff && own(x))).indexOf(r) + 1}` })).filter((i) => i.id)} />;
      })()}
      {editing && insertBar(null)}
      {layout.rows.filter((r) => !(heroOff && own(r))).map((r, ri) => (
        <Fragment key={r.id}>
        <div id={rowNavId(r, ri)} onClick={(e) => selectRow(r, e)} className={`pb-rowwrap${r.bg?.url ? " has-bg" : ""}${r.hero ? " hero" : r.cols > 1 ? " multi" : ""}${r.h_mode ? " sized" : ""}${r.hero === "custom" ? " custom" : ""}${r.hero === "plain" ? " plain" : ""}${r.bg_off && !r.bg?.url && !r.style?.bg ? " nobg" : ""}${r.inner ? " inner" : ""}${r.style?.bg || r.style?.radius !== undefined ? " styled" : ""}${r.style?.color || autoFg(r.style) ? " tcolor" : ""}${r.cells.some((c) => c.style?.shadow) ? " has-shadow" : ""}${overRow?.id === r.id ? ` row-drop-${overRow.pos}` : ""}`} data-t={r.hero || undefined} key={r.id} onDragOver={(e) => { if (!rowDrag.current || rowDrag.current === r.id) return; e.preventDefault(); const b = e.currentTarget.getBoundingClientRect(); const pos = e.clientY < b.top + b.height / 2 ? "before" : "after"; if (overRow?.id !== r.id || overRow.pos !== pos) setOverRow({ id: r.id, pos }); }}
          onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOverRow((o) => (o?.id === r.id ? null : o)); }}
          onDrop={(e) => { if (!rowDrag.current) return; e.preventDefault(); e.stopPropagation(); const pos = overRow?.id === r.id ? overRow.pos : "before"; dropRow(r.id, pos); rowDrag.current = null; setOverRow(null); setDragging(false); }}
          data-screen={r.screen ? "1" : undefined} data-sqm={r.sq_mobile ? "1" : undefined} data-glow={r.glow === false ? "off" : undefined} data-balign={!r.screen ? r.balign || undefined : undefined} data-pad={r.pad || undefined} data-fx={r.fx || undefined} data-hover={r.hover && r.hover !== "none" ? r.hover : undefined} data-loop={r.loop && r.loop !== "none" ? r.loop : undefined} data-bgpar={r.bgpar ? "1" : undefined} data-v={r.v || undefined} data-touch={r.top === "touch" ? "1" : undefined} data-prev={r.top === "prev" ? "1" : undefined} style={{ ...fxVars(r), ...styleCss(r.style), ...(r.mt !== undefined && r.mt !== null && r.top !== "touch" ? { marginTop: `calc(${r.mt}px - var(--pbg, 1.2rem))` } : {}), ...(r.padding ? { ...(r.padding.t != null ? { paddingTop: `${r.padding.t}px` } : {}), ...(r.padding.r != null ? { paddingRight: `${r.padding.r}px` } : {}), ...(r.padding.b != null ? { paddingBottom: `${r.padding.b}px` } : {}), ...(r.padding.l != null ? { paddingLeft: `${r.padding.l}px` } : {}) } : {}), ...(r.screen ? (() => { const w = Number(r.width && r.width !== "default" ? r.width : 100) || 100, al = r.balign || "center"; /* a block that is a part of the screen width: centred (or left / right when chosen), not stuck to the left edge */ return { width: `${w}vw`, maxWidth: "none", marginLeft: al === "left" ? "calc(50% - 50vw)" : al === "right" ? `calc(50% + 50vw - ${w}vw)` : `calc(50% - ${w / 2}vw)`, marginRight: "0", ...(r.padding?.l != null && r.padding?.r != null ? {} : { paddingLeft: r.padding?.l != null ? undefined : `max(1rem, calc((${w}cqw - var(--content-w, 1100px)) / 2))`, paddingRight: r.padding?.r != null ? undefined : `max(1rem, calc((${w}cqw - var(--content-w, 1100px)) / 2))` }) }; })() : r.wpx ? { width: `${r.wpx}px`, maxWidth: "100%" } : r.width && r.width !== "default" ? { width: `${r.width}%`, maxWidth: "none" } : {}), ...(r.h_mode ? { justifyContent: { top: "flex-start", center: "center", bottom: "flex-end" }[r.v || "center"], minHeight: r.h_mode === "px" ? `${r.h || 400}px` : r.h_mode === "pct" ? `${r.h || 50}vh` : "100svh" } : {}) }}>
          <BgLayer bg={r.bg} />
          {shell && <span className="pb-rowtools"><button type="button" className="pb-pencil" title={tx("Dit blok bewerken")} aria-label={tx("Dit blok bewerken")} onClick={(e) => { e.stopPropagation(); setItemOpen({}); setBarOpen({ [r.id]: true }); showSettings(); }}>✎</button><button type="button" className="pb-pencil del" title={tx("Dit blok verwijderen")} aria-label={tx("Dit blok verwijderen")} onClick={(e) => { e.stopPropagation(); removeRow(r); }}>×</button></span>}
          {editing && (
            <div className="pb-corner">
              <span className="pb-rowgrip" draggable title={tx("Sleep dit blok naar een andere plek, ook naar boven")}
                onDragStart={(e) => { rowDrag.current = r.id; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", r.id); const box = e.currentTarget.closest(".pb-rowwrap"); if (box) e.dataTransfer.setDragImage(box, 16, 16); setTimeout(() => setDragging(true), 0); }}
                onDragEnd={() => { rowDrag.current = null; setOverRow(null); setDragging(false); }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="9" cy="6" r="1.7" /><circle cx="15" cy="6" r="1.7" /><circle cx="9" cy="12" r="1.7" /><circle cx="15" cy="12" r="1.7" /><circle cx="9" cy="18" r="1.7" /><circle cx="15" cy="18" r="1.7" /></svg>
              </span>
              <button type="button" className={`pb-gear${barOpen[r.id] ? " on" : ""}`} onClick={(e) => gearClick(r.id, e)} aria-expanded={!!barOpen[r.id]} title={tx("Instellingen")} aria-label={tx("Instellingen")}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 110-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 114 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 110 4h-.1a1.7 1.7 0 00-1.5 1z" /></svg>
              </button>
              {!own(r) && <button type="button" className="pb-gear" title={tx("Dit blok kopiëren naar het klembord")} aria-label={tx("Dit blok kopiëren naar het klembord")} onClick={() => copyRow(r)}>{CopyIcon}</button>}
              {!own(r) && <button type="button" className="pb-gear" title={tx("Dit blok dupliceren")} aria-label={tx("Dit blok dupliceren")} onClick={() => dupRow(r)}>{DupIcon}</button>}
            </div>
          )}
          {editing && mediaEdit && r === layout.rows[0] && <MediaViewEditor view={mediaEdit} onClose={() => setMediaEdit(null)} onSaved={() => window.location.reload()} />}
          {editing && objEdit && typeof document !== "undefined" && r === layout.rows[0] && createPortal(
            <div className={`pb-objback${anchor ? " anchored" : ""}`} onMouseDown={(e) => { if (e.target === e.currentTarget) closeObjEdit(); }}>
              <div className="pb-objpop" role="dialog" aria-label={tx("Systeemobject bewerken")} style={anchor ? anchorStyle(anchor, 860) : { width: "min(860px, 100%)" }}>
                <div className="pb-objhead"><strong>{objEdit.data?.title || objEdit.names?.[""] || objEdit.slug}</strong><span style={{ flex: 1 }} /><button type="button" className="pb-panelx" onClick={closeObjEdit} aria-label={tx("Sluiten")}>×</button></div>
                <PluginFrame name={objEdit.data.name} file={objEdit.data.admin_web} bare route={{ params: {}, query: { popup: "1", ...(objEdit.data.query?.design ? { tab: "designs", edit: objEdit.data.query.design } : {}) } }} onWrite={() => { objDirty.current = true; }} />
              </div>
            </div>, document.body)}
          {editing && objPop && objPop.row === r.id && typeof document !== "undefined" && createPortal(
            <div className={`pb-objback${anchor ? " anchored" : ""}`} onMouseDown={(e) => { if (e.target === e.currentTarget) setObjPop(null); }}>
              <div className="pb-objpop" role="dialog" aria-label={tx("Systeemobjecten")} style={anchor ? anchorStyle(anchor, 640) : undefined}>
                <div className="pb-objhead"><strong>{tx("Systeemobjecten")}</strong>
                  <input type="search" value={objQ} onChange={(e) => setObjQ(e.target.value)} placeholder={tx("Zoeken")} autoFocus />
                  <button type="button" className="pb-panelx" onClick={() => setObjPop(null)} aria-label={tx("Sluiten")}>×</button></div>
                {!objects.length && <small className="muted">{tx("Nog geen systeemobjecten (zie Admin → Systeemobjecten).")}</small>}
                {(() => { // one tab per module: donations, subscriptions and every plugin on its own
                  const nameOf = (o) => `${o.names?.[Object.keys(o.names || {})[0]] || o.data?.name || o.slug}`;
                  const tabOf = (o) => (o.kind === "plugin" || o.kind === "plugin_item" || o.kind === "plugin_part") ? `plugin:${o.data?.name || "plugin"}` : o.kind;
                  const labelOf = (o) => o.kind === "widget" ? "Widgets" : o.kind === "donation" ? "Donaties" : o.kind === "plan" ? "Abonnementen" : o.kind === "marketing" ? "Marketing" : o.kind === "installation" ? "Standaardinstallaties" : o.kind === "pricelist" ? "Prijslijst" : o.kind === "ai" ? "AI" : o.kind === "calculator" ? "Prijsberekening" : o.kind === "orderform" ? "Easy2edit orderform" : o.kind === "media" ? "Media" : (o.data?.plugin_title || o.data?.title || o.data?.name || "Plugin");
                  const hits = objects.filter((o) => !objQ || nameOf(o).toLowerCase().includes(objQ.toLowerCase()));
                  const tabs = [];
                  for (const o of hits) if (!tabs.some((x) => x[0] === tabOf(o))) tabs.push([tabOf(o), labelOf(o), null, 0]);
                  tabs.forEach((x) => { x[3] = hits.filter((o) => tabOf(o) === x[0]).length; });
                  const cur = tabs.some((x) => x[0] === objTab) ? objTab : tabs[0]?.[0];
                  return <>
                    {tabs.length > 0 && <Tabs value={cur} onChange={setObjTab} tabs={tabs.map(([k, l, i, n]) => [k, tx(l), i || undefined, n])} />}
                    <div className="pb-objgrid" style={{ marginTop: ".7rem" }}>{hits.filter((o) => tabOf(o) === cur).map((o) => <button type="button" key={o.slug} onClick={() => { addItem(objPop.cell, "object", o.slug); setObjPop(null); }}>{nameOf(o)}</button>)}</div>
                    {objQ && !tabs.length && <small className="muted">{tx("Niets gevonden.")}</small>}
                  </>;
                })()}
              </div>
            </div>, document.body)}
          {editing && (anchorOf(r) || titleOf(r)) && <span className="pb-rowtag" title={tx("Het adres van dit blok")}>{titleOf(r)}{anchorOf(r) && <b> #{anchorOf(r)}</b>}</span>}
          {editing && barOpen[r.id] && typeof document !== "undefined" && createPortal(
            <div className={dock === "center" ? "pb-popback" : `pb-dockwrap dock-${dock}`} style={dock === "anchor" && barPos[r.id] ? { top: barPos[r.id].top, left: barPos[r.id].left, maxHeight: `calc(100vh - ${barPos[r.id].top}px - .8rem)` } : undefined} onMouseDown={(e) => { if (dock === "center" && e.target === e.currentTarget) toggleBar(r.id); }}>
            <div className={`pb-rowbar pop pb-center${dock !== "center" ? " docked" : ""}`} role="dialog" aria-label={tx("Instellingen")} onMouseDown={(e) => e.stopPropagation()}>
              <div className="pb-panelhead"><strong>{r.hero === "plain" ? tx("Raster") : r.hero ? tx("Hero") : tx("Rij")}</strong>
                <button type="button" className="icon-btn pb-panelx" onClick={() => toggleBar(r.id)} aria-label={tx("Sluiten")} title={tx("Sluiten")}>✕</button>
                <span className="pb-seg pb-dockseg" role="group" aria-label={tx("Plaats van dit venster")} title={tx("Plaats van dit venster: aan de zijkant zie je de pagina terwijl je aanpast")}>{[["anchor", "Bij het tandwiel"], ["left", "Links"], ["right", "Rechts"], ["center", "Midden"]].map(([k, l]) => <button type="button" key={k} className={dock === k ? "on" : ""} aria-pressed={dock === k} onClick={() => chooseDock(k)}>{tx(l)}</button>)}</span>
                <Tabs className="pb-paneltabs" value={panelTab[r.id] || "layout"} onChange={(v) => setPanelTab((t) => ({ ...t, [r.id]: v }))} tabs={[["layout", "Indeling"], ["size", "Afmetingen"], ["align", "Uitlijning"], ["pad", "Ruimte"], ["style", "Opmaak"], ["motion", "Animatie"], ["bg", "Achtergrond"]]} />
              </div>
              {(panelTab[r.id] || "layout") === "layout" && (
                <div className="pb-panelbody">
              <div className="pb-aligngroup wide pb-anchorbox">
                <strong>{tx("Titel en adres van dit blok")}</strong>
                <div className="pb-anchorrow">
                  <label>{tx("Titel")}<input value={r.title ?? titleOf(r)} maxLength={80} placeholder={tx("Bijvoorbeeld: Over ons")} onChange={(e) => setRow(r.id, { title: e.target.value })} /></label>
                  <label>{tx("Anker")}<span className="pb-anchorin">#<input value={r.anchor ?? anchorOf(r)} maxLength={40} placeholder="over-ons" onChange={(e) => setRow(r.id, { anchor: e.target.value.toLowerCase().replace(/[^a-z0-9-]+/g, "-") })} /></span></label>
                </div>
                {anchorOf(r) && <small className="muted">{tx("Link naar dit blok:")} <code>{typeof window !== "undefined" ? `${window.location.origin}${window.location.pathname}#${anchorOf(r)}` : `#${anchorOf(r)}`}</code>{" "}
                  <button type="button" className="btn sm" onClick={() => navigator.clipboard?.writeText(`${window.location.origin}${window.location.pathname}#${anchorOf(r)}`)}>{tx("Kopieer")}</button></small>}
              </div>
              <div className="pb-colchooser" role="group" aria-label={tx("Kolomindeling")}>
                <strong>{tx("Kolomindeling")}</strong>
                <span className="pb-coltiles">
                  {COLUMN_LAYOUTS.map(([name, widths]) => {
                    const on = r.cells.length === widths.length && r.cells.every((c, i) => (c.width || "auto") === widths[i] || (widths[i] === "auto" && (!c.width || c.width === "auto")) || (widths.every((w) => w === widths[0]) && r.cells.every((x) => (x.width || "auto") === "auto" || x.width === widths[0])));
                    return (
                      <button key={name} type="button" className={`pb-coltile${on ? " on" : ""}`} onClick={() => setColumns(r.id, widths)} title={`${widths.length} ${tx("kolommen")}: ${name}`}>
                        <span>{widths.map((w, i) => <i key={i} style={{ flex: w === "auto" ? 1 : Number(w) }} />)}</span>
                        <small>{name}</small>
                      </button>
                    );
                  })}
                </span>
              </div>
              <label>{tx("Kolommen")}<select value={r.cols} onChange={(e) => setRow(r.id, { cols: Number(e.target.value) })}>{[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n}</option>)}</select></label>
              {shell && (() => {   // the settings of a column are here, not on the page: the column that was clicked (the only one when the block has one)
                const sel = r.cells.find((c) => c.id === curCell) || (r.cells.length === 1 ? r.cells[0] : null);
                return (
                  <div className="pb-aligngroup" data-easy2edit-tag="ui-column-settings">
                    <strong>{tx("Geselecteerde kolom")}{sel ? ` ${r.cells.indexOf(sel) + 1}` : ""}</strong>
                    {!sel && <small className="muted">{tx("Klik op een kolom op de pagina om de instellingen ervan hier te zien.")}</small>}
                    {sel && <>
                      <label>{tx("Breedte van deze kolom")}<select value={sel.width || "auto"} onChange={(e) => setCell(sel.id, { width: e.target.value })}>{CELL_WIDTHS.map((w) => <option key={w} value={w}>{w === "auto" ? tx("Gelijk") : `${w}%`}</option>)}</select></label>
                      <span className="pb-stylerow"><span>{tx("Horizontaal uitlijnen")}</span><span className="pb-seg">{[["left", "⇤", "Links"], ["center", "↔", "Midden"], ["right", "⇥", "Rechts"]].map(([k, g, l]) => <button type="button" key={k} className={sel.halign === k ? "on" : ""} title={tx(l)} onClick={() => setCell(sel.id, { halign: k })}>{g}</button>)}</span></span>
                      <span className="pb-stylerow"><span>{tx("Verticaal uitlijnen")}</span><span className="pb-seg">{[["top", "⤒", "Boven"], ["center", "↕", "Midden"], ["bottom", "⤓", "Onder"]].map(([k, g, l]) => <button type="button" key={k} className={sel.valign === k ? "on" : ""} title={tx(l)} onClick={() => setCell(sel.id, { valign: k })}>{g}</button>)}</span></span>
                    </>}
                  </div>
                );
              })()}
              <label>{tx("Ruimte")}<select value={r.gap} onChange={(e) => setRow(r.id, { gap: e.target.value })}><option value="sm">{tx("Klein")}</option><option value="md">{tx("Normaal")}</option><option value="lg">{tx("Groot")}</option></select></label>
                </div>
              )}
              {panelTab[r.id] === "size" && (
                <div className="pb-panelbody">
              <label>{tx("Breedte is een deel van")}<select value={r.screen ? "screen" : "page"} onChange={(e) => setRow(r.id, { screen: e.target.value === "screen", width: e.target.value === "screen" && (!r.width || r.width === "default") ? "100" : r.width })}><option value="page">{tx("De pagina")}</option><option value="screen">{tx("De hele browser (volle breedte)")}</option></select></label>
              <div className="pb-aligngroup wide" data-easy2edit-tag="ui-block-width">
                <strong>{tx("Blokbreedte")}</strong>
                <span className="pb-coltiles">
                  {ROW_WIDTHS.map((w) => (
                    <button key={w} type="button" className={`pb-coltile${!r.wpx && (r.width || "default") === w ? " on" : ""}`} aria-pressed={!r.wpx && (r.width || "default") === w} onClick={() => setRow(r.id, { width: w, wpx: null })} title={w === "default" ? tx("Standaard") : w === "100" ? (r.screen ? "100% (hele browser)" : tx("100% (paginabreed)")) : `${w}%`}>
                      <span className="pb-wprev"><i style={{ width: w === "default" ? "78%" : `${w}%`, marginLeft: (r.balign || "center") === "left" ? 0 : "auto", marginRight: (r.balign || "center") === "right" ? 0 : "auto" }} /></span><small>{w === "default" ? tx("Standaard") : `${w}%`}</small>
                    </button>
                  ))}
                  {!r.screen && (
                    <button type="button" className={`pb-coltile${r.wpx ? " on" : ""}`} aria-pressed={!!r.wpx} onClick={() => setRow(r.id, { wpx: r.wpx || 800 })} title={tx("Een vaste breedte in pixels")}>
                      <span className="pb-wprev"><i style={{ width: "55%", marginLeft: (r.balign || "center") === "left" ? 0 : "auto", marginRight: (r.balign || "center") === "right" ? 0 : "auto" }} /></span><small>{tx("Pixels")}</small>
                    </button>
                  )}
                </span>
                {r.wpx && !r.screen && (
                  <span className="pb-stylerow"><span>{tx("Pixels")}</span>
                    <input type="range" min={200} max={2400} step={10} value={r.wpx} onChange={(e) => setRow(r.id, { wpx: Number(e.target.value) })} aria-label={tx("Blokbreedte")} style={{ width: 150 }} />
                    <input type="number" min={200} max={4000} value={r.wpx} onChange={(e) => e.target.value !== "" && setRow(r.id, { wpx: Math.min(4000, Math.max(120, Number(e.target.value) || 800)) })} aria-label={tx("Pixels")} style={{ width: "5.5rem" }} /><small className="muted">px</small></span>
                )}
              </div>
              <div className="pb-aligngroup">
                <strong>{tx("Blok in de pagina")}</strong>
                <span className="pb-seg">{[["left", "⇤", "Links"], ["center", "↔", "Midden"], ["right", "⇥", "Rechts"]].map(([k, g, l]) => <button type="button" key={k} className={(r.balign || "center") === k ? "on" : ""} aria-pressed={(r.balign || "center") === k} onClick={() => setRow(r.id, { balign: k })} title={tx(l)}>{g} {tx(l)}</button>)}</span>
              </div>
              <div className="pb-aligngroup">
                <strong>{tx("Van boven naar beneden")}</strong>
                <span className="pb-seg">{[["top", "⤒", "Boven"], ["center", "↕", "Midden"], ["bottom", "⤓", "Onder"]].map(([k, g, l]) => <button type="button" key={k} className={r.cells.every((c) => c.valign === k) ? "on" : ""} aria-pressed={r.cells.every((c) => c.valign === k)} title={tx(l)} onClick={() => change((lay) => { const row = lay.rows.find((x) => x.id === r.id); if (row) { row.v = k; row.cells.forEach((c) => { c.valign = k; }); } return lay; })}>{g} {tx(l)}</button>)}</span>
              </div>
              {true && (
                <label className="pb-hlabel">{tx("Hoogte")}
                  <span className="pb-hrow">
                  <select value={r.h_mode || "auto"} onChange={(e) => { const m = e.target.value; setRow(r.id, m === "auto" ? { h_mode: "", h: 0 } : { h_mode: m, h: m === "px" ? 400 : m === "pct" ? 50 : 100 }); }}>
                    <option value="auto">{tx("Automatisch")}</option><option value="px">{tx("Pixels")}</option><option value="pct">{tx("Procent van het scherm")}</option><option value="full">{tx("Volledig scherm")}</option>
                  </select>
                  {(r.h_mode === "px" || r.h_mode === "pct") && <input type="range" min={r.h_mode === "pct" ? 10 : 80} max={r.h_mode === "pct" ? 100 : 1600} step={r.h_mode === "pct" ? 1 : 10} value={r.h || (r.h_mode === "pct" ? 50 : 400)} onChange={(e) => setRow(r.id, { h: Number(e.target.value) })} style={{ width: 180 }} aria-label={tx("Hoogte")} />}
                  {(r.h_mode === "px" || r.h_mode === "pct") && <small className="muted">{r.h || (r.h_mode === "pct" ? 50 : 400)} {r.h_mode === "px" ? "px" : "%"}</small>}
                  </span>
                </label>
              )}
              <label>{tx("Ruimte boven en onder")}<select value={r.pad || ""} onChange={(e) => setRow(r.id, { pad: e.target.value })}><option value="">{tx("Pagina")}</option>{PAD_OPTS.map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}</select></label>
                </div>
              )}
              {panelTab[r.id] === "align" && (
                <div className="pb-panelbody">
                  <div className="pb-aligngroup">
                    <strong>{tx("Blok in de pagina")}</strong>
                    <span className="pb-seg">{[["left", "⇤", "Links"], ["center", "↔", "Midden"], ["right", "⇥", "Rechts"]].map(([k, g, l]) => <button type="button" key={k} className={(r.balign || "center") === k ? "on" : ""} onClick={() => setRow(r.id, { balign: k })} title={tx(l)}>{g} {tx(l)}</button>)}</span>
                    <span className="pb-stylerow"><span>{tx("Breedte van het blok")}</span>
                      <input type="range" min={30} max={100} step={5} value={Number(r.width) || 100} onChange={(e) => setRow(r.id, { width: String(e.target.value) })} aria-label={tx("Breedte van het blok")} style={{ width: 160 }} />
                      <small className="muted">{Number(r.width) || 100}%</small></span>
                    {(Number(r.width) || 100) >= 100 && <small className="muted">{tx("Een blok over de volle breedte heeft geen ruimte om te verschuiven: maak het smaller.")}</small>}
                  </div>
                  <div className="pb-aligngroup">
                    <strong>{tx("Horizontaal in het blok")}</strong>
                    <span className="pb-seg">{[["left", "⇤", "Links"], ["center", "↔", "Midden"], ["right", "⇥", "Rechts"]].map(([k, g, l]) => <button type="button" key={k} className={r.cells.every((c) => c.halign === k) ? "on" : ""} title={tx(l)} onClick={() => setAllCells(r.id, { halign: k })}>{g} {tx(l)}</button>)}</span>
                  </div>
                  <div className="pb-aligngroup">
                    <strong>{tx("Verticaal in de kolommen")}</strong>
                    <span className="pb-seg">{[["top", "⤒", "Boven"], ["center", "↕", "Midden"], ["bottom", "⤓", "Onder"]].map(([k, g, l]) => <button type="button" key={k} className={r.cells.every((c) => c.valign === k) ? "on" : ""} title={tx(l)} onClick={() => setAllCells(r.id, { valign: k })}>{g} {tx(l)}</button>)}</span>
                  </div>
              {true && (<>
                <label>{tx("Plek van het blok op de pagina")}
                  <select value={r.v || "center"} onChange={(e) => setRow(r.id, { v: e.target.value })} disabled={!r.h_mode} title={!r.h_mode ? tx("Kies eerst een hoogte") : undefined}>
                    <option value="top">{tx("Boven")}</option><option value="center">{tx("Gecentreerd")}</option><option value="bottom">{tx("Onder")}</option>
                  </select>
                </label>
              
                  {true && (
                    <label>{tx("Plaats in het scherm")}
                      <select value={r.top || ""} onChange={(e) => setRow(r.id, { top: e.target.value })}>
                        <option value="">{tx("Onder de header / het vorige blok (met ruimte)")}</option><option value="touch">{tx("Direct tegen de header")}</option><option value="prev">{tx("Tegen het vorige blok")}</option>
                      </select>
                    </label>
                  )}
                  <label className="pb-padslider wide">{tx("Ruimte tussen de blokken")}
                    <input type="range" min={0} max={200} step={4} value={r.mt ?? 24} onChange={(e) => setRow(r.id, { mt: Number(e.target.value) })} aria-label={tx("Ruimte tussen de blokken")} />
                    <small className="muted">{r.mt === undefined || r.mt === null ? tx("standaard") : `${r.mt} px`}</small>
                  </label>
                  {r.mt !== undefined && r.mt !== null && <button type="button" className="btn sm" onClick={() => setRow(r.id, { mt: null })}>{tx("Ruimte terug naar standaard")}</button>}
                </>)}
                </div>
              )}
              {panelTab[r.id] === "pad" && (
                <div className="pb-panelbody">
                  <div className="pb-aligngroup wide">
                    <strong>{tx("Ruimte binnen het blok (padding)")}</strong>
                    <div className="pb-padgrid">
                  <label className="pb-padslider">{tx("Boven")}
                    <input type="range" min={0} max={200} step={4} value={r.padding?.t ?? 0} onChange={(e) => setRow(r.id, { padding: { ...(r.padding || {}), t: Number(e.target.value) } })} aria-label={tx("Boven")} />
                    <small className="muted">{r.padding?.t ?? 0} px</small>
                  </label>
                  <label className="pb-padslider">{tx("Rechts")}
                    <input type="range" min={0} max={200} step={4} value={r.padding?.r ?? 0} onChange={(e) => setRow(r.id, { padding: { ...(r.padding || {}), r: Number(e.target.value) } })} aria-label={tx("Rechts")} />
                    <small className="muted">{r.padding?.r ?? 0} px</small>
                  </label>
                  <label className="pb-padslider">{tx("Onder")}
                    <input type="range" min={0} max={200} step={4} value={r.padding?.b ?? 0} onChange={(e) => setRow(r.id, { padding: { ...(r.padding || {}), b: Number(e.target.value) } })} aria-label={tx("Onder")} />
                    <small className="muted">{r.padding?.b ?? 0} px</small>
                  </label>
                  <label className="pb-padslider">{tx("Links")}
                    <input type="range" min={0} max={200} step={4} value={r.padding?.l ?? 0} onChange={(e) => setRow(r.id, { padding: { ...(r.padding || {}), l: Number(e.target.value) } })} aria-label={tx("Links")} />
                    <small className="muted">{r.padding?.l ?? 0} px</small>
                  </label>
                    </div>
                    <button type="button" className="btn sm" disabled={!r.padding} onClick={() => setRow(r.id, { padding: null })}>{tx("Terug naar standaard")}</button>
                  </div>
                </div>
              )}
              {panelTab[r.id] === "style" && (
                <div className="pb-panelbody">
              <div className="pb-stylebox">
                <strong>{tx("Opmaak van dit blok")}</strong>
                <div className="pb-stylerow"><span>{tx("Achtergrondkleur")}</span><ColorPick value={r.style?.bg || ""} onChange={(v) => setRow(r.id, { style: { ...(r.style || {}), bg: v, bg_a: r.style?.bg_a ?? 100 } })} />
                  {r.style?.bg && <label className="pb-alpha">{tx("Doorzichtigheid")}<input type="range" min={0} max={100} step={5} value={r.style?.bg_a ?? 100} onChange={(e) => setRow(r.id, { style: { ...r.style, bg_a: Number(e.target.value) } })} /><small>{r.style?.bg_a ?? 100}% {tx("zichtbaar")}</small></label>}</div>
                {r.style?.bg && <div className="pb-stylerow"><span>{tx("Verloop naar")}</span><ColorPick value={r.style?.bg2 || ""} onChange={(v) => setRow(r.id, { style: { ...(r.style || {}), bg2: v, bg_angle: r.style?.bg_angle ?? 180 } })} />
                  {r.style?.bg2 && <label className="pb-alpha">{tx("Hoek van het verloop")}<input type="range" min={0} max={360} step={15} value={r.style?.bg_angle ?? 180} onChange={(e) => setRow(r.id, { style: { ...r.style, bg_angle: Number(e.target.value) } })} /><small>{r.style?.bg_angle ?? 180}°</small></label>}</div>}
                <div className="pb-stylerow"><span>{tx("Tekstkleur")}</span><ColorPick value={r.style?.color || ""} onChange={(v) => setRow(r.id, { style: { ...(r.style || {}), color: v } })} /></div>
                <div className="pb-stylerow"><span>{tx("Ronde hoeken")}</span>
                  <input type="number" min={0} max={200} step={2} value={r.style?.radius ?? ""} placeholder={tx("Thema")} onChange={(e) => setRow(r.id, { style: { ...(r.style || {}), radius: e.target.value === "" ? "" : Number(e.target.value) } })} style={{ width: "6rem" }} /><small className="muted">px</small>
                  <input type="range" min={0} max={80} step={2} value={r.style?.radius ?? 0} onChange={(e) => setRow(r.id, { style: { ...(r.style || {}), radius: Number(e.target.value) } })} style={{ width: 140 }} aria-label={tx("Ronde hoeken")} />
                </div>
                <div className="pb-stylerow pb-mobradius"><span>{tx("Ronde hoeken op mobiel")}</span>
                  <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={!r.sq_mobile} onChange={(e) => setRow(r.id, { sq_mobile: !e.target.checked })} /><span /></span><span>{r.sq_mobile ? tx("Uit: op een telefoon zijn de hoeken recht") : tx("Aan: ook op een telefoon")}</span></label>
                </div>
                {(r.hero || r.h_mode) && (
                  <div className="pb-stylerow"><span>{tx("Glow-effect")}</span>
                    <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={r.glow !== false} onChange={(e) => setRow(r.id, { glow: e.target.checked })} /><span /></span><span>{r.glow === false ? tx("Uit: geen gloed onder het blok en geen ronde vlakken") : tx("Aan: gloed onder het blok")}</span></label>
                  </div>
                )}
                <div className="pb-stylerow"><span>{tx("Lettertype")}</span>
                  <select value={r.style?.font || ""} onChange={(e) => setRow(r.id, { style: { ...(r.style || {}), font: e.target.value } })}>
                    <option value="">{tx("Zoals het thema")}</option><option value="body">{tx("Lettertype van de tekst")}</option><option value="heading">{tx("Lettertype van de koppen")}</option><option value="serif">Serif</option><option value="mono">Monospace</option>
                  </select>
                  <button type="button" className="btn sm" disabled={!r.style || !Object.keys(r.style).length} onClick={() => setRow(r.id, { style: {} })}>{tx("Terug naar thema")}</button>
                </div>
              </div>
                </div>
              )}
              {panelTab[r.id] === "motion" && <BlockMotion r={r} setRow={setRow} />}
              {panelTab[r.id] === "bg" && (
                <div className="pb-panelbody">
              <div className="pb-stylerow"><span>{tx("Achtergrondkleur")}<InfoTip text="Een kleur van het thema of een eigen kleur." /></span><ColorPick value={r.style?.bg || ""} onChange={(v) => setRow(r.id, { style: { ...(r.style || {}), bg: v, bg_a: r.style?.bg_a ?? 100 }, bg_off: v ? false : r.bg_off })} /></div>
              <BgControls bg={r.bg} onChange={(bg) => setRow(r.id, (bg?.url || bg?.media) ? { bg, bg_off: false } : { bg: {}, bg_off: true, style: { ...(r.style || {}), bg: "", bg2: "" } })} />
                  <small className="muted">{tx("Een afbeelding of video achter dit blok, met de donkerte erover.")}</small>
                  {!r.bg_off || r.bg?.url || r.style?.bg ? <button type="button" className="btn sm danger" style={{ justifySelf: "start" }} onClick={() => setRow(r.id, { bg: {}, bg_off: true, style: { ...(r.style || {}), bg: "", bg2: "" } })}>{tx("Achtergrond leegmaken")}</button>
                    : <button type="button" className="btn sm" style={{ justifySelf: "start" }} onClick={() => setRow(r.id, { bg_off: false })}>{tx("Standaard achtergrond terugzetten")}</button>}
                </div>
              )}
              <div className="pb-panelfoot">
                <button type="button" className="btn sm" disabled={ri === 0} onClick={() => moveRow(r.id, -1)} title={tx("Omhoog")}>↑</button>
                <button type="button" className="btn sm" disabled={ri === layout.rows.length - 1} onClick={() => moveRow(r.id, 1)} title={tx("Omlaag")}>↓</button>
                <span className="pb-spacer" />
              <button type="button" className="btn sm danger pb-trash" onClick={() => removeRow(r)} title={r.hero === "plain" ? tx("Raster verwijderen") : r.hero ? tx("Hero verwijderen") : tx("Rij verwijderen")} aria-label={r.hero === "plain" ? tx("Raster verwijderen") : r.hero ? tx("Hero verwijderen") : tx("Rij verwijderen")}><IconTrash width={22} height={22} /></button>
              </div>
            </div>
            </div>, shell && sbTarget ? sbTarget : document.body
          )}
          {own(r) && (title || h1) && <h1 className="pb-hero-title">{title || h1}</h1>}
          <div className={`pb-row gap-${r.gap}`} style={{ "--cols": r.cols, "--tpl": columns(r) }}>
            {r.cells.map((c) => (
              <div className={`pb-cell${editing ? " edit" : ""}${!editing && (c.items || []).filter((x) => x.type === "button").length > 1 ? " btnrow" : ""}${c.style ? " card" : ""}${shell && curCell === c.id ? " sel" : ""}`} key={c.id} onClickCapture={() => { if (shell) setCurCell(c.id); }} onMouseDown={editing ? () => setCurCell(c.id) : undefined} style={{ "--ha": AL_H[c.halign], "--jv": AL_V[c.valign], ...(c.gap !== undefined ? { "--cg": `${c.gap}rem` } : {}), textAlign: c.halign, ...(c.style && (c.valign === "center" || c.valign === "bottom") ? { alignSelf: c.valign === "center" ? "center" : "flex-end" } : {}), ...(c.style ? { ...(c.style.bg ? { background: colorOf(c.style.bg) } : {}), ...(c.style.radius != null ? { borderRadius: `${c.style.radius}px` } : {}), ...(c.style.pad != null ? { padding: `${c.style.pad}px` } : {}), ...(c.style.border ? { border: `1px solid ${c.style.border}` } : {}), boxShadow: c.style.shadow ? "0 12px 34px rgba(14, 6, 56, .14)" : "none" } : {}) }}
                onDragOver={(e) => { if (drag.current || dragFixed() || panelDrag()) { e.preventDefault(); e.currentTarget.classList.add("drop-over"); } }} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.classList.remove("drop-over"); }}
                onDrop={(e) => { e.preventDefault(); e.currentTarget.classList.remove("drop-over"); if (panelDrag() && !drag.current) { dropPanel(c.id, null); return; } if (dragFixed() && !drag.current) { dropFixed(c.id, null); return; } if (drag.current) move(drag.current, c.id, null); drag.current = null; setOver(null); setDragOn(null); setDragging(false); }}>
                {editing && ["top", "bottom", "left", "right"].filter((sd) => (sd === "top" || sd === "bottom" || r.cols < 4)).map((sd) => { const tip = tx({ top: "Leeg blok erboven toevoegen", bottom: "Leeg blok eronder toevoegen", left: "Leeg blok links ernaast toevoegen", right: "Leeg blok rechts ernaast toevoegen" }[sd]); return (
                  <span key={sd} className={`pb-edge e-${sd}`}><button type="button" title={tip} aria-label={tip} onMouseDown={(e) => e.stopPropagation()} onClick={(e) => { e.stopPropagation(); splitCell(r.id, c.id, sd); }}>+</button><i className="ar a1" /><i className="ar a2" /></span>
                ); })}
                {shell && <span className="pb-celltools"><button type="button" className="pb-pencil" title={tx("Deze kolom bewerken")} aria-label={tx("Deze kolom bewerken")} onClick={(e) => { e.stopPropagation(); setCurCell(c.id); setItemOpen({}); setBarOpen({ [r.id]: true }); showSettings(); }}>✎</button><button type="button" className="pb-pencil del" title={tx("Deze kolom verwijderen")} aria-label={tx("Deze kolom verwijderen")} onClick={(e) => { e.stopPropagation(); delCell(r, c); }}>×</button></span>}
                {editing && !shell && (
                  <div className="pb-cellbar" onClick={(e) => e.stopPropagation()}>
                    <span className="pb-seg" title={tx("Horizontaal uitlijnen")}>{[["left", "⇤", "Links"], ["center", "↔", "Midden"], ["right", "⇥", "Rechts"]].map(([k, g, l]) => <button type="button" key={k} className={c.halign === k ? "on" : ""} title={tx(l)} onClick={() => setCell(c.id, { halign: k })}>{g}</button>)}</span>
                    <span className="pb-seg" title={tx("Verticaal uitlijnen")}>{[["top", "⤒", "Boven"], ["center", "↕", "Midden"], ["bottom", "⤓", "Onder"]].map(([k, g, l]) => <button type="button" key={k} className={c.valign === k ? "on" : ""} title={tx(l)} onClick={() => setCell(c.id, { valign: k })}>{g}</button>)}</span>
                    <label className="pb-w" title={tx("Breedte van deze kolom")}>{tx("Kolom")}<select value={c.width || "auto"} onChange={(e) => setCell(c.id, { width: e.target.value })}>{CELL_WIDTHS.map((w) => <option key={w} value={w}>{w === "auto" ? tx("Gelijk") : `${w}%`}</option>)}</select></label>
                    {r.cells[0] === c && <button type="button" className="btn sm danger pb-trash" onClick={() => removeRow(r)} title={r.hero === "plain" ? tx("Raster verwijderen") : r.hero ? tx("Hero verwijderen") : tx("Rij verwijderen")} aria-label={tx("Rij verwijderen")}><IconTrash width={22} height={22} /></button>}
                    <span className="pb-add">
                      {clip?.kind === "item" && <button type="button" className="btn sm" title={tx("Het gekopieerde onderdeel hier plakken")} onClick={() => pasteItem(c.id, null)}>{PasteIcon} {tx("Plakken")}</button>}
                      <button type="button" className="btn sm primary pb-addbtn" onClick={() => setMenu(menu === c.id ? null : c.id)}>+ {tx("Toevoegen")}</button>
                      {menu === c.id && (
                        <PageAddMenu cols={r.cols} objectCount={objOn ? objects.length : undefined} onGrid={(key) => { setMenu(null); addGridIn(key, c.id); }} onAdd={(type, widget) => addItem(c.id, type, "", widget)} onCols={(n) => { setMenu(null); setRow(r.id, { cols: n }); }} onObjects={() => { setMenu(null); setObjQ(""); setObjPop({ cell: c.id, row: r.id }); }} onComponents={() => { setMenu(null); setCompPop({ cell: c.id }); }} onComponent={(comp) => { setMenu(null); addComponent(c.id, comp); }} onClose={() => setMenu(null)} />
                      )}
                    </span>
                  </div>
                )}
                {c.items.map((it) => renderItem(c, it))}
                {editing && !c.items.length && <div className="pb-empty">{tx("Leeg: sleep hier iets naartoe of voeg iets toe")}</div>}
              </div>
            ))}
          </div>
        </div>
        {editing && insertBar(r.id)}
        </Fragment>
      ))}
      {editing && (
        <div className="pb-addrow">
          <strong>{tx("Blok of raster toevoegen")}:</strong>
          {[1, 2, 3, 4].map((n) => <button type="button" key={n} className="btn sm" onClick={() => addRow(n)}>{n === 1 ? tx("Blok") : `${n} ${tx("kolommen")}`}</button>)}
          <button type="button" className="btn sm primary" onClick={addHero}>{tx("Hero")}</button>
          <button type="button" className="btn sm primary plain-btn" onClick={addGrid} title={tx("Een raster met een eigen hoogte, zonder hero")}>{tx("Raster")}</button>
          {saving && <span className="muted">{saving === "saving" ? tx("Opslaan…") : tx("Opgeslagen")}</span>}
          {note && <div className="pb-note" role="status">{note}</div>}
        </div>
      )}
    </section>
  );
}
