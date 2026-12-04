// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// Ready-made grids for the page editor: one or more blocks (rows) with columns, empty or with example parts (heading, text, picture, button)
// that are filled in afterwards. A grid is added after the chosen block (click) or where it is dropped (drag from the Elements panel).
// rows: [{ w: column widths ("auto" or a percentage), c: per column the types of the parts in it, al: horizontal alignment, va: vertical alignment }]
import { tx } from "../lib/t";
import InfoTip from "./InfoTip";

const cols = (w, parts = []) => ({ w, c: w.map(() => parts) });

export const GRID_GROUPS = [
  ["kolommen", "Kolommen", "Eén blok met lege kolommen: sleep of voeg er zelf onderdelen in"],
  ["rasters", "Rasters", "Meerdere blokken onder elkaar, met lege vakken"],
  ["voorbeelden", "Voorbeelden", "Een kant-en-klare opbouw met kop, tekst, afbeelding en knop om in te vullen"],
];

export const GRID_PRESETS = [
  { key: "c1", group: "kolommen", name: "1 kolom", rows: [cols(["auto"])] },
  { key: "c2", group: "kolommen", name: "2 kolommen", rows: [cols(["50", "50"])] },
  { key: "c3", group: "kolommen", name: "3 kolommen", rows: [cols(["33", "33", "33"])] },
  { key: "c4", group: "kolommen", name: "4 kolommen", rows: [cols(["25", "25", "25", "25"])] },
  { key: "c6633", group: "kolommen", name: "66 / 33", rows: [cols(["66", "33"])] },
  { key: "c3366", group: "kolommen", name: "33 / 66", rows: [cols(["33", "66"])] },
  { key: "c7525", group: "kolommen", name: "75 / 25", rows: [cols(["75", "25"])] },
  { key: "c255025", group: "kolommen", name: "25 / 50 / 25", rows: [cols(["25", "50", "25"])] },

  { key: "g22", group: "rasters", name: "2 × 2", rows: [cols(["50", "50"]), cols(["50", "50"])] },
  { key: "g32", group: "rasters", name: "3 × 2", rows: [cols(["33", "33", "33"]), cols(["33", "33", "33"])] },
  { key: "g42", group: "rasters", name: "4 × 2", rows: [cols(["25", "25", "25", "25"]), cols(["25", "25", "25", "25"])] },
  { key: "g33", group: "rasters", name: "3 × 3", rows: [cols(["33", "33", "33"]), cols(["33", "33", "33"]), cols(["33", "33", "33"])] },
  { key: "g12", group: "rasters", name: "Breed + 2", rows: [cols(["auto"]), cols(["50", "50"])] },
  { key: "g13", group: "rasters", name: "Breed + 3", rows: [cols(["auto"]), cols(["33", "33", "33"])] },
  { key: "g21", group: "rasters", name: "2 + breed", rows: [cols(["50", "50"]), cols(["auto"])] },

  { key: "intro", group: "voorbeelden", name: "Kop en tekst", desc: "Een gecentreerde inleiding", rows: [{ ...cols(["auto"], ["heading", "text"]), al: "center" }] },
  { key: "textimg", group: "voorbeelden", name: "Tekst en afbeelding", desc: "Tekst met knop links, foto rechts", rows: [{ w: ["50", "50"], c: [["heading", "text", "button"], ["image"]], va: "center" }] },
  { key: "imgtext", group: "voorbeelden", name: "Afbeelding en tekst", desc: "Foto links, tekst met knop rechts", rows: [{ w: ["50", "50"], c: [["image"], ["heading", "text", "button"]], va: "center" }] },
  { key: "cards3", group: "voorbeelden", name: "Drie kaarten", desc: "Een kop met drie kaarten eronder", rows: [{ ...cols(["auto"], ["heading"]), al: "center" }, cols(["33", "33", "33"], ["image", "heading", "text"])] },
  { key: "feat4", group: "voorbeelden", name: "Vier kenmerken", desc: "Vier korte koppen met tekst", rows: [cols(["25", "25", "25", "25"], ["heading", "text"])] },
  { key: "text2", group: "voorbeelden", name: "Twee tekstkolommen", desc: "Twee koppen met een alinea", rows: [cols(["50", "50"], ["heading", "text"])] },
  { key: "feature", group: "voorbeelden", name: "Uitgelicht met zijkolom", desc: "Groot onderwerp met een smalle kolom ernaast", rows: [{ w: ["66", "33"], c: [["image", "heading", "text"], ["heading", "text", "button"]] }] },
  { key: "gallery", group: "voorbeelden", name: "Fotogalerij 3 × 2", desc: "Zes foto's in twee rijen", rows: [cols(["33", "33", "33"], ["image"]), cols(["33", "33", "33"], ["image"])] },
  { key: "cta", group: "voorbeelden", name: "Oproep met knop", desc: "Kop, tekst en knop in het midden", rows: [{ ...cols(["auto"], ["heading", "text", "button"]), al: "center" }] },
];

export const gridPreset = (key) => GRID_PRESETS.find((p) => p.key === key);

// A small drawing of the grid: the blocks under each other, the columns side by side, and a sign per part.
export function GridPreview({ preset }) {
  return (
    <span className="pb-gridprev" aria-hidden="true">
      {preset.rows.map((r, ri) => (
        <span key={ri} className="pb-gridprev-row">
          {r.w.map((w, ci) => (
            <span key={ci} className={`pb-gridprev-cell${r.al === "center" ? " mid" : ""}${r.va === "center" ? " vmid" : ""}`} style={{ flex: w === "auto" ? 1 : Number(w) }}>
              {(r.c[ci] || []).map((t, ti) => <i key={ti} className={`gp-${t}`} />)}
            </span>
          ))}
        </span>
      ))}
    </span>
  );
}

// The tiles of the Elements panel, per group: click to add, or drag onto the page.
export function GridTiles({ onGrid, dragProps, find = "" }) {
  const q = find.trim().toLowerCase();
  const hit = (p) => !q || `${tx(p.name)} ${p.name} ${p.desc ? tx(p.desc) : ""}`.toLowerCase().includes(q);
  return (
    <div className="pb-gridgroups">
      {GRID_GROUPS.map(([g, label, info]) => {
        const list = GRID_PRESETS.filter((p) => p.group === g && hit(p));
        if (!list.length) return null;
        return (
          <div key={g}>
            <h4 className="pb-gridhead">{tx(label)} <small className="muted">({list.length})</small><InfoTip text={info} /></h4>
            <div className="pb-gridtiles">
              {list.map((p) => (
                <button type="button" key={p.key} className="pb-gridtile" onClick={() => onGrid(p.key)} title={p.desc ? tx(p.desc) : tx(label)} {...(dragProps ? dragProps({ kind: "grid", grid: p.key }) : {})}>
                  <GridPreview preset={p} />
                  <small>{tx(p.name)}</small>
                </button>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
