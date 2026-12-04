// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useRef, useState } from "react";
import { api, errorText, mediaUrl } from "../lib/api";
import { tx } from "../lib/t";
import { IconImage, IconSearch, IconTrash } from "./Icons";
import MediaPicker from "./MediaPicker";

// One picture (a logo, a photo of a person): a drop zone (drag a file onto it or click to choose one), a choice from the media library,
// and a search on the internet (find: async () => [url]; take: async (url) => address in the media library) that shows what it found to choose from.
// The picture has a remove and a replace button. round: a round photo (a person).
export default function ImageDrop({ value, onChange, find = null, take = null, findLabel = "Zoek op internet", findHint = "", round = false, size = 120 }) {
  const fileRef = useRef(null);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [lib, setLib] = useState(false);
  const [found, setFound] = useState(null);  // the pictures found on the internet
  const upload = async (files) => {
    const f = [...(files || [])].find((x) => x.type.startsWith("image/") || /\.ico$/i.test(x.name));
    if (!f) { setErr(tx("Kies een afbeelding.")); return; }
    setBusy("upload"); setErr("");
    const fd = new FormData();
    fd.append("files", f);
    try {
      const r = await api("/media/upload/", { method: "POST", body: fd });
      if (r.items?.[0]) onChange(r.items[0].url); else setErr((r.errors || []).join(" ") || tx("Uploaden mislukt."));
    } catch (e) { setErr(errorText(e)); }
    setBusy("");
  };
  const search = async () => {
    setBusy("find"); setErr(""); setFound(null);
    try { const list = await find(); setFound(list); if (!list.length) setErr(tx("Niets gevonden op internet.")); } catch (e) { setErr(errorText(e)); }
    setBusy("");
  };
  const choose = async (url) => {
    setBusy("take"); setErr("");
    try { onChange(await take(url)); setFound(null); } catch (e) { setErr(errorText(e)); }
    setBusy("");
  };
  const box = { width: size, height: size, borderRadius: round ? "50%" : 14, flex: "none", display: "grid", placeItems: "center", overflow: "hidden" };
  const line = "var(--e2e-line, var(--line, rgba(0,0,0,.14)))";
  return (
    <div style={{ display: "grid", gap: ".8rem", padding: ".9rem 1rem", borderRadius: 14, border: `1px solid ${line}`, background: "color-mix(in srgb, var(--blue) 3%, var(--card, #fff))" }}>
      <div style={{ display: "flex", gap: "1.1rem", alignItems: "center", flexWrap: "wrap" }}>
        <div role="button" tabIndex={0} aria-label={tx("Sleep een afbeelding hierheen of klik om er een te kiezen")}
          onClick={() => fileRef.current?.click()} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") fileRef.current?.click(); }}
          onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files); }}
          style={{ ...box, cursor: "pointer", transition: "border-color .15s, background .15s", border: value ? `1px solid ${line}` : `2px dashed ${over ? "var(--blue)" : "color-mix(in srgb, var(--blue) 45%, transparent)"}`,
            background: over ? "color-mix(in srgb, var(--blue) 12%, #fff)" : "#fff", boxShadow: value ? "0 1px 3px rgba(0,0,0,.08)" : "none" }}>
          {value ? <img src={mediaUrl(value)} alt="" style={{ width: "100%", height: "100%", objectFit: round ? "cover" : "contain", padding: round ? 0 : 8 }} />
            : <span style={{ display: "grid", justifyItems: "center", gap: ".3rem", color: "var(--blue)", textAlign: "center", padding: ".5rem" }}>
                <IconImage />
                <span style={{ fontSize: ".72rem", lineHeight: 1.25, color: "var(--muted, #667)" }}>{busy === "upload" ? tx("Uploaden…") : tx("Sleep een afbeelding hierheen of klik")}</span>
              </span>}
        </div>
        <input ref={fileRef} type="file" accept="image/*,.ico" hidden onChange={(e) => { upload(e.target.files); e.target.value = ""; }} />
        <div style={{ display: "grid", gap: ".45rem", flex: "1 1 240px", minWidth: 0 }}>
          <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap", alignItems: "center" }}>
            {find && <button type="button" className="e2e-btn e2e-btn--sm" style={{ background: "var(--blue)", borderColor: "var(--blue)", color: "#fff", display: "inline-flex", alignItems: "center", gap: ".35rem" }} disabled={!!busy} onClick={search}><IconSearch width={13} height={13} /> {busy === "find" ? tx("Zoeken…") : tx(findLabel)}</button>}
            <button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" disabled={!!busy} onClick={() => setLib(true)}>{tx("Uit de mediabibliotheek")}</button>
            {value && <button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" disabled={!!busy} onClick={() => fileRef.current?.click()}>{tx("Vervangen")}</button>}
            {value && <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" style={{ display: "inline-flex", alignItems: "center", gap: ".3rem" }} onClick={() => onChange("")}><IconTrash width={13} height={13} /> {tx("Verwijderen")}</button>}
          </div>
          <span className="e2e-hint">{findHint ? tx(findHint) : tx("Sleep een bestand op het vak of klik erop om er een te kiezen.")}</span>
          {err && <span className="e2e-error">{err}</span>}
        </div>
      </div>
      {found?.length > 0 && (
        <div style={{ display: "grid", gap: ".55rem", paddingTop: ".75rem", borderTop: `1px solid ${line}` }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: ".6rem", flexWrap: "wrap" }}>
            <strong style={{ fontSize: ".85rem" }}>{tx("Gevonden op internet: klik op de juiste afbeelding om die te koppelen.")}</strong>
            <button type="button" className="e2e-btn e2e-btn--ghost e2e-btn--sm" onClick={() => setFound(null)}>{tx("Geen van deze")}</button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(110px, 1fr))", gap: ".6rem" }}>
            {found.map((u) => (
              <button key={u} type="button" disabled={!!busy} onClick={() => choose(u)} title={u} className="imgdrop-pick"
                style={{ aspectRatio: "1 / 1", borderRadius: round ? "50%" : 12, overflow: "hidden", border: `1px solid ${line}`, background: "#fff", padding: round ? 0 : 8, cursor: "pointer", boxShadow: "0 1px 3px rgba(0,0,0,.06)" }}>
                <img src={u} alt="" style={{ width: "100%", height: "100%", objectFit: round ? "cover" : "contain" }} onError={(e) => { e.currentTarget.parentElement.style.display = "none"; }} />
              </button>
            ))}
          </div>
          {busy === "take" && <span className="e2e-hint">{tx("Bezig met koppelen…")}</span>}
        </div>
      )}
      {lib && <MediaPicker onPick={(it) => { onChange(it.url); setLib(false); }} onClose={() => setLib(false)} />}
    </div>
  );
}
