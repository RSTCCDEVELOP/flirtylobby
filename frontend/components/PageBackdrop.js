// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";
import { mediaUrl } from "../lib/api";
import { BgGrid } from "./BgGrid";

// Background picture or video of the current page (set per page in Admin -> Pagina's -> Instellingen, taken from the media library).
// Sits behind the page; a dark layer on top keeps the text readable. Up to 8 pictures or videos are shown in a grid of 2, 4, 6 or 8 places.
export default function PageBackdrop({ map }) {
  const path = usePathname() || "/";
  const bg = map?.[path] || (path.length > 1 ? map?.[path.replace(/\/$/, "")] : null);
  useEffect(() => {
    document.body.dataset.pagebg = bg ? "1" : "";
    return () => { delete document.body.dataset.pagebg; };
  }, [bg]);
  if (!bg) return null;
  return (
    <div className="page-bg" aria-hidden="true">
      {bg.items?.length >= 2 || bg.gap || bg.padding || bg.border_width
        ? <BgGrid items={bg.items?.length ? bg.items : [{ type: bg.type, url: bg.url }]} cells={bg.items?.length >= 2 ? bg.cells : 1} look={bg} />
        : bg.type === "video"
          ? <video src={mediaUrl(bg.url)} autoPlay muted loop playsInline />
          : /* eslint-disable-next-line @next/next/no-img-element */ <img src={mediaUrl(bg.url)} alt="" />}
      <div className="page-bg-shade" style={{ opacity: bg.overlay }} />
    </div>
  );
}
