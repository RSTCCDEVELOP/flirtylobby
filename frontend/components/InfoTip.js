// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// STANDARD (whole system): the explanation of a heading is not a line under it but an "i" behind the title; a click shows it in an info box.
// Saves room. Use: <h3>{tx("Titel")} <InfoTip text="Uitleg" /></h3>. The text is translated here (tx). Works inside a clickable heading too
// (it is a span with role=button and stops the click), and the box is fixed on the screen, so a pop-up with overflow never cuts it off.
import { useEffect, useRef, useState } from "react";
import { tx } from "../lib/t";

export default function InfoTip({ text, title = "", raw = false }) {
  const [pos, setPos] = useState(null);  // {top, left, width} while the box is open
  const btn = useRef(null);
  const box = useRef(null);
  const body = raw ? text : tx(text);

  const open = () => {
    const r = btn.current?.getBoundingClientRect();
    if (!r) return;
    const width = Math.min(320, window.innerWidth - 16);
    const left = Math.max(8, Math.min(r.left + r.width / 2 - width / 2, window.innerWidth - width - 8));
    const below = r.bottom + 8 + 160 < window.innerHeight;
    setPos({ left, width, ...(below ? { top: r.bottom + 6 } : { bottom: window.innerHeight - r.top + 6 }) });
  };
  const toggle = (e) => { e.preventDefault(); e.stopPropagation(); if (pos) setPos(null); else open(); };

  useEffect(() => {
    if (!pos) return undefined;
    const close = (e) => { if (e.type === "keydown" && e.key !== "Escape") return; if (e.type === "mousedown" && (box.current?.contains(e.target) || btn.current?.contains(e.target))) return; setPos(null); };
    const gone = () => setPos(null);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    window.addEventListener("scroll", gone, true);
    window.addEventListener("resize", gone);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", close); window.removeEventListener("scroll", gone, true); window.removeEventListener("resize", gone); };
  }, [pos]);

  if (!body) return null;
  return (
    <>
      <span ref={btn} role="button" tabIndex={0} className={`infotip-btn${pos ? " is-open" : ""}`} aria-label={tx("Uitleg")} aria-expanded={!!pos} title={tx("Uitleg")}
        onClick={toggle} onMouseDown={(e) => e.stopPropagation()} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") toggle(e); }}>
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" aria-hidden="true"><path d="M12 11v6M12 7h.01" /></svg>
      </span>
      {pos && (
        <span ref={box} role="note" className="infotip-pop" style={{ top: pos.top, bottom: pos.bottom, left: pos.left, width: pos.width }} onClick={(e) => e.stopPropagation()}>
          {title ? <strong className="infotip-title">{raw ? title : tx(title)}</strong> : null}
          <span>{body}</span>
        </span>
      )}
    </>
  );
}
