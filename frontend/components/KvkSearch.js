// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { tx } from "../lib/t";
import { IconCheck, IconSearch, IconUsers } from "./Icons";
import KitScope from "../lib/ui-kit/KitScope";

const BOX = { border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 18%, transparent)", borderRadius: "var(--e2e-radius, 12px)", padding: ".9rem 1rem", display: "grid", gap: ".8rem", background: "color-mix(in srgb, var(--blue, #2f7de1) 6%, var(--card, #fff))" };
const KIND = { bedrijf: "Bedrijf", organisatie: "Organisatie", vereniging: "Vereniging", club: "Club" };

// The KVK Handelsregister in the entity screen. It only shows when the KVK link (Admin > API keys) is on and this person may use it: search on name, KVK number or postcode with house number,
// look at the data, and fill the whole screen with one click. When the KVK names contact persons they can be made users and linked at once (done when the entity is saved).
export default function KvkSearch({ onFill, canEdit }) {
  const [linked, setLinked] = useState(null);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [results, setResults] = useState(null); // null = popup closed
  const [err, setErr] = useState("");
  const [pick, setPick] = useState(null); // { row, fields, kind, persons: [{first_name, last_name, role, email, phone, on}] }

  useEffect(() => { api("/entities/kvk/status/").then((r) => setLinked(!!r.linked)).catch(() => setLinked(false)); }, []);
  if (!canEdit || !linked) return null;

  async function search(e) {
    e?.preventDefault();
    if (q.replace(/\s/g, "").length < 3) { setErr(tx("Typ minstens 3 tekens: een naam, een KVK-nummer of een postcode met huisnummer.")); return; }
    setBusy(true); setErr(""); setPick(null);
    try { setResults((await api("/entities/kvk/search/", { method: "POST", body: { q } })).results || []); }
    catch (x) { setErr(errorText(x)); setResults(null); }
    setBusy(false);
  }
  async function choose(row) {
    setBusy(true); setErr("");
    try {
      let d = { fields: {}, persons: [], kind: "" };
      if (row.kvk) d = await api("/entities/kvk/profile/", { method: "POST", body: { kvk: row.kvk } });
      // the website gives what the KVK does not have (phone, e-mail, VAT number); the KVK wins for the name and the address
      const fields = { ...(row.web || {}), ...(d.fields || {}) };
      if (row.web?.phone) fields.phone = row.web.phone;
      if (row.web?.email) fields.email = row.web.email;
      if (row.web?.vat_no) fields.vat_no = row.web.vat_no;
      setPick({ row, fields, kind: d.kind || "", persons: (d.persons || []).map((p) => ({ ...p, email: "", phone: "", on: true })) });
    } catch (x) { setErr(errorText(x)); }
    setBusy(false);
  }
  function fill() {
    const chosen = pick.persons.filter((p) => p.on);
    if (chosen.some((p) => !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(p.email))) { setErr(tx("Vul bij elke contactpersoon die je aanmaakt een geldig e-mailadres in, of zet hem uit.")); return; }
    onFill(pick.fields, pick.kind, chosen.map(({ on: _o, role: _r, ...p }) => p), pick.row.content);
    setPick(null); setResults(null); setErr("");
  }
  const setPerson = (i, patch) => setPick((p) => ({ ...p, persons: p.persons.map((x, j) => (j === i ? { ...x, ...patch } : x)) }));
  const F = pick?.fields || {};
  const rows = pick && [
    [tx("Naam"), F.company_name], [tx("Juridische naam"), F.legal_name], [tx("KVK-nummer"), F.registration_no], [tx("Rechtsvorm"), F.legal_form],
    [tx("Adres"), [F.street, F.house_number].filter(Boolean).join(" ")], [tx("Postcode en plaats"), [F.postal_code, F.city].filter(Boolean).join(" ")], [tx("Land"), F.country], [tx("Website"), F.website], [tx("Telefoon"), F.phone], [tx("E-mail"), F.email], [tx("Btw-nummer"), F.vat_no],
    [tx("Handelsnamen"), (F.trade_names || []).join(", ")], [tx("Soort"), pick.kind ? tx(KIND[pick.kind]) : ""],
    [tx("RSIN"), F.rsin], [tx("Vestigingsnummer"), F.establishment_no], [tx("Datum van inschrijving"), F.registered_on], [tx("Aantal werkzame personen"), F.employees],
    [tx("Activiteiten (SBI)"), (F.activities || []).map((a) => `${a.code} ${a.description}`).join("; ")],
  ].filter((r) => r[1]);

  const close = () => { setResults(null); setPick(null); setErr(""); };
  return (
    <KitScope tag="ui-card">
      <section style={BOX} data-help={tx("Zoek een Nederlands bedrijf in het Handelsregister van de KVK en vul alle gegevens in één keer in. Zoeken kost niets; de gegevens ophalen als je een bedrijf kiest kost de KVK een paar cent.")}>
        <h4 style={{ margin: 0, fontSize: ".95rem", display: "flex", alignItems: "center", gap: ".45rem" }}><IconSearch />{tx("Zoeken in het Handelsregister (KVK)")}</h4>
        <form onSubmit={search} style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) auto", gap: ".6rem", alignItems: "end" }}>
          <div className="e2e-field"><label className="e2e-label" htmlFor="kvk-q"><span>{tx("Zoeken op naam, KVK-nummer, postcode met huisnummer, website of e-mailadres")}</span></label>
            <input id="kvk-q" className="e2e-input" value={q} maxLength={80} onChange={(e) => setQ(e.target.value)} placeholder={tx("bv. Bakker, RST, Maarssen, 12345678, bakker.nl of info@bakker.nl")} /></div>
          <button className="e2e-btn e2e-btn--primary" disabled={busy}>{busy && !pick ? tx("Zoeken…") : tx("Zoeken")}</button>
        </form>
        <small className="muted">{tx("Zet een komma en een plaats achter de naam om alleen in die plaats te zoeken, bijvoorbeeld RST, Maarssen. Bij een website of e-mailadres wordt de website gelezen: telefoon, e-mail en btw-nummer worden dan ook ingevuld. Zoeken op een telefoonnummer kan niet.")}</small>
        {err && results === null && <div className="alert">{err}</div>}
      </section>
      {results !== null && (
        <div className="overlay" onClick={close}>
          <div className="card modal picker" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 760 }}>
            <h2 style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><IconSearch />{pick ? tx("Gegevens van de KVK") : tx("Kies een bedrijf")}</h2>
            {err && <div className="alert">{err}</div>}
            {!pick && (results.length ? (
              <>
                <p className="muted" style={{ margin: 0 }}>{results.length} {tx("resultaten voor")} <strong>{q}</strong>. {tx("Kies het bedrijf dat je bedoelt.")}</p>
                <div style={{ display: "grid", gap: ".45rem", maxHeight: "55vh", overflow: "auto" }}>
                  {results.map((r) => (
                    <div key={r.kvk} style={{ display: "flex", alignItems: "center", gap: ".8rem", padding: ".6rem .85rem", borderRadius: 10, background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", border: "1px solid var(--line, rgba(0,0,0,.1))" }}>
                      <div style={{ flex: 1, minWidth: 0 }}><strong>{r.naam}</strong>{r.type === "website" && <small className="muted"> ({tx("alleen de gegevens van de website")})</small>}<small className="muted" style={{ display: "block" }}>{[r.kvk, [r.straat, r.plaats].filter(Boolean).join(", ")].filter(Boolean).join(" · ")}</small></div>
                      <button type="button" className="e2e-btn e2e-btn--sm" disabled={busy} onClick={() => choose(r)}>{busy ? tx("Bezig…") : tx("Kiezen")}</button>
                    </div>
                  ))}
                </div>
              </>
            ) : <p className="muted" style={{ margin: 0 }}>{tx("Niets gevonden. Probeer een deel van de naam, of een KVK-nummer.")}</p>)}
            {pick && (
              <div style={{ display: "grid", gap: ".8rem" }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(14rem, 1fr))", gap: ".6rem 1.2rem", padding: ".8rem 1rem", borderRadius: 10, background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", border: "1px solid var(--line, rgba(0,0,0,.1))" }}>
                  {rows.map(([k, v]) => <div key={k} style={{ minWidth: 0 }}><small className="muted" style={{ display: "block" }}>{k}</small><span style={{ overflowWrap: "anywhere" }}>{v}</span></div>)}
                </div>
                {pick.persons.length > 0 && (
                  <div style={{ display: "grid", gap: ".5rem" }}>
                    <strong style={{ display: "flex", alignItems: "center", gap: ".4rem" }}><IconUsers width={15} height={15} />{tx("Contactpersonen")}</strong>
                    <p className="muted" style={{ margin: 0 }}>{tx("De KVK noemt deze personen. Wil je ze ook als gebruiker aanmaken en direct aan dit bedrijf koppelen? Vul hun e-mailadres in; dat gebeurt bij het opslaan.")}</p>
                    {pick.persons.map((p, i) => (
                      <div key={i} style={{ display: "grid", gridTemplateColumns: "auto minmax(0, 1fr) minmax(0, 1.2fr)", gap: ".7rem", alignItems: "center" }}>
                        <label className="e2e-switch"><input type="checkbox" checked={p.on} onChange={(e) => setPerson(i, { on: e.target.checked })} /></label>
                        <span><strong>{[p.first_name, p.last_name].filter(Boolean).join(" ")}</strong>{p.role && <small className="muted" style={{ display: "block" }}>{p.role}</small>}</span>
                        <input className="e2e-input" type="email" disabled={!p.on} value={p.email} placeholder={tx("E-mailadres")} onChange={(e) => setPerson(i, { email: e.target.value })} />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
            <div style={{ display: "flex", gap: ".6rem", justifyContent: "flex-end", borderTop: "1px solid var(--line, rgba(0,0,0,.12))", paddingTop: ".8rem" }}>
              {pick && <button type="button" className="e2e-btn" style={{ marginRight: "auto" }} onClick={() => { setPick(null); setErr(""); }}>{tx("Terug naar de resultaten")}</button>}
              <button type="button" className="e2e-btn" onClick={close}>{tx("Annuleren")}</button>
              {pick && <button type="button" className="e2e-btn e2e-btn--primary" onClick={fill}><IconCheck width={14} height={14} /> {tx("Alles invullen")}</button>}
            </div>
          </div>
        </div>
      )}
    </KitScope>
  );
}
