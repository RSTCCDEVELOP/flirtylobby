// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useMemo, useState } from "react";
import { Busy } from "../../../../components/PageLoader";
import Tabs from "../../../../components/Tabs";
import { useAuth } from "../../../../components/AuthContext";
import { api, errorText } from "../../../../lib/api";
import { tx } from "../../../../lib/t";
import InfoTip from "../../../../components/InfoTip";

// The designer LLM to read (superadmin+ only): the designs of the library with their layout, width, container, backgrounds, header and sections, the options with their allowed values, the components,
// the questions that the designer asks and the texts that the designer is given. Nothing can be changed here: the library is made in the code (backend/apps/core/design_models).
const TYPE = { full: "Volledige breedte (100%)", boxed: "Boxed (kolom met eigen pagina-achtergrond)", custom: "Eigen indeling" };
const Row = ({ k, children }) => <div style={{ display: "grid", gridTemplateColumns: "minmax(120px, 190px) 1fr", gap: ".6rem", padding: ".25rem 0", borderTop: "1px solid var(--line)", fontSize: ".88rem" }}><span className="muted">{k}</span><span style={{ minWidth: 0, overflowWrap: "anywhere" }}>{children}</span></div>;
const Chips = ({ items }) => <span style={{ display: "inline-flex", flexWrap: "wrap", gap: ".25rem" }}>{(items || []).map((x, i) => <span key={`${x}-${i}`} className="badge">{x}</span>)}</span>;
const Pre = ({ text }) => <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", margin: 0, padding: ".8rem", background: "var(--hover)", border: "1px solid var(--line)", borderRadius: 10, fontSize: ".8rem", maxHeight: "60vh", overflow: "auto" }}>{text || "-"}</pre>;

function Model({ m }) {
  const [open, setOpen] = useState(false);
  const width = m.max_width === 0 ? tx("Hele schermbreedte") : `${m.max_width || 1100} px`;
  return (
    <div className="card" style={{ padding: ".8rem 1rem", display: "grid", gap: ".4rem" }}>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} data-help={tx("Klik om alle gegevens van dit design te zien: lay-out, breedte, container, achtergronden, hero, navigatie, secties en wat ontbreekt.")} style={{ all: "unset", cursor: "pointer", display: "flex", gap: ".6rem", alignItems: "baseline", flexWrap: "wrap" }}>
        <strong>{m.name}</strong><span className="muted">{m.key}</span>
        <span className="badge">{tx(TYPE[m.layout_type] || m.layout_type)}{m.custom ? ` · ${m.custom}` : ""}</span><span className="badge">{width}</span>
        <span className={`badge ${m.ok ? "" : "danger"}`}>{m.ok ? tx("Te maken") : tx("Mist iets")}</span>
        <span style={{ marginLeft: "auto" }} aria-hidden="true">{open ? "−" : "+"}</span>
      </button>
      <span className="muted" style={{ fontSize: ".88rem" }}>{m.description}</span>
      {open && <div>
        <Row k={tx("Soort indeling")}>{tx(TYPE[m.layout_type] || m.layout_type)}{m.custom ? ` (${m.custom})` : ""}</Row>
        <Row k={tx("Breedte van de inhoud")}>{width}</Row>
        <Row k={tx("Container")}>{Object.keys(m.container || {}).length ? Object.entries(m.container).map(([k, v]) => `${k}: ${v}`).join(" · ") : "-"}</Row>
        <Row k={tx("Pagina-achtergrond")}>{m.surfaces}{m.page_background?.layout ? ` · ${tx("afbeeldingen")}: ${m.page_background.layout} (${m.page_background.places})` : ""}</Row>
        <Row k={tx("Header en menu")}>{Object.entries(m.theme || {}).map(([k, v]) => `${k}=${v}`).join(", ") || "-"}</Row>
        <Row k={tx("Hero en navigatie")}>{m.hero_concept || "-"} · {m.navigation || "-"}{m.design_style ? ` · ${m.design_style}` : ""}</Row>
        <Row k={tx("Menu")}><Chips items={m.menu} /></Row>
        <Row k={tx("Labels")}><Chips items={m.tags} /></Row>
        {(m.pages || []).map((p) => <Row key={p.file} k={`${tx("Pagina")} ${p.file}`}><Chips items={p.sections} /></Row>)}
        {m.needs?.length > 0 && <Row k={tx("Ontbreekt")}>{m.needs.join("; ")}</Row>}
        {m.notes?.length > 0 && <Row k={tx("Opmerkingen")}>{m.notes.join("; ")}</Row>}
        {Object.keys(m.errors || {}).length > 0 && <Row k={tx("Fouten")}>{Object.entries(m.errors).map(([k, v]) => `${k}: ${v}`).join("; ")}</Row>}
        {m.questions && <Row k={tx("Vragen van de designer")}><span style={{ whiteSpace: "pre-wrap" }}>{m.questions}</span></Row>}
      </div>}
    </div>
  );
}

