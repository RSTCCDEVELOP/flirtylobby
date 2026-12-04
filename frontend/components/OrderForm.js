// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// The easy2edit order form: the system object "easy2edit-orderform" on a page of a main site (a site manager server).
// A visitor goes through the same steps as the creator (website, address, contact, installation, design, hosting) without logging in,
// confirms his e-mail address with a code and sends it: it becomes a quote of the standard reseller; he gets an e-mail with his login to look at it.
import { useEffect, useState } from "react";
import { api, apiBase, errorText } from "../lib/api";
import { tx } from "../lib/t";
import KitScope from "../lib/ui-kit/KitScope";
import { IconBriefcase, IconGrid, IconSend, IconUser } from "./Icons";
import VerifyEmail from "./VerifyEmail";

const EMPTY = { customer_type: "company", site_name: "", frontend_url: "", company_name: "", kvk: "", vat_id: "", street: "", house_number: "", postal_code: "", city: "", country: "Nederland",
  contact_first_name: "", contact_last_name: "", contact_email: "", mobile: "", phone: "", preset: "", hosting: "", renew_months: 12, design: { mode: "later", template: "" }, remark: "" };
const STEPS = [
  ["site", "Website", ["site_name", "frontend_url", "company_name"]],
  ["address", "Adres", ["street", "house_number", "postal_code", "city", "country"]],
  ["contact", "Contact", ["contact_first_name", "contact_last_name", "contact_email", "mobile"]],
  ["preset", "Standaard installatie", ["preset"]],
  ["design", "Design", ["design"]],
  ["hosting", "Hosting en periode", ["hosting", "renew_months"]],
  ["overview", "Versturen", []],
];
const PERIODS = { 1: "Per maand", 3: "Per kwartaal", 12: "Per jaar" };

