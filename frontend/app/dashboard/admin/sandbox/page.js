// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { Busy } from "../../../../components/PageLoader";
import { tx } from "../../../../lib/t";
import { confirmDialog } from "../../../../lib/dialog";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useAuth } from "../../../../components/AuthContext";
import Collapsible, { CollapseAll } from "../../../../components/Collapsible";
import { api, errorText } from "../../../../lib/api";
import { lvl } from "../../../../lib/perms";
import InfoTip from "../../../../components/InfoTip";

const SIM = [
  ["email", "E-mail", "Berichten (inlogcodes, testmail) worden niet verstuurd maar komen in het sandbox-postvak."],
  ["sms", "Sms", "Sms-codes worden niet verstuurd maar komen in het sandbox-postvak."],
  ["payments", "Betalingen", "Betalingen krijgen een nagemaakte betaalpagina. Geen echt geld, geen Mollie of Stripe."],
  ["integrations", "Koppelingen testen", "De testknop bij API keys meldt 'gelukt' zonder echte verbinding."],
  ["geo", "Landcontrole", "Elke bezoeker komt uit het hieronder gekozen land, zonder IP-opzoeking."],
  ["geocoding", "Plaatsbepaling", "Zoeken op afstand: een plaats krijgt een vaste nagemaakte locatie, zonder OpenStreetMap."],
];
const STATUS = { open: ["Open", "off"], paid: ["Betaald", "ok"], failed: ["Mislukt", "off"], canceled: ["Geannuleerd", "off"], expired: ["Verlopen", "off"], refunded: ["Terugbetaald", "ok"] };
const money = (p) => new Intl.NumberFormat("nl-NL", { style: "currency", currency: p.currency }).format(p.amount);

