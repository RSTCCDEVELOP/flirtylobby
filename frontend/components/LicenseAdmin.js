// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useRef, useState } from "react";
import { api, errorText } from "../lib/api";
import { confirmDialog } from "../lib/dialog";
import { tx } from "../lib/t";
import Tabs from "./Tabs";
import Loading from "./Loading";
import EarningsView from "./EarningsView";
import KitScope from "../lib/ui-kit/KitScope";
import { IconCheck, IconPlus } from "./Icons";
import { useAuth } from "./AuthContext";

const eur = (v) => new Intl.NumberFormat("nl-NL", { style: "currency", currency: "EUR" }).format(Number(v));
const exVat = (incl, vat) => Number(incl || 0) / (1 + Number(vat || 0) / 100);  // the price ex VAT of a price incl. VAT
const PANEL = { display: "grid", gap: ".8rem", alignContent: "start", padding: "1rem 1.1rem", borderRadius: 14, border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 14%, transparent)", background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", minWidth: 0 };
const TH = { textAlign: "right", fontSize: ".72rem", textTransform: "uppercase", letterSpacing: ".04em", fontWeight: 600, padding: ".35rem .6rem", whiteSpace: "nowrap" };
const TD = { textAlign: "right", padding: ".45rem .6rem", whiteSpace: "nowrap", fontVariantNumeric: "tabular-nums" };
const TDL = { padding: ".45rem .6rem" };

