// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { Busy } from "../../../components/PageLoader";
import { api, downloadFile, errorText } from "../../../lib/api";
import { getLanguage, tx } from "../../../lib/t";
import InfoTip from "../../../components/InfoTip";
import { orderPdfName } from "../../../lib/orderpdf";

const nlDate = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("-") : "");
const STATUS = { open: "Klaar om te installeren", used: "Geïnstalleerd", expired: "Code verlopen" };

// The customer of the easy2edit creator: the status of his order and of the implementation of his website, the updates, the code and the key, and the PDF.
export default function MyOrder() {
  const [orders, setOrders] = useState(null);
  const [msg, setMsg] = useState("");
  useEffect(() => { api("/easy2edit/creator/mine/").then((r) => setOrders(r?.orders || [])).catch((e) => { setOrders([]); setMsg(errorText(e)); }); }, []);
  if (!orders) return <Busy page />;
  const pdf = (o) => downloadFile(`/easy2edit/creator/${o.id}/pdf/?lang=${getLanguage()}`, orderPdfName(o.code, o.company_name, o.frontend_url)).catch((e) => setMsg(errorText(e)));
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div>
        <h1 style={{ marginBottom: ".2rem" }}>{tx("Mijn easy2edit-order")} <InfoTip text="Volg hier de bestelling en de implementatie van je easy2edit-website." /></h1>
      </div>
      {msg && <div className="alert">{msg}</div>}
      {!orders.length && <div className="card"><p className="muted" style={{ margin: 0 }}>{tx("Je hebt geen lopende order.")}</p></div>}
      {orders.map((o) => {
        const st = o.stages || [];
        const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
        return (
          <section key={o.id} className="card" style={{ display: "grid", gap: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
              <div><h2 style={{ margin: 0 }}>{o.site_name}</h2><small className="muted">{o.company_name} · {o.frontend_url}</small></div>
              <span className={`badge${o.status === "used" ? " ok" : ""}`}>{tx(STATUS[o.status] || o.status)}</span>
            </div>
            <ol className="wz-steps">{st.map((x, i) => <li key={x.key} className={i === at ? "on" : i < at ? "done" : ""}><button type="button" disabled><span className="wz-n">{i < at ? "✓" : i + 1}</span><span>{tx(x.label)}</span></button></li>)}</ol>
            {o.status !== "used" && (
              <div className="pgs-card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".8rem 2rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
                <div><small className="muted">{tx("Licentiesleutel")}</small><div style={{ fontFamily: "ui-monospace, monospace", fontSize: "1.2rem", fontWeight: 700, whiteSpace: "nowrap" }}>{o.licence}</div></div>
                <div><small className="muted">{tx("Installatiecode")}</small><div style={{ fontFamily: "ui-monospace, monospace", fontSize: "1.5rem", fontWeight: 700, letterSpacing: ".1em", whiteSpace: "nowrap" }}>{o.code}</div></div>
                <small className="muted" style={{ flex: "1 1 200px" }}>{tx("Vul deze bij de eerste stap van de installatie in. Geldig tot {0}.", nlDate(o.expires_at))}</small>
              </div>
            )}
            <div className="row" style={{ justifyContent: "flex-start" }}><button type="button" className="btn" onClick={() => pdf(o)}>{tx("PDF om te printen")}</button></div>
            <div style={{ display: "grid", gap: ".5rem" }}>
              <h3 style={{ margin: 0 }}>{tx("Updates")}</h3>
              {!(o.updates || []).length && <p className="muted" style={{ margin: 0 }}>{tx("Nog geen updates. Je krijgt bericht zodra er nieuws is.")}</p>}
              {(o.updates || []).map((u, i) => (
                <div key={i} className="pgs-card" style={{ display: "grid", gap: ".2rem" }}>
                  <small className="muted">{nlDate(u.at)} {String(u.at).slice(11, 16)}{u.by ? ` · ${u.by}` : ""}</small>
                  <strong>{tx(st.find((x) => x.key === u.stage)?.label || u.stage)}</strong>
                  {u.text && <div style={{ whiteSpace: "pre-wrap" }}>{u.text}</div>}
                </div>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
