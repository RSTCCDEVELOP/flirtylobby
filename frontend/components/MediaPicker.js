// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { tx } from "../lib/t";
import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, errorText, mediaUrl } from "../lib/api";
import { MEDIA_DRAG } from "./BgGrid";

// Modal to choose an image from the media library, or upload a new one.
// STANDARD for every place where SEVERAL pictures or videos can be used (a gallery, a slider, slides, a background of up to 8 ...): pass `multiple` (and `max`, the number that still fits) and `onPickMany(items)`.
// `dock`: the chooser sits at the right and does not dim or block the screen, so the result (for example the preview of a background) stays visible and a tile can be DRAGGED from it onto a place of that result.
// The tiles are then selected one after the other (numbered, in the order they were chosen), several at once, and the button "Toevoegen" at the top right adds them all. Without `multiple` one click picks one item.
export default function MediaPicker({ onPick, onClose, dock = false, multiple = false, max = 8, onPickMany = null, onFiles = null, library = true, kind = "image", title = kind === "video" ? tx("Kies een video") : kind === "all" ? tx("Kies een afbeelding of video") : tx("Kies een afbeelding") }) {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const [tag, setTag] = useState("");  // filter on a tag
  const [tags, setTags] = useState([]); // [{tag, n}] of the library
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const [sel, setSel] = useState([]);  // multiple: the chosen items, in the order they were chosen
  const toggle = (i) => setSel((cur) => (cur.some((x) => x.id === i.id) ? cur.filter((x) => x.id !== i.id) : cur.length >= max ? cur : [...cur, i]));

  const load = useCallback(() => {
    api(`/media/?${kind === "all" ? "kind=" : `kind=${kind}`}${q ? `&q=${encodeURIComponent(q)}` : ""}${tag ? `&tag=${encodeURIComponent(tag)}` : ""}`).then((d) => { setItems(d.items); setTags(d.tags || []); }).catch((e) => setError(errorText(e)));
  }, [q, kind, tag]);
  useEffect(() => { if (library) load(); }, [load, library]);

  async function upload(e, dropped) {
    const files = dropped || [...e.target.files];
    if (e) e.target.value = "";
    if (!files.length) return;
    if (onFiles) return onFiles(files); // the screen takes the files itself (no stop in the library)
    setBusy(true);
    setError("");
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    try {
      const r = await api("/media/upload/", { method: "POST", body: fd });
      if (r.errors?.length) setError(r.errors.join(" "));
      if (multiple) { setSel((cur) => [...cur, ...r.items.filter((n) => !cur.some((x) => x.id === n.id))].slice(0, max)); load(); setBusy(false); return; }  // the new files are chosen too
      if (r.items.length === 1 && !r.errors?.length) return onPick(r.items[0]); // single upload: use it right away
      load();
    } catch (err) { setError(errorText(err)); }
    setBusy(false);
  }

  // in document.body, above everything: the page below (rows, toolbars of the edit mode) can never paint over it
  const ui = (
    <div className={`overlay media-picker-overlay${dock ? " dock" : ""}`} onClick={dock ? undefined : onClose}>
      <div className={`card modal picker ${over ? "drop-over" : ""}`} onClick={(e) => e.stopPropagation()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOver(false); }}
        onDrop={(e) => { e.preventDefault(); setOver(false); upload(null, [...e.dataTransfer.files].filter((f) => (kind === "all" ? /^(image|video)\//.test(f.type) : f.type.startsWith(kind === "video" ? "video/" : "image/")) || /\.ico$/i.test(f.name))); }}>
        <div className="page-head" style={{ marginBottom: ".5rem" }}>
          <h2 style={{ margin: 0 }}>{title}</h2>
          <div className="row">
            {multiple && <button type="button" className="btn primary" disabled={!sel.length} onClick={() => onPickMany?.(sel)} data-help={tx("Voegt alle gekozen afbeeldingen en video's in één keer toe.")}>{tx("Toevoegen")}{sel.length ? ` (${sel.length})` : ""}</button>}
            <input ref={input} type="file" accept={kind === "video" ? "video/*" : kind === "all" ? "image/*,video/*" : "image/*"} multiple hidden onChange={upload} />
            <button className="btn primary" onClick={() => input.current.click()} disabled={busy}>{busy ? tx("Uploaden…") : tx("Uploaden")}</button>
            <button className="btn" onClick={onClose}>{tx("Sluiten")}</button>
          </div>
        </div>
        <div className="dropzone" role="button" tabIndex={0} onClick={() => input.current.click()} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current.click()}>
          <span>{kind === "video" ? tx("Sleep een video hierheen of klik om te uploaden") : tx("Sleep een bestand hierheen of klik om te uploaden")}</span>
        </div>
        {library && <input placeholder={tx("Of kies uit de bibliotheek: zoek op naam…")} value={q} onChange={(e) => setQ(e.target.value)} />}
        {library && (tags.length > 0 || tag) && (
          <div className="chips media-tags" style={{ margin: ".4rem 0" }}>
            {tag && <button type="button" className="chip active" onClick={() => setTag("")}>✕ {tag}</button>}
            {tags.filter((t) => t.tag !== tag).slice(0, 24).map((t) => <button type="button" key={t.tag} className="chip" onClick={() => setTag(t.tag)}>{t.tag} <small>{t.n}</small></button>)}
          </div>
        )}
        {error && <div className="alert">{error}</div>}
        {multiple && <small className="muted">{tx("Kies er meer dan één: klik op de afbeeldingen en video's en gebruik daarna Toevoegen.")} {sel.length} / {max}</small>}
        {library && <div className="media-grid">
          {items.map((i) => (
            <button key={i.id} type="button" className={`media-tile${multiple && sel.some((x) => x.id === i.id) ? " sel" : ""}`} onClick={() => (multiple ? toggle(i) : onPick(i))} title={i.name} draggable onDragStart={(e) => { e.dataTransfer.setData(MEDIA_DRAG, JSON.stringify({ kind: "media", item: { id: i.id, url: i.url, kind: i.kind || (kind === "video" ? "video" : "image"), name: i.name } })); e.dataTransfer.effectAllowed = "copy"; }} aria-pressed={multiple ? sel.some((x) => x.id === i.id) : undefined}>
              {multiple && sel.some((x) => x.id === i.id) && <b className="media-sel">{sel.findIndex((x) => x.id === i.id) + 1}</b>}
              {(kind === "video" || (kind === "all" && i.kind === "video"))
                ? <video src={mediaUrl(i.url)} muted preload="metadata" />
                : /* eslint-disable-next-line @next/next/no-img-element */ <img src={mediaUrl(i.url)} alt={i.name} loading="lazy" />}
              <span>{i.name}</span>
            </button>
          ))}
          {!items.length && <p className="muted">{kind === "video" ? tx("Geen video's gevonden.") : kind === "all" ? tx("Geen afbeeldingen of video's gevonden.") : tx("Geen afbeeldingen gevonden.")}</p>}
        </div>}
      </div>
    </div>
  );
  return typeof document === "undefined" ? null : createPortal(ui, document.body);
}
