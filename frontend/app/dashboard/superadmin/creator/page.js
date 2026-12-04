// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useRef, useState } from "react";
import KvkSearch from "../../../../components/KvkSearch";
import PhoneInput from "../../../../components/PhoneInput";
import Tabs from "../../../../components/Tabs";
import { IconBriefcase, IconUser, IconEdit, IconGrid, IconLink, IconPlus, IconUpload, IconImage, IconRefresh, IconSearch, IconTrash, IconHistory, PresetIcon } from "../../../../components/Icons";
import DesignThumb from "../../../../components/DesignThumb";
import OrderView from "../../../../components/OrderView";
import { EMPTY_FILTER, ProjectFilters, StageProgress, TeamDialog, TeamLine, countStatus, filterProjects } from "../../../../components/CreatorProjects";
import { api, apiBase, apiUpload, downloadFile, mediaUrl, errorText } from "../../../../lib/api";
import { confirmDialog } from "../../../../lib/dialog";
import { getLanguage, tx } from "../../../../lib/t";
import InfoTip from "../../../../components/InfoTip";
import { orderPdfName } from "../../../../lib/orderpdf";

const EMPTY = { site_name: "", company_name: "", frontend_url: "", kvk: "", vat_id: "", street: "", house_number: "", postal_code: "", city: "", country: "Nederland",
  contact_first_name: "", contact_last_name: "", contact_email: "", mobile: "", phone: "", preset: "", hosting: "", renew_months: 12, license_until: "", reseller_id: "", note: "", send_mail: true, kind: "order", customer_type: "company", make_account: true,
  design: { mode: "later", hours: "", rate: "", template: "", files: [], sites: [], text: "" } };
const STEPS = [
  ["site", "Website", ["site_name", "company_name", "frontend_url"]],
  ["address", "Adres", ["street", "house_number", "postal_code", "city", "country"]],
  ["contact", "Contact", ["contact_first_name", "contact_last_name", "contact_email", "mobile"]],
  ["preset", "Standaard installatie", ["preset"]],
  ["design", "Design", ["design"]],
  ["hosting", "Hosting en periode", ["hosting"]],
  ["reseller", "Reseller", []],
  ["overview", "Overzicht", []],
];
const STATUS = { quote: "Offerte", open: "Open", used: "Gebruikt", cancelled: "Ingetrokken", expired: "Verlopen" };
const OPEN = (o) => o.status === "open" || o.status === "expired";
const QUOTE = (o) => o.status === "quote";
const nlDate = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("-") : "");

// One order in the lists: code and key, the actions (PDF, mail, new code, cancel, remove) and the status updates of the implementation (seen by the customer on his dashboard).
function OrderCard({ o, act, busy, onEdit, onOpen, people = [], onTeam = null }) {
  const [open, setOpen] = useState(false);
  const [up, setUp] = useState({ stage: o.stage, text: "", notify: true });
  const stageLabel = (k) => tx(o.stages?.find((x) => x.key === k)?.label || k);
  return (
    <div className="pgs-card" style={{ display: "grid", gap: ".75rem", padding: "1rem 1.1rem" }}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: ".8rem 1.2rem", alignItems: "center" }}>
        <div style={{ display: "flex", gap: ".75rem", alignItems: "center", minWidth: 0, gridColumn: "span 2" }}>
          <span aria-hidden="true" style={{ flex: "0 0 auto", width: 42, height: 42, borderRadius: 10, display: "grid", placeItems: "center", fontWeight: 700, color: "var(--blue)", background: "color-mix(in srgb, var(--blue) 14%, var(--card))" }}>
            {String(o.company_name || o.site_name || o.contact_email || "?").trim().slice(0, 1).toUpperCase()}
          </span>
          <div style={{ display: "grid", gap: ".1rem", minWidth: 0 }}>
            <strong style={{ fontSize: "1rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{o.company_name || o.contact || o.contact_email}</strong>
            <small className="muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{o.site_name}{o.frontend_url ? <> · <a href={/^https?:\/\//i.test(o.frontend_url) ? o.frontend_url : `https://${o.frontend_url}`} target="_blank" rel="noopener noreferrer">{o.frontend_url.replace(/^https?:\/\//i, "").replace(/\/$/, "")}</a></> : null}</small>
            <small className="muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {[o.reseller, !QUOTE(o) && o.code ? `${tx("Code")} ${o.code}` : "", OPEN(o) && o.expires_at ? `${tx("Geldig tot")} ${nlDate(o.expires_at)}` : "", nlDate(o.created_at)].filter(Boolean).join(" · ")}
            </small>
          </div>
        </div>
        <StageProgress o={o} label={stageLabel(o.stage)} />
        <TeamLine o={o} people={people} onEdit={onTeam} />
        <div style={{ display: "flex", gap: ".4rem", alignItems: "center", justifyContent: "flex-end", flexWrap: "wrap" }}>
          {o.completed_at ? <span className="badge ok">{tx("Project afgerond")}</span> : <span className={`badge${o.status === "used" ? " ok" : ""}`} style={{ whiteSpace: "nowrap" }}>{tx(STATUS[o.status] || o.status)}</span>}
          {!QUOTE(o) && <button type="button" className="btn sm primary" onClick={onOpen}>{tx("Openen")}</button>}
        </div>
      </div>
      <div className="row" style={{ gap: ".35rem", justifyContent: "flex-start", borderTop: "1px solid var(--border)", paddingTop: ".65rem" }}>
        <button type="button" className="btn sm" onClick={() => act(o, "pdf")}>{tx("PDF")}</button>
        {QUOTE(o) && <button type="button" className="btn sm" disabled={busy} onClick={onEdit}>{tx("Aanpassen")}</button>}
        {QUOTE(o) && <button type="button" className="btn sm" disabled={busy} onClick={() => act(o, "mail")}>{tx("Offerte mailen")}</button>}
        <button type="button" className="btn sm" disabled={busy} title={tx("Mail de klant opnieuw zijn login (met een link om een wachtwoord te kiezen als hij er nog geen heeft). Heeft hij nog geen account, dan wordt het nu gemaakt.")} onClick={() => act(o, "login")}>{tx("Login mailen")}</button>
        {QUOTE(o) && <button type="button" className="btn sm primary" disabled={busy} onClick={() => act(o, "accept")}>{tx("Omzetten naar order")}</button>}
        {OPEN(o) && <button type="button" className="btn sm" disabled={busy} onClick={() => act(o, "mail")}>{tx("Opnieuw mailen")}</button>}
        {OPEN(o) && <button type="button" className="btn sm" disabled={busy} onClick={() => act(o, "renew")}>{tx("Code en sleutel vernieuwen en mailen")}</button>}
        <button type="button" className={`btn sm${open ? " primary" : ""}`} onClick={() => setOpen(!open)}>{tx("Status")}{o.updates?.length ? ` (${o.updates.length})` : ""}</button>
        {o.status === "open" && <button type="button" className="btn sm" disabled={busy} onClick={() => act(o, "cancel")}>{tx("Intrekken")}</button>}
        <button type="button" className="btn sm danger" style={{ marginLeft: "auto" }} disabled={busy} onClick={() => act(o, "remove")}>{tx("Verwijderen")}</button>
      </div>
      {open && (
        <div style={{ display: "grid", gap: ".6rem", borderTop: "1px solid var(--border)", paddingTop: ".6rem" }}>
          <div className="form-grid">
            <label>{tx("Fase van de implementatie")}<select value={up.stage} onChange={(e) => setUp({ ...up, stage: e.target.value })}>{(o.stages || []).map((x) => <option key={x.key} value={x.key}>{tx(x.label)}</option>)}</select></label>
            <label className="check sec-toggle" style={{ alignItems: "center", alignSelf: "end" }}>
              <span className="switch"><input type="checkbox" checked={up.notify} onChange={(e) => setUp({ ...up, notify: e.target.checked })} /><span /></span>
              <span>{tx("Ook mailen naar de klant")}</span>
            </label>
          </div>
          <label>{tx("Bericht voor de klant")}<textarea rows={2} value={up.text} onChange={(e) => setUp({ ...up, text: e.target.value })} /></label>
          <div className="row" style={{ justifyContent: "flex-end" }}><button type="button" className="btn primary sm" disabled={busy} onClick={async () => { if (await act(o, "update", up)) setUp({ ...up, text: "" }); }}>{tx("Status bijwerken")}</button></div>
          {(o.updates || []).length > 0 && (
            <ol style={{ margin: 0, paddingLeft: "1.1rem", display: "grid", gap: ".35rem" }}>
              {o.updates.map((u, i) => <li key={i}><small className="muted">{nlDate(u.at)} {String(u.at).slice(11, 16)} · {u.by} · </small><strong>{stageLabel(u.stage)}</strong>{u.text ? <div style={{ whiteSpace: "pre-wrap" }}>{u.text}</div> : null}</li>)}
            </ol>
          )}
        </div>
      )}
    </div>
  );
}

const oneYear = () => { const d = new Date(); d.setFullYear(d.getFullYear() + 1); return d.toISOString().slice(0, 10); };

