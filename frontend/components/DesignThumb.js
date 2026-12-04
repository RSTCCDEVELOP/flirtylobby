// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// The preview of a design file of the easy2edit creator (a picture, or the first page of a PDF), fetched with the login token: the files are private.
import { useEffect, useState } from "react";
import { apiBase, getToken } from "../lib/api";
import { IconImage } from "./Icons";

export default function DesignThumb({ x }) {
  const isImg = String(x.type).startsWith("image/");
  const [src, setSrc] = useState(isImg && x.url ? x.url : "");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (src || x.thumb === false) return undefined;
    let url = "", gone = false;
    const token = getToken();
    fetch(`${apiBase()}/api/easy2edit/creator/design/${x.id}/thumb/`, { headers: token ? { Authorization: `Token ${token}` } : {} })
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => { if (gone) return; url = URL.createObjectURL(b); setSrc(url); })
      .catch(() => { if (!gone) setFailed(true); });
    return () => { gone = true; if (url) URL.revokeObjectURL(url); };
  }, [x.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const isPdf = String(x.type).includes("pdf");
  if (src && !failed) return (
    <span style={{ position: "relative", width: "100%", height: "100%", display: "block" }}>
      <img src={src} alt="" onError={() => setFailed(true)} style={{ width: "100%", height: "100%", objectFit: isPdf ? "contain" : "cover", objectPosition: "top", background: "#fff" }} />
      {isPdf && <span className="e2e-badge" style={{ position: "absolute", right: 6, bottom: 6, background: "var(--blue)", color: "#fff", borderColor: "var(--blue)", fontSize: ".7rem" }}>PDF</span>}
    </span>
  );
  return <strong>{isPdf ? "PDF" : <IconImage width={28} height={28} />}</strong>;
}
