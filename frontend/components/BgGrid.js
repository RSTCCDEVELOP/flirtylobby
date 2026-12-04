// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { mediaUrl } from "../lib/api";

export const BG_CELLS = [[2, 2, 1], [4, 2, 2], [6, 3, 2], [8, 4, 2]];  // the places of a page background of several items: [number, columns, rows]

// What is dragged from the media chooser (a picture or video) or from a tile of the background (to swap two places) onto a place of the grid.
export const MEDIA_DRAG = "application/x-easy2edit-media";

// The grid of a page background: the items fill the places in order; a place without an item stays EMPTY (nothing is repeated). look = {gap, padding, border_width, border_color} (pixels): the space between the
// tiles, the space around the grid and a border between the tiles (not along the outer edges: top, left, right and bottom). cells = 1 is one tile (a single picture that has a space or a border). In the editor (`editor`) every place is a drop target: onDropAt(index, data).
export function BgGrid({ items, cells, look = {}, preview, editor = false, onDropAt = null, layout = "", selected = -1, onSelect = null }) {
  const sides = layout === "sides" && cells === 4;  // two places at the left and two at the right, each over half of the page: the content of the page lies on top of them in the middle
  const [, cols, rows] = cells === 1 ? [1, 1, 1] : (BG_CELLS.find(([c]) => c === cells) || BG_CELLS[0]);
  const bw = Number(look.border_width) || 0;
  const drop = (i) => (editor ? {
    onDragOver: (e) => { e.preventDefault(); e.currentTarget.classList.add("over"); },
    onDragLeave: (e) => e.currentTarget.classList.remove("over"),
    onDrop: (e) => { e.preventDefault(); e.currentTarget.classList.remove("over"); try { onDropAt?.(i, JSON.parse(e.dataTransfer.getData(MEDIA_DRAG))); } catch { /* not ours */ } },
  } : {});
  return (
    <div className={`page-bg-grid${sides ? " sides" : ""}`} style={{ gridTemplateColumns: sides ? "1fr 1fr" : `repeat(${cols}, 1fr)`, gridTemplateRows: `repeat(${rows}, 1fr)`, gap: `${Number(look.gap) || 0}px`, padding: `${Number(look.padding) || 0}px` }}>
      {Array.from({ length: cells }, (_, i) => {
        const it = items[i] || null;
        const r = Math.floor(i / cols), c = i % cols, h = `${bw / 2}px solid ${look.border_color || "#ffffff"}`;  // a border only between the tiles: none along the top, left, right and bottom edge
        const st = bw && (it || editor) ? { boxSizing: "border-box", borderTop: r > 0 ? h : 0, borderBottom: r < rows - 1 ? h : 0, borderLeft: c > 0 ? h : 0, borderRight: c < cols - 1 ? h : 0 } : undefined;
        return (
          <div key={i} className={`bg-cell${it ? "" : " empty"}${selected === i ? " sel" : ""}`} onClick={editor && onSelect ? () => onSelect(i) : undefined} style={{ ...(sides ? { ...(st || {}), gridColumn: i < 2 ? 1 : 2, gridRow: (i % 2) + 1 } : st || {}), ...(it?.r ? { borderRadius: `${it.r.tl || 0}px ${it.r.tr || 0}px ${it.r.br || 0}px ${it.r.bl || 0}px` } : {}) }} {...drop(i)}>
            {it ? (it.type === "video" ? <video src={mediaUrl(it.url)} autoPlay muted loop playsInline /> : /* eslint-disable-next-line @next/next/no-img-element */ <img loading={preview ? "lazy" : undefined} decoding="async" src={mediaUrl(it.url)} alt="" />)
              : editor ? <span className="bg-empty-hint">{i + 1}</span> : null}
          </div>
        );
      })}
    </div>
  );
}
