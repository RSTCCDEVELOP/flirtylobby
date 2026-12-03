// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { IconBolt, IconCheck, IconEdit, IconEye, IconInfo, IconFolder, IconGrid, IconImage, IconPalette, IconSliders } from "../../../../components/Icons";
import Tabs from "../../../../components/Tabs";
import { api, mediaUrl } from "../../../../lib/api";
import { confirmDialog } from "../../../../lib/dialog";
import { tx } from "../../../../lib/t";
import { buildPrompt } from "./aiPrompt";
import { componentListText } from "../../../../lib/ui-kit/componentList";
import { hexOf, loadKit } from "../../../../lib/ui-kit/kitDoc";

import Loading from "../../../../components/Loading";
import { matches } from "../../../../lib/useView";
import { tileWords } from "../../../../lib/admin-tiles";
// The steps of the design flow: key, name, one line under the name, icon.
export const STEPS = [
  ["start", "Start", "Naam, soort en taal", IconEdit], ["style", "Stijl", "Thema en sfeer", IconPalette], ["colors", "Kleuren", "Palet en weergave", IconSliders], ["pages", "Pagina's", "Menu en volgorde", IconFolder],
  ["modules", "Modules", "Plugins en objecten", IconGrid], ["photos", "Foto's", "Eigen beeld", IconImage], ["preview", "Voorbeeld", "Controleren en maken", IconEye],
];
export const LAST = STEPS.length - 1;

export const DEVICES = [["web", "Web", "100%"], ["tablet", "iPad", "820px"], ["mobile", "Mobiel", "390px"]];

