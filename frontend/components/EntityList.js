// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api, errorText } from "../lib/api";
import { confirmDialog } from "../lib/dialog";
import { tx } from "../lib/t";
import { IconGlobe, IconBriefcase, IconCard, IconCheck, IconEdit, IconGroup, IconInfo, IconMail, IconPin, IconPlus, IconTrash, IconUsers, IconX } from "./Icons";
import KitScope from "../lib/ui-kit/KitScope";
import PhoneInput from "./PhoneInput";
import { ColorDot, ColorField, TagChip, TagPicker, useTagMap } from "./Tags";
import SmallEditor from "./SmallEditor";
import Tabs from "./Tabs";
import PaymentDetails from "./PaymentDetails";
import AddressFinder from "./AddressFinder";
import Notes from "./Notes";
import KvkSearch from "./KvkSearch";

// The other entities of the site (module Entiteit): companies, organisations, associations or clubs that users and user groups belong to.
// Rows with edit and delete, "+" on top; the popup has tabs and a "Gekoppeld" tab where users and user groups are picked through a search.
const ROW = { display: "grid", alignItems: "center", gap: ".7rem", padding: ".5rem .5rem", borderBottom: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.12)))", gridTemplateColumns: "minmax(160px,2fr) minmax(110px,1fr) minmax(100px,1fr) 90px 90px 80px" };
const SECTION = { border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 14%, transparent)", borderRadius: "var(--e2e-radius, 12px)", padding: ".9rem 1rem", display: "grid", gap: ".8rem", background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))" };
const SECTION_TITLE = { margin: 0, fontSize: ".9rem", display: "flex", alignItems: "center", gap: ".4rem" };
const ADDR = { display: "grid", gridTemplateColumns: "repeat(12, minmax(0, 1fr))", gap: ".8rem 1rem" };
const cut = { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", minWidth: 0 };
const nameOf = (u) => [u.first_name, u.last_name].filter(Boolean).join(" ") || u.email;
const EMPTY = { name: "", color: "", kind: "bedrijf", kind_name: "", legal_name: "", description: "", email: "", phone: "", website: "", street: "", house_number: "", postal_code: "", city: "", country: "", registration_no: "", vat_no: "", legal_form: "", rsin: "", establishment_no: "", registered_on: "", employees: "", trade_names: [], activities: [], web_info: {}, kvk_synced: "", locations: [], user_ids: [], group_ids: [] };


// A list of who is linked, with a "+" in its header: it opens a search; click a result to add it, the cross on a row removes it.
function LinkList({ title, icon, items, ids, onChange, render, matchText, canEdit, emptyText, searchLabel }) {
  const [adding, setAdding] = useState(false);
  const [q, setQ] = useState("");
  const chosen = ids.map((i) => (items || []).find((x) => x.id === i)).filter(Boolean);
  const hits = (items || []).filter((x) => !ids.includes(x.id) && matchText(x).toLowerCase().includes(q.trim().toLowerCase())).slice(0, 8);
  const add = (x) => { onChange([...ids, x.id]); setQ(""); };
  return (
    <KitScope tag="ui-link-list"><div className="e2e-linklist">
      <div className="e2e-linklist__head">
        <span className="e2e-linklist__title">{icon}{title}</span><span className="e2e-linklist__count">{ids.length}</span>
        {canEdit && <button type="button" className={`e2e-btn e2e-btn--sm e2e-linklist__add${adding ? " e2e-btn--primary" : ""}`} aria-label={tx("Toevoegen")} title={tx("Toevoegen")} aria-expanded={adding} onClick={() => { setAdding(!adding); setQ(""); }}><IconPlus width={14} height={14} /></button>}
      </div>
      {adding && (
        <div className="e2e-linklist__search">
          <input className="e2e-input" autoFocus value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Escape") setAdding(false); if (e.key === "Enter" && hits[0]) { e.preventDefault(); add(hits[0]); } }} placeholder={searchLabel} aria-label={searchLabel} />
          <div className="e2e-linklist__results">
            {hits.map((x) => (
              <button type="button" key={x.id} className="e2e-linklist__row e2e-linklist__pick" onClick={() => add(x)}>{render(x)}<span className="e2e-linklist__plus"><IconPlus width={14} height={14} /></span></button>
            ))}
            {!hits.length && <div className="e2e-linklist__empty">{tx("Niets gevonden.")}</div>}
          </div>
        </div>
      )}
      <div className="e2e-linklist__list">
        {chosen.map((x) => (
          <div key={x.id} className="e2e-linklist__row">
            {render(x)}
            {canEdit && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm e2e-linklist__x" aria-label={tx("Verwijderen")} title={tx("Verwijderen")} onClick={() => onChange(ids.filter((i) => i !== x.id))}><IconX width={14} height={14} /></button>}
          </div>
        ))}
        {!chosen.length && <div className="e2e-linklist__empty">{items ? emptyText : ""}</div>}
      </div>
    </div></KitScope>
  );
}
const initials = (t) => String(t || "?").trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
const userLine = (u) => <><span className="e2e-linklist__ico">{initials(nameOf(u))}</span><span className="e2e-linklist__txt"><strong><ColorDot color={u.color} />{nameOf(u)}</strong>{nameOf(u) !== u.email && <small>{u.email}</small>}</span></>;
const userMatch = (u) => `${nameOf(u)} ${u.email}`;
const groupLine = (g) => <><span className="e2e-linklist__ico"><IconGroup width={14} height={14} /></span><span className="e2e-linklist__txt"><strong>{g.name}</strong></span></>;

export default function EntityList({ canEdit, canManage }) {
  const [rows, setRows] = useState(null);
  const tagMap = useTagMap("entity");
  const [q, setQ] = useState("");
  const router = useRouter();
  const [msg, setMsg] = useState(null);
  const load = useCallback(() => api("/entities/").then(setRows).catch((e) => setMsg({ ok: false, text: errorText(e) })), []);
  useEffect(() => { load(); }, [load]);

  const open = (row) => router.push(row ? `/dashboard/admin/entity/edit?id=${row.id}` : "/dashboard/admin/entity/edit"); // editing happens on its own screen
  const remove = async (row) => {
    if (!(await confirmDialog(tx("{0} definitief verwijderen? De gekoppelde gebruikers en groepen blijven bestaan.", row.name), { danger: true, okLabel: tx("Verwijderen"), cancelLabel: tx("Annuleren") }))) return;
    try { await api(`/entities/${row.id}/`, { method: "DELETE" }); load(); } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  };
  const shown = useMemo(() => (rows || []).filter((r) => `${r.name} ${r.city} ${r.email} ${r.kind_label}`.toLowerCase().includes(q.trim().toLowerCase())), [rows, q]);

  if (!rows) return msg ? <div className="alert">{msg.text}</div> : null;
  return (
    <KitScope tag="ui-data-table">
      {msg && <div className={msg.ok ? "alert ok" : "alert"} style={{ marginBottom: ".8rem" }}>{msg.text}</div>}
      <div style={{ display: "flex", gap: ".6rem", alignItems: "center", marginBottom: ".6rem", flexWrap: "wrap" }}>
        {canManage && <button type="button" className="btn primary" onClick={() => open(null)} aria-label={tx("Entiteit toevoegen")}><IconPlus /> {tx("Toevoegen")}</button>}
        <input className="e2e-input" style={{ maxWidth: 260 }} value={q} onChange={(e) => setQ(e.target.value)} placeholder={tx("Zoeken")} aria-label={tx("Zoeken")} />
        <span className="muted" style={{ fontSize: ".85rem" }}>{shown.length}</span>
      </div>
      {shown.length ? (
        <div style={{ overflowX: "auto" }}>
          <div style={{ ...ROW, fontSize: ".78rem", textTransform: "uppercase", letterSpacing: ".04em", opacity: 0.65, padding: ".3rem .5rem" }}><span>{tx("Naam")}</span><span>{tx("Soort")}</span><span>{tx("Plaats")}</span><span>{tx("Gebruikers")}</span><span>{tx("Groepen")}</span><span /></div>
          {shown.map((r) => (
            <div key={r.id} style={ROW}>
              <strong style={cut} title={r.name}><ColorDot color={r.color} size={11} />{r.name}{r.is_own && <span className="e2e-chip" style={{ marginLeft: ".4rem", fontSize: ".72rem", fontWeight: 500, opacity: .75 }}>{tx("Deze website")}</span>}{tagMap.of(r.id).map((t) => <span key={t.id} style={{ marginLeft: ".35rem" }}><TagChip tag={t} /></span>)}</strong>
              <span style={cut}>{tx(r.kind_label)}</span>
              <span style={cut}>{r.city}</span>
              <span>{r.user_count}</span>
              <span>{r.group_count}</span>
              <div style={{ display: "flex", gap: ".25rem", justifyContent: "flex-end" }}>
                <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" aria-label={tx("Bewerken")} title={tx("Bewerken")} onClick={() => open(r)}><IconEdit width={14} height={14} /></button>
                {canManage && !r.is_own && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" aria-label={tx("Verwijderen")} title={tx("Verwijderen")} onClick={() => remove(r)}><IconTrash width={14} height={14} /></button>}
              </div>
            </div>
          ))}
        </div>
      ) : <p className="muted">{rows.length ? tx("Niets gevonden.") : tx("Nog geen entiteiten. Voeg er een toe met de knop Toevoegen: bijvoorbeeld een klant, een werkgever of een club waar gebruikers bij horen.")}</p>}
    </KitScope>
  );
}

// A value that is shown and can not be changed (the unique id, the easy2edit id, the websites): selectable text, no input.
export function ReadOnly({ label, value, empty = "", wide = false, boxed = false }) {
  if (boxed) return (
    <div className="e2e-field" style={{ ...(wide ? { gridColumn: "1 / -1" } : {}), border: "1px solid color-mix(in srgb, var(--blue) 28%, var(--line))", borderRadius: "var(--radius, 12px)", padding: ".7rem .9rem", background: "color-mix(in srgb, var(--blue) 9%, var(--card))" }}>
      <small className="muted" style={{ display: "block", fontWeight: 600, marginBottom: ".25rem" }}>{label}</small>
      <div style={{ userSelect: "all", fontFamily: "ui-monospace, monospace", fontSize: ".85rem", overflowWrap: "anywhere" }}>{value || <span className="muted">{empty}</span>}</div>
    </div>
  );
  return <div className="e2e-field" style={wide ? { gridColumn: "1 / -1" } : undefined}><label className="e2e-label"><span>{label}</span></label><div className="e2e-input" style={{ opacity: .85, userSelect: "all", fontFamily: "ui-monospace, monospace", fontSize: ".85rem", overflowWrap: "anywhere" }} aria-readonly="true">{value || <span className="muted">{empty}</span>}</div></div>;
}
export const EMPTY_ENTITY = EMPTY;
const VARS = [["naam", "Naam"], ["juridische_naam", "Juridische naam"], ["omschrijving", "Omschrijving"], ["email", "E-mail"], ["telefoon", "Telefoon"], ["website", "Website"], ["adres", "Adres"], ["plaats", "Plaats"], ["postcode", "Postcode"], ["land", "Land"], ["kvk", "Registratienummer (KvK)"], ["btw", "Btw-nummer"], ["soort", "Soort"], ["rechtsvorm", "Rechtsvorm"], ["handelsnamen", "Handelsnamen"], ["rsin", "RSIN"], ["oprichtingsdatum", "Datum van inschrijving"], ["werkzame_personen", "Aantal werkzame personen"], ["vestigingsnummer", "Vestigingsnummer"]];
const USER_VARS = [["naam", "Naam"], ["voornaam", "Voornaam"], ["achternaam", "Achternaam"], ["email", "E-mail"], ["functie", "Functie"], ["bedrijf", "Bedrijf"]];

// The screen to edit one entity (own page, not a popup): tabs General, Contact and address, Registration, Gekoppeld and, for the entity of the website, Tekstvariabelen.
export function EntityForm({ init, kinds, variables, canEdit, onClose, onSaved }) {
  const [f, setF] = useState(init);
  const [tab, setTab] = useState("general");
  const [users, setUsers] = useState(null);
  const [groups, setGroups] = useState(null);
  const [err, setErr] = useState(null);
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const [kvkPersons, setKvkPersons] = useState([]); // contact persons taken from the KVK: made users and linked when the entity is saved
  useEffect(() => { api("/users/").then(setUsers).catch(() => setUsers([])); api("/user-groups/").then(setGroups).catch(() => setGroups([])); }, []);
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));

  const save = async () => {
    const x = {};
    if (!String(f.name || "").trim()) x.name = tx("Vul een naam in.");
    if (f.kind === "vrij" && !String(f.kind_name || "").trim() && !f.own) x.kind_name = tx("Geef de vrije naam een naam.");
    if (f.email && !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(f.email)) x.email = tx("Het e-mailadres is niet geldig.");
    if (f.website && !/^https?:\/\/\S{3,190}$/.test(f.website)) x.website = tx("Het websiteadres moet beginnen met http:// of https://.");
    (f.locations || []).forEach((l, i) => {
      const any = Object.values(l).some((v) => String(v || "").trim());
      if (any && !String(l.name || "").trim()) x[`loc${i}`] = tx("Geef elke locatie een naam.");
      else if (l.email && !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(l.email)) x[`loc${i}`] = tx("Het e-mailadres is niet geldig.");
    });
    setErrs(x);
    if (Object.keys(x).length) { setTab(x.name || x.kind_name ? "general" : "contact"); return; }
    setBusy(true); setErr(null);
    try {
      const body = { ...f }; delete body.users0; delete body.groups0; delete body.own; delete body.id; delete body.ids;
      const saved = await api(f.id ? `/entities/${f.id}/` : "/entities/", { method: f.id ? "PUT" : "POST", body });
      if (kvkPersons.length) {
        const eid = f.id || saved?.id;
        if (!f.id && eid) set("id", eid);  // (saved once: a second try changes it, it does not make it again)
        try { await api(`/entities/${eid}/kvk-persons/`, { method: "POST", body: { persons: kvkPersons } }); setKvkPersons([]); }
        catch (e) { setErr(tx("Het bedrijf is opgeslagen, maar de contactpersonen niet:") + " " + errorText(e)); setBusy(false); return; }
      }
      onSaved();
    } catch (e) { setErr(errorText(e)); }
    setBusy(false);
  };

  // the KVK gave the data of a company: fill the screen (only what the KVK has; the kind only for an entity that is not the website's own)
  const fillFromKvk = (d, kind, persons, content) => {
    setF((x) => ({ ...x, name: d.company_name || x.name, legal_name: d.legal_name || x.legal_name, registration_no: d.registration_no || x.registration_no, street: d.street || x.street, house_number: d.house_number || x.house_number,
      postal_code: d.postal_code || x.postal_code, city: d.city || x.city, country: d.country || x.country, phone: d.phone || x.phone, email: d.email || x.email, vat_no: d.vat_no || x.vat_no, website: /^https?:\/\//.test(d.website || "") ? d.website : d.website ? `https://${d.website}` : x.website,
      legal_form: d.legal_form || x.legal_form, rsin: d.rsin || x.rsin, establishment_no: d.establishment_no || x.establishment_no, registered_on: d.registered_on || x.registered_on,
      employees: d.employees ?? x.employees, trade_names: d.trade_names?.length ? d.trade_names : x.trade_names, activities: d.activities?.length ? d.activities : x.activities, from_kvk: true, ...(content && Object.keys(content).length ? { web_info: content } : {}),
      ...(kind && !x.own && !x.id ? { kind } : {}) }));
    setKvkPersons(persons || []);
    setErrs({});
  };
  const [webBusy, setWebBusy] = useState(false);
  const [webMsg, setWebMsg] = useState("");
  const w = f.web_info || {};
  const SOCIAL_NAMES = { linkedin: "LinkedIn", facebook: "Facebook", instagram: "Instagram", x: "X", youtube: "YouTube", tiktok: "TikTok" };
  const putDescription = (t) => set("description", "html:<p>" + String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;") + "</p>");
  // read the website of the company: what it says about itself goes in the tab Content; what is still empty (phone, e-mail, VAT number ...) is filled in
  async function readWebsite() {
    setWebBusy(true); setWebMsg("");
    try {
      const r = await api("/entities/kvk/web/", { method: "POST", body: { url: f.website } });
      setF((x) => ({ ...x, web_info: r.content || {}, ...Object.fromEntries(["phone", "email", "vat_no", "registration_no"].filter((k) => r.fields?.[k] && !x[k]).map((k) => [k, r.fields[k]])) }));
    } catch (e) { setWebMsg(errorText(e)); }
    setWebBusy(false);
  }
  const field = (k, label, extra = {}) => (
    <div className="e2e-field" style={extra.wide ? { gridColumn: "1 / -1" } : undefined}>
      <label className="e2e-label" htmlFor={`el-${k}`}><span>{tx(label)}{extra.required && <span style={{ color: "var(--e2e-danger)" }}> *</span>}</span></label>
      {k === "phone" ? <PhoneInput id={`el-${k}`} country={f.country} value={f[k] || ""} onChange={(v) => set(k, v)} />
        : <input id={`el-${k}`} type={extra.type || "text"} className={`e2e-input${errs[k] ? " e2e-input--error" : ""}`} value={f[k] || ""} maxLength={extra.max || 160} disabled={!canEdit} onChange={(e) => set(k, e.target.value)} placeholder={extra.placeholder || ""} />}
      {errs[k] && <span className="e2e-error">{errs[k]}</span>}
    </div>
  );
  const grid = { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 26rem), 1fr))", gap: "1rem 1.4rem" };  // two columns, one on a narrow screen
  return (
      <div className="card entity-form" style={{ padding: "1.2rem 1.4rem" }}>
        <Tabs value={tab} onChange={setTab} tabs={[["general", tx("Algemeen"), <IconBriefcase key="g" />], ["contact", tx("Contact en adres"), <IconMail key="c" />], ["registration", tx("Registratie"), <IconInfo key="r" />], ["info", tx("Info"), <IconBriefcase key="i" />], ["content", tx("Content"), <IconGlobe key="w" />], ...(canEdit ? [["payments", tx("Betaalgegevens"), <IconCard key="p" />]] : []), ["links", `${tx("Gekoppeld")} (${f.user_ids.length + f.group_ids.length})`, <IconUsers key="l" />], ...(f.id && canEdit ? [["notes", tx("Notities"), <IconEdit key="n" />]] : []), ...(f.own ? [["variables", tx("Tekstvariabelen"), <IconCheck key="v" />]] : [])]} />
        {err && <div className="alert">{err}</div>}
        <div style={{ paddingTop: ".8rem" }}>
          {tab === "general" && (
            <div style={{ display: "grid", gap: "1rem" }}>
              <KvkSearch canEdit={canEdit} onFill={fillFromKvk} />
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconBriefcase width={15} height={15} />{tx("Gegevens")}</h4>
                <div style={grid}>
              <div className="e2e-field">
                <label className="e2e-label" htmlFor="el-name"><span>{tx("Naam")}<span style={{ color: "var(--e2e-danger)" }}> *</span></span></label>
                <div style={{ display: "flex", gap: ".6rem", alignItems: "center" }}>
                  <ColorField inline value={f.color || ""} onChange={(v) => set("color", v)} disabled={!canEdit} />
                  <input id="el-name" className={`e2e-input${errs.name ? " e2e-input--error" : ""}`} style={{ flex: 1 }} value={f.name || ""} maxLength={120} disabled={!canEdit} onChange={(e) => set("name", e.target.value)} />
                </div>
                {errs.name && <span className="e2e-error">{errs.name}</span>}
              </div>
              {field("legal_name", "Juridische naam", { max: 160 })}
              {!f.own && (
                <>
                  <div className="e2e-field">
                    <label className="e2e-label" htmlFor="el-kind"><span>{tx("Soort")}</span></label>
                    <select id="el-kind" className="e2e-input" value={f.kind} disabled={!canEdit} onChange={(e) => set("kind", e.target.value)}>{kinds.map((k) => <option key={k.key} value={k.key}>{tx(k.label)}</option>)}</select>
                  </div>
                  {f.kind === "vrij" && field("kind_name", "Vrije naam", { max: 40, placeholder: tx("Bijvoorbeeld: Stichting") })}
                </>
              )}
              {f.id && <div style={{ gridColumn: "1 / -1" }}><TagPicker kind="entity" refId={f.id} label={tx("Tags")} canEdit={canEdit} /></div>}
                </div>
              </section>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconInfo width={15} height={15} />{tx("Omschrijving")}</h4>
              <div className="e2e-field" style={{ gridColumn: "1 / -1" }}><SmallEditor value={f.description || ""} onChange={(v) => set("description", v)} minHeight={110} disabled={!canEdit} /></div>
              </section>
            </div>
          )}
          {tab === "contact" && (
            <div style={{ display: "grid", gap: "1rem" }}>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconMail width={15} height={15} />{tx("Contact")}</h4>
                <div style={grid}>{field("email", "E-mail")}{field("phone", "Telefoon", { max: 40 })}{field("website", "Website", { max: 200, placeholder: "https://" })}</div>
              </section>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconPin width={15} height={15} />{tx("Hoofdadres")}</h4>
                {canEdit && <AddressFinder onPick={(r) => setF((x) => ({ ...x, street: r.street || x.street, house_number: r.house_number || "", postal_code: r.postal_code || x.postal_code, city: r.city || x.city, country: r.country || x.country }))} />}
                <div style={ADDR}>
                  <div style={{ gridColumn: "span 6" }}>{field("street", "Straat", { max: 120 })}</div>
                  <div style={{ gridColumn: "span 2" }}>{field("house_number", "Huisnummer", { max: 20 })}</div>
                  <div style={{ gridColumn: "span 4" }}>{field("postal_code", "Postcode", { max: 20 })}</div>
                  <div style={{ gridColumn: "span 6" }}>{field("city", "Plaats", { max: 80 })}</div>
                  <div style={{ gridColumn: "span 6" }}>{field("country", "Land", { max: 80 })}</div>
                </div>
              </section>
              <section style={SECTION}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: ".6rem", flexWrap: "wrap" }}>
                  <h4 style={SECTION_TITLE}><IconPin width={15} height={15} />{tx("Extra locaties")} <span className="muted" style={{ fontWeight: 500 }}>({(f.locations || []).length})</span></h4>
                  {canEdit && (f.locations || []).length < 25 && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" onClick={() => set("locations", [...(f.locations || []), { name: "", street: "", house_number: "", postal_code: "", city: "", country: "", phone: "", email: "" }])}><IconPlus width={14} height={14} /> {tx("Locatie toevoegen")}</button>}
                </div>
                {!(f.locations || []).length && <p className="muted" style={{ margin: 0 }}>{tx("Heeft dit bedrijf meer vestigingen? Voeg ze toe met een naam, bijvoorbeeld Amsterdam of Magazijn.")}</p>}
                {(f.locations || []).map((l, i) => {
                  const setLoc = (k, v) => { set("locations", f.locations.map((x, j) => (j === i ? { ...x, [k]: v } : x))); setErrs((e) => ({ ...e, [`loc${i}`]: "" })); };
                  const inp = (k, label, span, max = 120) => (
                    <div className="e2e-field" style={{ gridColumn: `span ${span}` }}>
                      <label className="e2e-label" htmlFor={`el-loc${i}-${k}`}><span>{tx(label)}</span></label>
                      {k === "phone" ? <PhoneInput id={`el-loc${i}-${k}`} country={l.country || f.country} value={l[k] || ""} onChange={(v) => setLoc(k, v)} />
                        : <input id={`el-loc${i}-${k}`} className="e2e-input" value={l[k] || ""} maxLength={max} disabled={!canEdit} onChange={(e) => setLoc(k, e.target.value)} />}
                    </div>
                  );
                  return (
                    <div key={i} style={{ ...SECTION, background: "color-mix(in srgb, var(--e2e-primary, #e8803f) 4%, transparent)" }}>
                      <div style={{ display: "flex", gap: ".6rem", alignItems: "flex-end" }}>
                        <div className="e2e-field" style={{ flex: 1 }}>
                          <label className="e2e-label" htmlFor={`el-loc${i}-name`}><span>{tx("Naam van de locatie")}<span style={{ color: "var(--e2e-danger)" }}> *</span></span></label>
                          <input id={`el-loc${i}-name`} className={`e2e-input${errs[`loc${i}`] ? " e2e-input--error" : ""}`} value={l.name || ""} maxLength={80} disabled={!canEdit} placeholder={tx("Bijvoorbeeld: Amsterdam")} onChange={(e) => setLoc("name", e.target.value)} />
                        </div>
                        {canEdit && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" aria-label={tx("Verwijderen")} title={tx("Verwijderen")} onClick={() => set("locations", f.locations.filter((_, j) => j !== i))}><IconTrash width={14} height={14} /></button>}
                      </div>
                      {errs[`loc${i}`] && <span className="e2e-error">{errs[`loc${i}`]}</span>}
                      <div style={ADDR}>
                        {inp("street", "Straat", 6)}{inp("house_number", "Huisnummer", 2, 20)}{inp("postal_code", "Postcode", 4, 20)}
                        {inp("city", "Plaats", 6, 80)}{inp("country", "Land", 6, 80)}
                        {inp("phone", "Telefoon", 6, 40)}{inp("email", "E-mail", 6, 160)}
                      </div>
                    </div>
                  );
                })}
              </section>
            </div>
          )}
          {tab === "registration" && (
            <div style={{ display: "grid", gap: "1rem" }}>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconInfo width={15} height={15} />{tx("Registratie")}</h4>
                <div style={grid}>
                  {field("registration_no", "Registratienummer (KvK)", { max: 40 })}{field("vat_no", "Btw-nummer", { max: 40 })}
                </div>
              </section>
              {f.id && f.ids && (
                <section style={SECTION}>
                  <h4 style={SECTION_TITLE}><IconInfo width={15} height={15} />{tx("Gegevens van het systeem")}</h4>
                  <div style={grid}>
                    <ReadOnly boxed label={tx("Id")} value={f.ids.uid} />
                    <ReadOnly boxed label={tx("easy2edit id")} value={f.ids.remote_id} empty={tx("Nog niet aangemaakt op de easy2edit server")} />
                    <ReadOnly boxed label={tx("Websites")} value={(f.ids.domains || []).join(", ")} empty={tx("(geen)")} wide />
                  </div>
                </section>
              )}
            </div>
          )}
          {tab === "info" && (
            <div style={{ display: "grid", gap: "1rem" }}>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconBriefcase width={15} height={15} />{tx("Bedrijfsgegevens uit het Handelsregister")}</h4>
                <div style={grid}>
                  {field("legal_form", "Rechtsvorm", { max: 100 })}{field("rsin", "RSIN", { max: 20 })}
                  {field("establishment_no", "Vestigingsnummer", { max: 20 })}{field("registered_on", "Datum van inschrijving", { type: "date", max: 10 })}
                  {field("employees", "Aantal werkzame personen", { type: "number", max: 9 })}
                </div>
                <small className="muted">{f.kvk_synced ? `${tx("Laatst overgenomen uit het Handelsregister van de KVK:")} ${new Date(f.kvk_synced).toLocaleString()}` : tx("Zoek het bedrijf op het tabblad Algemeen: de gegevens worden dan vanzelf ingevuld.")}</small>
              </section>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconBriefcase width={15} height={15} />{tx("Handelsnamen")}</h4>
                <textarea className="e2e-input" rows={3} disabled={!canEdit} value={(f.trade_names || []).join("\n")} placeholder={tx("Eén handelsnaam per regel")} onChange={(e) => set("trade_names", e.target.value.split("\n"))} />
              </section>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconInfo width={15} height={15} />{tx("Activiteiten (SBI)")}</h4>
                {!(f.activities || []).length && <p className="muted" style={{ margin: 0 }}>{tx("Nog geen activiteiten. Ze worden ingevuld als je het bedrijf zoekt in het Handelsregister.")}</p>}
                {(f.activities || []).map((a, i) => (
                  <div key={i} style={{ display: "flex", gap: ".7rem", alignItems: "center" }}>
                    <code>{a.code}</code><span style={{ flex: 1 }}>{a.description}{a.main && <span className="e2e-badge" style={{ marginLeft: ".5rem" }}>{tx("Hoofdactiviteit")}</span>}</span>
                    {canEdit && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" aria-label={tx("Verwijderen")} title={tx("Verwijderen")} onClick={() => set("activities", f.activities.filter((_, j) => j !== i))}><IconX width={14} height={14} /></button>}
                  </div>
                ))}
              </section>
            </div>
          )}
          {tab === "content" && (
            <div style={{ display: "grid", gap: "1rem" }}>
              <section style={SECTION}>
                <h4 style={SECTION_TITLE}><IconGlobe width={15} height={15} />{tx("Gevonden op de website")}</h4>
                <div style={{ display: "flex", gap: ".6rem", alignItems: "flex-end", flexWrap: "wrap" }}>
                  <div style={{ flex: 1, minWidth: "14rem" }}>{field("website", "Website", { max: 200, placeholder: "https://" })}</div>
                  {canEdit && <button type="button" className="e2e-btn e2e-btn--primary" disabled={webBusy || !f.website} onClick={readWebsite}>{webBusy ? tx("Website lezen…") : tx("Website lezen")}</button>}
                </div>
                {webMsg && <div className="alert">{webMsg}</div>}
                {!w.url && !webMsg && <p className="muted" style={{ margin: 0 }}>{tx("Nog niets gelezen. Vul de website in en kies Website lezen: titel, omschrijving, afbeelding, social media en een stukje tekst worden hier getoond.")}</p>}
              </section>
              {w.url && (
                <section style={SECTION}>
                  <div style={{ display: "flex", gap: "1rem", alignItems: "flex-start", flexWrap: "wrap" }}>
                    {w.image && <img src={w.image} alt="" style={{ width: 140, maxHeight: 110, objectFit: "cover", borderRadius: 10, border: "1px solid var(--line, rgba(0,0,0,.12))" }} />}
                    <div style={{ flex: 1, minWidth: "14rem", display: "grid", gap: ".35rem" }}>
                      {w.title && <strong>{w.title}</strong>}
                      <a href={w.url} target="_blank" rel="noopener noreferrer" className="muted" style={{ overflowWrap: "anywhere" }}>{w.url}</a>
                      {w.description && <p style={{ margin: 0 }}>{w.description}</p>}
                      {canEdit && w.description && <div><button type="button" className="e2e-btn e2e-btn--sm" onClick={() => putDescription(w.description)}>{tx("Gebruik als omschrijving")}</button></div>}
                    </div>
                  </div>
                  {w.about && (
                    <div style={{ display: "grid", gap: ".4rem" }}>
                      <small className="muted">{tx("Tekst van de website")}</small>
                      <p style={{ margin: 0 }}>{w.about}</p>
                      {canEdit && <div><button type="button" className="e2e-btn e2e-btn--sm" onClick={() => putDescription(w.about)}>{tx("Gebruik als omschrijving")}</button></div>}
                    </div>
                  )}
                  {Object.keys(w.social || {}).length > 0 && (
                    <div style={{ display: "grid", gap: ".4rem" }}>
                      <small className="muted">{tx("Social media")}</small>
                      <div style={{ display: "flex", gap: ".5rem", flexWrap: "wrap" }}>{Object.entries(w.social).map(([k, u]) => <a key={k} className="e2e-badge" href={u} target="_blank" rel="noopener noreferrer">{SOCIAL_NAMES[k] || k}</a>)}</div>
                    </div>
                  )}
                  <div style={{ display: "flex", gap: ".6rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
                    <small className="muted">{w.scanned ? `${tx("Gelezen op")} ${new Date(w.scanned).toLocaleString()}` : ""}</small>
                    {canEdit && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" onClick={() => set("web_info", {})}>{tx("Verwijderen")}</button>}
                  </div>
                </section>
              )}
            </div>
          )}
          {tab === "notes" && f.id && <Notes kind="entity" id={f.id} />}
          {tab === "payments" && f.id && <PaymentDetails base={`/entities/${f.id}/payments/`} canEdit={canEdit} />}
          {tab === "payments" && !f.id && <div className="alert" role="note" style={{ background: "color-mix(in srgb, var(--blue) 7%, var(--card, #fff))", borderColor: "var(--line)", color: "inherit" }}>{tx("Sla het bedrijf eerst op. Daarna kun je hier de betaalgegevens invullen, de keuze om op rekening te betalen en het maximum instellen.")}</div>}
          {tab === "variables" && (
            <div>
              <p className="muted" style={{ marginTop: 0 }}>{tx("Schrijf een variabele in een tekst op een pagina (in de bewerkmodus): de website vult hem in. Verander je hier iets, dan werkt dat door op alle pagina's. In de bewerkmodus blijft de variabele zelf staan. In de pagina-editor staan ze ook als systeemobject (Variabele).")}</p>
              <div className="e2e-table-wrap"><table className="e2e-table"><thead><tr><th>{tx("Variabele")}</th><th>{tx("Wordt")}</th></tr></thead><tbody>
                {VARS.map(([k, label]) => <tr key={k}><td><code>{`{{organisatie.${k}}}`}</code> <small className="muted">{tx(label)}</small></td><td>{(variables || {})[k] || <span className="muted">{tx("(leeg)")}</span>}</td></tr>)}
                {USER_VARS.map(([k, label]) => <tr key={`u${k}`}><td><code>{`{{user.${k}}}`}</code> <small className="muted">{tx(label)}</small></td><td className="muted">{tx("De gebruiker die de pagina bekijkt")}</td></tr>)}
              </tbody></table></div>
            </div>
          )}
          {tab === "links" && (
            <div style={{ ...grid, alignItems: "start" }}>
              <LinkList title={tx("Gebruikers")} icon={<IconUsers width={14} height={14} />} items={users} ids={f.user_ids} onChange={(v) => set("user_ids", v)} render={userLine} matchText={userMatch} canEdit={canEdit} emptyText={tx("Nog niemand gekoppeld.")} searchLabel={tx("Zoek een gebruiker")} />
              <LinkList title={tx("Groepen")} icon={<IconGroup width={14} height={14} />} items={groups} ids={f.group_ids} onChange={(v) => set("group_ids", v)} render={groupLine} matchText={(g) => g.name} canEdit={canEdit} emptyText={tx("Nog geen groep gekoppeld.")} searchLabel={tx("Zoek een groep")} />
            </div>
          )}
        </div>
        <div style={{ display: "flex", gap: ".6rem", justifyContent: "flex-end", borderTop: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.12)))", paddingTop: ".8rem", marginTop: "1rem" }}>
          <button type="button" className="btn" onClick={onClose}>{tx("Annuleren")}</button>
          {canEdit && <button type="button" className="btn primary" disabled={busy} onClick={save}>{busy ? tx("Bezig…") : tx("Opslaan")}</button>}
        </div>
      </div>
  );
}


// The users and user groups that belong to the entity of the website itself (tab Gekoppeld of the page Bedrijf): pick them through a search and save.
export function EntityLinks({ canEdit }) {
  const [id, setId] = useState(null);
  const [users, setUsers] = useState(null);
  const [groups, setGroups] = useState(null);
  const [f, setF] = useState(null); // { user_ids, group_ids }
  const [base, setBase] = useState("");
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try {
      const list = await api("/entities/");
      const own = list.find((x) => x.is_own);
      if (!own) { setF({ user_ids: [], group_ids: [] }); return; }
      const d = await api(`/entities/${own.id}/`);
      const v = { user_ids: d.users.map((u) => u.id), group_ids: d.groups.map((g) => g.id) };
      setId(own.id); setF(v); setBase(JSON.stringify([[...v.user_ids].sort(), [...v.group_ids].sort()]));
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  }, []);
  useEffect(() => { load(); api("/users/").then(setUsers).catch(() => setUsers([])); api("/user-groups/").then(setGroups).catch(() => setGroups([])); }, [load]);
  if (!f) return msg ? <div className="alert">{msg.text}</div> : null;
  const dirty = JSON.stringify([[...f.user_ids].sort(), [...f.group_ids].sort()]) !== base;
  const save = async () => {
    setBusy(true); setMsg(null);
    try { await api(`/entities/${id}/`, { method: "PUT", body: { user_ids: f.user_ids, group_ids: f.group_ids } }); setMsg({ ok: true, text: tx("Opgeslagen.") }); await load(); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setBusy(false);
  };
  return (
    <div className="stack" style={{ gap: ".8rem" }}>
      <p className="muted" style={{ margin: 0 }}>{tx("De gebruikers en groepen die bij dit bedrijf horen. Voeg iemand toe met de + en zoek op naam; sla daarna op.")}</p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.2rem", alignItems: "start" }}>
        <LinkList title={tx("Gebruikers")} icon={<IconUsers width={14} height={14} />} items={users} ids={f.user_ids} onChange={(v) => setF((x) => ({ ...x, user_ids: v }))} render={userLine} matchText={userMatch} canEdit={canEdit} emptyText={tx("Nog niemand gekoppeld.")} searchLabel={tx("Zoek een gebruiker")} />
        <LinkList title={tx("Groepen")} icon={<IconGroup width={14} height={14} />} items={groups} ids={f.group_ids} onChange={(v) => setF((x) => ({ ...x, group_ids: v }))} render={groupLine} matchText={(g) => g.name} canEdit={canEdit} emptyText={tx("Nog geen groep gekoppeld.")} searchLabel={tx("Zoek een groep")} />
      </div>
      {msg && <div className={msg.ok ? "alert ok" : "alert"}>{msg.text}</div>}
      {canEdit && <div style={{ display: "flex", justifyContent: "flex-end" }}><button type="button" className="btn primary" disabled={!dirty || busy} onClick={save}>{busy ? tx("Bezig…") : tx("Opslaan")}</button></div>}
    </div>
  );
}
