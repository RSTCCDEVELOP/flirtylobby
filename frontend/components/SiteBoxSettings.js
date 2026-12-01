// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useRef, useState } from "react";
import { api, errorText } from "../lib/api";
import { tx } from "../lib/t";
import ColorInput from "./ColorInput";
import MediaPicker from "./MediaPicker";
import Tabs from "./Tabs";

// "Pagina en container" in the page editor (Settings -> Global): the background of the PAGE (around the website) and the CONTAINER (the column of a boxed website), each with its own colour, gradient and
// picture. Both are theme settings and show at once on the page; changing one never changes the other. The same names as the css variables that the server writes (see theme.py _box_vars).
const ref = (x) => (x ? (x.startsWith("#") ? x : `var(--${{ primary: "blue", secondary: "orange" }}[x] || x)`) : "");
const SHADOW = { soft: "0 8px 30px rgba(0,0,0,.12)", strong: "0 18px 60px rgba(0,0,0,.28)", none: "none" };

function applyLive(v, urls) {  // the page follows at once (the server writes the same variables when the page is loaded)
  const el = document.documentElement, set = (k, x) => (x === "" || x == null ? el.style.removeProperty(k) : el.style.setProperty(k, x));
  const layers = (p, base) => {
    const out = [];
    if (p === "page" && v.page_bg_overlay && v.page_bg_overlay_op) { const c = `color-mix(in srgb, ${ref(v.page_bg_overlay)} ${v.page_bg_overlay_op}%, transparent)`; out.push(`linear-gradient(${c},${c})`); }
    if (urls[p] && v[`${p}_bg_image`]) out.push(`url("${urls[p]}")`);
    if (v[`${p}_bg_to`]) out.push(`linear-gradient(${v[`${p}_bg_angle`] ?? 180}deg,${base},${ref(v[`${p}_bg_to`])})`);
    return out.join(",");
  };
  const pl = layers("page", "var(--page)"), bl = layers("box", v.box_bg ? ref(v.box_bg) : "var(--bg)");
  const size = (p) => (v[`${p}_bg_size`] === "custom" ? `${v[`${p}_bg_size_pct`] ?? 60}%` : v[`${p}_bg_size`] || "cover");
  set("--page-layers", pl); set("--page-size", pl ? size("page") : ""); set("--page-pos", pl ? v.page_bg_pos : ""); set("--page-repeat", pl ? v.page_bg_repeat : ""); set("--page-attach", pl ? v.page_bg_attach : "");
  set("--box-layers", bl); set("--box-size", bl ? size("box") : ""); set("--box-pos", bl ? v.box_bg_pos : ""); set("--box-repeat", bl ? v.box_bg_repeat : ""); set("--box-bg", v.box_bg ? ref(v.box_bg) : "");
  set("--content-w", `${v.content_w ?? 1100}px`); set("--box-op", `${v.box_op ?? 100}%`); set("--box-radius", `${v.box_radius ?? 0}px`); set("--box-shadow", SHADOW[v.box_shadow] || "none"); set("--box-pad", `${v.box_pad ?? 0}px`); set("--box-margin", `${v.box_margin ?? 0}px`);
  set("--box-border", v.box_border_w ? `${v.box_border_w}px solid ${v.box_border_c ? ref(v.box_border_c) : "var(--line)"}` : "");
  el.dataset.box = v.layout_box || "full"; el.dataset.pgfx = v.page_bg_to || v.page_bg_image ? "1" : "0"; el.dataset.boxfx = v.box_bg || v.box_bg_to || v.box_bg_image ? "1" : "0";
}