export const COLOR_ROLES = [["primary", "Hoofdkleur"], ["secondary", "Tweede kleur"], ["bg", "Achtergrond"], ["card", "Kaarten"], ["text", "Tekst"], ["dark", "Donkere vlakken"]];
export const THEME_MAP = { primary: "primary", secondary: "secondary", bg: "light_bg", card: "light_card", text: "light_text", dark: "dark_bg" }; // the colour of the design -> the colour of the theme
export const DARK_ROLES = [["dbg", "Achtergrond (donker)"], ["dcard", "Kaarten (donker)"], ["dtext", "Tekst (donker)"]];
export const THEME_DARK = { dbg: "dark_bg", dcard: "dark_card", dtext: "dark_text" };
export const DEFAULT_DARK = { dbg: "#0f172a", dcard: "#1e293b", dtext: "#e2e8f0" };
export const MODES = [["light", "Licht", "Alleen de lichte weergave."], ["dark", "Donker", "Alleen de donkere weergave."], ["both", "Licht en donker", "Beide, met de lichtdonker-schakelaar van het systeem."]];
export const DEFAULT_COLORS = { primary: "#2563eb", secondary: "#f59e0b", bg: "#f8fafc", card: "#ffffff", text: "#0f172a", dark: "#0f172a" };
export const FONTS = { sans: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif', serif: 'Georgia, "Times New Roman", serif', round: '"Trebuchet MS", "Segoe UI", system-ui, sans-serif', "serif-sans": 'Georgia, "Times New Roman", serif' };  // serif-sans: serif headings with sans-serif text (the tile shows the heading font)
export const FONT_NAMES = [["sans", "Modern (sans-serif)"], ["serif", "Klassiek (serif)"], ["round", "Vriendelijk (afgerond)"], ["serif-sans", "Elegant (serif koppen, strakke tekst)"]];
export const STYLE_TAGS = [["modern", "Modern"], ["warm", "Warm"], ["zakelijk", "Zakelijk"], ["speels", "Speels"], ["minimalistisch", "Minimalistisch"], ["luxe", "Luxe"], ["natuurlijk", "Natuurlijk"], ["technisch", "Technisch"], ["creatief", "Creatief"], ["klassiek", "Klassiek"]];
export const PAGE_SUGGEST = {
  company: ["Home", "Over ons", "Diensten", "FAQ", "Contact"], shop: ["Home", "Producten", "Over ons", "FAQ", "Contact"], community: ["Home", "Hoe het werkt", "Veiligheid", "FAQ", "Contact"],
  agenda: ["Home", "Agenda", "Over ons", "Contact"], blog: ["Home", "Artikelen", "Over mij", "Contact"], portfolio: ["Home", "Projecten", "Over mij", "Contact"], club: ["Home", "Activiteiten", "Lid worden", "Nieuws", "Contact"],
};
export const PAGE_EXTRA = ["Prijzen", "Team", "Referenties", "Blog", "Locatie", "Veelgestelde vragen", "Nieuws"];

export const lum = (h) => { const v = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
export const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
export const esc = (t) => String(t || "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const pagesOf = (b) => String(b.pages || "").split(",").map((p) => p.trim()).filter(Boolean);
// the pages that are made: every page that is ticked in the menu (the start page is always made)
export const activePages = (b) => pagesOf(b).filter((p, i) => i === 0 || !(b.pages_off || []).includes(p));

// The preview of a design must be the same as the website after the import. The import draws the components of the UI-kit (e2e-...) with the CSS of the kit in the colours of the theme, and it leaves the own rules
// of the design for those components out; so the preview does the same: the kit css, the colours of the design as tokens (--e2e-*), and the css of the design WITHOUT its own rules for e2e-... classes.
const lumOf = (h) => { const c = [1, 3, 5].map((i) => { const x = parseInt(h.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const onOf = (h) => (lumOf(h) < 0.4 ? "#ffffff" : "#151515"); // white text on a dark colour, dark text on a light one
export function designTokens(css) {
  const vars = {};
  for (const m of String(css || "").matchAll(/:root\s*\{([^}]*)\}/g)) for (const d of m[1].split(";")) { const i = d.indexOf(":"); if (i > 0) vars[d.slice(0, i).trim()] = d.slice(i + 1).trim(); }
  const col = (...names) => { for (const n of names) { const h = hexOf(vars[n]); if (h) return h; } return ""; };
  const t = { "--e2e-primary": col("--primary", "--brand", "--color-primary", "--blue"), "--e2e-secondary": col("--secondary", "--accent", "--color-secondary"), "--e2e-bg": col("--bg", "--page", "--background", "--color-bg"),
    "--e2e-surface": col("--bg-soft", "--surface", "--bg-alt", "--card"), "--e2e-text": col("--text", "--ink", "--color-text", "--foreground"), "--e2e-border": col("--line", "--border", "--color-border") };
  if (t["--e2e-primary"]) t["--e2e-on-primary"] = onOf(t["--e2e-primary"]);
  if (t["--e2e-secondary"]) t["--e2e-on-secondary"] = onOf(t["--e2e-secondary"]);
  if (vars["--font-heading"] || vars["--font"]) t["--e2e-font-heading"] = vars["--font-heading"] || vars["--font"];
  if (vars["--font-body"] || vars["--font"]) t["--e2e-font-body"] = vars["--font-body"] || vars["--font"];
  const r = parseFloat(vars["--radius"] || vars["--btn-radius"]); if (r) t["--e2e-radius"] = `${r}px`;
  return `:root{${Object.entries(t).filter(([, v]) => v).map(([k, v]) => `${k}:${v}`).join(";")}}`;
}
export function stripKitRules(css) {
  if (typeof CSSStyleSheet === "undefined") return css;
  let sheet;
  try { sheet = new CSSStyleSheet(); sheet.replaceSync(css); } catch { return css; }
  const walk = (list) => [...list].map((r) => {
    if (r.type === 1) { const keep = r.selectorText.split(",").map((s) => s.trim()).filter((s) => !/\.e2e-|\[data-e2e/.test(s)); return keep.length ? `${keep.join(",")}{${r.style.cssText}}` : ""; }
    if (r.type === 4) { const inner = walk(r.cssRules); return inner ? `@media ${r.conditionText}{${inner}}` : ""; }
    return r.cssText;
  }).join("\n");
  return walk(sheet.cssRules);
}

// A system object in the preview of a design: a MOCKUP that works like the real object (arrows, dots, thumbnails) but is not connected to the database: it only uses the photos of the design.
// The preview frame runs no scripts, so every style works with css only (hidden radio buttons + labels). The real object, with the real content, appears when the website is made.
const objectName = (slug) => { const w = String(slug || "").replace(/^(media|plugin)-/, "").replace(/^standaard-/, "").replace(/-/g, " "); return w.charAt(0).toUpperCase() + w.slice(1); };
const MOCK_KIND = [["coverflow", "coverflow"], ["slideshow", "fade"], ["filmstrip", "filmstrip"], ["vcarousel", "vertical"], ["book", "fade"], ["stack", "fade"], ["mosaic", "grid"], ["wall", "grid"], ["album", "grid"], ["videogrid", "grid"], ["playlist", "filmstrip"]];
let objSeq = 0;
const CHEV = (d) => `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d === "l" ? "M15 5l-7 7 7 7" : "M9 5l7 7-7 7"}"/></svg>`;
function objectPreview(slug, photos, none) {
  const name = esc(objectName(slug)), id = `mo${++objSeq}`;
  const tag = `<div style="font-size:.74rem;letter-spacing:.06em;text-transform:uppercase;opacity:.6;margin:.5rem 0 0">Systeemobject: ${name} (voorbeeld)</div>`;
  if (/^plugin-webshop-produ/.test(slug)) {  // the products of the webshop: four tiles as the module shows them (photo, heart, name, price, colours), with the photos of the design
    const pics = (photos || []).filter((x) => x && x.url && !/\.(mp4|webm)$/i.test(x.url || "")).map((x) => mediaUrl(x.url)).slice(-4);
    const items = [["Co-ord set", "79,95"], ["Basic T-shirt", "39,95"], ["Lounge set", "74,95"], ["Gestreepte top", "49,95"]];
    const heart = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.6C1.5 7.4 3.8 4 7.3 4c2 0 3.6 1.1 4.7 2.8C13.1 5.1 14.7 4 16.7 4c3.5 0 5.8 3.4 4.6 6.9-1.8 5-9.3 9.6-9.3 9.6z"/></svg>';
    const css = `.${id}-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:1rem}.${id}-t{display:grid;gap:.45rem}.${id}-m{position:relative;aspect-ratio:4/5;overflow:hidden;border-radius:var(--radius,10px);background:var(--line,#e2e8f0)}.${id}-m img{width:100%;height:100%;object-fit:cover;display:block}`
      + `.${id}-h{position:absolute;top:.6rem;right:.6rem;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.9);color:#111}.${id}-r{display:flex;justify-content:space-between;align-items:center;gap:.5rem}.${id}-d{display:flex;gap:.3rem}.${id}-d i{width:12px;height:12px;border-radius:50%;border:1px solid #0002}`;
    const tiles = items.map(([n, p], k) => `<div class="${id}-t"><div class="${id}-m">${pics[k] ? `<img loading="lazy" decoding="async" src="${esc(pics[k])}" alt="">` : (none ? `<img src="${esc(none)}" alt="">` : "")}<span class="${id}-h">${heart}</span></div><div class="${id}-r"><div><b>${n}</b><div>€ ${p}</div></div><div class="${id}-d"><i style="background:var(--primary,#933131)"></i><i style="background:#d9c7bd"></i>${k % 2 ? '<i style="background:#3b3b3b"></i>' : ""}</div></div></div>`).join("");
    return `<div data-sysobject-preview="${esc(slug)}"><style>${css}</style><div class="${id}-g">${tiles}</div>${tag}</div>`;
  }
  if (!/^media-/.test(slug)) {
    return `<div data-sysobject-preview="${esc(slug)}" style="border:1px dashed var(--line,#cbd5e1);border-radius:var(--radius,10px);padding:1.6rem 1rem;text-align:center"><b>${name}</b><div style="opacity:.65;font-size:.85rem;margin-top:.25rem">Dit onderdeel van easy2edit komt hier, met de echte inhoud.</div></div>`;
  }
  const real = (photos || []).filter((x) => x && x.url && !/\.(mp4|webm)$/i.test(x.url || "")).slice(0, 6).map((x) => mediaUrl(x.url));
  const urls = real.length ? real : [none, none, none, none].filter(Boolean);
  const n = urls.length || 4, kind = (MOCK_KIND.find(([k]) => slug.includes(k)) || [0, "slide"])[1];
  const img = (u, k, st = "") => (u ? `<img loading="lazy" decoding="async" src="${esc(u)}" alt="" style="${st}">` : `<i class="${id}-ph" style="${st}"></i>`);
  const list = urls.length ? urls : Array.from({ length: n }, () => null);
  const radios = list.map((_, k) => `<input type="radio" name="${id}" id="${id}-${k}" class="${id}-r"${k === 0 ? " checked" : ""}>`).join("");
  const dots = `<div class="${id}-dots">${list.map((_, k) => `<label for="${id}-${k}" aria-label="${k + 1}"></label>`).join("")}</div>`;
  const arrows = list.map((_, k) => `<label for="${id}-${(k + n - 1) % n}" class="${id}-a ${id}-p${k}">${CHEV("l")}</label><label for="${id}-${(k + 1) % n}" class="${id}-a ${id}-n${k} ${id}-nx">${CHEV("r")}</label>`).join("");
  let css = `.${id}{position:relative}.${id}-r{position:absolute;opacity:0;pointer-events:none}.${id}-view{position:relative;overflow:hidden;border-radius:var(--radius,10px);aspect-ratio:16/9;background:var(--line,#e2e8f0)}.${id}-view img,.${id}-ph{display:block;width:100%;height:100%;object-fit:cover}.${id}-ph{background:var(--line,#e2e8f0)}`
    + `.${id}-a{position:absolute;top:50%;transform:translateY(-50%);width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,.9);color:#111;display:none;align-items:center;justify-content:center;cursor:pointer;z-index:5;box-shadow:0 2px 8px #0004}.${id}-a:not(.${id}-nx){left:10px}.${id}-nx{right:10px}`
    + `.${id}-dots{display:flex;justify-content:center;gap:8px;margin-top:.6rem}.${id}-dots label{width:10px;height:10px;border-radius:50%;background:var(--line,#cbd5e1);cursor:pointer}`;
  list.forEach((_, k) => { css += `#${id}-${k}:checked~.${id}-view .${id}-p${k},#${id}-${k}:checked~.${id}-view .${id}-n${k}{display:flex}#${id}-${k}:checked~.${id}-dots label:nth-child(${k + 1}){background:var(--primary,#2563eb)}`; });
  let body;
  if (kind === "grid") {
    css += `.${id}-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.${id}-grid>*{aspect-ratio:1;overflow:hidden;border-radius:var(--radius,10px)}.${id}-grid>*:nth-child(1){grid-column:span 2;grid-row:span 2}.${id}-grid img,.${id}-grid .${id}-ph{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s}.${id}-grid>*:hover img{transform:scale(1.06)}`;
    return `<div data-sysobject-preview="${esc(slug)}"><style>${css}</style><div class="${id}-grid">${list.map((u) => `<div>${img(u)}</div>`).join("")}</div>${tag}</div>`;
  }
  if (kind === "filmstrip") {
    css += `.${id}-slide{position:absolute;inset:0;opacity:0;transition:opacity .4s}.${id}-strip{display:flex;gap:8px;margin-top:.6rem;overflow-x:auto}.${id}-strip label{flex:0 0 22%;aspect-ratio:16/10;border-radius:6px;overflow:hidden;opacity:.55;cursor:pointer;outline:2px solid transparent}.${id}-strip img,.${id}-strip .${id}-ph{width:100%;height:100%;object-fit:cover;display:block}`;
    list.forEach((_, k) => { css += `#${id}-${k}:checked~.${id}-view .${id}-s${k}{opacity:1}#${id}-${k}:checked~.${id}-strip label:nth-child(${k + 1}){opacity:1;outline-color:var(--primary,#2563eb)}`; });
    body = `<div class="${id}-view">${list.map((u, k) => `<div class="${id}-slide ${id}-s${k}">${img(u)}</div>`).join("")}${arrows}</div><div class="${id}-strip">${list.map((u, k) => `<label for="${id}-${k}">${img(u)}</label>`).join("")}</div>`;
    return `<div data-sysobject-preview="${esc(slug)}" class="${id}"><style>${css}</style>${radios}${body}${tag}</div>`;
  }
  if (kind === "coverflow") {
    css += `.${id}-view{aspect-ratio:21/9;background:transparent;overflow:visible;perspective:1100px}.${id}-slide{position:absolute;top:0;bottom:0;left:50%;width:48%;margin-left:-24%;transition:transform .5s,opacity .5s;opacity:0;border-radius:var(--radius,10px);overflow:hidden;box-shadow:0 12px 30px #0005}`;
    list.forEach((_, k) => list.forEach((__, i) => { let o = i - k; if (o > n / 2) o -= n; if (o < -n / 2) o += n; css += `#${id}-${k}:checked~.${id}-view .${id}-s${i}{transform:translateX(${o * 62}%) rotateY(${-o * 42}deg) scale(${o === 0 ? 1 : 0.78});opacity:${Math.abs(o) > 1 ? 0 : 1};z-index:${10 - Math.abs(o)}}`; }));
    body = `<div class="${id}-view">${list.map((u, i) => `<div class="${id}-slide ${id}-s${i}">${img(u)}</div>`).join("")}${arrows}</div>`;
    return `<div data-sysobject-preview="${esc(slug)}" class="${id}"><style>${css}</style>${radios}${body}${dots}${tag}</div>`;
  }
  if (kind === "fade") {
    css += `.${id}-slide{position:absolute;inset:0;opacity:0;transition:opacity .6s}`;
    list.forEach((_, k) => { css += `#${id}-${k}:checked~.${id}-view .${id}-s${k}{opacity:1}`; });
    body = `<div class="${id}-view">${list.map((u, k) => `<div class="${id}-slide ${id}-s${k}">${img(u)}</div>`).join("")}${arrows}</div>`;
    return `<div data-sysobject-preview="${esc(slug)}" class="${id}"><style>${css}</style>${radios}${body}${dots}${tag}</div>`;
  }
  const vert = kind === "vertical";  // carousel (slides sliding next to each other) and vertical carousel
  css += `.${id}-track{display:flex;${vert ? "flex-direction:column;height:100%" : "height:100%"};transition:transform .5s}.${id}-track>*{flex:0 0 100%;min-height:0}`;
  list.forEach((_, k) => { css += `#${id}-${k}:checked~.${id}-view .${id}-track{transform:translate${vert ? "Y" : "X"}(-${k * 100}%)}`; });
  body = `<div class="${id}-view"><div class="${id}-track">${list.map((u) => `<div>${img(u)}</div>`).join("")}</div>${arrows}</div>`;
  return `<div data-sysobject-preview="${esc(slug)}" class="${id}"><style>${css}</style>${radios}${body}${dots}${tag}</div>`;
}

// The page as one html text for the preview: the stylesheet, the svg pictures and the uploaded photos are put into it (the frame has no access to the other files).
export function previewHtml(files, name, photos = [], theme = "", placeholders = false, kit = null, vars = null) {
  objSeq = 0; // the same design gives the same html every time (the ids of the mock-ups restart): otherwise the preview frame reloads on every render and flickers
  let h = files[name] || "";
  if (theme) h = /<html\b[^>]*data-theme=/i.test(h) ? h.replace(/(<html\b[^>]*data-theme=)["'][^"']*["']/i, `$1"${theme}"`) : h.replace(/<html\b/i, `<html data-theme="${theme}"`); // the design in its light or its dark mode
  const css = files["style.css"] || "";
  h = h.replace(/<link\b[^>]*stylesheet[^>]*>/gi, () => (kit && kit.KIT_CSS ? `<style>${kit.KIT_CSS}</style><style>${designTokens(css)}</style><style>${stripKitRules(css)}</style>` : `<style>${css}</style>`));
  const find = (p) => {
    const base = p.split("?")[0].split("/").pop().toLowerCase();
    const photo = photos.find((x) => x.file === base);
    if (photo) return mediaUrl(photo.url);
    const f = files["img/" + base] || files[base];
    return f && base.endsWith(".svg") ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(f)}` : null;
  };
  const none = placeholders ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice"><rect width="400" height="300" fill="#e2e8f0"/><g fill="none" stroke="#94a3b8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><rect x="150" y="105" width="100" height="80" rx="10"/><circle cx="182" cy="133" r="9"/><path d="M155 180l32-32 22 20 14-12 27 24"/></g></svg>')}` : null; // a photo that is not here yet (chat design): a grey tile
  const at = (p) => find(p) || (none && /\.(?:jpe?g|png|webp|gif)(?:\?.*)?$/i.test(p) && !/^(?:https?:)?\/\//i.test(p) ? none : null);
  h = h.replace(/(src=["'])([^"']+\.(?:svg|jpe?g|png|webp|gif|mp4|webm))(["'])/gi, (m, a, p, b) => (at(p) ? a + at(p) + b : m));
  h = h.replace(/url\((["']?)([^)"']+\.(?:svg|jpe?g|png|webp|gif))\1\)/gi, (m, q, p) => (at(p) ? `url(${q}${at(p)}${q})` : m));
  h = h.replace(/<div\b[^>]*data-sysobject=["']([^"']+)["'][^>]*>\s*<\/div>/gi, (m, slug) => objectPreview(slug, photos, none));  // a system object is shown as itself (a slider, a list ...), not as an empty place
  if (vars) h = h.replace(/\{\{\s*(organisatie\.[a-z_]+)\s*\}\}/g, (m, k) => (vars[k] ? esc(vars[k]) : m));  // the variables of the organisation (the footer: © year {{organisatie.naam}}) show as on the live site
  return h;
}

// The place in a page (a DOM document of the design or of its preview) that a path of the check report points at, for example "/inhoud/2/children/0/props/titel".
// The same walk as the validator makes over the html (pagevalidate._section_nodes): the top-level blocks of <main>, a band with its columns, the components in them.
// Gives the element of the deepest part of the path that exists (a path into the props of a component gives that component), or null (paths of the page itself, like /pagina/slug, have no place).
export function elementOfPath(doc, pad) {
  const seg = String(pad || "").split("/").filter(Boolean).map((x) => x.replace(/~1/g, "/").replace(/~0/g, "~"));
  if (!doc || !seg.length) return null;
  if (seg[0] === "header" || seg[0] === "footer") return doc.querySelector(seg[0]);
  if (seg[0] !== "inhoud") return null;
  const main = doc.querySelector("main");
  if (!main) return null;
  const comp = (el) => el.getAttribute("data-easy2edit-tag") || el.getAttribute("data-sysobject") || el.getAttribute("data-sysobject-preview");  // (the preview draws a system object with the last one)
  const walk = (el) => (comp(el) ? [{ el, kids: [] }] : [...el.children].flatMap(walk));
  const nodes = (items) => items.flatMap((k) => {
    if (k.tagName === "SECTION" && k.classList.contains("band")) {
      const inner = k.classList.contains("cols") ? k : k.querySelector(".cols");
      return [{ el: k, kids: [...(inner ? inner.children : [])].filter((c) => c.classList.contains("col")).map((c) => ({ el: c, kids: walk(c) })) }];
    }
    return walk(k);
  });
  const wrapper = (c) => c.hasAttribute("id") && (!c.hasAttribute("class") || c.getAttribute("class") === "sec-plain") && c.firstElementChild?.tagName === "DIV";  // the wrapper with the id of a section is taken off
  const inhoud = [...main.children].filter((c) => c.tagName === "DIV").flatMap((c) => nodes(wrapper(c) ? [...c.children] : [c]));
  let node = inhoud[Number(seg[1])], last = node ? node.el : null, k = 2;
  while (node && seg[k] === "children" && seg[k + 1] !== undefined) {
    node = node.kids[Number(seg[k + 1])];
    if (node) last = node.el;
    k += 2;
  }
  return last;
}

// An example website in the chosen colours, font, corners and photos: what the design will look like, before any content is made (the texts are examples).
export function styleTile(b, mode = b.color_mode === "dark" ? "dark" : "light") {
  let c = { ...DEFAULT_COLORS, ...DEFAULT_DARK, ...(b.colors || {}) };
  if (mode === "dark") c = { ...c, bg: c.dbg, card: c.dcard, text: c.dtext };
  const sw = (b.langs || []).length > 0 && b.lang_switch !== false, ms = b.color_mode === "both";
  const r = b.radius ?? 14, rb = Math.max(0, r - 4), f = FONTS[b.font || "sans"], ph = (b.photos || []).slice(0, 4), pg = pagesOf(b);
  const name = esc(b.name || "Mijn website"), nav = pg.slice(0, 5), feat = (pg.slice(1, 4).length ? pg.slice(1, 4) : ["Onderdeel één", "Onderdeel twee", "Onderdeel drie"]);
  const ink = (bg) => (contrast(bg, "#ffffff") >= contrast(bg, "#111111") ? "#ffffff" : "#111111");
  const onDark = ink(c.dark), onPrimary = ink(c.primary), onSecondary = ink(c.secondary);
  const img = (i, h, tone) => (ph[i] ? `<img loading="lazy" decoding="async" src="${esc(mediaUrl(ph[i].url))}" alt="" style="height:${h}px">` : `<div class="ph" style="height:${h}px;background:linear-gradient(135deg,${tone},${tone}aa)"></div>`);
  const cards = feat.map((t, i) => `<div class="card">${img(i + 1, 120, i % 2 ? c.secondary : c.primary)}<h3>${esc(t)}</h3><p>Een korte, duidelijke tekst over dit onderdeel van de website.</p><a class="lnk">Lees meer →</a></div>`).join("");
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box}body{margin:0;font-family:${f};background:${c.bg};color:${c.text};line-height:1.6}.c{max-width:1040px;margin:0 auto;padding:0 1.4rem}a{text-decoration:none}
header{background:${c.card};border-bottom:1px solid ${c.text}1a}header .c{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:1rem 1.4rem;flex-wrap:wrap}.brand{font-size:1.2rem;font-weight:800;color:${c.primary}}nav{display:flex;gap:1.3rem;align-items:center}nav a{color:${c.text};font-size:.92rem}
.sw{border:1px solid ${c.text}44;border-radius:999px;padding:.15rem .6rem;font-size:.8rem}.ms{width:18px;height:18px;border-radius:50%;border:2px solid ${c.text};background:linear-gradient(90deg,${c.text} 50%,transparent 50%);display:inline-block}
.btn{display:inline-block;padding:.75rem 1.4rem;border-radius:${rb}px;font-weight:700;font-size:.95rem;margin-right:.6rem}.p{background:${c.primary};color:${onPrimary}}.o{border:2px solid currentColor;color:inherit}.s{background:${c.secondary};color:${onSecondary}}
.hero{background:${c.dark};color:${onDark};padding:3.4rem 0}.hero .c{display:grid;grid-template-columns:1.1fr 1fr;gap:2.4rem;align-items:center}.tag{display:inline-block;font-size:.78rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:.25rem .8rem;border-radius:999px;background:${c.primary};color:${onPrimary}}
.hero h1{font-size:2.5rem;line-height:1.12;margin:.8rem 0}.hero p{opacity:.85;margin:0 0 1.4rem;font-size:1.05rem}.hero .vis img,.hero .vis .ph{width:100%;object-fit:cover;border-radius:${r}px;display:block;box-shadow:0 18px 40px #0006}
section{padding:3rem 0}h2{font-size:1.7rem;margin:0 0 .4rem;line-height:1.2}.sub{margin:0 0 1.6rem;opacity:.7}.g{display:grid;grid-template-columns:repeat(3,1fr);gap:1.1rem}
.card{background:${c.card};border:1px solid ${c.text}1a;border-radius:${r}px;padding:1.1rem;box-shadow:0 8px 22px ${c.text}12}.card img,.card .ph{width:100%;object-fit:cover;border-radius:${rb}px;display:block}.card h3{margin:.9rem 0 .35rem;font-size:1.1rem}.card p{margin:0 0 .7rem;font-size:.92rem;opacity:.8}.lnk{color:${c.primary};font-weight:700;font-size:.9rem}
.cta{background:${c.primary};color:${onPrimary};text-align:center;padding:2.6rem 0}.cta h2{margin-bottom:.6rem}.cta .btn{background:${onPrimary};color:${c.primary};margin:0}
footer{background:${c.dark};color:${onDark};padding:1.6rem 0;font-size:.88rem}footer .c{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}footer a{color:${onDark};opacity:.8;margin-left:1rem}
@media(max-width:700px){.hero .c,.g{grid-template-columns:1fr}nav{display:none}.hero h1{font-size:1.9rem}}</style></head><body>
<header><div class="c"><span class="brand">${name}</span><nav>${nav.map((p) => `<a>${esc(p)}</a>`).join("")}${sw ? `<a class="sw">${esc(((b.lang || "").match(/\(([a-z-]+)\)/) || [0, "NL"])[1].toUpperCase())} ▾</a>` : ""}${ms ? `<a class="ms" title="${mode === "dark" ? "Donker" : "Licht"}"></a>` : ""}<a class="btn p" style="margin:0;padding:.5rem 1rem">Contact</a></nav></div></header>
<div class="hero"><div class="c"><div><span class="tag">Voorbeeld</span><h1>Een sterke kop die direct duidelijk maakt waar het om gaat</h1><p>Zo ziet gewone tekst eruit op een donker vlak, in jouw kleuren en lettertype.</p><a class="btn p">Hoofdknop</a><a class="btn o">Tweede knop</a></div><div class="vis">${img(0, 280, c.secondary)}</div></div></div>
<section><div class="c"><h2>Zo zien onderdelen eruit</h2><p class="sub">Kaarten met een afbeelding, een kop en een korte tekst.</p><div class="g">${cards}</div></div></section>
<div class="cta"><div class="c"><h2>Een duidelijke oproep om actie te ondernemen</h2><p style="margin:0 0 1.2rem;opacity:.9">Zo ziet een vlak in de hoofdkleur eruit.</p><a class="btn">Neem contact op</a></div></div>
<footer><div class="c"><span>© ${name}</span><span>${nav.map((p) => `<a>${esc(p)}</a>`).join("")}</span></div></footer></body></html>`;
}


export function Swatches({ colors, size = 22 }) {
  return <span style={{ display: "inline-flex" }}>{colors.filter(Boolean).map((c, i) => <i key={i} title={c} style={{ width: size, height: size, borderRadius: 6, background: c, border: "1px solid var(--line)", marginRight: -4, boxShadow: "0 0 0 2px var(--card)" }} />)}</span>;
}

// A colour typed or pasted as hex: #RRGGBB (or without the #, in capitals or not) applies at once; #RGB is made #RRGGBB when the field is left or Enter is pressed; anything else is not accepted
// (the field goes back to the colour that is set). The picker and this field always show the same colour. Only 3 and 6 digits: a transparency is chosen with a slider or in the editor.
export const normHex = (t) => {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(t || "").trim());
  if (!m) return null;
  const h = m[1].length === 3 ? m[1].split("").map((c) => c + c).join("") : m[1];
  return `#${h.toLowerCase()}`;
};
export function HexField({ value, onChange, label, className = "", style }) {
  const [t, setT] = useState(value || "");
  const [bad, setBad] = useState(false);
  useEffect(() => { setT(value || ""); setBad(false); }, [value]);  // the picker (or the AI) changed the colour: the field follows
  const type = (e) => {
    const v = e.target.value.replace(/[^#0-9a-fA-F]/g, "").slice(0, 7);
    setT(v);
    const n = normHex(v);
    setBad(!!v && !n && !/^#?[0-9a-f]{1,5}$/i.test(v.replace(/^#/, "")) ? true : false);
    if (n && v.replace(/^#/, "").length === 6) onChange(n);  // six digits: at once; three: when the field is left
  };
  const done = () => { const n = normHex(t); if (n) { if (n !== value) onChange(n); setT(n); setBad(false); } else { setT(value || ""); setBad(false); } };  // not a colour: back to the colour that is set
  return <input type="text" className={`hexfield ${className}`} value={t} maxLength={7} inputMode="text" autoCapitalize="off" spellCheck={false} aria-label={label} aria-invalid={bad || undefined} placeholder="#RRGGBB"
    onChange={type} onBlur={done} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); done(); } }} style={style} />;
}

export function Field({ label, hint, children }) { return <label className="dw-f">{tx(label)}{hint && <> <small className="muted">{tx(hint)}</small></>}{children}</label>; }

export const EN_TAGS = { modern: "modern", warm: "warm", zakelijk: "business-like", speels: "playful", minimalistisch: "minimalist", luxe: "luxurious", natuurlijk: "natural", technisch: "technical", creatief: "creative", klassiek: "classic" };

// Which modules and plugins does the website use? What the standard installation has is on unless the user switched it off (modules_off); everything outside the installation is
// off unless the user added it on purpose (modules_extra): that raises the price per month, so switching it on asks first.
export const isUsed = (m, b) => (m.in_installation !== false ? !(b.modules_off || []).includes(m.key) : (b.modules_extra || []).includes(m.key));
export const effOff = (catalog, b) => (catalog?.modules || []).filter((m) => !isUsed(m, b)).map((m) => m.key);
const euro = (v) => `€ ${Number(v || 0).toFixed(2).replace(".", ",")}`;
export async function flipModule(m, b, upd) {
  if (m.in_installation !== false) { const off = b.modules_off || []; upd({ modules_off: off.includes(m.key) ? off.filter((x) => x !== m.key) : [...off, m.key] }); return; }
  const extra = b.modules_extra || [];
  if (extra.includes(m.key)) { upd({ modules_extra: extra.filter((x) => x !== m.key) }); return; }
  const ok = await confirmDialog(tx("Let op: {0} hoort niet bij de standaard installatie. Je prijs per maand gaat omhoog met {1} (ex btw). Aanzetten?", tx(m.label), euro(m.extra_monthly)), { okLabel: tx("Toch aanzetten"), cancelLabel: tx("Annuleren") });
  if (ok) upd({ modules_extra: [...extra, m.key] });
}
// The price per month of the standard installation, and with the extra modules and plugins that were added.
export function MonthlyPrice({ catalog, b }) {
  const extra = (catalog?.modules || []).filter((m) => m.in_installation === false && (b.modules_extra || []).includes(m.key)).map((m) => m.key);
  const [pr, setPr] = useState(null);
  const sig = extra.join(",");
  useEffect(() => { if (catalog) api("/sitecreator/price/", { method: "POST", body: { extra } }).then(setPr).catch(() => setPr(null)); }, [catalog, sig]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!pr?.available) return null;
  return (
    <div className="alert ok" style={{ margin: ".8rem 0 0" }} role="status">
      <b>{tx("Prijs per maand")}: {euro(pr.monthly)}</b> <small>({tx("ex btw")})</small>
      {Number(pr.extra) > 0
        ? <small style={{ display: "block" }}>{tx("Standaard installatie")} {euro(pr.base)} + {tx("extra")} {euro(pr.extra)}: {pr.lines.map((l) => `${tx(l.label)} ${euro(l.price)}`).join(", ")}</small>
        : <small style={{ display: "block" }}>{tx("Dit is de prijs van de standaard installatie. Een module of plugin die daar niet bij hoort, kun je aanzetten; de prijs per maand gaat dan omhoog.")}</small>}
    </div>
  );
}

// First step of the creator, "Over je organisatie": the data of the entity (module Entiteit) that the prompt uses for the texts, the contact page and the footer; or the button to set it up.
export function AboutOrganisation({ org }) {
  if (!org) return null;
  const word = tx(org.label);
  return (
    <div className="alert" role="status" style={{ margin: "0 0 .8rem", display: "flex", gap: ".6rem", alignItems: "center", flexWrap: "wrap" }}>
      <IconInfo />
      <span style={{ flex: 1, minWidth: 200 }}><b>{tx("Over je {0}", word.toLowerCase())}</b>{" "}
        <small>{org.filled ? tx("De prompt gebruikt de gegevens van je {0} voor de teksten, de contactpagina en de footer.", word.toLowerCase()) : tx("Vul eerst de gegevens in: de prompt gebruikt ze voor de teksten, de contactpagina en de footer.")}</small></span>
      <Link className="btn sm" href="/dashboard/admin/entity">{org.filled ? tx("Gegevens bekijken") : tx("{0} instellen", word)}</Link>
    </div>
  );
}

// The text of the prompt for an external AI, made from everything that was chosen (also used by the quick start on the first step).

// The list of the UI-kit components (easy2edit_tag) as text for the prompt: loaded when it is needed.
function useComponentsText(setKey = "") {
  const [t, setT] = useState("");
  useEffect(() => { loadKit(setKey).then((k) => setT(componentListText(k, "list"))).catch(() => setT("")); }, [setKey]);
  return t;
}

export function promptText(b, catalog, componentsText = "") {
  const photos = (b.photos || []).filter((p) => p.file);
  return buildPrompt({
    name: b.name, kind: b.kind, lang: b.lang, pages: activePages(b).join(", "), extra: b.extra,
    style: [...(b.style_tags || []).map((t) => EN_TAGS[t] || t), b.style].filter(Boolean).join(", "),
    modules: (catalog?.modules || []).filter((m) => isUsed(m, b)), objects: (catalog?.objects || []).filter((o) => (b.objects || []).includes(o.slug)),
    parts: (catalog?.components || []).filter((c) => (b.components || []).includes(c.tag)),
    componentsText, organisation: catalog?.organisation?.text || "", palette: Object.keys(b.colors || {}).length ? { ...DEFAULT_COLORS, ...DEFAULT_DARK, ...b.colors } : null, colorMode: b.color_mode || "light",
    languages: { main: b.lang || "", mainCode: ((catalog?.languages || []).find((l) => l.default) || {}).code || "nl", extra: (b.langs || []).map((c) => (catalog?.languages || []).find((l) => l.code === c)).filter(Boolean), switcher: b.lang_switch !== false }, font: FONTS[b.font || "sans"], radius: b.radius ?? null, theme: b.theme_name || "", photos, rules: catalog?.rules || null,
  });
}


// The quick start on the first step: a short explanation, the switches of the modules and plugins that the site may use, and one button that makes the prompt and copies it.
export function QuickPrompt({ b, catalog, upd }) {
  const compText = useComponentsText(b.component_set || "");
  const [copied, setCopied] = useState(false);
  const [open, setOpen] = useState(false);
  const mods = catalog?.modules || [];
  const extra = (b.langs || []).length;
  const copy = async () => {
    const text = promptText(b, catalog, compText);
    try { await navigator.clipboard.writeText(text); } catch {
      const t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select(); document.execCommand("copy"); t.remove();
    }
    setCopied(true); setTimeout(() => setCopied(false), 2500);
  };
  return (
    <div className="dw-panel">
      <style>{DW_CSS}</style>
      <h3>{tx("Snel starten met een externe AI")}</h3>
      <AboutOrganisation org={catalog?.organisation} />
      <ol className="dw-hint" style={{ margin: "0 0 .6rem", paddingLeft: "1.2rem" }}>
        <li>{tx("Zet hieronder aan welke modules en plugins de site mag gebruiken.")}</li>
        <li>{tx("Kopieer de prompt en plak hem in je AI (Claude, ChatGPT, Gemini …). Die maakt een ZIP met de pagina's (html), style.css, de afbeeldingen in img/ en per extra taal een bestand vertalingen-<taal>.json.")}</li>
        <li>{tx("Lees het ZIP-bestand hieronder in: easy2edit importeert de pagina's, de afbeeldingen en de vertalingen, en zet de gekozen modules aan.")}</li>
      </ol>
      <div className="row" style={{ justifyContent: "flex-start", alignItems: "center", gap: ".6rem", flexWrap: "wrap" }}>
        <button type="button" className="btn primary" onClick={copy} disabled={!catalog}><IconBolt /> {copied ? tx("Gekopieerd naar het klembord") : tx("Kopieer AI-prompt")}</button>
        <button type="button" className="btn" onClick={() => setOpen(!open)} aria-expanded={open}>{tx("Modules en plugins")} ({mods.filter((m) => isUsed(m, b)).length}/{mods.length})</button>
        <small className="muted">{extra ? tx("Met {0} extra taal/talen: de prompt vraagt ook de vertaalbestanden.", extra) : tx("Kies bij de talen hieronder extra talen: dan vraagt de prompt ook de vertaalbestanden.")}</small>
      </div>
      <MonthlyPrice catalog={catalog} b={b} />
      {open && (
        <div className="dw-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", marginTop: ".8rem" }}>
          {mods.map((m) => { const out = m.in_installation === false, on = isUsed(m, b); return (
            <label key={m.key} className={`dw-mod ${on ? "on" : ""}`}>
              <span className="switch"><input type="checkbox" checked={on} onChange={() => flipModule(m, b, upd)} /><span /></span>
              <span className="dw-mod-t"><b>{tx(m.label)}</b><span className="dw-tags">{m.kind === "plugin" && <i>{tx("plugin")}</i>}{out && <i>{tx("buiten de installatie")}{Number(m.extra_monthly) > 0 ? ` · + ${euro(m.extra_monthly)} ${tx("p/m")}` : ""}</i>}</span></span>
            </label>); })}
        </div>
      )}
    </div>
  );
}

// The prompt for an external AI (Claude, ChatGPT, Gemini...) made from everything that was chosen in the step plan: the AI makes the website as HTML pages in a ZIP that can be read back in here.
export function DesignPromptPopup({ b, catalog, onClose }) {
  const compText = useComponentsText(b.component_set || "");
  const [tab, setTab] = useState("prompt");
  const [copied, setCopied] = useState(false);
  const photos = (b.photos || []).filter((p) => p.file);
  const text = promptText(b, catalog, compText);
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); } catch { document.getElementById("si-dprompt")?.select(); document.execCommand("copy"); }
    setCopied(true); setTimeout(() => setCopied(false), 2000);
  };
  const download = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" })); a.download = `${(b.name || "website").toLowerCase().replace(/[^a-z0-9]+/g, "-")}-prompt.txt`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
  const chips = [[tx("Pagina's"), activePages(b).length], [tx("Modules"), (catalog?.modules || []).filter((m) => isUsed(m, b)).length], [tx("Systeemobjecten"), (b.objects || []).length], [tx("Foto's"), photos.length]];
  return createPortal(
    <div className="pb-objback" style={{ zIndex: 1300 }} onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="pb-objpop" role="dialog" aria-label={tx("AI-prompt voor een externe AI")} style={{ width: "min(900px, 94vw)", maxHeight: "90vh", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div className="pb-objhead"><strong>{tx("AI-prompt voor een externe AI")}</strong><span style={{ flex: 1 }} /><button type="button" className="pb-panelx" onClick={onClose} aria-label={tx("Sluiten")}>×</button></div>
        <div style={{ padding: "1rem 1.2rem 1.2rem", overflowY: "auto", display: "flex", flexDirection: "column", gap: ".8rem" }}>
          <Tabs value={tab} onChange={setTab} tabs={[["prompt", "Prompt"], ["how", "Zo gebruik je het"]]} />
          {tab === "prompt" && (
            <div className="form">
              <p className="muted" style={{ margin: 0 }}>{tx("Deze prompt is gemaakt van je keuzes: stijl, kleuren, pagina's, modules, systeemobjecten en foto's. Een externe AI maakt er een ZIP-bestand mee met HTML-pagina's die je hier weer inleest.")}</p>
              <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>{chips.map(([l, n]) => <span key={l} className="badge">{l}: {n}</span>)}{b.theme_name && <span className="badge">{tx("Thema")}: {b.theme_name}</span>}</div>
              <textarea id="si-dprompt" readOnly rows={16} value={text} onFocus={(e) => e.target.select()} style={{ fontFamily: "ui-monospace, Menlo, monospace", fontSize: ".82rem" }} />
              <div className="row" style={{ justifyContent: "flex-start", alignItems: "center" }}>
                <button type="button" className="btn primary" onClick={copy}><IconBolt /> {copied ? tx("Gekopieerd") : tx("Prompt kopiëren")}</button>
                <button type="button" className="btn" onClick={download}>{tx("Downloaden als tekstbestand")}</button>
                <small className="muted">{text.length.toLocaleString()} {tx("tekens")}</small>
              </div>
            </div>
          )}
          {tab === "how" && (
            <ol className="muted" style={{ margin: 0, paddingLeft: "1.2rem", display: "flex", flexDirection: "column", gap: ".5rem" }}>
              <li>{tx("Kopieer de prompt en plak hem in een AI die bestanden kan maken (Claude, ChatGPT, Gemini).")}</li>
              <li>{tx("De AI levert één ZIP-bestand op met de HTML-pagina's, style.css en de illustraties. Je foto's staan er niet in: die zijn al bewaard in dit ontwerp en worden bij het importeren toegevoegd.")}</li>
              <li>{tx("Kom terug naar dit ontwerp, ga naar stap 1 en klik op ZIP-bestand inlezen. Claude verbetert het ontwerp daarna met je kleuren, foto's en modules, of je gaat meteen naar de stappen en importeert het.")}</li>
              <li>{tx("Kies bij het importeren de weergave Bewerkbaar: dan worden de pagina's opgebouwd met de blokken van de pagina-editor en komen de systeemobjecten als levende blokken op hun plek.")}</li>
            </ol>
          )}
        </div>
      </div>
    </div>, document.body);
}


// The overview of ALL modules and plugins of the system that a website can use (also new ones that are added later: they are on by default) and its system objects (live blocks).
export function ModulePicker({ catalog, b, upd }) {
  const objects = b.objects || [], off = b.modules_off || [];
  const onChange = (p) => upd({ ...(p.off ? { modules_off: p.off } : {}), ...(p.extra ? { modules_extra: p.extra } : {}), objects: p.objects });
  const [q, setQ] = useState("");
  if (!catalog) return <div className="dw-panel"><span className="muted"><Loading /></span></div>;
  const toggle = (list, k) => (list.includes(k) ? list.filter((x) => x !== k) : [...list, k]);
  const keys = catalog.modules.map((m) => m.key), shown = catalog.modules.filter((m) => matches(q, m.label, m.desc, m.key, tileWords(m.key)));
  const onCount = catalog.modules.filter((m) => isUsed(m, b)).length, kinds = [...new Set(catalog.objects.map((o) => o.kind_label))];
  return (
    <>
      <style>{DW_CSS}</style>
      <div className="dw-panel">
        <div className="dw-ph"><h3>{tx("Modules en plugins")} <span className="dw-count">{onCount} / {keys.length} {tx("aan")}</span></h3>
          <span className="dw-tools"><input className="dw-search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={tx("Zoeken…")} aria-label={tx("Zoeken…")} /><button type="button" className="btn sm" onClick={() => onChange({ off: [], objects })} title={tx("Zet alles aan wat bij de standaard installatie hoort")}>{tx("Alles aan")}</button><button type="button" className="btn sm" onClick={() => onChange({ off: catalog.modules.filter((m) => m.in_installation !== false).map((m) => m.key), extra: [], objects })}>{tx("Alles uit")}</button></span></div>
        <p className="dw-hint">{tx("Wat bij de standaard installatie hoort staat aan. De AI richt de pagina's er op in (de juiste knoppen, links en onderdelen) en bij het importeren worden ze aangezet. Zet uit wat je niet wilt. Een module of plugin die niet bij de installatie hoort kun je ook aanzetten; de prijs per maand gaat dan omhoog.")}</p>
        <div className="dw-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(290px, 1fr))" }}>
          {shown.map((m) => { const out = m.in_installation === false, on = isUsed(m, b); return (
            <label key={m.key} className={`dw-mod ${on ? "on" : ""}`}>
              <span className="switch"><input type="checkbox" checked={on} onChange={() => flipModule(m, b, upd)} /><span /></span>
              <span className="dw-mod-t"><b>{tx(m.label)}</b>
                <small>{tx(m.desc) || "—"}</small>
                <span className="dw-tags"><i className={m.enabled ? "ok" : ""}>{m.enabled ? tx("aan in het systeem") : tx("uit in het systeem")}</i>{m.kind === "plugin" && <i>{tx("plugin")}</i>}{m.auto && <i>{tx("automatisch")}</i>}{out && <i>{tx("buiten de installatie")}{Number(m.extra_monthly) > 0 ? ` · + ${euro(m.extra_monthly)} ${tx("p/m")}` : ""}</i>}</span></span>
            </label>); })}
          {!shown.length && <span className="muted">{tx("Niets gevonden.")}</span>}
        </div>
        <MonthlyPrice catalog={catalog} b={b} />
      </div>
      <div className="dw-panel">
        <div className="dw-ph"><h3>{tx("Systeemobjecten")} <span className="dw-count">{objects.length} {tx("gekozen")}</span></h3>
          <span className="dw-tools"><button type="button" className="btn sm" onClick={() => onChange({ off, objects: catalog.objects.map((o) => o.slug) })}>{tx("Alles aan")}</button><button type="button" className="btn sm" onClick={() => onChange({ off, objects: [] })}>{tx("Alles uit")}</button></span></div>
        <p className="dw-hint">{tx("Systeemobjecten zijn kant-en-klare, levende blokken (zoals het productenoverzicht, de agenda, een abonnement of een donatieknop). De AI zet ze op de plek waar ze passen; je kunt ze daarna in de pagina-editor verplaatsen. Ze werken bij de weergave Bewerkbaar.")}</p>
        {!catalog.objects.length && <span className="muted">{tx("Er zijn nog geen systeemobjecten beschikbaar.")}</span>}
        {kinds.map((kd) => (
          <div key={kd}>
            <small className="muted">{kd}</small>
            {(() => {
              const chip = (o) => { const on = objects.includes(o.slug); return <button type="button" key={o.slug} className={`dw-chip ${on ? "on" : ""}`} aria-pressed={on} title={`${o.description ? tx(o.description) + " · " : ""}${o.installed === false ? tx("wordt geïnstalleerd") : o.slug}`} onClick={() => onChange({ off, objects: toggle(objects, o.slug) })}>{on && <IconCheck />} {o.name}{o.installed === false && <small className="muted"> · {tx("wordt geïnstalleerd")}</small>}</button>; };
              const list = catalog.objects.filter((o) => o.kind_label === kd);
              if (!list.some((o) => o.category)) return <div className="dw-chips">{list.map(chip)}</div>;  // the widgets: grouped by category and sub category
              const cats = [...new Set(list.map((o) => o.category || "Overig"))].sort();
              return cats.map((cat) => (
                <div key={cat} style={{ marginTop: ".3rem" }}>
                  <small className="muted" style={{ fontWeight: 700 }}>{tx(cat)}</small>
                  {[...new Set(list.filter((o) => (o.category || "Overig") === cat).map((o) => o.subcategory || ""))].sort().map((sub) => (
                    <div key={sub} className="dw-chips" style={{ marginTop: ".2rem" }}>
                      {sub && <small className="muted" style={{ alignSelf: "center" }}>› {tx(sub)}</small>}
                      {list.filter((o) => (o.category || "Overig") === cat && (o.subcategory || "") === sub).map(chip)}
                    </div>
                  ))}
                </div>
              ));
            })()}
          </div>
        ))}
      </div>
    </>
  );
}

// The look of the design flow (stepper, panels, tiles). Uses the colours of the system, so it follows the light and dark mode.
export const DW_CSS = `
.dw{display:grid;grid-template-columns:276px minmax(0,1fr);flex:1;min-height:0;background:var(--bg)}
.dw-side{border-right:1px solid var(--line);background:var(--card);padding:1.3rem 1rem 1rem;display:flex;flex-direction:column;gap:1.1rem;overflow-y:auto}
.dw-brand strong{display:block;font-size:1.05rem;line-height:1.25;overflow-wrap:anywhere}.dw-brand small{color:var(--muted);font-size:.78rem}
.dw-bar{height:5px;border-radius:99px;background:var(--line);overflow:hidden;margin-top:.6rem}.dw-bar i{display:block;height:100%;background:var(--blue);border-radius:99px;transition:width .35s}
.dw-steps{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;flex:1}
.dw-steps li:not(:last-child)::after{content:"";display:block;width:2px;height:9px;background:var(--line);margin:0 0 0 .95rem}
.dw-step{display:flex;gap:.8rem;align-items:center;width:100%;text-align:left;background:none;border:0;padding:.5rem .55rem;border-radius:12px;color:var(--text);cursor:pointer;font:inherit}
.dw-step:hover{background:var(--hover)}.dw-step.on{background:color-mix(in srgb,var(--blue) 12%,transparent)}
.dw-dot{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;border:1.5px solid var(--line);color:var(--muted);flex:none;background:var(--card);transition:all .2s}
.dw-dot svg{width:17px;height:17px}.dw-step.done .dw-dot{border-color:var(--blue);color:var(--blue)}.dw-step.on .dw-dot{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:0 4px 12px color-mix(in srgb,var(--blue) 40%,transparent)}
.dw-txt{display:flex;flex-direction:column;min-width:0}.dw-txt b{font-size:.92rem;font-weight:650}.dw-txt small{color:var(--muted);font-size:.76rem}
.dw-side-foot{display:flex;flex-direction:column;gap:.6rem;font-size:.8rem;color:var(--muted)}
.dw-main{display:flex;flex-direction:column;min-width:0;min-height:0}
.dw-head{padding:1.5rem 2.2rem .5rem}.dw-kicker{font-size:.72rem;letter-spacing:.09em;text-transform:uppercase;color:var(--blue);font-weight:700}
.dw-head h2{margin:.15rem 0 .35rem;font-size:1.6rem;line-height:1.2}.dw-head p{margin:0;color:var(--muted);max-width:62rem}
.dw-body{flex:1;overflow-y:auto;padding:1rem 2.2rem 1.8rem;display:flex;flex-direction:column;gap:1.1rem}
.dw-panel{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:1.2rem 1.35rem;box-shadow:var(--shadow);display:flex;flex-direction:column;gap:.95rem}
.dw-panel h3{margin:0;font-size:1rem}.dw-ph{display:flex;justify-content:space-between;align-items:center;gap:.8rem;flex-wrap:wrap}.dw-tools{display:flex;gap:.45rem;align-items:center;flex-wrap:wrap}
.dw-hint{margin:-.45rem 0 0;color:var(--muted);font-size:.85rem;max-width:60rem}.dw-count{font-size:.75rem;font-weight:600;color:var(--muted);margin-left:.4rem;background:var(--hover);border:1px solid var(--line);border-radius:99px;padding:.1rem .55rem}
.dw-search{max-width:190px}
.dw-foot{border-top:1px solid var(--line);padding:.85rem 2.2rem;display:flex;align-items:center;gap:1rem;justify-content:space-between;background:var(--card)}
.dw-foot .dw-note{color:var(--muted);font-size:.8rem;flex:1;text-align:center}
.dw-grid{display:grid;gap:.9rem}.dw-2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
.dw-f{display:flex;flex-direction:column;gap:.35rem;font-weight:600;font-size:.84rem}.dw-f small{font-weight:400;color:var(--muted)}
.dw-opt{border:1.5px solid var(--line);border-radius:14px;background:var(--card);padding:.9rem;text-align:left;cursor:pointer;transition:border-color .15s,box-shadow .15s,transform .15s;color:var(--text);font:inherit;display:flex;flex-direction:column;gap:.3rem}
.dw-opt:hover{border-color:var(--muted);transform:translateY(-1px)}.dw-opt.on{border-color:var(--blue);box-shadow:0 0 0 3px color-mix(in srgb,var(--blue) 22%,transparent)}
.dw-opt b{font-size:.95rem}.dw-opt small{color:var(--muted);font-size:.8rem}
.dw-pal{display:flex;height:60px;border-radius:12px;overflow:hidden;border:1px solid var(--line)}.dw-pal div{flex:1}
.dw-band{display:flex;height:46px;border-radius:9px;overflow:hidden;margin:-.1rem 0 .2rem;border:1px solid var(--line)}.dw-band i{flex:1}
.dw-chips{display:flex;flex-wrap:wrap;gap:.45rem;margin-top:.35rem}
.dw-chip{display:inline-flex;align-items:center;gap:.35rem;border:1.5px solid var(--line);background:var(--card);color:var(--text);border-radius:99px;padding:.38rem .9rem;font:inherit;font-size:.84rem;cursor:pointer;transition:all .15s}
.dw-chip svg{width:14px;height:14px}.dw-chip:hover{border-color:var(--muted)}.dw-chip.on{background:var(--blue);border-color:var(--blue);color:#fff}
.dw-mod{display:flex;gap:.8rem;align-items:flex-start;border:1.5px solid var(--line);border-radius:14px;padding:.8rem .9rem;cursor:pointer;background:var(--card);transition:all .15s}
.dw-mod.on{border-color:color-mix(in srgb,var(--blue) 55%,var(--line));background:color-mix(in srgb,var(--blue) 5%,var(--card))}.dw-mod-t{display:flex;flex-direction:column;gap:.15rem;min-width:0}
.dw-mod-t small{color:var(--muted);font-size:.8rem;line-height:1.35}.dw-tags{display:flex;gap:.3rem;flex-wrap:wrap;margin-top:.25rem}
.dw-tags i{font-style:normal;font-size:.68rem;padding:.08rem .5rem;border-radius:99px;border:1px solid var(--line);color:var(--muted)}.dw-tags i.ok{color:var(--ok-fg);background:var(--ok-bg);border-color:transparent}
.dw-mode svg{width:34px;height:34px;margin-bottom:.2rem}
.hexfield{flex:1;min-width:0;width:100%;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85rem;padding:.3rem .45rem;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--text)}.hexfield[aria-invalid="true"]{border-color:var(--danger)}.dw-color{display:flex;align-items:center;gap:.7rem;border:1px solid var(--line);border-radius:12px;padding:.5rem .65rem}.dw-color input[type=color]{width:44px;height:38px;padding:0;border:0;background:none;cursor:pointer}.dw-color span{flex:1;min-width:0}.dw-color b{display:block;font-size:.82rem}.dw-color input[type=text]{max-width:104px;font-family:ui-monospace,Menlo,monospace}
.dw-drop{border:2px dashed var(--line);border-radius:14px;padding:1.6rem;text-align:center;color:var(--muted);cursor:pointer;transition:all .15s}.dw-drop:hover{border-color:var(--blue);color:var(--text)}
.dw-photo{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--card);display:flex;flex-direction:column}.dw-photo img{width:100%;height:140px;object-fit:cover;display:block}.dw-photo div{padding:.6rem;display:flex;flex-direction:column;gap:.4rem}
.dw-page{display:flex;gap:.6rem;align-items:center;border:1px solid var(--line);border-radius:12px;padding:.45rem .6rem;background:var(--card)}.dw-page>b{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;background:var(--hover);font-size:.75rem;color:var(--muted);flex:none}
.dw-zip{display:flex;gap:1rem;align-items:center;flex-wrap:wrap;border:1.5px dashed var(--line);border-radius:14px;padding:1rem 1.1rem}.dw-zip>span{flex:1;min-width:220px}
.dw-doc{border:1px solid var(--line);border-radius:14px;padding:.8rem .95rem;display:flex;flex-direction:column;gap:.7rem;background:var(--card)}.dw-doc-h{display:flex;align-items:center;gap:.7rem;flex-wrap:wrap}.dw-doc-h>svg{width:22px;height:22px;color:var(--muted);flex:none}
.dw-doc-b{display:flex;flex-direction:column;gap:.7rem}.dw-doc-b ul{margin:.25rem 0 0;padding-left:1.15rem;display:flex;flex-direction:column;gap:.15rem;font-size:.9rem}
.dw-prog{height:9px;border-radius:99px;background:var(--line);overflow:hidden}.dw-prog i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--blue),color-mix(in srgb,var(--blue) 55%,#fff));transition:width .5s;background-size:200% 100%;animation:dwflow 1.6s linear infinite}@keyframes dwflow{from{background-position:200% 0}to{background-position:0 0}}
.dw-tag{display:inline-flex;align-items:center;gap:.3rem;font-size:.78rem;padding:.2rem .65rem;border-radius:99px;background:var(--ok-bg);color:var(--ok-fg)}.dw-tag svg{width:13px;height:13px}
.dw-stat{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.8rem}.dw-stat>div{border:1px solid var(--line);border-radius:14px;padding:.8rem .9rem;background:var(--card);display:flex;flex-direction:column;gap:.15rem}.dw-stat small{color:var(--muted)}
@media (max-width:900px){.dw{grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr)}.dw-side{flex-direction:row;overflow-x:auto;border-right:0;border-bottom:1px solid var(--line);padding:.55rem}.dw-steps{flex-direction:row}.dw-steps li::after{display:none}.dw-txt small,.dw-brand,.dw-side-foot{display:none}.dw-head,.dw-body,.dw-foot{padding-left:1rem;padding-right:1rem}.dw-2{grid-template-columns:1fr}.dw-foot .dw-note{display:none}}
`;
