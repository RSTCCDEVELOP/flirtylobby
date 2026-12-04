// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// One easy2edit order as its customer sees it (Mijn easy2edit-order): the stages, the key and the code, how it works, the design files and the updates.
// The same view is used by the reseller and the superadmin who open the order in the creator (staff): they also set the stage and write to the customer.
// The customer writes to his reseller in the same place. onUpdate({stage, text, notify}) / onMessage(text) -> a promise of true when done.
import { useState } from "react";
import { downloadFile } from "../lib/api";
import { tx } from "../lib/t";
import DesignThumb from "./DesignThumb";

export const nlDate = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("-") : "");
export const STATUS = { quote: "Offerte", open: "Klaar om te installeren", used: "Geïnstalleerd", expired: "Code verlopen", cancelled: "Ingetrokken" };

export default function OrderView({ o, staff = false, busy = false, onUpdate, onMessage, actions = null }) {
  const st = o.stages || [];
  const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
  const [stage, setStage] = useState(o.stage);
  const [text, setText] = useState("");
  const [notify, setNotify] = useState(true);
  const send = async () => {
    const done = staff ? await onUpdate?.({ stage, text, notify }) : await onMessage?.(text);
    if (done) setText("");
  };
  const chosen = Math.max(0, st.findIndex((x) => x.key === stage));
  return (
    <section className="card" style={{ display: "grid", gap: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
        <div><h2 style={{ margin: 0 }}>{o.site_name}</h2><small className="muted">{[o.company_name, o.frontend_url].filter(Boolean).join(" · ")}</small></div>
        <span className={`badge${o.status === "used" ? " ok" : ""}`}>{tx(STATUS[o.status] || o.status)}</span>
      </div>
      <ol className="wz-steps">{st.map((x, i) => {
        const idx = staff ? chosen : at;
        return <li key={x.key} className={i === idx ? "on" : i < idx ? "done" : ""}><button type="button" disabled={!staff} title={staff ? tx("Zet de order in deze fase") : undefined} onClick={() => setStage(x.key)}><span className="wz-n">{i < idx ? "✓" : i + 1}</span><span>{tx(x.label)}</span></button></li>;
      })}</ol>
      <WithDesign o={o}>
        {o.status !== "used" && o.code && (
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
      {actions && <div className="row" style={{ justifyContent: "flex-start", gap: ".5rem" }}>{actions}</div>}
      {(staff ? onUpdate : onMessage) && (
        <div className="pgs-card" style={{ display: "grid", gap: ".6rem", background: "color-mix(in srgb, var(--blue) 5%, var(--card))" }}>
          <strong>{staff ? tx("Bericht aan de klant") : tx("Bericht aan je reseller")}</strong>
          <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder={staff ? tx("Bijvoorbeeld: het design is klaar, kijk je even mee?") : tx("Een vraag of een wijziging? Schrijf het hier.")} />
          <div style={{ display: "flex", gap: ".8rem 1.2rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
            {staff ? (
              <label className="check sec-toggle" style={{ alignItems: "center" }}>
                <span className="switch"><input type="checkbox" checked={notify} onChange={(e) => setNotify(e.target.checked)} /><span /></span>
                <span>{tx("Ook mailen naar de klant")}</span>
              </label>
            ) : <small className="muted">{tx("Je reseller krijgt je bericht per e-mail.")}</small>}
            <button type="button" className="btn primary" disabled={busy || (!text.trim() && (!staff || stage === o.stage))} onClick={send}>
              {busy ? tx("Bezig…") : staff ? (stage !== o.stage ? tx("Fase en bericht opslaan") : tx("Bericht versturen")) : tx("Bericht versturen")}</button>
          </div>
        </div>
      )}
      <div style={{ display: "grid", gap: ".5rem" }}>
        <h3 style={{ margin: 0 }}>{tx("Updates")}</h3>
        {!(o.updates || []).length && <p className="muted" style={{ margin: 0 }}>{tx("Nog geen updates. Je krijgt bericht zodra er nieuws is.")}</p>}
        {(o.updates || []).map((u, i) => (
          <div key={i} className="pgs-card" style={{ display: "grid", gap: ".2rem", ...(u.from === "customer" ? { background: "color-mix(in srgb, var(--ok, #1a7f37) 7%, var(--card))" } : {}) }}>
            <small className="muted">{nlDate(u.at)} {String(u.at).slice(11, 16)}{u.by ? ` · ${u.by}` : ""}{u.from === "customer" ? ` · ${tx("klant")}` : ""}</small>
            {u.from === "customer" ? <strong>{tx("Bericht van de klant")}</strong> : <strong>{tx(st.find((x) => x.key === u.stage)?.label || u.stage)}</strong>}
            {u.text && <div style={{ whiteSpace: "pre-wrap" }}>{u.text}</div>}
          </div>
        ))}
      </div>
    </section>
  );
}

// A card with design files (pictures or PDFs the customer uploaded): two columns, the text left and the files right (a click downloads the file).
export function WithDesign({ o, children }) {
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
