// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { IconCheck, IconCopy } from "./Icons";
import { tx } from "../lib/t";

// A picture in full size to look at, with a button that copies it to the clipboard. `src` is a data url or an address of the same site; `load` (optional) is an async function that returns the full size
// picture ({image: dataurl}) while `src` (the small one) is shown first.
export default function ImageLightbox({ src, title = "", load, onClose }) {
  const [big, setBig] = useState(src);
  const [state, setState] = useState("");  // "", "ok", "fail"
  useEffect(() => {
    let live = true;
    if (load) load().then((r) => { if (live && r?.image) setBig(r.image); }).catch(() => {});
    const key = (e) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", key);
    return () => { live = false; window.removeEventListener("keydown", key); };
  }, [load, onClose]);
  const copy = async () => {
    try {
      const img = new Image();
      img.crossOrigin = "anonymous";
      await new Promise((ok, no) => { img.onload = ok; img.onerror = no; img.src = big; });
      const c = document.createElement("canvas");
      c.width = img.naturalWidth; c.height = img.naturalHeight;
      c.getContext("2d").drawImage(img, 0, 0);
      const blob = await new Promise((ok) => c.toBlob(ok, "image/png"));  // the clipboard takes png
      await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
      setState("ok");
    } catch { setState("fail"); }
    setTimeout(() => setState(""), 2500);
  };
  return createPortal(
    <div className="pb-objback" style={{ zIndex: 1400 }} onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="pb-objpop" role="dialog" aria-label={title || tx("Afbeelding")} style={{ width: "min(1100px, 96vw)", maxHeight: "94vh", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div className="pb-objhead">
          <strong>{title || tx("Afbeelding")}</strong><span style={{ flex: 1 }} />
          <button type="button" className="btn sm" onClick={copy} title={tx("Kopieer naar klembord")}>{state === "ok" ? <IconCheck /> : <IconCopy />} {state === "ok" ? tx("Gekopieerd") : state === "fail" ? tx("Kopiëren lukte niet") : tx("Kopieer naar klembord")}</button>
          <button type="button" className="pb-panelx" onClick={onClose} aria-label={tx("Sluiten")}>×</button>
        </div>
        <div style={{ overflow: "auto", padding: ".8rem", display: "grid", placeItems: "center", background: "var(--card)" }}>
          <img src={big} alt={title} style={{ display: "block", maxWidth: "100%", height: "auto", borderRadius: 8 }} />
        </div>
      </div>
    </div>,
    document.body,
  );
}