export default function Sandbox() {
  const { user } = useAuth();
  const L = lvl(user, "sandbox");
  const [s, setS] = useState(null);
  const [codes, setCodes] = useState([]);
  const [payments, setPayments] = useState([]);
  const [messages, setMessages] = useState([]);
  const [msg, setMsg] = useState(null);
  const [form, setForm] = useState({ provider: "mollie", amount: "24.95", currency: "EUR", description: tx("Testbestelling"), outcome: "" });
  const [open, setOpen] = useState(null);
  const [mails, setMails] = useState(""); // override: one e-mail address per line
  const [pay, setPay] = useState({ provider: "stripe", targets: [] }); // which payment link and functions the simulation stands in for
  const names = useMemo(() => { const dn = new Intl.DisplayNames(["nl"], { type: "region" }); return Object.fromEntries(codes.map((c) => [c, dn.of(c) || c])); }, [codes]);

  const loadData = useCallback(() => {
    api("/sandbox/payments/").then(setPayments).catch(() => {});
    api("/sandbox/messages/").then(setMessages).catch(() => {});
  }, []);
  useEffect(() => {
    api("/sandbox/settings/").then((d) => { setS(d.settings); setMails((d.settings.override_emails || []).join(", ")); setCodes(d.country_codes); setPay({ provider: d.payment_provider, targets: d.payment_targets }); setForm((f) => ({ ...f, provider: d.payment_provider })); }).catch((e) => setMsg({ ok: false, text: errorText(e) }));
    loadData();
  }, [loadData]);

  async function save(patch) {
    const next = { ...s, ...patch, simulate: { ...s.simulate, ...(patch.simulate || {}) } };
    setS(next);
    try {
      const d = await api("/sandbox/settings/", { method: "PUT", body: next });
      window.dispatchEvent(new Event("sandbox-changed")); // the label in the header follows at once
      setS(d.settings);
      setMails((d.settings.override_emails || []).join(", "));
      setMsg({ ok: true, text: tx("Sandbox-instellingen opgeslagen.") });
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
  }
  const run = async (fn, okText) => { try { await fn(); if (okText) setMsg({ ok: true, text: okText }); } catch (e) { setMsg({ ok: false, text: errorText(e) }); } loadData(); };

  if (!s) return msg ? <div className="alert">{msg.text}</div> : <Busy />;
  const edit = L >= 2;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{tx("Sandbox")}<InfoTip text="Testomgeving: externe diensten worden gesimuleerd, zodat je betalingen, e-mailverificaties en meer kunt uitproberen zonder dat echte API's worden aangeroepen." /></h1>
        </div>
        <CollapseAll />
      </div>
      {msg && <div className={msg.ok ? "alert ok" : "alert"} style={{ marginBottom: "1rem" }}>{msg.text}</div>}
      {s.enabled && <div className="alert" style={{ background: "#fef3c7", color: "#78350f", marginBottom: "1rem" }}><strong>{tx("Sandbox staat aan.")}</strong> {tx("De onderdelen hieronder worden gesimuleerd. Zet hem uit voor je live gaat.")}</div>}

      <Collapsible id="sandbox-settings" title={tx("Instellingen")}>
        <label className="check sec-toggle">
          <span className="switch"><input type="checkbox" checked={s.enabled} disabled={!edit} onChange={(e) => save({ enabled: e.target.checked })} /><span /></span>
          <span><strong>{tx("Sandbox (testomgeving) aan")}</strong></span>
        </label>
        <label className="check sec-toggle">
          <span className="switch"><input type="checkbox" checked={s.banner} disabled={!edit} onChange={(e) => save({ banner: e.target.checked })} /><span /></span>
          <span>{tx("Oranje label \"SANDBOX\" op elke pagina tonen")}</span>
        </label>
        <label className="check sec-toggle">
          <span className="switch"><input type="checkbox" checked={s.button !== false} disabled={!edit} onChange={(e) => save({ button: e.target.checked })} /><span /></span>
          <span>{tx("Sandbox-knop in de kop tonen")}<InfoTip text="Het label blijft in de kop staan, ook als de sandbox uit is (dan staat er LIVE), en is een knop om de sandbox aan en uit te zetten, zodat je ook live kunt testen. Alleen voor wie de sandbox mag beheren. Zet dit uit om de knop weg te halen." /></span>
        </label>
        <h3>{tx("Wat wordt gesimuleerd")}<InfoTip text="Niet gesimuleerd: het verplaatsen van bestanden naar S3 en het ophalen van Google Fonts. Die gebruiken nog de echte diensten." /></h3>
        <div className="bot-grid">
          {SIM.map(([k, label, hint]) => (
            <label key={k} className="check sec-toggle">
              <span className="switch"><input type="checkbox" checked={s.simulate[k]} disabled={!edit} onChange={(e) => save({ simulate: { [k]: e.target.checked } })} /><span /></span>
              <span>{label}<InfoTip text={hint} /></span>
            </label>
          ))}
        </div>
        {s.simulate.payments && (
          <label className="check sec-toggle">
            <span className="switch"><input type="checkbox" checked={!!s.auto_pay} disabled={!edit} onChange={(e) => save({ auto_pay: e.target.checked })} /><span /></span>
            <span><strong>{tx("Betalingen meteen als betaald afronden")}<InfoTip text="Geen betaalpagina: elke betaling van de webshop, abonnementen of donaties lijkt direct gelukt, alsof de klant heeft betaald. Uit = je kiest zelf op de betaalpagina hoe de betaling afloopt." /></strong></span>
          </label>
        )}
        {s.simulate.payments && <div className="pay-targets">
          <span className="muted">{tx("Geldt voor wat aan staat")}:</span>
          {pay.targets.map((t) => <span key={t.key} className={`badge ${t.on ? "ok" : "off"}`} title={t.on ? tx("Aan: betaalt via de simulatie") : tx("Uit")}>{tx(t.label)}</span>)}
          <span className="muted">· {tx("Gesimuleerd als")} <strong>{pay.provider === "stripe" ? "Stripe" : "Mollie"}</strong></span>
        </div>}
        <div className="theme-grid">
          <label>{tx("Vaste verificatiecode")}<InfoTip text="leeg = willekeurig (zie postvak)" />
            <input value={s.fixed_code} inputMode="numeric" maxLength={6} placeholder={tx("bv. 123456")} disabled={!edit} onChange={(e) => setS({ ...s, fixed_code: e.target.value })} onBlur={(e) => save({ fixed_code: e.target.value })} />
          </label>
          <label>{tx("Land van alle bezoekers")}<InfoTip text="bij gesimuleerde landcontrole" />
            <select value={s.geo_country} disabled={!edit} onChange={(e) => save({ geo_country: e.target.value })}>
              {codes.map((c) => <option key={c} value={c}>{names[c]} ({c})</option>)}
            </select>
          </label>
        </div>
      </Collapsible>

      <Collapsible id="sandbox-codes" title={<>{tx("Verificatiecodes en e-mail testen")}<InfoTip text="Wat gebeurt er met codes en berichten (aanmelden, inloggen, e-mail en sms) zolang de sandbox aan staat?" /></>}>
        <div className="vis-options">{[
          ["screen", "Code in het scherm tonen", "Er wordt niets verstuurd. De code staat in het verificatiescherm met een knop Invullen, zodat je de flow snel test."],
          ["mailbox", "Naar het sandbox-postvak", "Niet echt verstuurd: e-mail en sms komen in het sandbox-postvak hieronder."],
          ["send", "Echt versturen", "E-mail en sms gaan echt naar het adres of nummer, via je gekoppelde diensten. Zo test je ook de bezorging."],
        ].map(([k, label, hint]) => {
          const cur = s.code_on_screen ? "screen" : s.simulate.email ? "mailbox" : "send";
          return (
            <label key={k} className={`card vis ${cur === k ? "active" : ""}`}>
              <input type="radio" name="codes" disabled={!edit} checked={cur === k} onChange={() => save({ code_on_screen: k === "screen", simulate: { email: k !== "send", sms: k !== "send" } })} />
              <span><strong>{tx(label)}<InfoTip text={hint} /></strong></span>
            </label>
          );
        })}</div>
        {!s.code_on_screen && !s.simulate.email && <div className="alert">{tx("Let op: e-mail en sms worden nu echt verstuurd, ook al staat de sandbox aan.")}</div>}
      </Collapsible>

      <Collapsible id="sandbox-override" title={<>{tx("Override (uitzonderingen op de regels)")}<InfoTip text="Uitzonderingen op de beveiligingsregels, handig om te testen of voor vaste testaccounts." /></>}>
        <label className="check sec-toggle">
          <span className="switch"><input type="checkbox" checked={s.override_on !== false} disabled={!edit} onChange={(e) => save({ override_on: e.target.checked })} /><span /></span>
          <span><strong>{tx("Override gebruiken")}<InfoTip text="Uit = de lijst hieronder telt niet mee: ook deze adressen doen de verificatie, ook als de sandbox aan staat." /></strong></span>
        </label>
        <label>{tx("E-mailadressen zonder verificatie")}<InfoTip text="Deze adressen hoeven geen verificatie te doen, ook al wordt die gevraagd: niet bij aanmelden (geen e-mail- of sms-code), niet bij inloggen (geen 2-staps code, geen bevestiging van het e-mailadres) en de verplichte 2-staps-instelling wordt overgeslagen. Gescheiden door een komma." />
          <input value={mails} disabled={!edit} placeholder="test@voorbeeld.nl, demo@voorbeeld.nl" onChange={(e) => setMails(e.target.value)} onBlur={() => save({ override_emails: mails })} />
        </label>
        <label className="check sec-toggle">
          <span className="switch"><input type="checkbox" checked={!!s.override_always} disabled={!edit} onChange={(e) => save({ override_always: e.target.checked })} /><span /></span>
          <span><strong>{tx("Ook actief als de sandbox uit staat")}<InfoTip text="Uit = de override werkt alleen zolang de sandbox aan staat. Aan = ook op de echte website; gebruik dit alleen voor adressen van jezelf." /></strong></span>
        </label>
        {s.override_always && mails.trim() && !s.enabled && <div className="alert">{tx("Let op: de override is nu actief op de echte website. Deze adressen kunnen zonder verificatie inloggen en zich aanmelden.")}</div>}
      </Collapsible>

      {payments.length > 0 && <Collapsible id="sandbox-payments" title={tx("Gesimuleerde betalingen ({0})", payments.length)}>
        <div className="int-list" style={{ marginTop: "1rem" }}>
          {payments.map((p) => (
            <div className="card int-item" key={p.ref}>
              <div className="int-main">
                <strong>{money(p)} <span className={`badge ${STATUS[p.status][1]}`} style={{ marginLeft: ".4rem" }}>{STATUS[p.status][0]}</span></strong>
                <span className="muted">{p.description || "—"} · {p.provider === "stripe" ? tx("Stripe") : tx("Mollie")} · <code>{p.ref}</code></span>
                {open === p.ref && p.events.map((e, i) => <small key={i} className="muted">{new Date(e.at).toLocaleString("nl-NL")}: {e.text}</small>)}
              </div>
              <div className="int-actions">
                <button className="btn sm" onClick={() => setOpen(open === p.ref ? null : p.ref)}>{tx("Gebeurtenissen")}</button>
                {p.status === "open" && <a className="btn sm" href={p.checkout_path} target="_blank" rel="noreferrer">{tx("Betaalpagina")}</a>}
                {p.status === "open" && edit && ["paid", "failed", "canceled", "expired"].map((o) => (
                  <button key={o} className="btn sm" onClick={() => run(() => api(`/sandbox/payments/${p.ref}/outcome/`, { method: "POST", body: { outcome: o } }))}>{STATUS[o][0]}</button>
                ))}
                {p.status === "paid" && edit && <button className="btn sm" onClick={() => run(() => api(`/sandbox/payments/${p.ref}/outcome/`, { method: "POST", body: { outcome: "refunded" } }))}>{tx("Terugbetalen")}</button>}
              </div>
            </div>
          ))}
          {!payments.length && <p className="muted">{tx("Nog geen gesimuleerde betalingen.")}</p>}
        </div>
        {payments.length > 0 && L >= 3 && <button className="btn sm danger" style={{ marginTop: ".75rem" }} onClick={async () => (await confirmDialog(tx("Alle gesimuleerde betalingen wissen?"), { danger: true })) && run(() => api("/sandbox/clear/", { method: "POST", body: { what: "payments" } }))}>{tx("Alles wissen")}</button>}
      </Collapsible>}

      <Collapsible id="sandbox-inbox" title={tx("Sandbox-postvak: e-mail en sms ({0})", messages.length)}>
        <p className="muted" style={{ marginTop: 0 }}>{tx("Berichten die het systeem zou versturen. Hier vind je bijvoorbeeld de verificatiecode.")} <button className="btn sm" onClick={loadData}>{tx("Verversen")}</button></p>
        <div className="int-list">
          {messages.map((m) => (
            <div className="inbox-msg" key={m.id}>
              <span><span className={`badge ${m.kind === "sms" ? "ok" : "off"}`}>{m.kind === "sms" ? "SMS" : tx("E-mail")}</span> <strong>{m.subject || tx("(sms)")}</strong> <small className="muted">{tx("aan")} {m.to}{m.sender && tx(" · van {0}", m.sender)} · {new Date(m.created_at).toLocaleString("nl-NL")}</small></span>
              <pre>{m.body}</pre>
            </div>
          ))}
          {!messages.length && <p className="muted">{tx("Het postvak is leeg.")}</p>}
        </div>
        {messages.length > 0 && L >= 3 && <button className="btn sm danger" style={{ marginTop: ".75rem" }} onClick={() => run(() => api("/sandbox/clear/", { method: "POST", body: { what: "messages" } }))}>{tx("Postvak legen")}</button>}
      </Collapsible>
    </>
  );
}