export default function OrderForm() {
  const [conf, setConf] = useState(null);
  const [f, setF] = useState(EMPTY);
  const [step, setStep] = useState(0);
  const [errs, setErrs] = useState({});
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [ask, setAsk] = useState(false);  // the pop-up that confirms the e-mail address
  const [proof, setProof] = useState({ token: "", email: "" });
  const [done, setDone] = useState(null);
  useEffect(() => {
    api("/easy2edit/orderform/").then((c) => { setConf(c); setF((x) => ({ ...x, preset: x.preset || c.presets?.[0]?.key || "", hosting: x.hosting || c.hosting?.[0]?.key || "" })); }).catch(() => setConf(false));
  }, []);
  if (conf === false) return null;
  if (!conf) return <div className="muted" style={{ padding: "1rem" }}>{tx("Laden…")}</div>;
  const isPrivate = f.customer_type === "private";
  const set = (k, v) => { setF((x) => ({ ...x, [k]: v })); setErrs((x) => ({ ...x, [k]: "" })); };
  const need = (k) => !(isPrivate && k === "company_name");
  const missing = (i) => STEPS[i][2].filter((k) => need(k) && k !== "design" && !String(f[k] ?? "").trim());
  const next = () => {
    const m = missing(step);
    if (m.length) { setErrs(Object.fromEntries(m.map((k) => [k, tx("Dit veld is verplicht.")]))); return; }
    if (step === 2 && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.contact_email.trim())) { setErrs({ contact_email: tx("Vul een geldig e-mailadres in.") }); return; }
    if (step === 4 && f.design.mode === "template" && !f.design.template) { setErrs({ design: tx("Kies een template.") }); return; }
    setStep(step + 1);
  };
  const post = async (token) => {
    setBusy(true); setMsg("");
    try {
      const r = await api("/easy2edit/orderform/", { method: "POST", body: { ...f, token } });
      setDone(r);
    } catch (e) {
      if (e?.data?.verify) { setAsk(true); }
      const fe = e?.data?.errors || {};
      if (Object.keys(fe).length) {
        setErrs(fe);
        const at = STEPS.findIndex((s) => s[2].some((k) => fe[k]));
        if (at >= 0) setStep(at);
      }
      setMsg(errorText(e));
    }
    setBusy(false);
  };
  const send = () => {
    const email = f.contact_email.trim().toLowerCase();
    if (!(proof.token && proof.email === email)) { setAsk(true); return; }
    post(proof.token);
  };
  const verified = (token, email) => { setAsk(false); const e = email.trim().toLowerCase(); setProof({ token, email: e }); setF((x) => ({ ...x, contact_email: e })); post(token); };

  if (done) return (
    <KitScope tag="ui-card" bridge>
      <section className="card" style={{ display: "grid", gap: ".6rem" }}>
        <h3 style={{ margin: 0 }}>{tx("Bedankt voor je aanvraag")}</h3>
        <p style={{ margin: 0 }}>{done.mailed ? tx("We hebben je offerte voor {0} gemaild naar {1}. In de e-mail staat hoe je inlogt om de offerte te bekijken, aan te passen of akkoord te geven.", done.site_name, done.mailed) : tx("We hebben je aanvraag voor {0} ontvangen. We nemen contact met je op.", done.site_name)}</p>
      </section>
    </KitScope>
  );

  const field = (k, label, props = {}) => (
    <label key={k}>{tx(label)}{need(k) && STEPS.some((s) => s[2].includes(k)) ? " *" : ""}
      <input value={f[k] ?? ""} onChange={(e) => set(k, e.target.value)} aria-invalid={!!errs[k]} {...props} />
      {errs[k] && <small className="err">{tx(errs[k])}</small>}
    </label>
  );
  const tiles = (list, value, onPick, render) => (
    <div role="radiogroup" className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
      {list.map((x) => (
        <button type="button" role="radio" aria-checked={value === x.key} key={x.key} className={`preset opt${value === x.key ? " active" : ""}`} onClick={() => onPick(x.key)} style={{ display: "grid", gap: ".4rem", textAlign: "left", padding: ".9rem" }}>
          {render(x)}
        </button>
      ))}
    </div>
  );
  const key = STEPS[step][0];
  const preset = (conf.presets || []).find((p) => p.key === f.preset);
  const host = (conf.hosting || []).find((h) => h.key === f.hosting);
  const tpl = (conf.templates || []).find((t) => t.key === f.design.template);
  const rows = [
    ["Website", `${f.site_name} · ${f.frontend_url}`],
    [isPrivate ? "Privépersoon" : "Bedrijf", isPrivate ? `${f.contact_first_name} ${f.contact_last_name}` : [f.company_name, f.kvk && `KVK ${f.kvk}`].filter(Boolean).join(" · ")],
    ["Adres", `${f.street} ${f.house_number}, ${f.postal_code} ${f.city}, ${f.country}`],
    ["Contactpersoon", `${f.contact_first_name} ${f.contact_last_name} · ${f.contact_email} · ${f.mobile}`],
    ["Standaard installatie", preset?.name || "-"],
    ["Design", f.design.mode === "template" ? tpl?.name || "-" : tx("Later kiezen, samen met je reseller")],
    ["Hosting", `${host?.label || "-"} · ${tx(PERIODS[f.renew_months] || "")}`],
  ];
  return (
    <KitScope tag="ui-card" bridge>
      <section className="card" data-easy2edit-tag="ui-card" style={{ display: "grid", gap: "1rem" }}>
        <ol className="wz-steps">{STEPS.map(([k, l], i) => <li key={k} className={step === i ? "on" : step > i ? "done" : ""}><button type="button" disabled={i > step} onClick={() => setStep(i)}><span className="wz-n">{step > i ? "✓" : i + 1}</span><span>{tx(l)}</span></button></li>)}</ol>
        {key === "site" && <>
          {tiles([{ key: "company", l: "Bedrijf", d: "Een bedrijf of organisatie, met bedrijfsnaam en KVK-nummer.", I: IconBriefcase }, { key: "private", l: "Privépersoon", d: "Een particulier: geen bedrijfsgegevens.", I: IconUser }], f.customer_type,
            (t) => setF((x) => ({ ...x, customer_type: t, ...(t === "private" ? { company_name: "", kvk: "", vat_id: "" } : {}) })),
            (x) => <><span style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><x.I /><strong>{tx(x.l)}</strong></span><small className="muted">{tx(x.d)}</small></>)}
          <div className="form-grid">
            {field("site_name", "Naam van de website")}
            {field("frontend_url", "Adres van de website", { placeholder: "www.voorbeeld.nl" })}
            {!isPrivate && field("company_name", "Bedrijfsnaam")}
            {!isPrivate && field("kvk", "KVK-nummer")}
            {!isPrivate && field("vat_id", "Btw-nummer")}
          </div>
        </>}
        {key === "address" && <div className="form-grid">
          {field("street", "Straat")}{field("house_number", "Huisnummer")}{field("postal_code", "Postcode")}{field("city", "Plaats")}{field("country", "Land")}
        </div>}
        {key === "contact" && <div className="form-grid">
          {field("contact_first_name", "Voornaam")}{field("contact_last_name", "Achternaam")}
          {field("contact_email", "E-mailadres", { type: "email", autoComplete: "email" })}{field("mobile", "Mobiel nummer", { type: "tel", autoComplete: "tel" })}
          {field("phone", "Telefoonnummer", { type: "tel" })}
        </div>}
        {key === "preset" && tiles(conf.presets || [], f.preset, (k) => set("preset", k), (p) => <><strong>{p.name}</strong>{p.desc && <small className="muted">{p.desc}</small>}</>)}
        {key === "design" && <>
          {tiles([{ key: "later", l: "Later kiezen", d: "Je kiest het design later, samen met je reseller." }, { key: "template", l: "Een template", d: "Kies een kant-en-klaar design." }], f.design.mode,
            (m) => { setF((x) => ({ ...x, design: { ...x.design, mode: m } })); setErrs({}); }, (x) => <><strong>{tx(x.l)}</strong><small className="muted">{tx(x.d)}</small></>)}
          {f.design.mode === "template" && (
            <div className="preset-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(250px, 1fr))" }}>
              {(conf.templates || []).map((t) => (
                <button type="button" key={t.key} aria-pressed={f.design.template === t.key} className={`preset opt${f.design.template === t.key ? " active" : ""}`} onClick={() => { setF((x) => ({ ...x, design: { mode: "template", template: t.key } })); setErrs({}); }} style={{ display: "grid", gap: ".5rem", textAlign: "left", padding: ".7rem" }}>
                  <span style={{ aspectRatio: "16 / 10", borderRadius: 8, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg)" }}>
                    {t.previews ? <img src={`${apiBase()}/api/templates/${t.key}/preview/0/`} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <IconGrid />}
                  </span>
                  <strong>{t.name}</strong>
                </button>
              ))}
            </div>
          )}
          {errs.design && <small className="err">{tx(errs.design)}</small>}
        </>}
        {key === "hosting" && <>
          {tiles(conf.hosting || [], f.hosting, (k) => set("hosting", k), (h) => <><strong>{h.label}</strong>{h.desc && <small className="muted">{h.desc}</small>}</>)}
          {tiles((conf.periods || [1, 3, 12]).map((n) => ({ key: n })), f.renew_months, (n) => set("renew_months", n), (x) => <strong>{tx(PERIODS[x.key])}</strong>)}
        </>}
        {key === "overview" && <>
          <div className="pgs-card" style={{ display: "grid", gap: ".5rem" }}>
            <strong>{tx("Je aanvraag")}</strong>
            <dl style={{ display: "grid", gridTemplateColumns: "minmax(140px, max-content) 1fr", gap: ".35rem 1.2rem", margin: 0 }}>
              {rows.map(([k, v]) => <div key={k} style={{ display: "contents" }}><dt className="muted">{tx(k)}</dt><dd style={{ margin: 0, overflowWrap: "anywhere" }}>{v}</dd></div>)}
            </dl>
          </div>
          <label>{tx("Opmerking of vraag")}
            <textarea rows={3} value={f.remark} onChange={(e) => set("remark", e.target.value)} placeholder={tx("Bijvoorbeeld: wanneer de website klaar moet zijn, of wat je nog wilt weten.")} />
          </label>
          <small className="muted">{tx("Je krijgt eerst een code per e-mail om je e-mailadres te bevestigen. Daarna maken we je offerte en een account waarmee je hem bekijkt.")}</small>
        </>}
        {msg && <div className="alert">{msg}</div>}
        <div style={{ display: "flex", justifyContent: "space-between", gap: ".6rem", flexWrap: "wrap" }}>
          {step > 0 ? <button type="button" className="btn" onClick={() => setStep(step - 1)}>{tx("Vorige")}</button> : <span />}
          {key !== "overview" ? <button type="button" className="btn primary" onClick={next}>{tx("Volgende")}</button>
            : <button type="button" className="btn primary" disabled={busy} onClick={send}><IconSend /> {busy ? tx("Bezig…") : tx("Offerte aanvragen")}</button>}
        </div>
        {ask && <VerifyEmail email={f.contact_email} method="code" base="/easy2edit/orderform/verify" onVerified={verified} onClose={() => setAsk(false)} />}
      </section>
    </KitScope>
  );
}