// Price (incl. VAT) per module, plugin and game: what is in use counts towards the price of the licence. Folds per group, one open at a time.
function ComponentPrices({ onTotal }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState("");
  const [error, setError] = useState("");
  const timer = useRef(null);
  useEffect(() => { api("/system/license/prices/").then((r) => { setD(r); onTotal(r.total); }).catch((e) => setError(errorText(e))); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return error ? <div className="alert">{error}</div> : null;
  const set = (item, v) => {
    setD((x) => ({ ...x, items: x.items.map((i) => (i === item ? { ...i, price: v } : i)) }));
    clearTimeout(timer.current);
    timer.current = setTimeout(() => api("/system/license/prices/", { method: "PUT", body: { prices: { [`${item.kind}:${item.key}`]: v } } }).then((r) => { setD((x) => ({ ...x, total: r.total, in_use: r.in_use })); onTotal(r.total); }).catch((e) => setError(errorText(e))), 600);
  };
  const groups = [...new Set(d.items.map((i) => i.group))];
  const vat = d.vat_rate;
  return (
    <div style={{ display: "grid", gap: ".5rem" }}>
      {error && <div className="alert">{error}</div>}
      <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 6.5rem 6.5rem", alignItems: "center", gap: ".5rem", padding: "0 .8rem" }}>
        <span />
        <span style={TH}>{tx("excl. btw")}</span><span style={TH}>{tx("incl. btw")}</span>
      </div>
      {groups.map((g) => {
        const list = d.items.filter((i) => i.group === g), isOpen = open === g, used = list.filter((i) => i.active).reduce((acc, i) => acc + Number(i.price || 0), 0);
        return (
          <div key={g} className="info-acc" style={{ margin: 0 }}>
            <button type="button" className="info-acc-head" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? "" : g)} style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 6.5rem 6.5rem auto", gap: ".5rem", alignItems: "center", textAlign: "left" }}>
              <span>{tx(g)}</span><span style={{ textAlign: "right", fontWeight: 500 }}>{eur(exVat(used, vat))}</span><span style={{ textAlign: "right" }}>{eur(used)}</span><span className="info-chev" data-open={isOpen}>▾</span>
            </button>
            {isOpen && (
              <div style={{ display: "grid", gap: ".15rem", padding: ".4rem .8rem" }}>
                {list.map((i) => (
                  <div key={`${i.kind}:${i.key}`} style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 6.5rem 6.5rem", gap: ".5rem", alignItems: "center", padding: ".25rem 0", borderBottom: "1px solid var(--line, rgba(0,0,0,.07))" }} title={i.computed ? tx("Berekend uit de backup-limieten: stel de prijs per backup hiernaast bij Verlengen in") : tx("Komt uit de prijslijst (Super admin → Prijzen)")}>
                    <span style={{ minWidth: 0, overflowWrap: "anywhere" }}>{tx(i.label)} <small className="muted">{i.active ? tx("in gebruik") : tx("uit")}</small></span>
                    <span style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }} className="muted">{eur(exVat(i.price, vat))}</span>
                    <span style={{ textAlign: "right", fontVariantNumeric: "tabular-nums", fontWeight: 600 }}>{eur(i.price)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}


const METHOD_HINT = { online: "De gebruiker betaalt elke periode zelf online, bijvoorbeeld met iDEAL of creditcard.", auto: "Elke periode wordt het bedrag automatisch geïncasseerd (een abonnement).", invoice: "De gebruiker krijgt een factuur en betaalt die zelf." };

// The margins of the producer (tab Producent, superadmin+): the share of the end-user price of the software that is for the producer (the rest is the discount of the reseller) and the margin on the
// purchase price of tokens and APIs, split in a part for the reseller and a part for the product. With a reseller margin of 0 the product margin is the whole margin. It is the standard of every API.
const BLOCK = { display: "grid", gap: ".8rem", padding: ".9rem 1rem", borderRadius: 12, border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 14%, transparent)", background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))" };
function ProducerMargins() {
  const [f, setF] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [ref, setRef] = useState(null);  // what the examples start from: the VAT rate, the base price of the licence (ex VAT in the price list) and what a million tokens are worth
  const [exSoft, setExSoft] = useState("");
  const [exTok, setExTok] = useState("");
  useEffect(() => {
    api("/system/pricing/").then((r) => {
      setF({ token_margin: String(r.producer.token_margin), reseller_margin: String(r.producer.reseller_margin), rst_share: String(r.producer.rst_share) });
      const vat = Number(r.config.vat_rate || 0), base = Number(r.config.base_price || 0), tv = Number(r.token_value_eur || 0);
      setRef({ vat, base, tv });
      setExSoft(String(Math.round(base * (1 + vat / 100) * 100) / 100));  // the end-user price of the licence, incl. VAT
      setExTok(String(Math.round(tv * (1 + r.producer.token_margin / 100) * (1 + vat / 100) * 100) / 100));  // the end-user price of a million tokens, incl. VAT
    }).catch((e) => setError(errorText(e)));
  }, []);
  if (!f) return error ? <div className="alert">{error}</div> : null;
  const n = (v) => (Number.isFinite(Number(v)) ? Number(v) : 0);
  const tm = n(f.token_margin), rm = n(f.reseller_margin), share = n(f.rst_share);
  const product = Math.round((tm - rm) * 100) / 100;
  const onPrice = (m) => (Math.round((m / (100 + m)) * 10000) / 100).toLocaleString("nl-NL");
  const save = async () => {
    setBusy(true); setError(""); setMsg("");
    try {
      const r = await api("/system/pricing/", { method: "POST", body: { producer: { token_margin: tm, reseller_margin: rm }, rst_share: share } });
      setF({ token_margin: String(r.producer.token_margin), reseller_margin: String(r.producer.reseller_margin), rst_share: String(r.producer.rst_share) });
      setMsg(tx("Opgeslagen."));
    } catch (e) { setError(errorText(e)); }
    setBusy(false);
  };
  const num = (k, label, max = 500) => <label>{label}<input type="number" min="0" max={max} step="0.5" value={f[k]} onChange={(e) => { setF({ ...f, [k]: e.target.value }); setMsg(""); }} /></label>;
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      {error && <div className="alert">{error}</div>}
      <p className="muted" style={{ margin: 0 }}>{tx("De standaard marges van de producent. Ze gelden voor alle tokens en API's, tenzij een API een eigen marge heeft (Admin → API keys → Kosten). Alleen een superadmin+ ziet en wijzigt dit.")}</p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 24rem), 1fr))", gap: "1rem", alignItems: "stretch" }}>
      <section style={BLOCK}>
        <h4 style={{ margin: 0 }}>{tx("Softwareprijs van de eindgebruiker")}</h4>
        <div style={{ display: "grid", gap: ".8rem" }}>
          {num("rst_share", tx("Aandeel van de producent in de eindgebruikersprijs (%)"), 100)}
          <label>{tx("Korting voor de reseller (%)")}<input value={(Math.round((100 - share) * 100) / 100).toLocaleString("nl-NL")} readOnly /></label>
        </div>
        <small className="muted">{tx("De reseller koopt de software in voor dit aandeel van de prijs die de eindgebruiker betaalt; de rest is zijn korting.")}</small>
      </section>
      <section style={BLOCK}>
        <h4 style={{ margin: 0 }}>{tx("Marge op tokens en API's (op de inkoopprijs)")}</h4>
        <div style={{ display: "grid", gap: ".8rem" }}>
          {num("token_margin", tx("Totale marge (%)"))}
          {num("reseller_margin", tx("Marge voor de reseller (%)"))}
        </div>
        <div className="card" style={{ display: "grid", gap: ".25rem" }}>
          <span>{tx("Marge voor het product")}: <strong>{product.toLocaleString("nl-NL")}%</strong> <small className="muted">({tx("totaal")} {tm.toLocaleString("nl-NL")}% − {tx("reseller")} {rm.toLocaleString("nl-NL")}%)</small></span>
          <small className="muted">{tx("Is de marge voor de reseller 0, dan is de marge voor het product de hele marge: dus hoger.")}</small>
          <small className="muted">{tx("Als percentage van de verkoopprijs")}: {tx("totaal")} {onPrice(tm)}% · {tx("reseller")} {onPrice(rm)}% · {tx("product")} {onPrice(Math.max(product, 0))}%</small>
        </div>
      </section>
      </div>
      <section style={BLOCK}>
        <h4 style={{ margin: 0 }}>{tx("Prijsvoorbeeld")}</h4>
        <small className="muted">{tx("Het hele systeem gaat uit van de prijs die de eindgebruiker betaalt, inclusief btw. Vul zo'n prijs in: hieronder zie je wat er van over blijft voor de belasting, de reseller en de producent.")} {ref ? `${tx("Btw")}: ${ref.vat}%.` : ""}</small>
        {ref && (() => {
          const v = ref.vat / 100;
          const row = (label, val, strong) => <tr key={label}><td>{label}</td><td style={{ textAlign: "right", fontWeight: strong ? 700 : 400 }}>{val}</td></tr>;
          const P = Math.max(0, n(exSoft)), E = P / (1 + v), prod = E * share / 100, resel = E - prod;
          const T = Math.max(0, n(exTok)), Et = T / (1 + v), buy = Et / (1 + tm / 100), mar = Et - buy, mres = buy * rm / 100, mprod = mar - mres;
          return (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(20rem, 1fr))", gap: "1rem", alignItems: "start" }}>
              <div className="card" style={{ display: "grid", gap: ".5rem" }}>
                <strong>{tx("Software (licentie per maand)")}</strong>
                <label>{tx("Prijs voor de eindgebruiker, incl. btw (€)")}<input type="number" min="0" step="0.01" value={exSoft} onChange={(e) => setExSoft(e.target.value)} /></label>
                <table className="e2e-table" style={{ width: "100%" }}><tbody>
                  {row(tx("Eindgebruiker betaalt (incl. btw)"), eur(P), true)}
                  {row(`${tx("Btw")} ${ref.vat}%`, eur(P - E))}
                  {row(tx("Prijs excl. btw"), eur(E), true)}
                  {row(`${tx("Aandeel producent")} (${share}%) — ${tx("inkoopprijs reseller")}`, eur(prod))}
                  {row(`${tx("Korting / marge reseller")} (${Math.round((100 - share) * 100) / 100}%)`, eur(resel))}
                </tbody></table>
                <small className="muted">{tx("Gerekend over de softwareprijs, zonder hosting.")}</small>
              </div>
              <div className="card" style={{ display: "grid", gap: ".5rem" }}>
                <strong>{tx("1 miljoen tokens")}</strong>
                <label>{tx("Prijs voor de eindgebruiker, incl. btw (€)")}<input type="number" min="0" step="0.01" value={exTok} onChange={(e) => setExTok(e.target.value)} /></label>
                <table className="e2e-table" style={{ width: "100%" }}><tbody>
                  {row(tx("Eindgebruiker betaalt (incl. btw)"), eur(T), true)}
                  {row(`${tx("Btw")} ${ref.vat}%`, eur(T - Et))}
                  {row(tx("Verkoopprijs excl. btw"), eur(Et), true)}
                  {row(tx("Inkoopprijs"), eur(buy))}
                  {row(`${tx("Marge")} (${tm}% ${tx("op de inkoop")})`, eur(mar), true)}
                  {row(`— ${tx("voor de reseller")} (${rm}%)`, eur(mres))}
                  {row(`— ${tx("voor het product")} (${product}%)`, eur(mprod))}
                </tbody></table>
                <small className="muted">{tx("De inkoopprijs is wat de leverancier van de tokens of de API ons rekent.")}</small>
              </div>
            </div>
          );
        })()}
      </section>
      <div style={{ display: "flex", gap: ".7rem", alignItems: "center", justifyContent: "flex-end" }}>
        {msg && <span className="muted">{msg}</span>}
        <button type="button" className="btn primary" disabled={busy || rm > tm} onClick={save}>{busy ? tx("Bezig…") : tx("Opslaan")}</button>
      </div>
    </div>
  );
}

// Tab Prijzen: the prices come from the master site (the easy2edit server); this shows where they come from and fetches them again.
function MasterPrices({ onSynced }) {
  const [r, setR] = useState(null);
  const [busy, setBusy] = useState(false);
  const fetchNow = async () => {
    setBusy(true);
    try { const x = await api("/system/pricing/master/"); setR(x); if (x.source === "master") onSynced?.(); } catch (e) { setR({ ok: false, error: errorText(e) }); }
    setBusy(false);
  };
  useEffect(() => { fetchNow(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!r) return <Loading compact />;
  return (
    <div className={r.ok ? "" : "alert"} style={{ display: "flex", gap: ".8rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", padding: ".65rem 1rem", borderRadius: 12, ...(r.ok ? { background: "color-mix(in srgb, var(--blue, #2f7de1) 8%, var(--card, #fff))", border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 16%, transparent)" } : {}) }}>
      <span>
        {r.is_master ? tx("Deze website is de master: de prijzen staan hier zelf in de prijslijst (Super admin → Prijzen).")
          : r.ok ? `${tx("De prijzen komen van de master site (easy2edit-server).")} ${r.fetched_at ? `${tx("Opgehaald op")} ${new Date(r.fetched_at).toLocaleString()}.` : ""}`
          : `${tx("De master site is niet bereikbaar")}: ${r.error || ""} ${r.fetched_at ? `${tx("De prijzen van")} ${new Date(r.fetched_at).toLocaleString()} ${tx("blijven gelden.")}` : tx("De eigen prijslijst geldt.")}`}
      </span>
      {!r.is_master && <button type="button" className="btn" disabled={busy} onClick={fetchNow}>{busy ? tx("Ophalen…") : tx("Nu ophalen")}</button>}
    </div>
  );
}

// Tab Eindgebruiker (superadmin+): what the end user costs and has made, in totals per week, month, quarter and year, incl. VAT, and what the reseller and the product earn on it.
function EndUser() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/system/pricing/enduser/").then(setD).catch((e) => setError(errorText(e))); }, []);
  if (!d) return error ? <div className="alert">{error}</div> : <Loading compact />;
  if (d.main_only) {
    return (
      <section style={PANEL}>
        <h4 style={{ margin: 0 }}>{tx("Kosten en facturen")}</h4>
        <p style={{ margin: 0 }}>{tx("De kosten, de verdiensten en alle facturen worden bijgehouden op de easy2edit-server (main), niet op deze website. Daar kun je ze bekijken als je inlogt.")}</p>
        {d.invoices_url && <div><a className="btn primary" href={d.invoices_url} target="_blank" rel="noopener noreferrer">{tx("Facturen bekijken op de main server")}</a></div>}
      </section>
    );
  }
  return <EarningsView data={d} />;
}

function StripeLink({ setError }) {
  const [d, setD] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState("");
  useEffect(() => { api("/system/license/stripe/").then(setD).catch((e) => setError(errorText(e))); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return null;
  const run = async (what, body) => {
    setBusy(what); setMsg(null);
    try { const r = await api("/system/license/stripe/", { method: "POST", body }); setD((x) => ({ ...x, ...r })); setMsg({ ok: r.ok !== false, text: r.message }); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setBusy("");
  };
  const BOX = { display: "grid", gap: ".9rem", padding: "1.2rem 1.3rem", border: "1px solid var(--line)", borderRadius: "var(--radius, 12px)", background: "var(--card)" };
  const row = (label, value) => <div key={label} style={{ display: "flex", gap: ".8rem", justifyContent: "space-between", padding: ".4rem 0", borderBottom: "1px solid var(--line, rgba(0,0,0,.07))" }}><span className="e2e-hint">{label}</span><strong style={{ textAlign: "right" }}>{value}</strong></div>;
  return (
    <section className="e2e-stack" style={BOX}>
      <div>
        <h3 style={{ margin: 0 }}>{tx("Stripe (API-koppeling)")}</h3>
        <span className="e2e-hint">{tx("De licentiebetalingen lopen via de Stripe-koppeling bij Admin → API keys. De sleutels, de betaalmethoden en de omschrijving op het bankafschrift staan daar.")}</span>
      </div>
      {d.from_link ? (
        <>
          <div>
            {row(tx("Koppeling"), <>{d.link.name} <span className={`e2e-badge ${d.link.last_test_ok === false ? "e2e-badge--danger" : "e2e-badge--success"}`}>{d.mode === "test" ? tx("testomgeving") : tx("live")}</span></>)}
            {row(tx("Verbinding"), d.link.last_test_ok === true ? tx("getest, werkt") : d.link.last_test_ok === false ? (d.link.last_test_message || tx("test mislukt")) : tx("nog niet getest"))}
            {row(tx("Webhook"), d.has_webhook_secret ? tx("ingesteld") : tx("nog niet ingesteld"))}
            {row(tx("Betaalmethoden"), (d.payment_methods || []).length ? d.payment_methods.map((k) => (d.methods.find((m) => m.key === k) || {}).label || k).join(", ") : tx("volgens je Stripe-dashboard"))}
            {d.descriptor && row(tx("Op het bankafschrift"), d.descriptor)}
          </div>
          <div style={{ display: "flex", gap: ".6rem", flexWrap: "wrap" }}>
            <button type="button" className="e2e-btn e2e-btn--primary e2e-btn--sm" disabled={!!busy} onClick={() => run("hook", { setup_webhook: true })}>{busy === "hook" ? tx("Bezig…") : d.has_webhook_secret ? tx("Webhook opnieuw instellen") : tx("Webhook instellen in Stripe")}</button>
            <button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" disabled={!!busy} onClick={() => run("test", {})}>{busy === "test" ? tx("Testen…") : tx("Verbinding testen")}</button>
            <a className="e2e-btn e2e-btn--outline e2e-btn--sm" href="/dashboard/admin/integrations">{tx("Koppeling openen")}</a>
          </div>
          <span className="e2e-hint">{tx("De webhook luistert naar checkout.session.completed, invoice.paid, invoice.payment_failed en customer.subscription.deleted op")} <code>{d.webhook_url}</code></span>
        </>
      ) : (
        <div style={{ display: "flex", gap: ".8rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
          <span>{tx("Er is nog geen Stripe-koppeling die aan staat. Koppel Stripe bij Admin → API keys om licentiebetalingen te ontvangen.")}</span>
          <a className="e2e-btn e2e-btn--primary e2e-btn--sm" href="/dashboard/admin/integrations">{tx("Stripe koppelen")}</a>
        </div>
      )}
      {msg && <div className={`e2e-alert${msg.ok ? "" : " e2e-alert--danger"}`} role="status">{msg.text}</div>}
    </section>
  );
}

// Super admin: the licence number of this installation and the client (opdrachtgever). Both show in the Info pop-up.
export default function LicenseAdmin() {
  const [lic, setLic] = useState(null);
  const { user } = useAuth();
  const [tab, setTab] = useState("prices");
  const [euTab, setEuTab] = useState(user?.is_superadmin_plus ? "info" : "pay");  // inside Eindgebruiker: Info (the general tab) and Betalen
  const [pick, setPick] = useState(null);  // the popup to change the reseller: the list of the master
  const [error, setError] = useState("");
  const timer = useRef(null);
  useEffect(() => { api("/system/license/").then(setLic).catch((e) => setError(errorText(e))); }, []);
  if (!lic) return error ? <div className="alert">{error}</div> : null;
  const field = (k, v) => {
    setLic(k.startsWith("reseller_") ? { ...lic, reseller: { ...(lic.reseller || {}), [k.slice(9)]: v } } : { ...lic, [k]: v });
    clearTimeout(timer.current);
    timer.current = setTimeout(() => api("/system/license/", { method: "PUT", body: { [k]: v } }).then((r) => setLic((x) => ({ ...x, expired: r.expired, has: r.has, price: r.price, monthly: r.monthly, quarterly: r.quarterly, yearly: r.yearly, backup_slots: r.backup_slots }))).catch((e) => setError(errorText(e))), 600); // saved by itself
  };
  const chooseReseller = async (r) => {
    setError("");
    try {
      const x = await api("/system/license/", { method: "PUT", body: { reseller_name: r.name, reseller_email: r.email || "", reseller_url: /^https?:\/\//.test(r.website || "") ? r.website : "" } });
      setLic((l) => ({ ...l, reseller: x.reseller || { name: r.name, email: r.email || "", url: r.website || "" } }));
      setPick(null);
    } catch (e) { setPick((p) => ({ ...p, error: errorText(e) })); }
  };
  const reload = () => api("/system/license/").then(setLic).catch((e) => setError(errorText(e)));
  const setMethod = async (m) => {  // the way the user pays: one is active (choosing another one stops collecting by itself)
    setError("");
    try { const r = await api("/system/license/", { method: "PUT", body: { payment_method: m } }); setLic((x) => ({ ...x, billing: r.billing })); } catch (e) { setError(errorText(e)); }
  };
  const sub = async (what) => { setError(""); try { const r = await api("/system/license/subscribe/", what === "stop" ? { method: "DELETE" } : { method: "POST", body: {} }); if (what !== "stop" && r.url && !/^https?:/.test(r.url)) { window.location.assign(r.url); return; } await reload(); } catch (e) { setError(errorText(e)); } };
  const invoicePaid = async () => {
    if (!(await confirmDialog(tx("Is de factuur betaald? De licentie loopt dan een periode door."), { okLabel: tx("Verlengen"), cancelLabel: tx("Annuleren") }))) return;
    try { setLic(await api("/system/license/invoice-paid/", { method: "POST", body: {} })); } catch (e) { setError(errorText(e)); }
  };
  const remove = async () => {
    if (!(await confirmDialog(tx("De licentie leegmaken en verwijderen? De website werkt daarna zonder licentie en toont onderaan elke pagina dat er geen licentie in gebruik is."), { okLabel: tx("Licentie verwijderen"), cancelLabel: tx("Annuleren") }))) return;
    try { setLic(await api("/system/license/", { method: "DELETE" })); } catch (e) { setError(errorText(e)); }
  };
  const make = async () => {
    if (lic.number && !(await confirmDialog(tx("Er is al een licentienummer. Een nieuw nummer vervangt het huidige. Doorgaan?"), { okLabel: tx("Nieuw nummer"), cancelLabel: tx("Annuleren") }))) return;
    try { setLic(await api("/system/license/", { method: "POST", body: {} })); } catch (e) { setError(errorText(e)); }
  };
  return (
    <div style={{ display: "grid", gap: ".8rem" }}>
      {error && <div className="alert">{error}</div>}
      {lic.expired && <div className="alert">{tx("De licentie is verlopen: de website toont de onderhoudspagina.")}</div>}
      <Tabs value={tab} onChange={setTab} tabs={[["prices", "Prijzen"], ["enduser", "Eindgebruiker"], ["reseller", "Reseller"], ...(user?.is_superadmin_plus ? [["producer", "Producent"]] : [])]} />
      {tab === "reseller" && (
        <div style={{ display: "grid", gap: "1rem", maxWidth: "46rem" }}>
          <section style={PANEL}>
            <div style={{ display: "flex", gap: ".8rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
              <h4 style={{ margin: 0 }}>{tx("Reseller van deze website")}</h4>
              {user?.is_superadmin_plus && <button type="button" className="btn primary" onClick={() => setPick({ q: "", list: null, error: "", busy: false })}><IconPlus /> {tx("Andere reseller kiezen")}</button>}
            </div>
            {lic.reseller?.name ? (
              <div style={{ display: "grid", gap: ".25rem" }}>
                <strong style={{ fontSize: "1.05rem" }}>{lic.reseller.name}</strong>
                {lic.reseller.email && <a href={`mailto:${lic.reseller.email}`}>{lic.reseller.email}</a>}
                {lic.reseller.url && <a href={lic.reseller.url} target="_blank" rel="noreferrer" style={{ overflowWrap: "anywhere" }}>{lic.reseller.url}</a>}
              </div>
            ) : <p className="muted" style={{ margin: 0 }}>{tx("Er is nog geen reseller gekozen.")}</p>}
            <small className="muted">{tx("De resellers komen van de master site (easy2edit-server). Kies een andere reseller met de plusknop: zijn naam, e-mailadres en bestelmoment worden overgenomen.")}</small>
          </section>
          <details>
            <summary className="muted" style={{ cursor: "pointer" }}>{tx("Gegevens zelf aanpassen")}</summary>
            <div style={{ display: "grid", gap: ".8rem", marginTop: ".6rem" }}>
              <label>{tx("Reseller")}<input value={lic.reseller?.name || ""} maxLength={120} onChange={(e) => field("reseller_name", e.target.value)} placeholder={tx("Naam van de reseller")} /></label>
              <label>{tx("E-mail reseller")}<input type="email" value={lic.reseller?.email || ""} onChange={(e) => field("reseller_email", e.target.value)} /></label>
              <label>{tx("Link om de licentie te bestellen of te betalen")}<input value={lic.reseller?.url || ""} placeholder="https://…" onChange={(e) => field("reseller_url", e.target.value)} /></label>
            </div>
          </details>
        </div>
      )}
      {pick && <ResellerPicker state={pick} setState={setPick} onChoose={chooseReseller} />}
      {tab === "producer" && user?.is_superadmin_plus && <ProducerMargins />}
      {tab === "prices" && user?.is_superadmin_plus && <MasterPrices onSynced={reload} />}
      {tab === "prices" && (() => {
        const vat = lic.vat_rate ?? 21;
        const rows = [[tx("Basisprijs per maand"), lic.base_price], [tx("Alles in gebruik, per maand"), lic.monthly], [tx("Per kwartaal"), lic.quarterly], [tx("Per jaar"), lic.yearly]];
        return (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 26rem), 1fr))", gap: "1rem", alignItems: "start" }}>
            <div style={{ display: "grid", gap: "1rem", minWidth: 0 }}>
              <section style={PANEL}>
                <h4 style={{ margin: 0 }}>{tx("Licentieprijs")}</h4>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: ".92rem" }}>
                  <thead><tr style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.12))" }}><th style={{ ...TH, textAlign: "left" }} /><th style={TH}>{tx("excl. btw")}</th><th style={TH}>{tx("incl. btw")}</th></tr></thead>
                  <tbody>{rows.map(([label, v], i) => (
                    <tr key={label} style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.07))", ...(i === 1 ? { fontWeight: 700, background: "color-mix(in srgb, var(--blue, #2f7de1) 7%, transparent)" } : null) }}>
                      <td style={TDL}>{label}</td><td style={TD}>{eur(exVat(v ?? 0, vat))}</td><td style={TD}>{eur(v ?? 0)}</td>
                    </tr>))}</tbody>
                </table>
                <small className="muted">{tx("Een verlenging kost nu {0} ({1}).", eur(lic.price ?? 0), lic.renew_months === 1 ? tx("per maand") : lic.renew_months === 3 ? tx("per kwartaal") : tx("per jaar"))} ({tx("excl. btw")} {eur(exVat(lic.price ?? 0, vat))}) {tx("De backup-limieten tellen mee: {0} backups in totaal.", lic.backup_slots ?? 0)} {tx("Btw")}: {vat}%.</small>
              </section>
              <section style={PANEL}>
                <h4 style={{ margin: 0 }}>{tx("Instellingen")}</h4>
                <label>{tx("Betaalperiode")}
                  <select value={lic.renew_months ?? 12} onChange={(e) => field("renew_months", e.target.value)}>
                    <option value={1}>{tx("Per maand")}</option><option value={3}>{tx("Per kwartaal")}</option><option value={12}>{tx("Per jaar")}</option>
                  </select>
                </label>
                <label>{tx("Backups in de basisprijs")}<input type="number" min="0" max="1000" value={lic.backup_included ?? 5} onChange={(e) => field("backup_included", e.target.value)} /></label>
                <label>{tx("Prijs per extra backup per maand (incl. btw)")}<input type="number" min="0" step="0.01" value={lic.backup_slot_price ?? 0} onChange={(e) => field("backup_slot_price", e.target.value)} />
                  <small className="muted">{eur(exVat(lic.backup_slot_price ?? 0, vat))} {tx("excl. btw")}</small></label>
                <small className="muted">{tx("Alle prijzen zijn per maand en incl. btw: de basisprijs plus alles wat in gebruik is (modules, plugins, spelletjes en het aantal backups boven wat in de basisprijs zit). De betaalperiode bepaalt hoeveel maanden je in één keer betaalt. Met een prijs boven 0 kunnen beheerders de licentie zelf betalen (Admin → Licentie).")}</small>
              </section>
            </div>
            <section style={PANEL}>
              <h4 style={{ margin: 0 }}>{tx("Prijzen per onderdeel")}</h4>
              <ComponentPrices key={`${lic.base_price}-${lic.backup_included}-${lic.backup_slot_price}-${lic.backup_slots}`} onTotal={(t) => setLic((x) => ({ ...x, price: t }))} />
            </section>
          </div>
        );
      })()}
      {tab === "enduser" && <Tabs value={user?.is_superadmin_plus ? euTab : "pay"} onChange={setEuTab} tabs={[...(user?.is_superadmin_plus ? [["info", "Info"]] : []), ["pay", "Betalen"]]} />}
      {tab === "enduser" && user?.is_superadmin_plus && euTab === "info" && <EndUser />}
      {tab === "enduser" && (euTab === "pay" || !user?.is_superadmin_plus) && (
        <KitScope tag="ui-form-fields">
          <div className="e2e-stack" style={{ gap: "1.2rem" }}>
            <section className="e2e-stack" style={{ gap: "1rem", padding: "1.2rem 1.3rem", border: "1px solid var(--line)", borderRadius: "var(--radius, 12px)", background: "var(--card)" }}>
              <div>
                <h3 style={{ margin: 0 }}>{tx("Betaalwijze van de gebruiker")}</h3>
                <span className="e2e-hint">{tx("Hoe betaalt deze gebruiker de licentie? Er is er altijd precies één actief.")}</span>
              </div>
              <div className="e2e-grid" style={{ "--e2e-min": "220px", gap: ".8rem" }} role="radiogroup" aria-label={tx("Betaalwijze van de gebruiker")}>
                {(lic.billing?.methods || []).map((m) => {
                  const on = lic.billing.method === m.key;
                  return (
                    <label key={m.key} style={{ display: "flex", gap: ".7rem", alignItems: "flex-start", padding: ".85rem 1rem", border: `1px solid ${on ? "var(--e2e-primary)" : "var(--line)"}`, borderRadius: "var(--radius, 10px)", background: on ? "var(--e2e-primary-soft, transparent)" : "transparent", cursor: "pointer" }}>
                      <input type="radio" name="lic-method" checked={on} onChange={() => setMethod(m.key)} style={{ flex: "0 0 auto", width: "1.05rem", height: "1.05rem", margin: ".2rem 0 0" }} />
                      <span style={{ flex: 1, minWidth: 0 }}><strong>{tx(m.label)}</strong><br /><span className="e2e-hint">{tx(METHOD_HINT[m.key] || "")}</span></span>
                      {on && <span className="e2e-badge e2e-badge--success">{tx("actief")}</span>}
                    </label>
                  );
                })}
              </div>
              {lic.billing?.method === "auto" && (
                <div style={{ display: "flex", alignItems: "center", gap: ".8rem", flexWrap: "wrap", padding: ".8rem 1rem", borderRadius: "var(--radius, 10px)", background: "var(--bg)", border: "1px solid var(--line)" }} data-easy2edit-tag="ui-button-variants">
                  <span><strong>{tx("Abonnement")}</strong> <span className={`e2e-badge ${lic.billing?.sub_status === "active" ? "e2e-badge--success" : ""}`}>{lic.billing?.sub_status === "active" ? tx("actief") : lic.billing?.sub_status === "cancelled" ? tx("gestopt") : tx("niet gestart")}</span>{lic.billing?.sub_provider && <span className="e2e-hint"> · {lic.billing.sub_provider}</span>}</span>
                  <span style={{ marginLeft: "auto", display: "inline-flex", gap: ".5rem", flexWrap: "wrap" }}>
                    {lic.billing?.sub_status !== "active"
                      ? <button type="button" className="e2e-btn e2e-btn--sm" onClick={() => sub("start")}>{tx("Abonnement maken (automatische incasso)")}</button>
                      : <button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" onClick={() => sub("stop")}>{tx("Abonnement stoppen")}</button>}
                  </span>
                </div>
              )}
              {lic.billing?.method === "invoice" && (
                <div style={{ display: "flex", alignItems: "center", gap: ".8rem", flexWrap: "wrap", padding: ".8rem 1rem", borderRadius: "var(--radius, 10px)", background: "var(--bg)", border: "1px solid var(--line)" }}>
                  <span className="e2e-hint">{tx("De factuur wordt iedere 1e van de maand verstuurd.")}</span>
                  <button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" style={{ marginLeft: "auto" }} onClick={invoicePaid}>{tx("Factuur betaald: licentie verlengen")}</button>
                </div>
              )}
              <span className="e2e-hint">{lic.billing?.provider ? `${tx("Betaallink")}: ${lic.billing.provider}` : tx("Er is nog geen betaallink (Mollie of Stripe) gekoppeld bij Admin → API keys; met de sandbox aan kun je het testen.")}</span>
            </section>
            <section className="e2e-stack" style={{ gap: ".8rem", padding: "1.2rem 1.3rem", border: "1px solid var(--line)", borderRadius: "var(--radius, 12px)", background: "var(--card)" }}>
              <div>
                <h3 style={{ margin: 0 }}>{tx("Wat ziet de beheerder")}</h3>
                <span className="e2e-hint">{tx("Welke manieren van betalen krijgt de beheerder te zien (Admin → Systeem → Licentie)?")}</span>
              </div>
              <div className="e2e-row" style={{ gap: "1.4rem", flexWrap: "wrap" }}>
                {(lic.billing?.methods || []).map((m) => {
                  const cur = lic.billing.allowed || [];
                  return (
                    <label key={m.key} className="e2e-switch" style={{ display: "inline-flex", flexDirection: "row", alignItems: "center", gap: ".6rem" }}>
                      <input type="checkbox" checked={cur.includes(m.key)} disabled={cur.includes(m.key) && (cur.length === 1 || lic.billing.method === m.key)}
                        onChange={(e) => { const next = e.target.checked ? [...cur, m.key] : cur.filter((x) => x !== m.key); setLic((x) => ({ ...x, billing: { ...x.billing, allowed: next, methods: x.billing.methods.map((y) => ({ ...y, offered: next.includes(y.key) })) } })); field("allowed_methods", next); }} />
                      <span>{tx(m.label)}</span>
                    </label>
                  );
                })}
              </div>
            </section>
            <StripeLink setError={setError} />
          </div>
        </KitScope>
      )}
    </div>
  );
}