// The easy2edit creator: a new easy2edit website with the steps of the onboarding, without paying. It makes an order with an installation code (000-000) and a licence key,
// the customer (company), the contact person and the link with the reseller. The new installation fills in the key and the code in the first step of its onboarding.
// quoteId: the wizard of a quote (offerte) for its customer (on his dashboard) or for the creator who changes it: no tabs, no reseller to choose,
// and at the end "Opslaan" and "Akkoord geven" instead of "Order maken". onAccepted(answer) / onClose(): what happens after.
export default function Creator({ quoteId = null, onAccepted = null, onClose = null }) {
  const customer = !!quoteId;
  const steps = customer ? STEPS.filter(([k]) => k !== "reseller") : STEPS;
  const [conf, setConf] = useState(null);
  const [tab, setTab] = useState("projects");  // the creator starts with the list of projects
  const [filter, setFilterRaw] = useState(EMPTY_FILTER);
  const setFilter = (v) => { setFilterRaw(v); try { sessionStorage.setItem("creator-filter", JSON.stringify(v)); } catch {} };
  useEffect(() => { try { const v = JSON.parse(sessionStorage.getItem("creator-filter") || "null"); if (v) setFilterRaw({ ...EMPTY_FILTER, ...v }); } catch {} }, []);
  const [teamOf, setTeamOf] = useState(null);  // the project whose people are being linked
  const [editQuote, setEditQuote] = useState(null);  // the creator changes a quote (the wizard of the quote)
  const [view, setView] = useState(null);  // an order opened as the customer sees it: to follow it and to talk with the customer
  const openOrder = async (id) => { try { setView(await api(`/easy2edit/creator/${id}/?lang=${getLanguage()}`)); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } };
  const [step, setStep] = useState(0);
  const [f, setF] = useState({ ...EMPTY, license_until: oneYear() });
  const [errs, setErrs] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  const load = () => (customer ? api(`/easy2edit/creator/quote/${quoteId}/`).then((c) => {
    setConf(c);
    const q = c.quote?.data || {};
    setF({ ...EMPTY, ...q, kind: "quote", send_mail: false, design: { ...EMPTY.design, files: [], sites: [], ...(q.design || {}) } });
    setStep(steps.length - 1);  // the quote is filled in already: it opens on the overview, every step can be opened
  }) : api("/easy2edit/creator/").then((c) => { setConf(c); setF((x) => ({ ...x, preset: x.preset || c.presets?.[0]?.key || "", hosting: x.hosting || c.hosting?.[0]?.key || "", reseller_id: x.reseller_id || c.reseller_default || "" })); })).catch((e) => setMsg({ ok: false, text: errorText(e) }));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {  // ?open=<id> (from the dashboard): open that order at once
    if (customer || typeof window === "undefined") return;
    const id = Number(new URLSearchParams(window.location.search).get("open"));
    if (id) openOrder(id);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const set = (k) => (e) => { const v = e?.target ? (e.target.type === "checkbox" ? e.target.checked : e.target.value) : e; setF((x) => ({ ...x, [k]: v })); setErrs((x) => ({ ...x, [k]: "" })); };
  const field = (k, label, props = {}) => (
    <label className={errs[k] ? "invalid" : ""}>{tx(label)}<input value={f[k] || ""} onChange={set(k)} {...props} />{errs[k] && <small className="err">{tx(errs[k])}</small>}</label>
  );
  const fillFromKvk = (k) => { const v = (x) => String(x || "").trim(); setF((o) => ({ ...o, company_name: v(k.company_name) || o.company_name, kvk: v(k.registration_no) || o.kvk, street: v(k.street) || o.street, house_number: v(k.house_number) || o.house_number,
    postal_code: v(k.postal_code) || o.postal_code, city: v(k.city) || o.city, country: v(k.country) || o.country, phone: o.phone || v(k.phone), contact_email: o.contact_email || v(k.email), vat_id: o.vat_id || v(k.vat_no),
    frontend_url: o.frontend_url || v(k.website).replace(/^https?:\/\//i, "").replace(/\/+$/, ""), site_name: o.site_name || v(k.company_name) })); };
  // The Contact step: look for the company on the internet (its website: e-mail, phone, VAT number) and fill in what is found and still empty; else a message.
  const [web, setWeb] = useState({ busy: false, msg: null });
  async function searchWeb() {
    if (!f.company_name && !f.frontend_url) { setWeb({ busy: false, msg: { ok: false, text: tx("Vul eerst de bedrijfsnaam of het adres van de website in (stap Website).") } }); return; }
    setWeb({ busy: true, msg: null });
    try {
      const r = await api("/entities/kvk/online/", { method: "POST", body: { name: f.company_name, kvk: f.kvk, postal_code: f.postal_code, city: f.city, website: f.frontend_url } });
      const g = r?.fields || {}; const v = (x) => String(x || "").trim();
      const tel = v(g.phone); const mob = /^(\+31\s*\(?0?\)?\s*6|0031\s*6|06)/.test(tel.replace(/[\s-]/g, ""));
      const add = {};
      if (v(g.email) && !v(f.contact_email)) add.contact_email = v(g.email);
      if (tel && mob && !v(f.mobile)) add.mobile = tel;
      if (tel && !mob && !v(f.phone)) add.phone = tel;
      if (v(g.vat_no) && !v(f.vat_id)) add.vat_id = v(g.vat_no);
      if (v(r?.website) && !v(f.frontend_url)) add.frontend_url = v(r.website).replace(/^https?:\/\//i, "").replace(/\/+$/, "");
      if (!r?.found) setWeb({ busy: false, msg: { ok: false, text: tx("Er is op internet geen website van dit bedrijf gevonden. Vul de gegevens zelf in.") } });
      else if (!Object.keys(add).length) setWeb({ busy: false, msg: { ok: false, text: tx("Op {0} zijn geen nieuwe gegevens gevonden.", r.website) } });
      else { setF((o) => ({ ...o, ...add })); setErrs((x) => ({ ...x, ...Object.fromEntries(Object.keys(add).map((k) => [k, ""])) })); setWeb({ busy: false, msg: { ok: true, text: tx("Gegevens gevonden op {0} en ingevuld.", r.website) } }); }
    } catch (x) { setWeb({ busy: false, msg: { ok: false, text: errorText(x) } }); }
  }
  const isPrivate = f.customer_type === "private";
  const missing = (i) => steps[i][2].filter((k) => !(isPrivate && k === "company_name") && !String(f[k] || "").trim());
  const setType = (t) => { setF((x) => ({ ...x, customer_type: t, ...(t === "private" ? { company_name: "", kvk: "", vat_id: "" } : {}) })); setErrs((x) => ({ ...x, company_name: "" })); };  // a private person: the company data go
  // Next in the Website step: is there already an easy2edit at this address? Then its data come through the API: the installation, the hosting and the period (and empty basic fields).
  const [found, setFound] = useState(null);
  async function lookupSite(force = false) {
    const url = String(f.frontend_url || "").trim();
    if (!url || (!force && found?.url === url)) return found?.r || null;
    try {
      const r = await api(`/easy2edit/creator/lookup/?url=${encodeURIComponent(url)}`);
      if (!r?.found) { setFound({ url, r: null }); return null; }
      const fill = r.fill || {};
      setF((o) => { const n = { ...o }; Object.entries(fill).forEach(([k, v]) => { if (["preset", "hosting", "renew_months", "license_until"].includes(k) || !String(o[k] || "").trim()) n[k] = v; }); return n; });
      setFound({ url, r });
      return r;
    } catch { setFound({ url, r: null }); return null; }
  }
  // The button Read behind the address: is it an easy2edit website (Site manager, its API)? Then its data first. Then the website itself is read (name, company, KVK, VAT, address, e-mail, phone).
  const [read, setRead] = useState({ busy: false, msg: null });
  async function readSite() {
    const url = String(f.frontend_url || "").trim();
    if (!url) { setRead({ busy: false, msg: { ok: false, text: tx("Vul eerst het adres van de website in.") } }); return; }
    setRead({ busy: true, msg: null });
    const e2e = await lookupSite(true);
    let web = null, why = "";
    try { web = await api("/entities/kvk/web/", { method: "POST", body: { url } }); } catch (x) { why = errorText(x); }
    const g = web?.fields || {}; const v = (x) => String(x || "").trim();
    const title = v(web?.content?.title).split(/\s+[|\-–—]\s+/)[0];
    const map = { site_name: title, company_name: v(g.company_name) || v(g.legal_name), kvk: v(g.registration_no), vat_id: v(g.vat_no), street: v(g.street), house_number: v(g.house_number),
      postal_code: v(g.postal_code), city: v(g.city), country: v(g.country), contact_email: v(g.email), phone: v(g.phone) };
    const add = Object.fromEntries(Object.entries(map).filter(([k, x]) => x && !v(f[k]) && !(e2e?.fill || {})[k]));
    if (Object.keys(add).length) { setF((o) => ({ ...o, ...add })); setErrs((x) => ({ ...x, ...Object.fromEntries(Object.keys(add).map((k) => [k, ""])) })); }
    const n = Object.keys(add).length + Object.keys(e2e?.fill || {}).length;
    if (e2e) setRead({ busy: false, msg: { ok: true, text: tx("Dit is een easy2edit-website ({0}, build {1}): de gegevens zijn via de API opgehaald en ingevuld, ook de standaard installatie en de hosting.", e2e.site?.name || url, e2e.site?.build || "-") } });
    else if (web && n) setRead({ busy: false, msg: { ok: true, text: tx("De website is gelezen: {0} gegevens ingevuld.", n) } });
    else if (web) setRead({ busy: false, msg: { ok: false, text: tx("De website bestaat, maar er zijn geen nieuwe gegevens op gevonden.") } });
    else setRead({ busy: false, msg: { ok: false, text: why || tx("Deze website is niet bereikbaar.") } });
  }
  const [rq, setRq] = useState("");  // the search in the step Reseller
  const next = async () => {
    const m = missing(step); if (m.length) { setErrs(Object.fromEntries(m.map((k) => [k, "Dit veld is verplicht."]))); return; }
    if (steps[step][0] === "design") { const e = designError(f.design); if (e) { setErrs((x) => ({ ...x, design: e })); return; } }
    if (steps[step][0] === "site" && !customer) { setBusy(true); await lookupSite(); setBusy(false); }
    setStep((s) => Math.min(s + 1, steps.length - 1));
  };
  const foundBox = found?.r && found.url === String(f.frontend_url || "").trim() && (["site", "preset", "hosting"].includes(steps[step][0])) && (
    <div className="alert ok" style={{ marginBottom: ".8rem" }}>
      {tx("Op {0} staat al een easy2edit ({1}, build {2}). De standaard installatie, de hosting en de periode zijn via de API opgehaald en ingevuld.", found.r.site.url || found.url, found.r.site.name || "-", found.r.site.build || "-")}
      {!found.r.fill?.preset && !found.r.fill?.hosting && <> {tx("De website gaf zijn installatie en hosting niet door: kies ze zelf.")}</>}
      {found.r.warning && <><br /><small>{found.r.warning}</small></>}
    </div>
  );
  const resend = async (action) => {  // the creator, in a quote: the quote or the login to the customer again (what is saved)
    setBusy(true); setMsg(null);
    try { const r = await api(`/easy2edit/creator/${quoteId}/`, { method: "POST", body: { action } }); setMsg({ ok: true, text: action === "login" ? tx("De login is gemaild naar {0}.", r.mailed) : tx("De offerte is gemaild naar {0}.", r.mailed) }); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setBusy(false);
  };
  const make = async () => {
    setBusy(true); setMsg(null);
    try {
      const r = await api("/easy2edit/creator/", { method: "POST", body: { ...f, reseller_id: conf?.may_choose_reseller ? f.reseller_id : "" } });
      setDone(r); load();
      if (r.mail_error) setMsg({ ok: false, text: tx("De order is gemaakt, maar de e-mail kon niet worden verstuurd: {0}", r.mail_error) });
    } catch (e) {
      const er = e?.data?.errors || {};
      setErrs(er); setMsg({ ok: false, text: errorText(e) });
      const first = steps.findIndex(([, , keys]) => keys.some((k) => er[k]));
      if (first >= 0) setStep(first);
    } finally { setBusy(false); }
  };
  const quoteErr = (e) => {
    const er = e?.data?.errors || {};
    setErrs(er); setMsg({ ok: false, text: errorText(e) });
    const first = steps.findIndex(([, , keys]) => keys.some((k) => er[k]));
    if (first >= 0) setStep(first);
  };
  const saveQuote = async () => {
    setBusy(true); setMsg(null);
    try { await api(`/easy2edit/creator/quote/${quoteId}/`, { method: "PUT", body: f }); setMsg({ ok: true, text: tx("De wijzigingen zijn opgeslagen.") }); }
    catch (e) { quoteErr(e); } finally { setBusy(false); }
  };
  const acceptQuote = async () => {
    if (!(await confirmDialog(tx("Akkoord geven op deze offerte? Je krijgt daarna de installatiecode en de licentiesleutel per e-mail."), { okLabel: tx("Akkoord geven") }))) return;
    setBusy(true); setMsg(null);
    try { const r = await api(`/easy2edit/creator/quote/${quoteId}/`, { method: "POST", body: { action: "accept", data: f } }); onAccepted?.(r); }
    catch (e) { quoteErr(e); } finally { setBusy(false); }
  };
  const again = () => { setDone(null); setStep(0); setF({ ...EMPTY, design: { ...EMPTY.design, files: [], sites: [] }, license_until: oneYear(), preset: conf?.presets?.[0]?.key || "", hosting: conf?.hosting?.[0]?.key || "", reseller_id: conf?.reseller_default || "" }); setErrs({}); setMsg(null); };
  const copy = (t) => navigator.clipboard?.writeText(t);
  const [acting, setActing] = useState(false);
  const orderAct = async (o, how, extra = {}) => {
    setMsg(null);
    if (how === "pdf") { try { await downloadFile(`/easy2edit/creator/${o.id}/pdf/?lang=${getLanguage()}`, orderPdfName(o.code, o.company_name, o.frontend_url)); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } return true; }
    if (how === "renew" && !(await confirmDialog(tx("Een nieuwe installatiecode en licentiesleutel maken voor {0}? De oude werken dan niet meer. De nieuwe worden gemaild naar {1}.", o.site_name, o.contact_email), { okLabel: tx("Vernieuwen en mailen") }))) return false;
    if (how === "accept" && !(await confirmDialog(tx("De offerte van {0} omzetten naar een order? Er wordt een installatiecode en een licentiesleutel gemaakt en gemaild naar {1}.", o.site_name, o.contact_email), { okLabel: tx("Omzetten naar order") }))) return false;
    if (how === "cancel" && !(await confirmDialog(tx("De order van {0} intrekken? De code werkt dan niet meer.", o.site_name), { okLabel: tx("Intrekken"), danger: true }))) return false;
    let people = null;
    if (how === "remove") {
      if (!(await confirmDialog(tx("De order van {0} verwijderen? De code en de sleutel werken dan niet meer. Alle bestanden van de order (berichten en designs) en de facturen die nog niet betaald zijn worden ook verwijderd.", o.site_name), { okLabel: tx("Verwijderen"), danger: true }))) return false;
      people = await confirmDialog(tx("Ook de gebruiker ({0}) en het bedrijf ({1}) verwijderen? Kies Nee om ze te bewaren: de gebruiker wordt dan op inactief gezet en kan niet meer inloggen.", o.contact_email, o.company_name), { okLabel: tx("Ja, verwijderen"), cancelLabel: tx("Nee, op inactief"), danger: true });
    }
    setActing(true);
    try {
      if (how === "remove") {
        const r = await api(`/easy2edit/creator/${o.id}/?people=${people ? 1 : 0}`, { method: "DELETE" });
        const who = { deleted: tx("verwijderd"), inactive: tx("op inactief gezet"), kept: tx("bewaard (ook in gebruik bij iets anders)") };
        setMsg({ ok: true, text: tx("De order is verwijderd. Gebruiker: {0}. Bedrijf: {1}.", who[r.person] || "-", who[r.entity] || "-") + " " + tx("Opgeruimd: {0} bestanden, {1} facturen.", r.files || 0, r.invoices || 0) + (r.invoices_kept ? " " + tx("{0} betaalde facturen zijn bewaard voor de boekhouding.", r.invoices_kept) : "") });
      } else {
        const body = how === "update" || how === "mail_update" ? { action: how, ...extra } : { action: how, mail_to: o.contact_email };
        const r = await api(`/easy2edit/creator/${o.id}/`, { method: "POST", body });
        setMsg({ ok: true, text: how === "mail_update" ? tx("De update is gemaild naar {0}.", r.mailed) : how === "login" ? tx("De login is gemaild naar {0}.", r.mailed) : how === "accept" ? tx("De offerte is omgezet naar een order: code {0} is gemaild naar {1}.", r.code, r.mailed) : how === "mail" && o.status === "quote" ? tx("De offerte is gemaild naar {0}.", r.mailed) : how === "update" ? tx("De status is bijgewerkt.") : how === "cancel" ? tx("De order is ingetrokken.") : how === "renew" ? tx("Nieuwe code {0} gemaild naar {1}.", r.code, r.mailed) : tx("De code is gemaild naar {0}.", r.mailed) });
      }
      load();
      return true;
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); load(); return false; } finally { setActing(false); }
  };
  if (!conf) return <div className="card">{msg ? <div className="alert">{msg.text}</div> : tx("Laden…")}</div>;
  const presetName = (k) => conf.presets.find((p) => p.key === k)?.name || k;
  const hostName = (k) => conf.hosting.find((h) => h.key === k)?.label || k;
  const resellerName = conf.may_choose_reseller ? (conf.resellers || []).find((r) => String(r.id) === String(f.reseller_id))?.name : conf.reseller?.name;
  const period = (m) => (Number(m) === 1 ? tx("Per maand") : Number(m) === 3 ? tx("Per kwartaal") : tx("Per jaar"));
  if (view) return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ margin: 0 }}>{tx("Order van de klant")}</h1>
        <button type="button" className="btn" onClick={() => { setView(null); load(); }}>{tx("Terug naar de orders")}</button>
      </div>
      {msg && <div className={msg.ok ? "alert ok" : "alert"}>{msg.text}</div>}
      <OrderView key={view.id} o={view} staff busy={acting}
        onInvoice={async ({ mode, files, text, own }) => { try { await api(`/easy2edit/creator/${view.id}/`, { method: "POST", body: { action: "invoice", mode, files, text, own: !!own } }); await openOrder(view.id); setMsg({ ok: true, text: mode === "later" ? tx("Genoteerd: de klant wordt later gefactureerd.") : own ? tx("Genoteerd: de factuur komt uit de eigen administratie van de reseller.") : tx("De factuur is verstuurd naar {0}.", view.contact_email) }); return true; } catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; } }}
        onDesign={async ({ how, fid, quiet }) => {  // the design picture: the newest file of the messages, or a picture of the live website (that takes a while)
          if (how === "screenshot") setMsg({ ok: true, text: tx("Een schermafbeelding van de live website wordt gemaakt…") });
          try { await api(`/easy2edit/creator/${view.id}/`, { method: "POST", body: { action: "design", how, fid } }); await openOrder(view.id); setMsg({ ok: true, text: how === "screenshot" ? tx("De schermafbeelding van de live website staat nu bij Design.") : tx("Het designbeeld is bijgewerkt.") }); return true; }
          catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; }
        }}
        onComplete={async () => { try { await api(`/easy2edit/creator/${view.id}/`, { method: "POST", body: { action: "complete" } }); await openOrder(view.id); setMsg({ ok: true, text: tx("Het project is afgerond.") }); return true; } catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; } }}
        onTask={async (stage, key, change) => { try { await api(`/easy2edit/creator/${view.id}/`, { method: "POST", body: { action: "task", stage, key, ...change } }); await openOrder(view.id); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } }}
        onPoll={() => { const id = view.id; api(`/easy2edit/creator/${id}/?lang=${getLanguage()}`).then((r) => setView((v) => (v && v.id === id ? r : v))).catch(() => {}); }}
        onUpdate={async (up) => { const done = await orderAct(view, "update", up); if (done) await openOrder(view.id); return done; }}
        onMailUpdate={async (id) => { const done = await orderAct(view, "mail_update", { update: id }); if (done) await openOrder(view.id); return done; }}
        actions={<>
          <button type="button" className="btn" onClick={() => orderAct(view, "pdf")}>{tx("PDF om te printen")}</button>
          <button type="button" className="btn" disabled={acting} onClick={() => orderAct(view, "login")}>{tx("Login mailen")}</button>
          {view.status === "open" && <button type="button" className="btn" disabled={acting} onClick={() => orderAct(view, "mail")}>{tx("Opnieuw mailen")}</button>}
        </>} />
    </div>
  );
  if (editQuote) return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ margin: 0 }}>{tx("Offerte aanpassen")}</h1>
        <button type="button" className="btn" onClick={() => { setEditQuote(null); load(); }}>{tx("Terug naar de offertes")}</button>
      </div>
      <Creator quoteId={editQuote} onAccepted={(r) => { setEditQuote(null); setTab("projects"); setFilter({ ...EMPTY_FILTER, status: "open" }); load(); setMsg({ ok: true, text: r.mailed ? tx("De offerte is akkoord gegeven: code {0} is gemaild naar {1}.", r.order.code, r.mailed) : tx("De offerte is akkoord gegeven: code {0}.", r.order.code) }); }} />
    </div>
  );
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      {!customer && <div>
        <h1 style={{ marginBottom: ".2rem" }}>{tx("easy2edit implementaties")} <InfoTip text="Maak een nieuwe easy2edit-website zoals bij de onboarding, maar zonder betaling. Je krijgt een installatiecode (000-000) en een licentiesleutel: daarmee installeert de klant de website. De klant, de gebruiker en de koppeling met de reseller worden meteen gemaakt." /></h1>
      </div>}
      {!customer && <Tabs className="tabs-one-row" value={tab} onChange={setTab} tabs={[["projects", `${tx("Projecten")} (${countStatus(conf.orders, "active")})`], ["new", tx("Nieuwe order")]]} />}
      {msg && <div className={msg.ok ? "alert ok" : "alert"}>{msg.text}</div>}

      {tab === "new" && done && (
        <section className="card" style={{ display: "grid", gap: "1rem", justifyItems: "start" }}>
          <h2 style={{ margin: 0 }}>{done.order.kind === "quote" ? tx("De offerte is gemaakt") : tx("De order is gemaakt")}</h2>
          {done.order.kind === "quote" ? (
            <div className="pgs-card" style={{ display: "grid", gap: ".5rem", padding: "1.2rem 1.4rem", width: "100%", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
              <strong>{done.order.site_name} · {done.order.company_name}</strong>
              <small className="muted">{tx("De klant ziet de offerte op zijn dashboard en kan hem daar aanpassen of akkoord geven. Na het akkoord krijgt hij de installatiecode en de licentiesleutel.")}</small>
              {done.mailed && <small>{tx("Gemaild naar {0}.", done.mailed)}</small>}
            </div>
          ) : (
          <div className="pgs-card" style={{ display: "grid", gap: ".8rem", padding: "1.2rem 1.4rem", width: "100%", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
            <div><small className="muted">{tx("Installatiecode")}</small>
              <div style={{ display: "flex", alignItems: "center", gap: ".8rem" }}><strong style={{ fontFamily: "ui-monospace, monospace", fontSize: "2.2rem", letterSpacing: ".12em", whiteSpace: "nowrap" }}>{done.order.code}</strong><button type="button" className="btn sm" onClick={() => copy(done.order.code)}>{tx("Kopiëren")}</button></div></div>
            <div><small className="muted">{tx("Licentiesleutel")}</small>
              <div style={{ display: "flex", alignItems: "center", gap: ".8rem" }}><strong style={{ fontFamily: "ui-monospace, monospace", fontSize: "1.3rem", letterSpacing: ".06em", whiteSpace: "nowrap" }}>{done.order.licence}</strong><button type="button" className="btn sm" onClick={() => copy(done.order.licence)}>{tx("Kopiëren")}</button></div></div>
            <small className="muted">{tx("Geldig tot {0}. De klant vult de licentiesleutel en de installatiecode in bij de eerste stap van de installatie.", done.order.expires_at)}</small>
            {done.mailed && <small>{tx("Gemaild naar {0}.", done.mailed)}</small>}
          </div>
          )}
          <div className="row" style={{ gap: ".5rem" }}><button type="button" className="btn" onClick={() => orderAct(done.order, "pdf")}>{tx("PDF om te printen")}</button><button type="button" className="btn primary" onClick={again}>{tx("Nog een order maken")}</button><button type="button" className="btn" onClick={() => { setTab("projects"); setFilter({ ...EMPTY_FILTER, status: done.order.kind === "quote" ? "quote" : "active" }); }}>{done.order.kind === "quote" ? tx("Naar de offertes") : tx("Naar de orders")}</button></div>
        </section>
      )}

      {tab === "new" && !done && (
        <section className="card" style={{ display: "grid", gap: "1rem" }}>
          <ol className="wz-steps">{steps.map(([k, l], i) => <li key={k} className={step === i ? "on" : step > i ? "done" : ""}><button type="button" disabled={!customer && i > step} onClick={() => setStep(i)}><span className="wz-n">{step > i ? "✓" : i + 1}</span><span>{tx(l)}</span></button></li>)}</ol>
          {steps[step][0] === "site" && <>
            <div role="radiogroup" aria-label={tx("Soort klant")} className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
              {[["company", "Bedrijf", "Een bedrijf of organisatie, met bedrijfsnaam en KVK-nummer.", IconBriefcase], ["private", "Privépersoon", "Een particulier: geen bedrijfsgegevens.", IconUser]].map(([k, l, desc, I]) => (
                <button type="button" role="radio" aria-checked={f.customer_type === k} key={k} className={`preset opt${f.customer_type === k ? " active" : ""}`} onClick={() => setType(k)} style={{ display: "grid", gap: ".4rem", textAlign: "left", padding: ".9rem" }}>
                  <span style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><I /><strong>{tx(l)}</strong></span>
                  <small className="muted">{tx(desc)}</small>
                </button>
              ))}
            </div>
            {!customer && !isPrivate && <div className="pgs-card" style={{ display: "flex", alignItems: "center", gap: ".8rem", flexWrap: "wrap" }}>
              <KvkSearch canEdit asButton noPersons initial={f.company_name} onFill={fillFromKvk} />
              <small className="muted" style={{ flex: "1 1 240px" }}>{tx("Zoek het bedrijf in het Handelsregister (KVK): de naam, het KVK-nummer en het adres worden ingevuld.")}</small>
            </div>}
            <div className="form-grid">
              {field("site_name", "Naam van de website")}
              {!isPrivate && field("company_name", "Bedrijfsnaam")}
              <label className={errs.frontend_url ? "invalid" : ""}>{tx("Adres van de website")}
                <span style={{ display: "flex", gap: ".5rem" }}>
                  <input value={f.frontend_url || ""} onChange={set("frontend_url")} placeholder="www.voorbeeld.nl" style={{ flex: 1, minWidth: 0 }} />
                  {!customer && <button type="button" className="btn primary" disabled={read.busy} onClick={readSite} title={tx("Lees de website en vul de naam en de gegevens in; bij een easy2edit-website via de API")} style={{ display: "inline-flex", alignItems: "center", gap: ".35rem" }}><IconSearch width={14} height={14} /> {read.busy ? tx("Lezen…") : tx("Lezen")}</button>}
                </span>
                {errs.frontend_url && <small className="err">{tx(errs.frontend_url)}</small>}
                {read.msg && <small className={read.msg.ok ? "" : "err"} style={read.msg.ok ? { color: "var(--ok, #1a7f37)" } : undefined}>{read.msg.text}</small>}
              </label>
              {!isPrivate && field("kvk", "KVK-nummer")}
              {!isPrivate && field("vat_id", "Btw-nummer")}
            </div>
          </>}
          {steps[step][0] === "address" && <div className="form-grid">{field("street", "Straat")}{field("house_number", "Huisnummer")}{field("postal_code", "Postcode")}{field("city", "Plaats")}{field("country", "Land")}</div>}
          {steps[step][0] === "contact" && <>
            {!customer && <div style={{ display: "flex", alignItems: "center", gap: ".7rem", flexWrap: "wrap", marginBottom: ".8rem" }}>
              <button type="button" className="btn primary" disabled={web.busy} onClick={searchWeb} style={{ display: "inline-flex", alignItems: "center", gap: ".4rem" }}><IconSearch width={14} height={14} /> {web.busy ? tx("Zoeken…") : tx("Zoek gegevens op internet")}</button>
              <small className="muted">{tx("Zoekt de website van het bedrijf en vult het e-mailadres en de telefoonnummers in als die gevonden worden.")}</small>
            </div>}
            {web.msg && <div className={`alert${web.msg.ok ? " ok" : ""}`} style={{ marginBottom: ".8rem" }}>{web.msg.text}</div>}
            <div className="form-grid">
              {field("contact_first_name", "Voornaam")}{field("contact_last_name", "Achternaam")}{field("contact_email", "E-mailadres", { type: "email" })}
              <label className={errs.mobile ? "invalid" : ""}>{tx("Mobiel nummer")}<PhoneInput country={f.country} value={f.mobile || ""} onChange={set("mobile")} />{errs.mobile && <small className="err">{tx(errs.mobile)}</small>}</label>
              <label>{tx("Telefoonnummer")}<PhoneInput country={f.country} value={f.phone || ""} onChange={set("phone")} /></label>
            </div>
          </>}
          {steps[step][0] === "preset" && foundBox}
          {steps[step][0] === "preset" && (
            <div className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
              {conf.presets.map((p) => (
                <button type="button" key={p.key} className={`preset opt${f.preset === p.key ? " active" : ""}`} onClick={() => set("preset")(p.key)} style={{ display: "grid", gap: ".4rem", textAlign: "left", padding: ".9rem" }}>
                  <span style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><PresetIcon name={p.icon} size={22} /><strong>{tx(p.name)}</strong></span>
                  <small className="muted">{tx(p.desc)}</small>
                </button>
              ))}
            </div>
          )}
          {steps[step][0] === "design" && <DesignStep conf={conf} rateDefault={(conf.may_choose_reseller ? (conf.resellers || []).find((r) => String(r.id) === String(f.reseller_id || conf.reseller_default || "")) : conf.reseller)?.hourly_rate || ""} d={f.design} err={errs.design} onChange={(d) => { setF((x) => ({ ...x, design: d })); setErrs((x) => ({ ...x, design: "" })); }} />}
          {steps[step][0] === "hosting" && <>{foundBox}
            <div className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
              {conf.hosting.map((h) => (
                <button type="button" key={h.key} className={`preset opt${f.hosting === h.key ? " active" : ""}`} onClick={() => set("hosting")(h.key)} style={{ display: "grid", gap: ".3rem", textAlign: "left", padding: ".9rem" }}>
                  <strong>{tx(h.label)}</strong>{h.desc && <small className="muted">{tx(h.desc)}</small>}{h.price && <small>€ {h.price} {tx("per maand, ex btw")}</small>}
                </button>
              ))}
            </div>
            <div className="form-grid">
              <label>{tx("Betalen")}<select value={f.renew_months} onChange={(e) => set("renew_months")(Number(e.target.value))}>{conf.periods.map((m) => <option key={m} value={m}>{period(m)}</option>)}</select></label>
              <label className={errs.license_until ? "invalid" : ""}>{tx("Licentie geldig tot")}<input type="date" value={f.license_until} onChange={set("license_until")} />{errs.license_until && <small className="err">{tx(errs.license_until)}</small>}</label>
            </div>
          </>}
          {steps[step][0] === "reseller" && (conf.may_choose_reseller ? (
            <div style={{ display: "grid", gap: "1.1rem", paddingTop: ".4rem" }}>
              <div style={{ display: "flex", gap: ".8rem 1.2rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
                <strong style={{ flex: "0 1 auto" }}>{tx("Reseller van deze website")}<InfoTip text="Kies wie deze website verkoopt. Kies je niets, dan wordt de standaard reseller genomen." /></strong>
                <input className="e2e-input" type="search" style={{ flex: "0 1 260px", width: 260, maxWidth: "100%" }} value={rq} onChange={(e) => setRq(e.target.value)} placeholder={tx("Zoek een reseller")} aria-label={tx("Zoek een reseller")} />
              </div>
              {(() => {
                const q = rq.trim().toLowerCase();
                const list = (conf.resellers || []).filter((r) => !q || `${r.name} ${r.city} ${r.website}`.toLowerCase().includes(q));
                const picked = String(f.reseller_id || conf.reseller_default || "");
                if (!list.length) return <p className="muted">{tx("Geen resellers gevonden.")}</p>;
                return (
                  <div role="radiogroup" aria-label={tx("Reseller van deze website")} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: "1rem" }}>
                    {list.map((r) => <ResellerTile key={r.id} r={r} on={picked === String(r.id)} isDefault={r.id === conf.reseller_default} onPick={() => setF((x) => ({ ...x, reseller_id: r.id }))} />)}
                  </div>
                );
              })()}
              {errs.reseller_id && <small className="err">{tx(errs.reseller_id)}</small>}
            </div>
          ) : (
            <div style={{ display: "grid", gap: ".9rem", paddingTop: ".4rem" }}>
              <strong>{tx("Reseller van deze website")}<InfoTip text="Als reseller maak je een website altijd voor je eigen reseller." /></strong>
              {conf.reseller ? <div style={{ maxWidth: 340 }}><ResellerTile r={conf.reseller} on fixed /></div> : <p className="muted">{tx("Deze website komt bij de standaard reseller.")}</p>}
            </div>
          ))}
          {steps[step][0] === "overview" && (
            <div style={{ display: "grid", gap: ".8rem" }}>
              {!customer && (
                <label className="check sec-toggle" style={{ alignItems: "center", padding: ".8rem 1rem", borderRadius: 12, background: "color-mix(in srgb, var(--blue) 6%, var(--card))" }}>
                  <span className="switch"><input type="checkbox" checked={f.kind === "quote"} onChange={(e) => setF((x) => ({ ...x, kind: e.target.checked ? "quote" : "order" }))} /><span /></span>
                  <span style={{ display: "grid", gap: ".15rem" }}><strong>{f.kind === "quote" ? tx("Offerte") : tx("Order")}<InfoTip text="Zet aan voor een offerte: er wordt nog geen installatiecode en licentiesleutel gemaakt. De klant ziet de offerte op zijn dashboard en kan hem daar aanpassen of akkoord geven; na het akkoord wordt het een order met een code en een sleutel." /></strong>
                    <small className="muted">{f.kind === "quote" ? tx("Nog geen code en sleutel: de klant geeft akkoord op zijn dashboard.") : tx("Met installatiecode en licentiesleutel.")}</small></span>
                </label>
              )}
              {f.kind === "quote" || customer ? (
                <div className="pgs-card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".8rem 2rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
                  <div><small className="muted">{tx("Soort")}</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{tx("Offerte")}</div></div>
                  <small className="muted" style={{ flex: "1 1 240px" }}>{customer ? tx("Pas de offerte aan waar nodig en geef akkoord. Daarna krijg je de installatiecode en de licentiesleutel per e-mail.") : tx("Er wordt nog geen installatiecode en licentiesleutel gemaakt. Die komen pas als de klant akkoord geeft. De prijzen en de PDF zijn zichtbaar zodra de offerte is gemaakt.")}</small>
                  {customer && conf?.staff && <>
                    <button type="button" className="btn" disabled={busy} onClick={() => resend("mail")}>{tx("Offerte opnieuw mailen")}</button>
                    <button type="button" className="btn" disabled={busy} title={tx("Mail de klant opnieuw zijn login (met een link om een wachtwoord te kiezen als hij er nog geen heeft). Heeft hij nog geen account, dan wordt het nu gemaakt.")} onClick={() => resend("login")}>{tx("Login mailen")}</button>
                  </>}
                  {customer && <button type="button" className="btn" onClick={() => downloadFile(`/easy2edit/creator/${quoteId}/pdf/?lang=${getLanguage()}`, orderPdfName("", f.company_name, f.frontend_url)).catch((e) => setMsg({ ok: false, text: errorText(e) }))}>{tx("PDF om te printen")}</button>}
                </div>
              ) : (
                <div className="pgs-card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".8rem 2rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
                  <div><small className="muted">{tx("Soort")}</small><div style={{ fontSize: "1.4rem", fontWeight: 700 }}>{tx("Order")}</div></div>
                  <small className="muted" style={{ flex: "1 1 240px" }}>{tx("De installatiecode, de licentiesleutel en de prijzen worden zichtbaar zodra je de order maakt. Daarna kun je ook de PDF printen.")}</small>
                </div>
              )}
              <div className="pgs-card" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: ".6rem 1.2rem" }}>
                {[["Website", `${f.site_name} · ${f.frontend_url}`], isPrivate ? ["Klant", tx("Privépersoon")] : ["Bedrijf", `${f.company_name}${f.kvk ? ` · KVK ${f.kvk}` : ""}`], ["Adres", `${f.street} ${f.house_number}, ${f.postal_code} ${f.city}, ${f.country}`],
                  ["Contactpersoon", `${f.contact_first_name} ${f.contact_last_name} · ${f.contact_email}`], ["Standaard installatie", presetName(f.preset)], ["Design", designText(f.design, conf, customer)], ["Hosting", hostName(f.hosting)],
                  ["Betalen", period(f.renew_months)], ["Licentie geldig tot", f.license_until], ["Reseller", resellerName || tx("De standaard reseller")]].map(([l, v]) => (
                  <div key={l}><small className="muted">{tx(l)}</small><div>{v}</div></div>
                ))}
              </div>
              {!customer && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "1rem 1.6rem", alignItems: "start" }}>
                <label style={{ display: "grid", gap: ".35rem" }}>{tx("Notitie (intern)")}<textarea rows={4} value={f.note} onChange={set("note")} style={{ minHeight: "7rem" }} /></label>
                <div style={{ display: "grid", gap: ".9rem", alignContent: "start", paddingTop: "1.4rem" }}>
                <label className="check sec-toggle" style={{ alignItems: "flex-start" }}>
                  <span className="switch"><input type="checkbox" checked={f.make_account !== false} onChange={set("make_account")} /><span /></span>
                  <span style={{ display: "grid", gap: ".2rem" }}><strong>{tx("Account voor de klant aanmaken")}<InfoTip text="Aan: de klant wordt een gebruiker met een eigen login (en bij een bedrijf wordt ook het bedrijf aangemaakt). Hij krijgt een e-mail met een link om zijn wachtwoord te kiezen en ziet zijn offerte of order op zijn dashboard. Uit: er wordt geen gebruiker en geen bedrijf gemaakt." /></strong>
                    <small className="muted">{f.make_account !== false ? (isPrivate ? tx("{0} krijgt een login om de eigen offerte of order te bekijken.", f.contact_email || "…") : tx("{0} krijgt een login; het bedrijf {1} wordt aangemaakt als het nog niet bestaat.", f.contact_email || "…", f.company_name || "…")) : tx("Geen gebruiker en geen bedrijf: de klant ziet de offerte of order niet op een dashboard.")}</small></span>
                </label>
                <label className="check sec-toggle" style={{ alignItems: "flex-start" }}>
                  <span className="switch"><input type="checkbox" checked={!!f.send_mail} onChange={set("send_mail")} /><span /></span>
                  {f.kind === "quote"
                    ? <span style={{ display: "grid", gap: ".2rem" }}><strong>{tx("De offerte mailen naar de klant")}</strong><small className="muted">{f.make_account !== false ? tx("{0} krijgt een e-mail en ziet de offerte op zijn dashboard.", f.contact_email || "…") : tx("{0} krijgt de offerte per e-mail.", f.contact_email || "…")}</small></span>
                    : <span style={{ display: "grid", gap: ".2rem" }}><strong>{tx("De code mailen naar de klant")}</strong><small className="muted">{tx("De licentiesleutel en de installatiecode gaan naar {0}.", f.contact_email || "…")}</small></span>}
                </label>
                </div>
              </div>}
              <small className="muted">{tx("Er wordt niets betaald: de klant hoeft bij de installatie niet te betalen. De code is {0} dagen geldig.", conf.days_valid)}</small>
            </div>
          )}
          <div className="row" style={{ gap: ".5rem" }}>
            {step > 0 && <button type="button" className="btn" onClick={() => setStep(step - 1)}>{tx("Terug")}</button>}
            {step < steps.length - 1 ? <button type="button" className="btn primary" disabled={busy} onClick={next}>{busy && steps[step][0] === "site" ? tx("Zoeken…") : tx("Volgende")}</button>
              : customer ? <>
                <button type="button" className="btn" disabled={busy} onClick={saveQuote}>{tx("Wijzigingen opslaan")}</button>
                <button type="button" className="btn primary" disabled={busy} onClick={acceptQuote}>{busy ? tx("Bezig…") : tx("Akkoord geven")}</button>
              </> : <button type="button" className="btn primary" disabled={busy} onClick={make}>{busy ? tx("Bezig…") : f.kind === "quote" ? tx("Offerte maken") : tx("Order maken")}</button>}
          </div>
        </section>
      )}

      {tab === "projects" && (() => {
        const stages = [];
        conf.orders.forEach((o) => (o.stages || []).forEach((x) => { if (!stages.some((y) => y.key === x.key)) stages.push(x); }));
        const list = filterProjects(conf.orders, filter, conf.me || "");
        return (
        <section className="card" style={{ display: "grid", gap: ".6rem" }}>
          <ProjectFilters f={filter} onChange={setFilter} orders={conf.orders} people={conf.people || []} stages={stages} />
          <small className="muted">{tx("{0} van {1} projecten", list.length, conf.orders.length)}</small>
          {!list.length && <p className="muted">{conf.orders.length ? tx("Geen projecten met deze filters.") : tx("Nog geen projecten. Maak er een met Nieuwe order.")}</p>}
          {list.map((o) => <OrderCard key={`${o.id}-${o.code}-${o.updates?.length || 0}-${(o.team || []).join()}`} o={o} act={orderAct} busy={acting} people={conf.people || []} onTeam={() => setTeamOf(o)} onEdit={() => setEditQuote(o.id)} onOpen={() => openOrder(o.id)} />)}
          {teamOf && <TeamDialog o={teamOf} people={conf.people || []} busy={acting} onClose={() => setTeamOf(null)} onSave={async (team) => {
            try { await api(`/easy2edit/creator/${teamOf.id}/`, { method: "POST", body: { action: "team", team } }); await load(); setMsg({ ok: true, text: tx("De gekoppelde mensen zijn opgeslagen.") }); return true; }
            catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; }
          }} />}
        </section>
        );
      })()}
    </div>
  );
}

