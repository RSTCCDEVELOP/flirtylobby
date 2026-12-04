// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { confirmDialog } from "../lib/dialog";
import { tx } from "../lib/t";
import { IconRocket, IconX } from "./Icons";

// The tile on the dashboard of a customer of the easy2edit creator: the status of his order / the implementation of his website. Only when he has one (on the easy2edit server).
export default function MyOrderTile() {
  const [orders, setOrders] = useState([]);
  const [work, setWork] = useState([]);  // the team (a reseller or a superadmin): the orders that are not delivered yet
  useEffect(() => { api("/easy2edit/creator/mine/").then((r) => { setOrders(r?.orders || []); setWork(r?.work || []); }).catch(() => setOrders([])); }, []);
  const shown = orders.filter((o) => o.on_dashboard !== false);  // the customer can take the tile off his dashboard: the order stays under Mijn bestellingen
  const hide = async () => {
    if (!(await confirmDialog(tx("De order van je dashboard halen? Je vindt hem terug onder Mijn bestellingen, en op de orderpagina zet je hem weer terug."), { okLabel: tx("Van dashboard halen") }))) return;
    const ids = shown.map((o) => o.id);
    setOrders((x) => x.map((o) => (ids.includes(o.id) ? { ...o, on_dashboard: false } : o)));
    await Promise.all(ids.map((id) => api(`/easy2edit/creator/mine/${id}/dashboard/`, { method: "POST", body: { show: false } }).catch(() => {})));
  };
  return <>{!!shown.length && <Own orders={shown} onHide={hide} />}{!!work.length && <Work work={work} />}</>;
}

// The orders that the team still works on, until they are delivered: the newest message first; a mark where the customer waits for an answer.
function Work({ work }) {
  const waiting = work.filter((w) => w.waiting).length;
  return (
    <div className="dash-order-tile" style={{ display: "grid", gap: ".6rem", alignItems: "stretch" }}>
      <div style={{ display: "flex", alignItems: "center", gap: ".85rem" }}>
        <span className="dot-ico"><IconRocket width={20} height={20} /></span>
        <span style={{ display: "grid", gap: ".15rem", flex: 1, minWidth: 0 }}>
          <strong>{tx("Lopende opdrachten")} ({work.length})</strong>
          <small className="muted">{waiting ? tx("{0} wachten op een antwoord van je", waiting) : tx("Opdrachten die nog niet zijn opgeleverd")}</small>
        </span>
        <Link href="/dashboard/superadmin/creator" className="btn sm">{tx("Alle projecten")}</Link>
      </div>
      <div style={{ display: "grid", gap: ".35rem" }}>
        {work.slice(0, 6).map((w) => (
          <Link key={w.id} href={`/dashboard/superadmin/creator?open=${w.id}`} style={{ display: "flex", alignItems: "center", gap: ".7rem", padding: ".45rem .6rem", borderRadius: 10, background: "var(--card)", border: "1px solid var(--line)", color: "inherit", textDecoration: "none" }}>
            <span style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}><strong>{w.site_name || w.frontend_url}</strong> <small className="muted">{w.frontend_url}</small></span>
            {w.waiting && <span className="badge" style={{ background: "color-mix(in srgb, var(--blue) 18%, var(--card))" }}>{tx("Nieuw bericht")}</span>}
            {w.invoice_open && <span className="badge">{tx("Factuur nog niet verstuurd")}</span>}
            {w.to_finish && <span className="badge">{tx("Klaar om af te ronden")}</span>}
            <span className="badge">{w.kind === "quote" ? tx("Offerte") : w.completed ? tx("Project afgerond") : `${w.stage_n}/${w.stages} ${tx(w.stage_label)}`}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}

// The customer: his own order (the first one), with the stage it is in.
function Own({ orders, onHide }) {
  const o = orders[0];
  const st = o.stages || [];
  const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
  const label = tx(st[at]?.label || o.stage);
  return (
    <Link href="/dashboard/mijn-order" className="dash-order-tile">
      <span className="dot-ico"><IconRocket width={20} height={20} /></span>
      <span style={{ display: "grid", gap: ".25rem", flex: 1, minWidth: 0 }}>
        <strong>{tx("Mijn easy2edit-order")}{orders.length > 1 ? ` (${orders.length})` : ""}</strong>
        <small className="muted">{o.site_name || o.frontend_url} · {o.kind === "quote" ? tx("Er staat een offerte klaar: bekijk hem en geef akkoord") : <>{tx("Fase")}: {label}</>}{o.updates?.[0]?.text ? ` · ${o.updates[0].text.slice(0, 80)}` : ""}</small>
        <span className="dot-bar" aria-hidden="true"><i style={{ width: `${((at + 1) / Math.max(1, st.length)) * 100}%` }} /></span>
      </span>
      <span className="btn sm primary">{o.kind === "quote" ? tx("Offerte bekijken") : tx("Bekijken")}</span>
      <button type="button" className="icon-btn" title={tx("Van dashboard halen")} aria-label={tx("Van dashboard halen")} onClick={(e) => { e.preventDefault(); e.stopPropagation(); onHide(); }}><IconX width={16} height={16} /></button>
    </Link>
  );
}
