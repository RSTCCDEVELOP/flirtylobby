// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useState } from "react";
import { tx } from "../lib/t";
import InfoTip from "./InfoTip";

const eur = (v) => new Intl.NumberFormat("nl-NL", { style: "currency", currency: "EUR" }).format(Number(v || 0));
const PANEL = { display: "grid", gap: ".8rem", alignContent: "start", padding: "1rem 1.1rem", borderRadius: 14, border: "1px solid color-mix(in srgb, var(--blue, #2f7de1) 14%, transparent)", background: "color-mix(in srgb, var(--blue, #2f7de1) 5%, var(--card, #fff))", minWidth: 0 };
const TH = { textAlign: "right", fontSize: ".72rem", textTransform: "uppercase", letterSpacing: ".04em", fontWeight: 600, padding: ".35rem .6rem", whiteSpace: "nowrap" };
const TD = { textAlign: "right", padding: ".45rem .6rem", whiteSpace: "nowrap", fontVariantNumeric: "tabular-nums" };

// The costs of the end users and the earnings of the reseller and the product, in totals per week, month, quarter and year. It only exists on the easy2edit main server (data = the answer of /earnings/):
// a superadmin+ sees everything, a reseller his own websites and his own earnings.
export default function EarningsView({ data }) {
  const [open, setOpen] = useState("");
  const COLS = [["week", tx("Week")], ["month", tx("Maand")], ["quarter", tx("Kwartaal")], ["year", tx("Jaar")]];
  const ROW = { fixed: tx("Licentie (software, hosting en back-ups)"), ai: tx("AI-tokens (gebruik)"), api: tx("API's (gebruik)"), total: tx("Totaal") };
  const vat = Number(data.vat_rate || 0);
  const exv = (v) => Number(v || 0) / (1 + vat / 100);
  const table = (title, rows, hint, both) => (
    <section style={PANEL}>
      <h4 style={{ margin: 0 }}>{title}{hint && <InfoTip text={hint} raw />}</h4>
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: ".9rem" }}>
          <thead><tr style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.12))" }}><th style={{ ...TH, textAlign: "left" }} />{COLS.map(([k, l]) => <th key={k} style={TH}>{l}</th>)}</tr></thead>
          <tbody>
            {["fixed", "ai", "api", "total"].map((r) => (
              <tr key={r} style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.07))", ...(r === "total" ? { fontWeight: 700, background: "color-mix(in srgb, var(--blue, #2f7de1) 7%, transparent)" } : null) }}>
                <td style={{ padding: ".45rem .6rem" }}>{ROW[r]}</td>
                {COLS.map(([k]) => <td key={k} style={TD}>{eur(rows[r][k])}{both && <small className="muted" style={{ display: "block", fontWeight: 400 }}>{eur(exv(rows[r][k]))} {tx("excl.")}</small>}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
  const t = data.totals;
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <p className="muted" style={{ margin: 0 }}>{tx("Deze gegevens staan alleen op de easy2edit-server (main). De licentie is het vaste bedrag per periode; het gebruik is wat er in de afgelopen week, maand, kwartaal en jaar aan AI-tokens en API's is gebruikt. De kosten van de eindgebruiker staan inclusief btw met eronder de prijs exclusief btw; de verdiensten zijn exclusief btw.")}</p>
      {table(tx("Kosten van de eindgebruikers"), t.costs, "", true)}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 26rem), 1fr))", gap: "1rem", alignItems: "start" }}>
        {table(tx("Verdienste van de reseller (excl. btw)"), t.reseller, tx("De reseller houdt het deel van de softwareprijs dat niet naar de producent gaat (zonder btw), de winst op de hosting en zijn deel van de marge op tokens en API's."))}
        {t.product && table(tx("Verdienste van het product (producent, excl. btw)"), t.product, tx("De producent krijgt zijn aandeel van de softwareprijs (zonder btw) en de rest van de marge op tokens en API's."))}
      </div>
      <section style={PANEL}>
        <h4 style={{ margin: 0 }}>{tx("Per website")} ({data.sites.length})</h4>
        {!data.sites.length ? <p className="muted" style={{ margin: 0 }}>{tx("Er zijn nog geen websites.")}</p> : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: ".88rem" }}>
              <thead><tr style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.12))" }}><th style={{ ...TH, textAlign: "left" }}>{tx("Website")}</th>{data.role === "superadmin+" && <th style={{ ...TH, textAlign: "left" }}>{tx("Reseller")}</th>}<th style={TH}>{tx("Kosten per maand")}</th><th style={TH}>{tx("Reseller per maand")}</th>{data.role === "superadmin+" && <th style={TH}>{tx("Product per maand")}</th>}</tr></thead>
              <tbody>
                {data.sites.map((s) => (
                  <tr key={s.id} style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.07))", cursor: "pointer" }} onClick={() => setOpen(open === s.id ? "" : s.id)}>
                    <td style={{ padding: ".45rem .6rem" }}><strong>{s.name}</strong>{s.license !== "active" && <small className="muted"> ({tx("geen actieve licentie")})</small>}<small className="muted" style={{ display: "block" }}>{s.url}</small></td>
                    {data.role === "superadmin+" && <td style={{ padding: ".45rem .6rem" }}>{s.reseller || "—"}</td>}
                    <td style={TD}>{eur(s.costs.total.month)}</td><td style={TD}>{eur(s.reseller_earnings.total.month)}</td>{data.role === "superadmin+" && <td style={TD}>{eur(s.product_earnings.total.month)}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
