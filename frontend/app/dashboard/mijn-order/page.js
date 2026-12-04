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
import OrderView, { WithDesign } from "../../../components/OrderView";


// The customer of the easy2edit creator: the status of his order and of the implementation of his website, the updates, the code and the key, and the PDF.
export default function MyOrder() {
  const [orders, setOrders] = useState(null);
  const [msg, setMsg] = useState("");
  const [ok, setOk] = useState("");
  const [edit, setEdit] = useState(null);  // the quote that is open in the wizard
  const [busy, setBusy] = useState(false);
  const load = () => api(`/easy2edit/creator/mine/?lang=${getLanguage()}`).then((r) => setOrders(r?.orders || [])).catch((e) => { setOrders([]); setMsg(errorText(e)); });
  const poll = () => api(`/easy2edit/creator/mine/?lang=${getLanguage()}`).then((r) => r?.orders && setOrders(r.orders)).catch(() => {});  // quietly, in the background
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
  const message = async (o, m) => {  // the customer writes to his reseller ({topic, text, files})
    setBusy(true); setMsg(""); setOk("");
    try { await api(`/easy2edit/creator/mine/${o.id}/message/`, { method: "POST", body: m }); setOk(tx("Je bericht is verstuurd naar je reseller.")); load(); return true; }
    catch (e) { setMsg(errorText(e)); return false; } finally { setBusy(false); }
  };
  const answer_ = async (o, stage, key) => {  // the customer approves a task the team asked him to (remarks go in the chat)
    setBusy(true); setMsg(""); setOk("");
    try { await api(`/easy2edit/creator/mine/${o.id}/task/`, { method: "POST", body: { stage, key } }); setOk(tx("Je akkoord is doorgegeven aan je reseller.")); await poll(); return true; }
    catch (e) { setMsg(errorText(e)); return false; } finally { setBusy(false); }
  };
  const dashboard = async (o, show) => {  // the tile of the order on the dashboard: off (the order stays under Mijn bestellingen) or back on
    setOrders((x) => x.map((y) => (y.id === o.id ? { ...y, on_dashboard: show } : y)));
    try { await api(`/easy2edit/creator/mine/${o.id}/dashboard/`, { method: "POST", body: { show } }); } catch (e) { setMsg(errorText(e)); load(); }
  };
  const onDash = (o) => (
    <label className="check" style={{ display: "inline-flex", alignItems: "center", gap: ".45rem", margin: 0, fontWeight: 500 }}>
      <span className="switch"><input type="checkbox" checked={o.on_dashboard !== false} onChange={(e) => dashboard(o, e.target.checked)} /><span /></span>
      <span>{tx("Op mijn dashboard tonen")}</span>
    </label>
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
        return <OrderView key={o.id} o={o} busy={busy} onPoll={o.id === orders.find((x) => x.kind !== "quote")?.id ? poll : undefined} onMessage={(m) => message(o, m)} onAnswer={(stage, key) => answer_(o, stage, key)} actions={<>{onDash(o)}<button type="button" className="btn" onClick={() => pdf(o)}>{tx("PDF om te printen")}</button></>} />;
      })}
    </div>
  );
}
