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
import { tx } from "../lib/t";
import { IconRocket } from "./Icons";

// The tile on the dashboard of a customer of the easy2edit creator: the status of his order / the implementation of his website. Only when he has one (on the easy2edit server).
export default function MyOrderTile() {
  const [orders, setOrders] = useState([]);
  useEffect(() => { api("/easy2edit/creator/mine/").then((r) => setOrders(r?.orders || [])).catch(() => setOrders([])); }, []);
  if (!orders.length) return null;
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
    </Link>
  );
}
