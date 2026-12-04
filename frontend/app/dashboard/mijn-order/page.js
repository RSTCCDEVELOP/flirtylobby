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
import { confirmDialog } from "../../../lib/dialog";
import Creator from "../superadmin/creator/page";
import DesignThumb from "../../../components/DesignThumb";

const nlDate = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("-") : "");
const STATUS = { quote: "Offerte", open: "Klaar om te installeren", used: "Geïnstalleerd", expired: "Code verlopen" };

// The customer of the easy2edit creator: the status of his order and of the implementation of his website, the updates, the code and the key, and the PDF.
export default function MyOrder() {
  const [orders, setOrders] = useState(null);
  const [msg, setMsg] = useState("");
  const [ok, setOk] = useState("");
  const [edit, setEdit] = useState(null);  // the quote that is open in the wizard
  const [busy, setBusy] = useState(false);
  const load = () => api(`/easy2edit/creator/mine/?lang=${getLanguage()}`).then((r) => setOrders(r?.orders || [])).catch((e) => { setOrders([]); setMsg(errorText(e)); });
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const accepted = (r) => { setEdit(null); setOk(r.mailed ? tx("Bedankt voor je akkoord. De installatiecode en de licentiesleutel zijn gemaild naar {0}.", r.mailed) : tx("Bedankt voor je akkoord. Je installatiecode is {0}.", r.order.code)); load(); };
  const accept = async (o) => {
    if (!(await confirmDialog(tx("Akkoord geven op deze offerte? Je krijgt daarna de installatiecode en de licentiesleutel per e-mail."), { okLabel: tx("Akkoord geven") }))) return;
    setBusy(true); setMsg("");
    try { accepted(await api(`/easy2edit/creator/quote/${o.id}/`, { method: "POST", body: { action: "accept" } })); } catch (e) { setMsg(errorText(e)); } finally { setBusy(false); }
  };
  if (!orders) return <Busy page />;
  if (edit) return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <h1 style={{ margin: 0 }}>{tx("Offerte bekijken en aanpassen")}</h1>
        <button type="button" className="btn" onClick={() => { setEdit(null); load(); }}>{tx("Terug")}</button>
      </div>
      <Creator quoteId={edit} onAccepted={accepted} />
    </div>
  );
  const pdf = (o) => downloadFile(`/easy2edit/creator/${o.id}/pdf/?lang=${getLanguage()}`, orderPdfName(o.code, o.company_name, o.frontend_url)).catch((e) => setMsg(errorText(e)));
  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div>
        <h1 style={{ marginBottom: ".2rem" }}>{tx("Mijn easy2edit-order")} <InfoTip text="Volg hier de bestelling en de implementatie van je easy2edit-website." /></h1>
      </div>
      {msg && <div className="alert">{msg}</div>}
      {ok && <div className="alert ok">{ok}</div>}
      {!orders.length && <div className="card"><p className="muted" style={{ margin: 0 }}>{tx("Je hebt geen lopende order.")}</p></div>}
      {orders.map((o) => {
        const st = o.stages || [];
        const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
        if (o.kind === "quote") return (
          <section key={o.id} className="card" style={{ display: "grid", gap: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
              <div><h2 style={{ margin: 0 }}>{o.site_name}</h2><small className="muted">{o.company_name} · {o.frontend_url}</small></div>
              <span className="badge">{tx("Offerte")}</span>
            </div>
            <WithDesign o={o}>
            <div className="pgs-card" style={{ display: "grid", gap: ".4rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
              <strong>{tx("Er staat een offerte voor je klaar")}</strong>
              <small className="muted">{tx("Bekijk de offerte en pas hem aan waar nodig: de gegevens, de installatie, het design en de hosting. Geef daarna akkoord; je krijgt dan de installatiecode en de licentiesleutel per e-mail.")}</small>
            </div>
            {!!(o.how || []).length && o.status !== "used" && (
              <div className="pgs-card" style={{ display: "grid", gap: ".4rem" }}>
                <strong>{tx("Hoe werkt het")}</strong>
                <ul style={{ margin: 0, paddingLeft: "1.1rem", display: "grid", gap: ".3rem" }}>{o.how.map((x, i) => <li key={i}>{x}</li>)}</ul>
              </div>
            )}
            </WithDesign>
            <div className="row" style={{ justifyContent: "flex-start", gap: ".5rem" }}>
              <button type="button" className="btn" onClick={() => setEdit(o.id)}>{tx("Bekijken en aanpassen")}</button>
              <button type="button" className="btn" onClick={() => pdf(o)}>{tx("PDF om te printen")}</button>
              <button type="button" className="btn primary" disabled={busy} onClick={() => accept(o)}>{busy ? tx("Bezig…") : tx("Akkoord geven")}</button>
            </div>
          </section>
        );
        return (
          <section key={o.id} className="card" style={{ display: "grid", gap: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
              <div><h2 style={{ margin: 0 }}>{o.site_name}</h2><small className="muted">{o.company_name} · {o.frontend_url}</small></div>
              <span className={`badge${o.status === "used" ? " ok" : ""}`}>{tx(STATUS[o.status] || o.status)}</span>
            </div>
            <ol className="wz-steps">{st.map((x, i) => <li key={x.key} className={i === at ? "on" : i < at ? "done" : ""}><button type="button" disabled><span className="wz-n">{i < at ? "✓" : i + 1}</span><span>{tx(x.label)}</span></button></li>)}</ol>
            <WithDesign o={o}>
            {o.status !== "used" && (
              <div className="pgs-card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".8rem 2rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
                <div><small className="muted">{tx("Licentiesleutel")}</small><div style={{ fontFamily: "ui-monospace, monospace", fontSize: "1.2rem", fontWeight: 700, whiteSpace: "nowrap" }}>{o.licence}</div></div>
                <div><small className="muted">{tx("Installatiecode")}</small><div style={{ fontFamily: "ui-monospace, monospace", fontSize: "1.5rem", fontWeight: 700, letterSpacing: ".1em", whiteSpace: "nowrap" }}>{o.code}</div></div>
                <small className="muted" style={{ flex: "1 1 200px" }}>{tx("Vul deze bij de eerste stap van de installatie in. Geldig tot {0}.", nlDate(o.expires_at))}</small>
              </div>
            )}
            {!!(o.how || []).length && o.status !== "used" && (
              <div className="pgs-card" style={{ display: "grid", gap: ".4rem" }}>
                <strong>{tx("Hoe werkt het")}</strong>
                <ul style={{ margin: 0, paddingLeft: "1.1rem", display: "grid", gap: ".3rem" }}>{o.how.map((x, i) => <li key={i}>{x}</li>)}</ul>
              </div>
            )}
            </WithDesign>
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

// A card with design files (pictures or PDFs the customer uploaded): two columns, the text left and the files right (a click downloads the file).
function WithDesign({ o, children }) {
  const files = o.design?.files || [];
  if (!files.length) return children;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem 1.4rem", alignItems: "start" }}>
      <div style={{ display: "grid", gap: "1rem", minWidth: 0 }}>{children}</div>
      <div style={{ display: "grid", gap: ".6rem" }}>
        <strong>{tx("Design")}</strong>
        <div style={{ display: "grid", gridTemplateColumns: files.length > 1 ? "repeat(auto-fill, minmax(140px, 1fr))" : "1fr", gap: ".6rem" }}>
          {files.map((x) => (
            <button key={x.id} type="button" title={x.name} onClick={() => downloadFile(`/easy2edit/creator/design/${x.id}/`, x.name).catch(() => {})}
              style={{ display: "grid", gap: ".3rem", padding: 0, border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden", background: "var(--card)", cursor: "pointer", textAlign: "left" }}>
              <span style={{ display: "grid", placeItems: "center", aspectRatio: files.length > 1 ? "3 / 4" : "4 / 3", background: "color-mix(in srgb, var(--blue) 5%, var(--card))", color: "var(--blue)" }}><DesignThumb x={x} /></span>
              <small className="muted" style={{ padding: "0 .6rem .5rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{x.name}</small>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