export default function SiteBoxSettings() {
  const [theme, setTheme] = useState(null);
  const [tab, setTab] = useState("page");
  const [msg, setMsg] = useState(null);
  const [picker, setPicker] = useState("");  // "page" | "box": which picture is being chosen
  const [urls, setUrls] = useState({});
  const latest = useRef(null);
  useEffect(() => { api("/theme/").then((t) => { setTheme(t); latest.current = t.values; }).catch((e) => setMsg(errorText(e))); }, []);
  if (!theme) return msg ? <div className="alert">{msg}</div> : null;
  const fields = Object.fromEntries(theme.schema.flatMap((g) => g.fields).map((f) => [f.key, f]));
  const val = (k) => theme.values[k] ?? fields[k]?.default;
  const save = async (values) => { try { await api("/theme/", { method: "PUT", body: { values } }); setMsg(null); } catch (e) { setMsg(errorText(e)); } };
  const set = async (key, v, commit = true, nextUrls = urls) => {
    const values = { ...latest.current, [key]: v };
    latest.current = values; setTheme((t) => ({ ...t, values })); applyLive(values, nextUrls);
    if (commit) await save(values);
  };
  const colour = (k, label) => (
    <div key={k} className="hed-field"><span className="hed-lbl">{tx(label)}</span>
      <ColorInput value={val(k) || ""} tokens allowNone onValue={(c) => set(k, c || (fields[k]?.type === "color" ? val(k) : ""))} /></div>
  );
  const slider = (k, label) => { const f = fields[k]; return (
    <div key={k} className="hed-field"><span className="hed-lbl">{tx(label)}<b className="hed-val">{val(k)}{f.unit ? ` ${f.unit}` : ""}</b></span>
      <input type="range" min={f.min} max={f.max} step={f.step} value={val(k)} onChange={(e) => set(k, Number(e.target.value), false)} onPointerUp={() => save(latest.current)} onKeyUp={() => save(latest.current)} /></div>); };
  const pick = (k, label) => { const f = fields[k]; return (
    <label key={k} className="hed-field"><span className="hed-lbl">{tx(label)}</span>
      <select value={val(k)} onChange={(e) => set(k, e.target.value)}>{f.choices.map((c) => <option key={c.value} value={c.value}>{tx(c.label)}</option>)}</select></label>); };
  const image = (p, label) => { const k = `${p}_bg_image`; return (
    <div key={k} className="hed-field"><span className="hed-lbl">{tx(label)}</span>
      <span style={{ display: "flex", gap: ".4rem", alignItems: "center", flexWrap: "wrap" }}>
        {urls[p] && val(k) ? /* eslint-disable-next-line @next/next/no-img-element */ <img src={urls[p]} alt="" style={{ height: 44, borderRadius: 8, border: "1px solid var(--line)" }} /> : null}
        <button type="button" className="btn sm" onClick={() => setPicker(p)}>{val(k) ? tx("Vervangen") : tx("Afbeelding kiezen")}</button>
        {val(k) ? <button type="button" className="btn sm" onClick={() => set(k, 0)}>{tx("Verwijderen")}</button> : null}
      </span></div>); };
  const onPick = (item) => { const p = picker; setPicker(""); if (!item) return; const next = { ...urls, [p]: item.url }; setUrls(next); set(`${p}_bg_image`, item.id, true, next); };
  return (
    <section className="fxs fxs-box">
      <Tabs className="fxs-top" value={tab} onChange={setTab} tabs={[["page", "Pagina"], ["box", "Container"]]} />
      {msg && <div className="alert">{msg}</div>}
      <div className="fxs-panel">
        {tab === "page" && (<>
          <p className="muted fxs-sub">{tx("De achtergrond om de website heen. Hij is los van de achtergrond van de container.")}</p>
          {colour("light_page", "Kleur van de pagina-achtergrond")}
          {colour("page_bg_to", "Tweede kleur (verloop)")}
          {val("page_bg_to") ? slider("page_bg_angle", "Hoek van het verloop") : null}
          {image("page", "Afbeelding")}
          {val("page_bg_image") ? <>{pick("page_bg_size", "Formaat")}{val("page_bg_size") === "custom" ? slider("page_bg_size_pct", "Eigen formaat (breedte)") : null}{pick("page_bg_pos", "Plek")}{pick("page_bg_repeat", "Herhalen")}{pick("page_bg_attach", "Scrollen")}</> : null}
          {colour("page_bg_overlay", "Laag eroverheen (kleur)")}
          {val("page_bg_overlay") ? slider("page_bg_overlay_op", "Doorzichtigheid van de laag") : null}
        </>)}
        {tab === "box" && (<>
          <p className="muted fxs-sub">{tx("De kolom van de website. Zet de indeling op Boxed om de pagina-achtergrond naast de kolom te zien.")}</p>
          {pick("layout_box", "Indeling van de website")}
          {slider("content_w", "Breedte van de inhoud")}
          {colour("box_bg", "Achtergrondkleur")}
          {colour("box_bg_to", "Tweede kleur (verloop)")}
          {val("box_bg_to") ? slider("box_bg_angle", "Hoek van het verloop") : null}
          {slider("box_op", "Dekking van de achtergrond")}
          {image("box", "Achtergrondafbeelding")}
          {val("box_bg_image") ? <>{pick("box_bg_size", "Formaat van de afbeelding")}{val("box_bg_size") === "custom" ? slider("box_bg_size_pct", "Eigen formaat (breedte)") : null}{pick("box_bg_pos", "Plek van de afbeelding")}{pick("box_bg_repeat", "Herhalen")}</> : null}
          {slider("box_radius", "Ronde hoeken")}
          {pick("box_shadow", "Schaduw")}
          {slider("box_border_w", "Randdikte")}
          {val("box_border_w") ? colour("box_border_c", "Randkleur") : null}
          {slider("box_pad", "Ruimte binnenin")}
          {slider("box_margin", "Ruimte buitenom (boven en onder)")}
        </>)}
      </div>
      {picker && <MediaPicker kind="image" dock title={tx("Kies een afbeelding")} onClose={() => setPicker("")} onPick={onPick} />}
    </section>
  );
}
