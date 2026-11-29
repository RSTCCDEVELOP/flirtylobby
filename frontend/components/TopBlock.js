// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { getLanguage } from "../lib/t";
import { tokenVar } from "./ColorInput";
import { TopIcon } from "./TopbarIcons";

// The top block of a page: a row under the header with up to 4 short texts and an icon (free shipping, return period ...). Set per page (Page settings -> Top block).
// In the page editor the tab sends the event "page-topblock" while it is changed, so the page follows at once.
export const pickText = (text, lang) => (text && (text[lang] || text.nl || text.en || Object.values(text).find(Boolean))) || "";

export default function TopBlock({ data }) {
  const [tb, setTb] = useState(data || null);
  useEffect(() => {
    const on = (e) => setTb(e.detail || null);
    window.addEventListener("page-topblock", on);
    return () => window.removeEventListener("page-topblock", on);
  }, []);
  if (!tb?.on || !tb.items?.length) return null;
  const lang = getLanguage() || "nl";
  const col = (v) => (v ? tokenVar(v) || v : undefined);
  return (
    <div className={`page-topblock size-${tb.size || "normal"} align-${tb.align || "between"}${tb.divider === false ? " nodiv" : ""}`} style={{ "--tb-bg": col(tb.bg), "--tb-fg": col(tb.fg) }} data-easy2edit-tag="ui-top-block">
      {tb.items.map((it, i) => {
        const text = pickText(it.text, lang);
        return <span key={i} className="tb-item"><TopIcon name={it.icon} size={22} />{text && <span className="tb-text">{text}</span>}</span>;
      })}
    </div>
  );
}