export default function DesignerLlmPage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [tab, setTab] = useState("designs");
  const [q, setQ] = useState("");
  useEffect(() => { if (user?.is_superadmin_plus) api("/designer-llm/").then(setData).catch((e) => setErr(errorText(e))); }, [user]);
  const find = (s) => String(s || "").toLowerCase().includes(q.trim().toLowerCase());
  const models = useMemo(() => (data?.models || []).filter((m) => !q.trim() || [m.name, m.key, m.description, (m.tags || []).join(" ")].some(find)), [data, q]); // eslint-disable-line react-hooks/exhaustive-deps
  const comps = useMemo(() => (data?.components || []).filter((c) => !q.trim() || [c.tag, c.name, c.category, c.description].some(find)), [data, q]); // eslint-disable-line react-hooks/exhaustive-deps
  if (user && !user.is_superadmin_plus) return <div className="alert">{tx("Alleen een superadmin+ kan de designer LLM bekijken.")}</div>;
  if (err) return <div className="alert">{err}</div>;
  if (!data) return <Busy page />;
  const o = data.options;
  return (
    <>
      <div className="page-head"><div><h1>{tx("Designer LLM")}<InfoTip text="Alles wat de designer weet en kan, om terug te lezen. Alleen om te bekijken: de designs staan in de code." /></h1>
        <p className="muted" style={{ margin: 0 }}>{data.counts.models} {tx("designs")}, {data.counts.buildable} {tx("te maken")}, {data.counts.components} {tx("componenten")}.</p></div></div>
      <div className="card" style={{ padding: "1rem", display: "grid", gap: ".8rem" }}>
        <Tabs value={tab} onChange={setTab} tabs={[["designs", "Designs"], ["options", "Opties"], ["components", "Componenten"], ["ask", "Vragen"], ["texts", "Teksten voor de LLM"], ["knowledge", "Kennis"]]} />
        {(tab === "designs" || tab === "components") && <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={tx("Zoeken")} aria-label={tx("Zoeken")} data-help={tx("Zoekt in de naam, de sleutel, de beschrijving en de labels.")} style={{ maxWidth: 360 }} />}
        {tab === "designs" && <div style={{ display: "grid", gap: ".5rem" }}>{models.map((m) => <Model key={m.key} m={m} />)}{!models.length && <p className="muted">{tx("Niets gevonden.")}</p>}</div>}
        {tab === "options" && <div>
          <Row k={tx("Soorten indeling")}><Chips items={o.layout_types} /></Row>
          <Row k={tx("Eigen indelingen")}><Chips items={o.custom_kinds} /></Row>
          <Row k={tx("Breedtes (0 = hele scherm)")}><Chips items={o.max_widths.map(String)} /></Row>
          <Row k={tx("Pagina-achtergrond (rollen)")}><Chips items={o.surfaces} /></Row>
          <Row k={tx("Afbeeldingen in de pagina-achtergrond")}><Chips items={o.page_background_layouts} /></Row>
          <Row k={tx("Kolomverhoudingen")}><Chips items={o.column_ratios} /></Row>
          <Row k={tx("Container-instellingen")}>{Object.entries(o.container).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(" - ") : v}`).join(" · ")}</Row>
          <Row k={tx("Menu-iconen")}><Chips items={o.menu_icons} /></Row>
          <h3 style={{ margin: "1rem 0 .3rem" }}>{tx("Instellingen van het thema (alleen lay-out)")}</h3>
          {o.theme.map((t) => <Row key={t.key} k={t.key}>{t.label} · {tx("standaard")}: {String(t.default)}{t.choices?.length ? <> · <Chips items={t.choices} /></> : null}</Row>)}
        </div>}
        {tab === "options" && data.master && <div>
          <h3 style={{ margin: "1rem 0 .3rem" }}>{tx("Parameters van de master prompt")}<InfoTip text="Wat de master prompt adviseert, en wat het in easy2edit werkelijk is (gecontroleerd, niet aangenomen)." /></h3>
          {data.master.parameters.map((x) => <Row key={x.name} k={x.name}><span className={`badge ${x.status === "full" ? "" : "warn"}`}>{x.status === "full" ? tx("Ja") : tx("Deels")}</span> {x.values} → {x.maps_to}</Row>)}
          <h3 style={{ margin: "1rem 0 .3rem" }}>{tx("Hero-concepten")}</h3>
          {data.master.heroes.map((x) => <Row key={x.id} k={x.id}>{x.name} · <span className={`badge ${x.status === "full" ? "" : x.status === "gap" ? "bad" : "warn"}`}>{x.status === "full" ? tx("Ja") : x.status === "gap" ? tx("Ontbreekt") : tx("Deels")}</span> <Chips items={x.components} /></Row>)}
          <h3 style={{ margin: "1rem 0 .3rem" }}>{tx("Navigatie-concepten")}</h3>
          {data.master.navigation.map((x) => <Row key={x.id} k={x.id}>{x.name} · <span className={`badge ${x.status === "full" ? "" : x.status === "gap" ? "bad" : "warn"}`}>{x.status === "full" ? tx("Ja") : x.status === "gap" ? tx("Ontbreekt") : tx("Deels")}</span> {Object.entries(x.theme).map(([k, v]) => `${k}=${v}`).join(", ")}</Row>)}
          <h3 style={{ margin: "1rem 0 .3rem" }}>{tx("Ontwerpstijlen")}</h3>
          <Chips items={data.master.styles} />
        </div>}
        {tab === "components" && <div>{comps.map((c) => <Row key={c.tag} k={c.tag}><strong>{c.name}</strong> <span className="muted">{c.category}</span>{c.in_design ? <span className="badge" style={{ marginLeft: ".4rem" }}>{tx("in een design")}</span> : null}<br /><span className="muted">{c.description}</span></Row>)}{!comps.length && <p className="muted">{tx("Niets gevonden.")}</p>}</div>}
        {tab === "ask" && <div>{Object.entries(data.ask).map(([k, v]) => <Row key={k} k={k}><Pre text={JSON.stringify(v, null, 2)} /></Row>)}</div>}
        {tab === "texts" && <div style={{ display: "grid", gap: ".8rem" }}>
          {[["Master prompt van de designer", data.texts.master_prompt], ["Master prompt in het kort (in de prompt van de planner)", data.texts.master_short], ["Het model (schema)", data.texts.schema], ["De bibliotheek (wat de designer ziet)", data.texts.library], ["Wat de designer weet van het systeem", data.texts.knowledge], ["Regel voor aangeleverd materiaal", data.texts.material_rule]].map(([t, v]) => <div key={t}><h3 style={{ margin: "0 0 .3rem" }}>{tx(t)}</h3><Pre text={v} /></div>)}
        </div>}
        {tab === "knowledge" && <div>{Object.entries(data.knowledge).map(([k, v]) => <Row key={k} k={k}><Chips items={Array.isArray(v) ? v : Object.keys(v || {})} /></Row>)}</div>}
      </div>
    </>
  );
}
