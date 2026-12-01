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
import { api, errorText } from "../lib/api";
import { useSession } from "./Session";
import ColorInput, { tokenVar } from "./ColorInput";
import Loading from "./Loading";
import Tabs from "./Tabs";

const ATTR = { topbar: "tbar", topbar_align: "tbal", topbar_pos: "tbp", topbar_width: "tbw", topbar_icon_1: "tbi1", topbar_icon_2: "tbi2", topbar_icon_3: "tbi3", topbar_icon_4: "tbi4", topbar_icon_5: "tbi5", topbar_items: "tbn", topbar_tools: "tbt" };
const DEF = { topbar: "hide", topbar_align: "between", topbar_pos: "top", topbar_width: "content", topbar_icon_1: "truck", topbar_icon_2: "calendar", topbar_icon_3: "leaf", topbar_icon_4: "return", topbar_icon_5: "star", topbar_items: "3", topbar_tools: "no" };

// The edit panel of the top bar (the strip above the header): Page menu -> Top bar. It opens in the panel at the left of the editor, like Edit header, and everything follows live on the page.
export default function TopbarEdit() {
  const { editing } = useSession();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState(null);
  const [msg, setMsg] = useState(null);
  const [tab, setTab] = useState("general");
  const timer = useRef(null);
  useEffect(() => { if (open) api("/theme/").then(setTheme).catch((e) => setMsg(errorText(e))); }, [open]);
  useEffect(() => {
    if (!editing) return undefined;
    const on = () => { window.dispatchEvent(new Event("pb-show-settings")); setTimeout(() => setOpen(true), 60); };
    const off = () => setOpen(false);
    window.addEventListener("pb-open-topbar", on); window.addEventListener("pb-close-hf", off);
    return () => { window.removeEventListener("pb-open-topbar", on); window.removeEventListener("pb-close-hf", off); };
  }, [editing]);
  useEffect(() => { if (editing) window.dispatchEvent(new CustomEvent("pb-hf-state", { detail: open ? "topbar" : "" })); }, [open, editing]);
  if (!editing || !open || typeof document === "undefined") return null;
  const host = document.documentElement.dataset.pbbar === "1" ? document.querySelector(".pb-sb-settings") : null;
  const fields = theme ? theme.schema.flatMap((g) => g.fields) : [];
  const fld = (k) => fields.find((x) => x.key === k);
  const root = document.documentElement;
  const set = (key, v, delay = 0) => {  // the page follows at once; it is saved a moment later
    const values = { ...theme.values, [key]: v };
    setTheme({ ...theme, values });
    if (ATTR[key]) root.dataset[ATTR[key]] = v || DEF[key];
    if (key === "topbar_h") root.style.setProperty("--topbar-h", `${v}px`);
    if (key === "topbar_line_top") root.style.setProperty("--topbar-lt", `${v}px`);
    if (key === "topbar_line_bottom") root.style.setProperty("--topbar-lb", `${v}px`);
    if (key === "topbar_line_c") root.style.setProperty("--topbar-line", (v ? tokenVar(v) || v : "") || "color-mix(in srgb, currentColor 40%, transparent)");
    if (key === "topbar_bg" || key === "topbar_fg") { const c = v ? tokenVar(v) || v : ""; root.style.setProperty(key === "topbar_bg" ? "--topbar-bg" : "--topbar-fg", c || (key === "topbar_bg" ? "var(--blue)" : "#fff")); }
    clearTimeout(timer.current);
    timer.current = setTimeout(async () => { try { await api("/theme/", { method: "PUT", body: { values } }); setMsg(null); } catch (e) { setMsg(errorText(e)); } }, delay || 300);
  };
  const sel = (k, l) => { const f = fld(k); return f ? <label key={k}>{tx(l)}<select value={theme.values[k] || f.default} onChange={(e) => set(k, e.target.value)}>{f.choices.map((c) => <option key={c.value} value={c.value}>{tx(c.label)}</option>)}</select></label> : null; };
  const on = theme?.values?.topbar === "show";
  const hf = fld("topbar_h");
  const body = (
    <div className={host ? "pb-hdock-in" : "pb-objpop"} role="dialog" aria-label={tx("Topbalk")} style={host ? undefined : { width: "min(560px, 100%)" }}>
      <div className="pb-objhead"><strong>{tx("Topbalk")}</strong><span style={{ flex: 1 }} /><button type="button" className="pb-panelx" onClick={() => setOpen(false)} aria-label={tx("Sluiten")}>×</button></div>
      {msg && <div className="alert">{msg}</div>}
      {!theme ? <p className="muted"><Loading /></p> : (
        <div className="hed">
          <Tabs value={tab} onChange={setTab} className="tabs-one-row" tabs={[["general", "Algemeen"], ["size", "Afmetingen"], ["look", "Iconen en kleuren"], ["lines", "Layout"]]} />
          {tab === "general" && (
            <section className="hed-card">
              <h4>{tx("Topbalk")}</h4>
              <small className="muted">{tx("Een balk boven de header met maximaal drie korte teksten, bijvoorbeeld gratis verzending of de bedenktijd. De teksten pas je aan op de pagina zelf (klik erop), per taal. De balk scrolt niet weg: hij blijft bovenaan staan.")}</small>
              <label className="hed-sw"><span className="switch"><input type="checkbox" checked={on} onChange={(e) => set("topbar", e.target.checked ? "show" : "hide")} /><span /></span><span className="hed-sw-t"><b>{tx("Topbalk tonen")}</b></span></label>
              {fld("topbar_pos") && <div className="hed-field"><span className="hed-lbl">{tx("Positie van de topbalk")}</span>
                <div className="hed-seg" role="group" aria-label={tx("Positie van de topbalk")}>{fld("topbar_pos").choices.map((c) => <button type="button" key={c.value} className={(theme.values.topbar_pos || "top") === c.value ? "on" : ""} aria-pressed={(theme.values.topbar_pos || "top") === c.value} onClick={() => set("topbar_pos", c.value)}>{tx(c.label)}</button>)}</div></div>}
              {sel("topbar_align", "Uitlijning")}
            </section>
          )}
          {tab === "size" && (
            <section className="hed-card">
              <h4>{tx("Afmetingen")}</h4>
              {fld("topbar_width") && <div className="hed-field"><span className="hed-lbl">{tx("Breedte van de topbalk")}</span>
                <div className="hed-seg" role="group" aria-label={tx("Breedte van de topbalk")}>{fld("topbar_width").choices.map((c) => <button type="button" key={c.value} className={(theme.values.topbar_width || "content") === c.value ? "on" : ""} aria-pressed={(theme.values.topbar_width || "content") === c.value} onClick={() => set("topbar_width", c.value)}>{tx(c.label)}</button>)}</div></div>}
              {hf && <div className="hed-field"><span className="hed-lbl">{tx("Hoogte van de topbalk")}<b className="hed-val">{Number(theme.values.topbar_h) || 36} px</b></span>
                <input type="range" min={hf.min} max={hf.max} step={2} value={Number(theme.values.topbar_h) || 36} onChange={(e) => set("topbar_h", Number(e.target.value), 400)} /></div>}
            </section>
          )}
          {tab === "lines" && (
            <section className="hed-card">
              <h4>{tx("Lijnen")}</h4>
              <small className="muted">{tx("Een lijn boven en/of onder de topbalk. Dikte 0 = geen lijn.")}</small>
              {[["topbar_line_top", "Lijn boven"], ["topbar_line_bottom", "Lijn onder"]].map(([k, l]) => fld(k) && <div className="hed-field" key={k}><span className="hed-lbl">{tx(l)}<b className="hed-val">{Number(theme.values[k]) || 0} px</b></span>
                <input type="range" min={fld(k).min} max={fld(k).max} step={1} value={Number(theme.values[k]) || 0} onChange={(e) => set(k, Number(e.target.value), 400)} /></div>)}
              <label>{tx("Kleur van de lijnen")}<ColorInput value={theme.values.topbar_line_c || ""} tokens allowNone onValue={(x) => set("topbar_line_c", x)} style={{ width: 44, height: 34 }} /></label>
            </section>
          )}
          {tab === "look" && (
            <section className="hed-card">
              <h4>{tx("Iconen en kleuren")}</h4>
              {sel("topbar_items", "Aantal teksten")}
              {sel("topbar_tools", "Taal- en valutakiezer rechts")}
              {[1, 2, 3, 4, 5].filter((n) => n <= 3 || theme.values.topbar_items === "5").map((n) => sel(`topbar_icon_${n}`, `${tx("Icoon van tekst")} ${n}`))}
              <div className="theme-grid">
                <label>{tx("Achtergrond")}<ColorInput value={theme.values.topbar_bg || ""} tokens allowNone onValue={(x) => set("topbar_bg", x)} style={{ width: 44, height: 34 }} /></label>
                <label>{tx("Tekstkleur")}<ColorInput value={theme.values.topbar_fg || ""} tokens allowNone onValue={(x) => set("topbar_fg", x)} style={{ width: 44, height: 34 }} /></label>
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
  return createPortal(host ? <div className="pb-hdock">{body}</div> : <div className="pb-objback" onMouseDown={(e) => { if (e.target === e.currentTarget) setOpen(false); }}>{body}</div>, host || document.body);
}