// a reseller as a tile in the step Reseller: logo (or its first letter), name, place and website; the chosen one is marked in the theme colour
function ResellerTile({ r, on, fixed = false, isDefault = false, onPick }) {
  const [bad, setBad] = useState(false);  // the logo does not load: the first letter
  const host = String(r.website || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
  return (
    <button type="button" role="radio" aria-checked={!!on} disabled={fixed} onClick={onPick}
      style={{ display: "flex", gap: ".75rem", alignItems: "center", textAlign: "left", padding: ".95rem 1rem", borderRadius: 12, cursor: fixed ? "default" : "pointer", font: "inherit", color: "inherit", width: "100%",
        border: `${on ? 2 : 1}px solid ${on ? "var(--blue)" : "var(--line, rgba(0,0,0,.12))"}`, background: on ? "color-mix(in srgb, var(--blue) 8%, var(--card, #fff))" : "var(--card, #fff)" }}>
      <span style={{ width: 46, height: 46, flex: "0 0 46px", borderRadius: 10, display: "grid", placeItems: "center", overflow: "hidden", background: "color-mix(in srgb, var(--blue) 10%, transparent)", color: "var(--blue)", fontWeight: 700, fontSize: "1.2rem" }}>
        {r.logo && !bad ? <img src={mediaUrl(r.logo)} alt="" onError={() => setBad(true)} style={{ width: "100%", height: "100%", objectFit: "contain" }} /> : (r.name || "?").slice(0, 1).toUpperCase()}
      </span>
      <span style={{ minWidth: 0, display: "flex", flexDirection: "column", gap: ".15rem" }}>
        <strong style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", color: on ? "var(--blue)" : "inherit" }}>{r.name}</strong>
        <small className="muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{[r.city, host].filter(Boolean).join(" · ") || "–"}</small>
        {isDefault && <span className="e2e-badge" style={{ alignSelf: "flex-start", background: "var(--blue)", color: "#fff", borderColor: "var(--blue)", fontSize: ".7rem" }}>{tx("Standaard")}</span>}
      </span>
    </button>
  );
}

// ── the step Design: custom made (hours), a web template, a proposal of the customer (pictures or PDFs), or no choice yet ──
const DESIGN = [
  ["custom", "Op maat gemaakt", "Een eigen ontwerp, gemaakt in een aantal uren.", "edit"],
  ["template", "Keuze template", "Kies een van de templates uit de bibliotheek.", "grid"],
  ["proposal", "Voorstel design", "De klant heeft een voorstel: upload afbeeldingen of PDF's.", "image"],
  ["later", "Geen keuze, later", "Het design wordt later gekozen.", "history"],
];
const SITES_MAX = 5;  // websites the customer likes (custom made)
// the web addresses in a text (pasted or dropped): https://..., www.... or a bare domain
const urlsIn = (text) => {
  const t = String(text || "");
  const found = t.match(/(https?:\/\/[^\s<>"']+|www\.[^\s<>"']+)/gi) || [];
  if (!found.length && /^\s*([a-z0-9-]+\.)+[a-z]{2,}(\/\S*)?\s*$/i.test(t)) found.push(t.trim());
  return found.map((u) => u.replace(/[.,;)\]]+$/, ""));
};
const DESIGN_ICON = { edit: IconEdit, grid: IconGrid, image: IconImage, history: IconHistory };

function designError(d) {
  if (!d || d.mode === "later") return "";
  if (d.mode === "custom" && !(Number(String(d.hours || "").replace(",", ".")) > 0)) return "Geef het aantal uren voor het ontwerp op maat.";
  if (d.mode === "template" && !d.template) return "Kies een template.";
  if (d.mode === "proposal" && !(d.files || []).length) return "Voeg een afbeelding of PDF van het voorstel toe.";
  return "";
}

function designText(d, conf, price = true) {
  if (!d || d.mode === "later") return tx("Nog geen keuze (later)");
  if (d.mode === "custom") {
    const h = Number(String(d.hours || 0).replace(",", ".")), r = String(d.rate ?? "") === "" ? null : Number(String(d.rate).replace(",", "."));
    const base = tx("Op maat gemaakt, {0} uur", String(h).replace(".", ","));
    return !price || r === null || Number.isNaN(r) ? base : `${base} × € ${r.toFixed(2).replace(".", ",")} = € ${(h * r).toFixed(2).replace(".", ",")} ${tx("(ex btw)")}`;
  }
  if (d.mode === "template") return `${tx("Template")}: ${(conf.templates || []).find((t) => t.key === d.template)?.name || d.template}`;
  return tx("Voorstel design ({0} bestanden)", (d.files || []).length);
}

function DesignStep({ conf, d, err, onChange, rateDefault = "" }) {
  const [busy, setBusy] = useState(false);
  const [upErr, setUpErr] = useState("");
  const [tq, setTq] = useState("");
  const addRef = useRef(null);
  const repRef = useRef(null);
  const [replacing, setReplacing] = useState(-1);
  const [over, setOver] = useState(false);  // a file is dragged over the drop zone
  const put = (k) => (v) => onChange({ ...d, [k]: v });
  const max = conf.design_max_files || 10;
  const upload = async (file) => {
    const form = new FormData(); form.append("file", file);
    const r = await apiUpload("/easy2edit/creator/design/", form);
    return { ...r, url: URL.createObjectURL(file) };  // url: only to show it here (the server keeps the file)
  };
  const add = async (list) => {
    setUpErr(""); setBusy(true);
    const files = [...(d.files || [])];
    try { for (const file of Array.from(list || []).slice(0, Math.max(0, max - files.length))) files.push(await upload(file)); }
    catch (e) { setUpErr(errorText(e)); }
    onChange({ ...d, files }); setBusy(false);
  };
  const replace = async (file) => {
    if (!file || replacing < 0) return;
    setUpErr(""); setBusy(true);
    try { const r = await upload(file); onChange({ ...d, files: (d.files || []).map((x, i) => (i === replacing ? r : x)) }); }
    catch (e) { setUpErr(errorText(e)); }
    setBusy(false); setReplacing(-1);
  };
  const remove = (i) => onChange({ ...d, files: (d.files || []).filter((_, n) => n !== i) });
  const [siteOver, setSiteOver] = useState(false);
  const [siteNew, setSiteNew] = useState("");  // the website being typed: only added (and counted) once something is filled in
  const [siteErr, setSiteErr] = useState("");
  const siteInput = useRef(null);
  // the hourly rate of the reseller (remembered from the last order) is filled in when custom made is chosen and no rate is given yet
  useEffect(() => { if (d.mode === "custom" && (d.rate === undefined || d.rate === null || d.rate === "") && rateDefault) onChange({ ...d, rate: String(rateDefault).replace(".", ",") }); }, [d.mode, rateDefault]); // eslint-disable-line react-hooks/exhaustive-deps
  const num = (v) => Number(String(v ?? "").replace(",", "."));
  const total = num(d.hours) > 0 && num(d.rate) >= 0 && String(d.rate ?? "") !== "" ? num(d.hours) * num(d.rate) : null;
  const siteList = d.sites || [];
  const addTyped = () => {  // the typed website: only a real address is added, an empty field never
    const found = urlsIn(siteNew);
    if (!found.length) { setSiteErr(tx("Vul een geldig webadres in, bijvoorbeeld www.voorbeeld.nl.")); return; }
    addSites(found); setSiteNew(""); setSiteErr("");
  };
  const addSites = (list) => {
    const have = (d.sites || []).filter((x) => String(x).trim());
    const norm = (u) => u.replace(/^https?:\/\//i, "").replace(/\/$/, "").toLowerCase();
    const add = list.filter((u, i) => !have.some((x) => norm(x) === norm(u)) && list.findIndex((y) => norm(y) === norm(u)) === i);
    if (add.length) onChange({ ...d, sites: [...have, ...add].slice(0, SITES_MAX) });
  };
  // Ctrl+V on this screen (not in a text field): a web address is added to the websites (custom made), a picture or PDF to the files
  const latest = useRef({});
  latest.current = { d, add, addSites };
  useEffect(() => {
    if (d.mode !== "custom" && d.mode !== "proposal") return undefined;
    const onPaste = (e) => {
      const el = document.activeElement;
      if (el && (el.tagName === "TEXTAREA" || (el.tagName === "INPUT" && !["button", "checkbox", "radio", "file"].includes(el.type)) || el.isContentEditable)) return;
      const { d: cur, add: addFiles, addSites: addS } = latest.current;
      const files = Array.from(e.clipboardData?.files || []).filter((f) => /^image\/|pdf$/.test(f.type));
      if (files.length) { e.preventDefault(); addFiles(files); return; }
      const urls = urlsIn(e.clipboardData?.getData("text/plain"));
      if (urls.length && cur.mode === "custom") { e.preventDefault(); addS(urls); }
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, [d.mode]);
  const open = async (x) => {
    if (x.url) { window.open(x.url, "_blank", "noopener"); return; }
    try { await downloadFile(`/easy2edit/creator/design/${x.id}/`, x.name); } catch (e) { setUpErr(errorText(e)); }
  };
  const q = tq.trim().toLowerCase();
  const filesBox = (title, info) => (
    <div style={{ display: "grid", gap: ".9rem" }}>
          <div style={{ display: "flex", gap: ".8rem 1.2rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
            <strong style={{ flex: "0 1 auto" }}>{tx(title)}<InfoTip text={info} /> <span className="muted" style={{ fontWeight: 400 }}>({(d.files || []).length}/{max})</span></strong>
            
            <input ref={addRef} type="file" multiple hidden accept="image/jpeg,image/png,image/webp,image/gif,application/pdf" onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
            <input ref={repRef} type="file" hidden accept="image/jpeg,image/png,image/webp,image/gif,application/pdf" onChange={(e) => { replace(e.target.files?.[0]); e.target.value = ""; }} />
          </div>
          {(d.files || []).length < max && (
            <div role="button" tabIndex={0} aria-label={tx("Sleep bestanden hierheen of klik om te kiezen")} onClick={() => !busy && addRef.current?.click()}
              onKeyDown={(e) => { if ((e.key === "Enter" || e.key === " ") && !busy) { e.preventDefault(); addRef.current?.click(); } }}
              onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); if (!busy) add(e.dataTransfer.files); }}
              style={{ display: "grid", placeItems: "center", gap: ".35rem", padding: "1.6rem 1rem", textAlign: "center", borderRadius: 12, cursor: busy ? "progress" : "pointer",
                border: `2px dashed ${over ? "var(--blue)" : "color-mix(in srgb, var(--blue) 35%, transparent)"}`, background: over ? "color-mix(in srgb, var(--blue) 12%, var(--card))" : "var(--card, #fff)", color: "var(--blue)", transition: "background .15s, border-color .15s" }}>
              <IconUpload width={28} height={28} />
              <strong>{busy ? tx("Bezig met uploaden…") : tx("Sleep bestanden hierheen of klik om te kiezen")}</strong>
              <small className="muted">{tx("Afbeeldingen of PDF, maximaal 20 MB per bestand. Een afbeelding kun je ook plakken met Ctrl+V.")} · {(d.files || []).length}/{max}</small>
            </div>
          )}
          {!!(d.files || []).length && (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: "1rem" }}>
              {(d.files || []).map((x, i) => (
                <div key={x.id} className="pgs-card" style={{ display: "grid", gap: ".45rem", padding: ".6rem" }}>
                  <button type="button" onClick={() => open(x)} title={tx("Bekijken")} style={{ aspectRatio: "16 / 10", borderRadius: 8, overflow: "hidden", display: "grid", placeItems: "center", border: 0, padding: 0, cursor: "pointer", background: "color-mix(in srgb, var(--blue) 8%, transparent)", color: "var(--blue)", font: "inherit" }}>
                    <DesignThumb x={x} />
                  </button>
                  <small style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{i + 1}. {x.name}</small>
                  <div className="row" style={{ gap: ".35rem", justifyContent: "flex-start" }}>
                    <button type="button" className="btn sm" disabled={busy} onClick={() => { setReplacing(i); repRef.current?.click(); }}><IconRefresh width={14} height={14} /> {tx("Vervangen")}</button>
                    <button type="button" className="btn sm danger" disabled={busy} onClick={() => remove(i)}><IconTrash width={14} height={14} /> {tx("Verwijderen")}</button>
                  </div>
                </div>
              ))}
            </div>
          )}
    </div>
  );
  const templates = (conf.templates || []).filter((t) => !q || `${t.name} ${t.description}`.toLowerCase().includes(q));
  return (
    <div style={{ display: "grid", gap: "1.1rem", paddingTop: ".4rem" }}>
      <strong>{tx("Design van de website")}<InfoTip text="Kies hoe het design van de nieuwe website tot stand komt. Je kunt dit ook later kiezen." /></strong>
      <div role="radiogroup" aria-label={tx("Design van de website")} className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
        {DESIGN.map(([k, l, desc, ic]) => { const I = DESIGN_ICON[ic]; return (
          <button type="button" role="radio" aria-checked={d.mode === k} key={k} className={`preset opt${d.mode === k ? " active" : ""}`} onClick={() => put("mode")(k)} style={{ display: "grid", gap: ".4rem", textAlign: "left", padding: ".9rem" }}>
            <span style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><I width={20} height={20} /><strong>{tx(l)}</strong></span>
            <small className="muted">{tx(desc)}</small>
          </button>
        ); })}
      </div>

      {d.mode === "custom" && (
        <div className="pgs-card" style={{ display: "grid", gap: "1.3rem", padding: "1.2rem", background: "color-mix(in srgb, var(--blue) 5%, var(--card))" }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: "1rem 1.4rem", alignItems: "end" }}>
            <label className={err && !(num(d.hours) > 0) ? "invalid" : ""}>{tx("Aantal uren")}<input type="number" min="0.5" step="0.5" inputMode="decimal" value={d.hours} onChange={(e) => put("hours")(e.target.value)} /></label>
            <label><span>{tx("Uurtarief (€, ex btw)")}<InfoTip text="Het uurtarief wordt per reseller onthouden: bij de volgende order staat het al ingevuld." /></span><input inputMode="decimal" placeholder="0,00" value={d.rate ?? ""} onChange={(e) => put("rate")(e.target.value.replace(/[^\d,.]/g, ""))} /></label>
            <label>{tx("Totaal (ex btw)")}<input readOnly tabIndex={-1} value={total === null ? "–" : `€ ${total.toFixed(2).replace(".", ",")}`} style={{ fontWeight: 700, background: "color-mix(in srgb, var(--blue) 6%, var(--card, #fff))" }} /></label>
          </div>
          <label>{tx("Wensen voor het ontwerp")}<textarea rows={3} value={d.text || ""} onChange={(e) => put("text")(e.target.value)} /></label>
          <div style={{ display: "grid", gap: ".7rem" }}>
            <div style={{ display: "flex", gap: ".8rem 1.2rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
              <strong>{tx("Websites die de klant mooi vindt")}<InfoTip text="Voorbeelden van websites die de klant mooi vindt, als inspiratie voor het ontwerp. Maximaal 5." /> <span className="muted" style={{ fontWeight: 400 }}>({siteList.length}/{SITES_MAX})</span></strong>
            </div>
            {siteList.length < SITES_MAX && (
              <div style={{ display: "flex", gap: ".5rem", alignItems: "center" }}>
                <input ref={siteInput} type="url" inputMode="url" placeholder="www.voorbeeld.nl" value={siteNew} style={{ flex: 1, minWidth: 0 }} aria-label={tx("Website toevoegen")}
                  onChange={(e) => { setSiteNew(e.target.value); setSiteErr(""); }} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addTyped(); } }} />
                <button type="button" className="btn" disabled={!siteNew.trim()} onClick={addTyped}><IconPlus width={14} height={14} /> {tx("Website toevoegen")}</button>
              </div>
            )}
            {siteErr && <small className="alert" style={{ margin: 0 }}>{siteErr}</small>}
            {siteList.length < SITES_MAX && (
              <div role="button" tabIndex={0} onClick={() => siteInput.current?.focus()} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); siteInput.current?.focus(); } }}
                onDragOver={(e) => { e.preventDefault(); setSiteOver(true); }} onDragLeave={() => setSiteOver(false)}
                onDrop={(e) => { e.preventDefault(); setSiteOver(false); addSites(urlsIn(e.dataTransfer.getData("text/uri-list") || e.dataTransfer.getData("text/plain"))); }}
                style={{ display: "grid", placeItems: "center", gap: ".3rem", padding: "1.1rem 1rem", textAlign: "center", borderRadius: 12, cursor: "pointer",
                  border: `2px dashed ${siteOver ? "var(--blue)" : "color-mix(in srgb, var(--blue) 35%, transparent)"}`, background: siteOver ? "color-mix(in srgb, var(--blue) 12%, var(--card))" : "var(--card, #fff)", color: "var(--blue)", transition: "background .15s, border-color .15s" }}>
                <IconLink width={24} height={24} />
                <strong>{tx("Sleep een link hierheen, plak met Ctrl+V of klik om te typen")}</strong>
                <small className="muted">{siteList.length}/{SITES_MAX}</small>
              </div>
            )}
            {!!siteList.length && (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: ".7rem 1rem" }}>
                {siteList.map((u, i) => (
                  <div key={i} style={{ display: "flex", gap: ".4rem", alignItems: "center" }}>
                    <span className="muted" style={{ width: "1.2rem", textAlign: "right" }}>{i + 1}.</span>
                    <input type="url" inputMode="url" placeholder="www.voorbeeld.nl" value={u} style={{ flex: 1, minWidth: 0 }} onChange={(e) => put("sites")(siteList.map((x, n) => (n === i ? e.target.value : x)))}
                      onBlur={() => { if (!String(u).trim()) put("sites")(siteList.filter((_, n) => n !== i)); }} />
                    <button type="button" className="btn sm danger" title={tx("Verwijderen")} aria-label={tx("Verwijderen")} onClick={() => put("sites")(siteList.filter((_, n) => n !== i))}><IconTrash width={14} height={14} /></button>
                  </div>
                ))}
              </div>
            )}
          </div>
          {filesBox("Voorbeelden", "Afbeeldingen (jpg, png, webp, gif) of PDF's als voorbeeld voor het ontwerp, maximaal 20 MB per bestand.")}
        </div>
      )}

      {d.mode === "template" && (
        <div style={{ display: "grid", gap: "1rem" }}>
          <div style={{ display: "flex", gap: ".8rem 1.2rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
            <strong style={{ flex: "0 1 auto" }}>{tx("Kies template")}</strong>
            <input className="e2e-input" type="search" style={{ flex: "0 1 260px", width: 260, maxWidth: "100%" }} value={tq} onChange={(e) => setTq(e.target.value)} placeholder={tx("Zoek een template")} aria-label={tx("Zoek een template")} />
          </div>
          {!templates.length ? <p className="muted">{tx("Geen templates gevonden.")}</p> : (
            <div role="radiogroup" aria-label={tx("Kies template")} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))", gap: "1rem" }}>
              {templates.map((t) => { const on = d.template === t.key; return (
                <button type="button" role="radio" aria-checked={on} key={t.key} onClick={() => put("template")(t.key)}
                  style={{ display: "grid", gap: ".45rem", textAlign: "left", padding: ".6rem", borderRadius: 12, cursor: "pointer", font: "inherit", color: "inherit",
                    border: `${on ? 2 : 1}px solid ${on ? "var(--blue)" : "var(--line, rgba(0,0,0,.12))"}`, background: on ? "color-mix(in srgb, var(--blue) 8%, var(--card, #fff))" : "var(--card, #fff)" }}>
                  <span style={{ aspectRatio: "16 / 10", borderRadius: 8, overflow: "hidden", display: "grid", placeItems: "center", background: "color-mix(in srgb, var(--blue) 8%, transparent)", color: "var(--blue)" }}>
                    {t.previews ? <img src={`${apiBase()}/api/templates/${t.key}/preview/0/`} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <IconGrid width={28} height={28} />}
                  </span>
                  <strong style={{ color: on ? "var(--blue)" : "inherit" }}>{t.name}</strong>
                  {t.description && <small className="muted" style={{ display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>{t.description}</small>}
                </button>
              ); })}
            </div>
          )}
        </div>
      )}

      {d.mode === "proposal" && (
        <div className="pgs-card" style={{ display: "grid", gap: "1.3rem", padding: "1.2rem", background: "color-mix(in srgb, var(--blue) 5%, var(--card))" }}>
          {filesBox("Voorstel design", "Upload afbeeldingen (jpg, png, webp, gif) of PDF's van het voorstel, maximaal 20 MB per bestand.")}
          <label>{tx("Toelichting bij het voorstel")}<textarea rows={3} value={d.text || ""} onChange={(e) => put("text")(e.target.value)} /></label>
        </div>
      )}
      {(err || upErr) && <small className="err">{tx(err || upErr)}</small>}
    </div>
  );
}

// the small picture of a design file: a picture itself, or the first page of a PDF (drawn by the server); "PDF" when there is no picture
