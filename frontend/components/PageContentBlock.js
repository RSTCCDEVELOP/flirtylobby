// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";
import { tokenVar } from "./ColorInput";

const safeUrl = (u) => (/^(\/|https?:\/\/)[^\s"'()<>\\]{1,500}$/.test(String(u || "")) ? u : "");

// The content block of a page (Page -> Design): one background behind ALL the blocks of the page, as wide as the header, the content column or the whole page,
// with a colour and/or an image. The wrapper is always there (display: contents when there is no block), so the blocks are never built again when it is switched on.
// In the page editor the Design tab sends the event "page-content" while it is changed, so the result shows at once, before it is saved.
export default function PageContentBlock({ initial, children }) {
  const [c, setC] = useState(initial || {});
  useEffect(() => {
    const on = (e) => setC(e.detail || {});
    window.addEventListener("page-content", on);
    return () => window.removeEventListener("page-content", on);
  }, []);
  const img = safeUrl(c.image);
  const bg = tokenVar(c.bg) || c.bg || "";  // a theme colour is kept by its name (primary, ok ...): it follows the theme
  const on = !!(bg || img);
  if (!on) return <div style={{ display: "contents" }}>{children}</div>;
  const shade = Math.max(0, Math.min(0.9, Number(c.shade) || 0));
  const layers = [shade && img ? `linear-gradient(rgba(0,0,0,${shade}),rgba(0,0,0,${shade}))` : "", img ? `url("${img}")` : ""].filter(Boolean).join(",");
  return (
    <div className="page-content-block" data-cw={c.width || "header"} data-easy2edit-tag="ui-content-block"
      style={{ backgroundColor: bg || undefined, backgroundImage: layers || undefined, "--pcb-pad": `${Number(c.padding) || 0}px`, "--pcb-radius": `${Number(c.radius) || 0}px` }}>
      {children}
    </div>
  );
}
