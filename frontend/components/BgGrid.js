// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { mediaUrl } from "../lib/api";

export const BG_CELLS = [[2, 2, 1], [4, 2, 2], [6, 3, 2], [8, 4, 2]];  // the places of a page background of several items: [number, columns, rows]

// The grid of a page background: the items fill the places in order and start again from the first when there are fewer items than places. look = {gap, padding, border_width, border_color} (pixels):
// the space between the tiles, the space around the grid and a border around every tile. cells = 1 is one tile (a single picture that has a space or a border).
export function BgGrid({ items, cells, look = {}, preview }) {
  const [, cols, rows] = cells === 1 ? [1, 1, 1] : (BG_CELLS.find(([c]) => c === cells) || BG_CELLS[0]);
  const bw = Number(look.border_width) || 0;
  return (
    <div className="page-bg-grid" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)`, gridTemplateRows: `repeat(${rows}, 1fr)`, gap: `${Number(look.gap) || 0}px`, padding: `${Number(look.padding) || 0}px` }}>
      {Array.from({ length: cells }, (_, i) => {
        const it = items[i % items.length];
        const st = bw ? { border: `${bw}px solid ${look.border_color || "#ffffff"}`, boxSizing: "border-box" } : undefined;
        return it.type === "video" ? <video key={i} style={st} src={mediaUrl(it.url)} autoPlay muted loop playsInline /> : /* eslint-disable-next-line @next/next/no-img-element */ <img key={i} style={st} loading={preview ? "lazy" : undefined} decoding="async" src={mediaUrl(it.url)} alt="" />;
      })}
    </div>
  );
}
