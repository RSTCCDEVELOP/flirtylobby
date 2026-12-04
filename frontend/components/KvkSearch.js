// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api, errorText } from "../lib/api";
import { tx } from "../lib/t";
import { IconBriefcase, IconCheck, IconGlobe, IconInfo, IconMail, IconRefresh, IconSearch, IconUsers } from "./Icons";
import Tabs from "./Tabs";
import KitScope from "../lib/ui-kit/KitScope";
import InfoTip from "./InfoTip";

const BOX = { border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 18%, transparent)", borderRadius: "var(--e2e-radius, 12px)", padding: ".9rem 1rem", display: "grid", gap: ".8rem", background: "color-mix(in srgb, var(--blue, #2f7de1) 6%, var(--card, #fff))" };
const SOCIAL = { linkedin: "LinkedIn", facebook: "Facebook", instagram: "Instagram", x: "X", youtube: "YouTube", tiktok: "TikTok" };
const KIND = { bedrijf: "Bedrijf", organisatie: "Organisatie", vereniging: "Vereniging", club: "Club" };

// The KVK Handelsregister in the entity screen. It only shows when the KVK link (Admin > API keys) is on and this person may use it: search on name, KVK number or postcode with house number,
// look at the data, and fill the whole screen with one click. When the KVK names contact persons they can be made users and linked at once (done when the entity is saved).
// asButton: only a "KVK" button; the search field is in the popup (the licence wizard). initial: the text that the search field starts with. noPersons: no tab to make users of the contact persons.
// the buttons of the popup: all the same height and width; Kiezen in its own colour (outlined), Annuleren as a quiet secondary button
const BTN = { minHeight: 38, minWidth: 110, justifyContent: "center", display: "inline-flex", alignItems: "center", gap: ".4rem", whiteSpace: "nowrap" };
const PICK = { background: "var(--card, #fff)", color: "var(--blue, #2f7de1)", border: "1.5px solid var(--blue, #2f7de1)", fontWeight: 600 };
const SECOND = { background: "transparent", color: "var(--text, inherit)", border: "1px solid var(--line, rgba(0,0,0,.18))" };

export default function KvkSearch({ onFill, canEdit, asButton = false, initial = "", noPersons = false }) {
  const [linked, setLinked] = useState(null);
  const [linkState, setLinkState] = useState("");  // "off": no KVK link on; "nokey": the link is on but has no key yet
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [results, setResults] = useState(null); // null = popup closed (as a button: no results yet)
  const [open, setOpen] = useState(false); // as a button: the popup is open
  const [err, setErr] = useState("");
  const [ptab, setPtab] = useState("general");
  const [online, setOnline] = useState({ busy: false, res: null, err: "", site: "" }); // the Online tab: the update button searches the internet
  const [pick, setPick] = useState(null); // { row, fields, kind, persons: [{first_name, last_name, role, email, phone, on}] }

  useEffect(() => { api("/entities/kvk/status/").then((r) => { setLinked(!!r.linked); setLinkState(r.state || ""); }).catch(() => setLinked(false)); }, []);
  if (!canEdit || (!linked && !asButton)) return null;  // (the button always shows: without the link its popup says where to switch it on)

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
      setPtab("general");
      setOnline({ busy: false, res: null, err: "", site: row.web?.website || "" });
      setPick({ row, fields, kind: d.kind || "", persons: (d.persons || []).map((p) => ({ ...p, email: "", phone: "", on: !noPersons })) });
    } catch (x) { setErr(errorText(x)); }
    setBusy(false);
  }
  function fill() {
    const chosen = pick.persons.filter((p) => p.on);
    if (chosen.some((p) => !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(p.email))) { setErr(tx("Vul bij elke contactpersoon die je aanmaakt een geldig e-mailadres in, of zet hem uit.")); return; }
    onFill(pick.fields, pick.kind, chosen.map(({ on: _o, role: _r, ...p }) => p), pick.row.content);
    setPick(null); setResults(null); setErr(""); setOpen(false);
  }
  const setPerson = (i, patch) => setPick((p) => ({ ...p, persons: p.persons.map((x, j) => (j === i ? { ...x, ...patch } : x)) }));
  // the update button: look for the website of the company (the given one, the one OpenStreetMap has, or a likely one that names this company) and read it; what is found is added to the data
  async function searchOnline() {
    const F0 = pick.fields;
    setOnline((o) => ({ ...o, busy: true, err: "", res: null }));
    try {
      const r = await api("/entities/kvk/online/", { method: "POST", body: { name: F0.company_name, legal_name: F0.legal_name, trade_names: F0.trade_names || [], kvk: F0.registration_no, postal_code: F0.postal_code, city: F0.city, website: online.site } });
      setOnline((o) => ({ ...o, busy: false, res: r }));
      if (r.found) {
        const add = {};
        ["phone", "email", "vat_no", "website"].forEach((k) => { if (r.fields?.[k] && !F0[k]) add[k] = r.fields[k]; });
        setPick((p) => ({ ...p, fields: { ...p.fields, ...add }, row: { ...p.row, content: r.content } }));
      }
    } catch (x) { setOnline((o) => ({ ...o, busy: false, err: errorText(x) })); }
  }
  const F = pick?.fields || {};
  const C = pick?.row?.content || {};
  const sections = pick && {
    general: [[tx("Naam"), F.company_name], [tx("Juridische naam"), F.legal_name], [tx("Soort"), pick.kind ? tx(KIND[pick.kind]) : ""], [tx("Rechtsvorm"), F.legal_form], [tx("Handelsnamen"), (F.trade_names || []).join(", ")]],
    contact: [[tx("Adres"), [F.street, F.house_number].filter(Boolean).join(" ")], [tx("Postcode en plaats"), [F.postal_code, F.city].filter(Boolean).join(" ")], [tx("Land"), F.country],
              [tx("Website"), F.website], [tx("Telefoon"), F.phone], [tx("E-mail"), F.email]],
    registration: [[tx("KVK-nummer"), F.registration_no], [tx("Btw-nummer"), F.vat_no], [tx("RSIN"), F.rsin], [tx("Vestigingsnummer"), F.establishment_no], [tx("Datum van inschrijving"), F.registered_on], [tx("Aantal werkzame personen"), F.employees]],
  };
  const filled = (k) => (sections?.[k] || []).filter((r) => r[1] !== undefined && r[1] !== "" && r[1] !== null);
  const ptabs = pick ? [["general", tx("Algemeen"), <IconBriefcase key="g" />], ...(filled("contact").length ? [["contact", tx("Contact en adres"), <IconMail key="c" />]] : []),
    ["registration", tx("Registratie"), <IconInfo key="r" />], ["online", tx("Online"), <IconGlobe key="o" />],
    ...(pick.persons.length && !noPersons ? [["persons", `${tx("Contactpersonen")} (${pick.persons.length})`, <IconUsers key="p" />]] : [])] : [];
  const KV = ({ rows }) => rows.length ? (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(14rem, 1fr))", gap: ".7rem 1.2rem", padding: ".8rem 1rem", borderRadius: 10, background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", border: "1px solid var(--line, rgba(0,0,0,.1))" }}>
      {rows.map(([k, v]) => <div key={k} style={{ minWidth: 0 }}><small className="muted" style={{ display: "block" }}>{k}</small><span style={{ overflowWrap: "anywhere" }}>{v}</span></div>)}
    </div>
  ) : <p className="muted" style={{ margin: 0 }}>{tx("De KVK heeft hier geen gegevens over.")}</p>;

  const close = () => { setResults(null); setPick(null); setErr(""); setOpen(false); };
  const form = (
    <form onSubmit={search} style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) auto", gap: ".6rem", alignItems: "end" }}>
      <div className="e2e-field"><label className="e2e-label" htmlFor="kvk-q"><span>{tx("Zoeken op naam, KVK-nummer, postcode met huisnummer, website of e-mailadres")}</span></label>
        <input id="kvk-q" className="e2e-input" value={q} maxLength={80} autoFocus={asButton} onChange={(e) => setQ(e.target.value)} placeholder={tx("bv. Bakker, RST, Maarssen, 12345678, bakker.nl of info@bakker.nl")} /></div>
      <button className="e2e-btn e2e-btn--primary" style={BTN} disabled={busy}>{busy && !pick ? tx("Zoeken…") : tx("Zoeken")}</button>
    </form>
  );
  const popup = (results !== null || (asButton && open)) && (
    <div className="overlay" onClick={close} style={asButton ? { zIndex: 3100 } : undefined}>
      <div className="card modal picker" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 760 }}>
        <h2 style={{ display: "flex", alignItems: "center", gap: ".5rem" }}><IconSearch />{pick ? tx("Gegevens van de KVK") : asButton ? tx("Zoeken in het Handelsregister (KVK)") : tx("Kies een bedrijf")}</h2>
        {asButton && !pick && (linked ? form : linked === false && <div className="alert">{linkState === "nokey" ? tx("De KVK-koppeling staat aan, maar heeft nog geen sleutel. Die komt van de easy2edit-server zodra deze website is goedgekeurd. Je kunt hem ook zelf invullen bij Admin → API keys (KVK Handelsregister).") : tx("De KVK-koppeling staat uit. Zet hem aan bij Admin → API keys (KVK Handelsregister) om bedrijven te zoeken.")}</div>)}
        {err && <div className="alert">{err}</div>}
        {!pick && results !== null && (results.length ? (
          <>
                <p className="muted" style={{ margin: 0 }}>{results.length} {tx("resultaten voor")} <strong>{q}</strong>. {tx("Kies het bedrijf dat je bedoelt.")}</p>
                <div style={{ display: "grid", gap: ".45rem", maxHeight: "55vh", overflow: "auto" }}>
                  {results.map((r) => (
                    <div key={r.kvk} role="button" tabIndex={0} className="kvk-hit" aria-label={`${tx("Kiezen")}: ${r.naam}`} onClick={() => !busy && choose(r)} onKeyDown={(e) => { if ((e.key === "Enter" || e.key === " ") && !busy) { e.preventDefault(); choose(r); } }}
                      style={{ display: "flex", alignItems: "center", gap: ".8rem", padding: ".6rem .85rem", borderRadius: 10, cursor: busy ? "progress" : "pointer", background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", border: "1px solid var(--line, rgba(0,0,0,.1))" }}>
                      <div style={{ flex: 1, minWidth: 0 }}><strong>{r.naam}</strong>{r.type === "website" && <small className="muted"> ({tx("alleen de gegevens van de website")})</small>}<small className="muted" style={{ display: "block" }}>{[r.kvk, [r.straat, r.plaats].filter(Boolean).join(", ")].filter(Boolean).join(" · ")}</small></div>
                      <button type="button" className="e2e-btn" style={{ ...BTN, ...PICK }} disabled={busy} onClick={(e) => { e.stopPropagation(); choose(r); }}>{busy ? tx("Bezig…") : tx("Kiezen")}</button>
                    </div>
                  ))}
                </div>
              </>
        ) : <p className="muted" style={{ margin: 0 }}>{tx("Niets gevonden. Probeer een deel van de naam, of een KVK-nummer.")}</p>)}
        {pick && (
              <div style={{ display: "grid", gap: ".9rem" }}>
                <Tabs value={ptabs.some((t) => t[0] === ptab) ? ptab : "general"} onChange={setPtab} tabs={ptabs} />
                {ptab === "general" && <KV rows={filled("general")} />}
                {ptab === "contact" && <KV rows={filled("contact")} />}
                {ptab === "registration" && (
                  <>
                    <KV rows={filled("registration")} />
                    {(F.activities || []).length > 0 && (
                      <div style={{ display: "grid", gap: ".35rem" }}>
                        <strong>{tx("Activiteiten (SBI)")}</strong>
                        {F.activities.map((a, i) => <div key={i} style={{ display: "flex", gap: ".7rem" }}><code>{a.code}</code><span style={{ flex: 1 }}>{a.description}{a.main && <span className="e2e-badge" style={{ marginLeft: ".5rem" }}>{tx("Hoofdactiviteit")}</span>}</span></div>)}
                      </div>
                    )}
                  </>
                )}
                {ptab === "online" && (
                  <div style={{ display: "grid", gap: ".8rem" }}>
                    <div style={{ display: "flex", gap: ".6rem", alignItems: "flex-end", flexWrap: "wrap" }}>
                      <div className="e2e-field" style={{ flex: 1, minWidth: "14rem" }}><label className="e2e-label" htmlFor="kvk-site"><span>{tx("Website (leeg = zoeken)")}</span></label>
                        <input id="kvk-site" className="e2e-input" value={online.site} placeholder="bakker.nl" onChange={(e) => setOnline((o) => ({ ...o, site: e.target.value }))} /></div>
                      <button type="button" className="e2e-btn e2e-btn--primary" disabled={online.busy} onClick={searchOnline}><IconRefresh width={14} height={14} /> {online.busy ? tx("Zoeken…") : online.res ? tx("Opnieuw zoeken") : tx("Online gegevens zoeken")}</button>
                    </div>
                    {online.err && <div className="alert">{online.err}</div>}
                    {!online.res && !online.err && !online.busy && !C.url && <p className="muted" style={{ margin: 0 }}>{tx("Zoek op internet naar de website van dit bedrijf. Wat er staat (telefoon, e-mail, btw-nummer, tekst, afbeelding, social media) wordt hier getoond en bij Alles invullen meegenomen.")}</p>}
                    {online.res && !online.res.found && <div className="alert">{tx("Er is geen website gevonden die bij dit bedrijf hoort. Vul hierboven de website in als je die weet.")}</div>}
                    {online.res?.found && <div className="alert ok">{tx("Website gevonden")}: <a href={online.res.website} target="_blank" rel="noopener noreferrer">{online.res.website}</a> ({online.res.source === "opgegeven" ? tx("door jou opgegeven") : online.res.source === "OpenStreetMap" ? "OpenStreetMap" : tx("gevonden op de naam")}{online.res.why?.length && online.res.source !== "opgegeven" ? `; ${tx("klopt op")}: ${online.res.why.join(", ")}` : ""})</div>}
                    {(C.url || C.title || C.description || C.about || C.image) && (
                      <div style={{ display: "flex", gap: "1rem", alignItems: "flex-start", flexWrap: "wrap" }}>
                        {C.image && <img src={C.image} alt="" style={{ width: 150, maxHeight: 120, objectFit: "cover", borderRadius: 10, border: "1px solid var(--line, rgba(0,0,0,.12))" }} />}
                        <div style={{ flex: 1, minWidth: "14rem", display: "grid", gap: ".5rem" }}>
                          {C.title && <strong>{C.title}</strong>}
                          {C.url && <small className="muted" style={{ overflowWrap: "anywhere" }}>{C.url}</small>}
                          {C.description && <p style={{ margin: 0 }}>{C.description}</p>}
                          {C.about && <p style={{ margin: 0 }} className="muted">{C.about}</p>}
                          {Object.keys(C.social || {}).length > 0 && <div style={{ display: "flex", gap: ".5rem", flexWrap: "wrap" }}>{Object.entries(C.social).map(([k, u]) => <a key={k} className="e2e-badge" href={u} target="_blank" rel="noopener noreferrer">{SOCIAL[k] || k}</a>)}</div>}
                        </div>
                      </div>
                    )}
                    {(F.phone || F.email || F.vat_no) && <KV rows={[[tx("Telefoon"), F.phone], [tx("E-mail"), F.email], [tx("Btw-nummer"), F.vat_no]].filter((r) => r[1])} />}
                  </div>
                )}
                {ptab === "persons" && (
                  <div style={{ display: "grid", gap: ".5rem" }}>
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
              {pick && <button type="button" className="e2e-btn" style={{ ...BTN, ...SECOND, marginRight: "auto" }} onClick={() => { setPick(null); setErr(""); }}>{tx("Terug naar de resultaten")}</button>}
              <button type="button" className="e2e-btn" style={{ ...BTN, ...SECOND }} onClick={close}>{tx("Annuleren")}</button>
              {pick && <button type="button" className="e2e-btn e2e-btn--primary" style={BTN} onClick={fill}><IconCheck width={14} height={14} /> {tx("Alles invullen")}</button>}
            </div>
      </div>
    </div>
  );
  if (asButton) return (  /* a plain button (the screen around it has the styles already); the popup goes on top of the page AND of the wizard (.overlay is z-index 3000) */
    <>
      <button type="button" className="e2e-btn e2e-btn--primary" data-kvk-button style={{ whiteSpace: "nowrap", display: "inline-flex", alignItems: "center", gap: ".4rem", background: "var(--blue)", borderColor: "var(--blue)", color: "#fff" }} title={tx("Zoek het bedrijf in het Handelsregister van de KVK en vul de gegevens in (alleen voor superadmins)")}
        onClick={() => { setQ((x) => x || String(initial || "").slice(0, 80)); setErr(""); setOpen(true); }}><IconSearch width={14} height={14} /> {tx("Zoeken in KVK")}</button>
      {popup && typeof document !== "undefined" && createPortal(<KitScope tag="ui-card"><div style={{ position: "relative", zIndex: 3100 }}>{popup}</div></KitScope>, document.body)}
    </>
  );
  return (
    <KitScope tag="ui-card">
      <section style={BOX} data-help={tx("Zoek een Nederlands bedrijf in het Handelsregister van de KVK en vul alle gegevens in één keer in. Zoeken kost niets; de gegevens ophalen als je een bedrijf kiest kost de KVK een paar cent.")}>
        <h4 style={{ margin: 0, fontSize: ".95rem", display: "flex", alignItems: "center", gap: ".45rem" }}><IconSearch />{tx("Zoeken in het Handelsregister (KVK)")}<InfoTip text="Zet een komma en een plaats achter de naam om alleen in die plaats te zoeken, bijvoorbeeld RST, Maarssen. Bij een website of e-mailadres wordt de website gelezen: telefoon, e-mail en btw-nummer worden dan ook ingevuld. Zoeken op een telefoonnummer kan niet." /></h4>
        {form}
        {err && results === null && <div className="alert">{err}</div>}
      </section>
      {popup}
    </KitScope>
  );
}
