// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useState } from "react";

// The space above the header (which="header") or below the footer (which="footer") of a page. In the page editor the sliders of Page -> Page set-up send the event "page-space" while they are moved,
// so the result is seen at once on the page, before it is saved.
export default function PageSpace({ which, initial = 0 }) {
  const [h, setH] = useState(Number(initial) || 0);
  useEffect(() => {
    const on = (e) => { const v = Number(e.detail?.[which]); if (Number.isFinite(v)) setH(Math.max(0, Math.min(300, v))); };
    window.addEventListener("page-space", on);
    return () => window.removeEventListener("page-space", on);
  }, [which]);
  return h > 0 ? <div className="page-space" style={{ height: h, transition: "height .12s ease" }} aria-hidden="true" /> : null;
}
