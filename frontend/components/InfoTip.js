// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// STANDARD (whole system): the explanation of a heading is not a line under it but an "i" behind the title; a click shows it in an info box.
// Saves room. Use: <h3>{tx("Titel")} <InfoTip text="Uitleg" /></h3>. The text is translated here (tx). Works inside a clickable heading too
// (it is a span with role=button and stops the click). The box opens right NEXT to the i (to the right, or to the left when there is no room), on the body
// of the page: a pop-up with a transform or overflow never moves or cuts it off.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { tx } from "../lib/t";

export default function InfoTip({ text, title = "", raw = false }) {
  const [pos, setPos] = useState(null);  // {top, left, width} while the box is open
  const btn = useRef(null);
  const box = useRef(null);
  const body = raw ? text : tx(text);

  const open = () => {
    const r = btn.current?.getBoundingClientRect();
    if (!r) return;
    const vw = window.innerWidth;
    const width = Math.min(320, vw - 16);
    const right = r.right + 8 + width <= vw - 8;  // beside the i: right when it fits, else left of it, else under it (a small screen)
    const leftSide = !right && r.left - 8 - width >= 8;
    const left = right ? r.right + 8 : leftSide ? r.left - 8 - width : Math.max(8, Math.min(r.left, vw - width - 8));
    setPos({ left, width, top: right || leftSide ? r.top - 6 : r.bottom + 6, side: right ? "right" : leftSide ? "left" : "below" });
  };
  useLayoutEffect(() => {  // keep the box on the screen: when it would run off at the bottom, it moves up
    if (!pos || !box.current || pos.fixed) return;
    const h = box.current.offsetHeight;
    const top = Math.max(8, Math.min(pos.top, window.innerHeight - h - 8));
    setPos({ ...pos, top, fixed: true });
  }, [pos]);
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
      {pos && typeof document !== "undefined" && createPortal(
        <span ref={box} role="note" className={`infotip-pop infotip-pop--${pos.side}`} style={{ top: pos.top, left: pos.left, width: pos.width }} onClick={(e) => e.stopPropagation()} onMouseDown={(e) => e.stopPropagation()}>
          {title ? <strong className="infotip-title">{raw ? title : tx(title)}</strong> : null}
          <span>{body}</span>
        </span>,
        document.body,
      )}
    </>
  );
}
