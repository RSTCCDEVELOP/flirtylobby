# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The DESIGN MODEL: one JSON document that describes a whole website design in the terms of easy2edit, so that a generator (the creator, an AI, or a person) can make a design from the
customer's input, and so that a design that was handed over (for example a PDF) can be checked: can it be made with what easy2edit has today, and what is missing?

  {"model": "easy2edit-design", "version": 1, "name": "...",
   "brief":  {"business": "...", "audience": "...", "tone": "...", "languages": ["nl"], "direction": "photo|editorial|visual|classic|bold", "component_set": ""},
   "layout_type": "full|boxed|custom"   A: full = 100% of the browser (max_width 0); B: boxed = a centred column of 1100 px with its OWN page background around it and its own container (container: radius, shadow,
                                         border_w, padding, margin, optional bg/border_c as #rrggbb); C: custom = another structure, named in "custom": sidebar, split, asymmetric, bento, floating, overlap, dashboard, columns
                                         (with its width 960, 1280 or 1440 in max_width). Always say the type, the width, the page background (surfaces) and the container separately.
   "hero_concept": "H01".."H15"      the hero concept of the master prompt (see HERO_CONCEPTS); "navigation_type": one of NAV_CONCEPTS; "design_style": a style of DESIGN_STYLES or a combination (free text)
   "page_photo": {"overlay": 0.55}   the page background is ONE photograph behind the whole page (darkened by a layer), as a boxed design shows next to its column (use it with layout_type boxed)
   "max_width": 0|960|1100|1280|1440   the width of the content: 0 = page-wide (bands and pictures run edge to edge, as in most PDFs), a number = a centred column; a framed design (page background around it) has a column,
   "theme":  {<the real keys of the theme, for example "header_layout": "split", "header_style": "plain", "header_side": "left", "topbar": "show", "font_heading": "Fraunces", "radius": 14>},
   "menu":   [{"title": "Home", "icon": "home", "children": [{"title": "...", "icon": ""}]}]       the menu; an icon shows in the side menu (home, hanger, layers, grid, book, heart, user, search, bag, star, tag, gift, info, mail, calendar, leaf)
   "pages":  [{"file": "index.html", "title": "...", "description": "...", "sections": [ SECTION, ... ]}]}

  RULE: the header (ui-navbar) and the footer (ui-footer) are added by the system, ONCE each, on every page: ONE header at the top, ONE footer at the bottom. Never put "ui-navbar" or "ui-footer" in
  the sections of a page (that gives a second footer); say how they look with the theme (header_*, footer_*) and the menu.

  RULE: the main content block is ONE colour by default: a free design has bands with "bg": "none". A tinted band ("bg": "soft") only where the design that is described SHOWS one (for example a tinted finder panel) or the customer asks for it; the colour otherwise comes from the components.

  SECTION = {"tag": "ui-...", "id": "x", "goal": "what it says", "title": "", "eyebrow": "", "intro": "", "options": {...}}      one component of the component set
          | {"sysobject": "slug", "id": "x", "options": {...}}                                                                a live part (shop, media, widget)
          | {"layout": "band", "id": "x", "cols": "1|2|3|4|2-1|1-2|3-1|1-3|1-2-1", "bg": "none|soft", "valign": "top|center", "screen": false, "cells": [{"tag"|"sysobject": ..., "also": [more components in the same column, at most 3]}, ...],
             "width": "default|50|60|70|80|90|720px" (a band narrower than the page: a share or a fixed width in px), "balign": "left|center|right" (its place), "v": "top|center|bottom" (its content up and down)}
             a cell of a band can itself be a GRID INSIDE THE COLUMN: {"layout": "band", "cols": "2|3|4", "cells": [...]} (one level deep, never a grid in that grid)
          a sysobject section can say in "options": "w": "80%|640px", "align": "left|center|right", "pad": px (the width, place and inner space of the live block)
          | {"missing": {"naam": "...", "doel": "...", "voorbeeldinhoud": {...}}}                                          a part for which no component exists (a component request)

`check(model)` returns what is valid and what is missing (`needs`): a tag that is not in the component set, a column ratio, an option or a theme value that the system does not know. The creator
turns the needs into component requests (Admin -> Component requests), `to_plan(model)` gives the plan in the format that the creator uses."""
import re

from . import componentpacks, theme

MODEL = "easy2edit-design"
VERSION = 1
COLS = ("1", "2", "3", "4", "2-1", "1-2", "3-1", "1-3", "1-2-1")  # the column ratios that a band of the creator knows
MENU_ICONS = ("home", "hanger", "layers", "grid", "book", "heart", "user", "search", "bag", "star", "tag", "gift", "info", "mail", "calendar", "leaf")  # the icons of a menu item (frontend/components/MenuIcons.js)
CHROME_TAGS = ("ui-navbar", "ui-footer")  # the header and the footer: made once by the system for every page, never a section of a page
SUPPORTED_OPTIONS = {"layout", "style", "size", "ratio", "hover", "button", "show_sizes", "show_heart", "show_flag", "show_price", "show_summary", "show_stock", "filter_panel", "only", "autoplay", "w", "align", "pad"}  # settings of the shop object


OPTION_VALUES = {"layout": ("grid", "rows", "carousel", "finder"), "style": ("card", "flat", "outline", "editorial"), "size": ("sm", "md", "lg"), "ratio": ("1/1", "4/3", "16/9", "3/4"), "hover": ("lift", "second", "plane", "none")}  # the choices of the shop object (webshop plugin, DESIGN_CHOICES)


def _need(kind, where, what, why=""):
    return {"kind": kind, "where": where, "what": what, "why": why}


def _walk(sections, where, depth=0):
    """Every section with its place and its depth (0 = on the page, 1 = in a column of a band, 2 = a band inside a column), bands opened."""
    for n, s in enumerate(sections or []):
        here = f"{where} section {n + 1}" if depth == 0 else f"{where} part {n + 1}"
        yield here, s, depth
        if isinstance(s, dict) and s.get("layout") == "band":
            for m, c in enumerate(s.get("cells") or []):
                yield from _walk([c], f"{here} column {m + 1}", depth + 1)
                for j, a in enumerate((c.get("also") or []) if isinstance(c, dict) else []):
                    yield f"{here} column {m + 1} part {j + 2}", a, depth + 1


def check(model, set_key=None):
    """{"ok": bool, "theme": clean values, "errors": {...}, "needs": [...], "sections": n}. ok = nothing is missing and nothing is wrong."""
    errors, needs, notes = {}, [], []  # notes: properties that the theme cannot store yet (reported, they do not block the design)
    if not isinstance(model, dict) or model.get("model") != MODEL:
        return {"ok": False, "theme": {}, "errors": {"model": f'Not a design model (model must be "{MODEL}").'}, "needs": [], "sections": 0}
    tags = {c["easy2edit_tag"] for c in componentpacks.get(set_key or None)["components"]}
    if "max_width" in model and content_width(model) is None:
        errors["max_width"] = "Use 0 (page-wide), 960, 1100, 1280 or 1440."
    if model.get("page_photo") is not None and not isinstance(model["page_photo"], dict):
        errors["page_photo"] = 'Use {"overlay": 0-0.9}.'
    if model.get("hero_concept") is not None and model["hero_concept"] not in HERO_CONCEPTS:
        errors["hero_concept"] = "Use one of: " + ", ".join(HERO_CONCEPTS)
    if model.get("navigation_type") is not None and model["navigation_type"] not in NAV_CONCEPTS:
        errors["navigation_type"] = "Use one of: " + ", ".join(NAV_CONCEPTS)
    if "layout_type" in model and model["layout_type"] not in LAYOUT_TYPES:
        errors["layout_type"] = "Use one of: " + ", ".join(LAYOUT_TYPES)
    if model.get("custom") is not None and model["custom"] not in CUSTOM_KINDS:
        errors["custom"] = "Use one of: " + ", ".join(CUSTOM_KINDS)
    if layout_type(model) == "custom" and not model.get("custom"):
        needs.append(_need("layout", "design", "custom layout without a name", "say which structure: " + ", ".join(CUSTOM_KINDS)))
    if isinstance(model.get("container"), dict):
        for k, v in model["container"].items():
            if k not in CONTAINER_KEYS or (k not in container(model) and v is not None):
                errors[f"container.{k}"] = "Unknown or invalid container setting (valid: " + ", ".join(CONTAINER_KEYS) + ")."
        for k in container(model):
            if k not in CONTAINER_LIVE:
                notes.append(f"container {k}: shows in the creator design only (the theme of easy2edit does not store it yet)")
    sf = (model.get("surfaces") or {}).get("page")
    if sf is not None and sf not in SURFACE_ROLES:
        errors["surfaces.page"] = "Unknown role: " + ", ".join(SURFACE_ROLES)
    pb = model.get("page_background")
    if pb is not None and (not isinstance(pb, dict) or pb.get("layout") not in PAGE_BG_LAYOUTS):
        errors["page_background"] = "layout must be one of: " + ", ".join(PAGE_BG_LAYOUTS)
    for k in (model.get("theme") or {}):
        if k not in LAYOUT_THEME_KEYS:
            errors[f"theme.{k}"] = "A design model is layout only: colours, fonts and photos belong to the site."
    clean, terr = theme.validate(model.get("theme") or {})
    for k, v in terr.items():
        errors[f"theme.{k}"] = v
    for n, it in enumerate(model.get("menu") or []):
        for sub_ in [it] + list(it.get("children") or []) if isinstance(it, dict) else []:
            if sub_.get("icon") and sub_["icon"] not in MENU_ICONS:
                needs.append(_need("menu icon", f"menu item {n + 1}", str(sub_["icon"]), "an icon of the list: " + ", ".join(MENU_ICONS)))
    count = 0
    for page in model.get("pages") or []:
        where = f"page {page.get('file') or '?'}"
        for here, s, depth in _walk(page.get("sections"), where):
            if not isinstance(s, dict):
                errors[here] = "A section is an object."
                continue
            count += 1
            if s.get("missing"):
                m = s["missing"]
                needs.append(_need("component", here, str(m.get("naam") or m.get("voorgesteld_type") or "?"), str(m.get("doel") or "")))
            elif s.get("layout") == "band":
                if depth >= 2:  # a grid inside a column is a grid part of the editor (one level deep); a grid in that grid does not exist
                    needs.append(_need("columns", here, "a grid inside a grid", "a grid inside a column is one level deep: put the parts side by side in that grid, or use a component"))
                elif depth == 1 and str(s.get("cols")) not in ("2", "3", "4"):
                    needs.append(_need("columns", here, f"column ratio {s.get('cols')!r} of a grid inside a column", "a grid inside a column knows: 2, 3, 4"))
                w = str(s.get("width") or "default")
                if not re.fullmatch(r"(default|50|60|70|80|90|100|[1-9][0-9]{2,3}px)", w):
                    errors[f"{here} width"] = 'Use "default", a share 50-100 or a width in px ("720px").'
                if s.get("balign") not in (None, "left", "center", "right"):
                    errors[f"{here} balign"] = "Use left, center or right."
                if s.get("v") not in (None, "top", "center", "bottom"):
                    errors[f"{here} v"] = "Use top, center or bottom."
                if depth == 0 and s.get("cols") not in COLS:
                    needs.append(_need("columns", here, f"column ratio {s.get('cols')!r}", "a band knows: " + ", ".join(COLS)))
            elif s.get("tag") in CHROME_TAGS:
                errors[here] = f'{s["tag"]} is not a section: the system adds ONE header and ONE footer to every page (a second footer would show twice). Describe them with the theme (header_*, footer_*) and the menu.'
            elif s.get("tag"):
                if s["tag"] not in tags:
                    needs.append(_need("component", here, s["tag"], str(s.get("goal") or "")))
            elif not s.get("sysobject"):
                errors[here] = 'A section has a "tag", a "sysobject", a "layout": "band" or a "missing".'
            for opt, val in (s.get("options") or {}).items():
                if opt not in SUPPORTED_OPTIONS:
                    needs.append(_need("option", here, opt, f"setting {opt!r} of {s.get('tag') or s.get('sysobject') or 'the section'} does not exist"))
                elif opt in OPTION_VALUES and val not in OPTION_VALUES[opt]:
                    needs.append(_need("option", here, f"{opt}={val}", f"{opt} knows: " + ", ".join(OPTION_VALUES[opt])))
    return {"ok": not errors and not needs, "theme": clean, "errors": errors, "needs": needs, "notes": notes, "sections": count}


def to_plan(model):
    """The plan in the format of the creator (`_site_plan`): pages with sections; a part that is missing becomes a {"missing": ...} section (the creator asks for the component)."""
    out = []
    for page in model.get("pages") or []:
        secs = []
        for s in page.get("sections") or []:
            if isinstance(s, dict) and s.get("tag") in CHROME_TAGS:  # one header and one footer, made by the system: never a section
                continue
            secs.append({k: v for k, v in s.items() if k != "options"} if isinstance(s, dict) else s)
        out.append({"file": page.get("file") or "index.html", "title": str(page.get("title") or "")[:60], "description": str(page.get("description") or "")[:155], "sections": secs})
    return {"pages": out, "brand": str((model.get("brief") or {}).get("business") or model.get("name") or "")[:40]}


def schema_text(set_key=None):
    """The model for the AI: the format above and, built from the system itself, what is allowed (the theme keys with their choices, the tags of the component set)."""
    lines = [__doc__.split("`check(model)`")[0].strip(), "", "ALLOWED THEME KEYS (value = choice, number range or colour):"]
    for key, f in theme.FIELDS.items():
        if f["type"] == "choice" and key.startswith(("header", "topbar", "menu", "footer", "font", "block", "tab", "default_mode")):
            lines.append(f"- {key}: " + " | ".join(str(c["value"]) for c in f["choices"][:14]))
        elif f["type"] == "number" and key.startswith(("header", "topbar", "radius")):
            lines.append(f"- {key}: number {f['min']}..{f['max']}")
    lines += ["", "TAGS OF THE COMPONENT SET: " + ", ".join(sorted(c["easy2edit_tag"] for c in componentpacks.get(set_key or None)["components"]))]
    lines += ["", "SHOP OBJECT OPTIONS (section options): " + ", ".join(sorted(SUPPORTED_OPTIONS))]
    return "\n".join(lines)


# ── the LIBRARY of design models: every file in design_models/ is one design that the creator can build. New designs are added from PDFs (see md/architecture/creator-design-model.md). ──
from pathlib import Path  # noqa: E402

LIB_DIR = Path(__file__).parent / "design_models"


EXTRA_SOURCES = {}   # name -> function() -> [model dict]: models that are not in the files (the designer service: approved and synchronised models). An extra model with the key of a file model replaces it.
_PREVIEW = {}        # key -> model: a model that is checked before it is approved (see preview())


def file_models():
    """The design models in the files of the library (apps/core/design_models), sorted by file name."""
    import json

    out = []
    for f in sorted(LIB_DIR.glob("*.json")):
        try:
            m = json.loads(f.read_text())
        except ValueError:
            continue
        if m.get("model") == MODEL and m.get("key"):
            out.append(m)
    return out


def all_models():
    """Every model of the library: the files, with the extra sources on top (same key = the extra model wins)."""
    by = {m["key"]: m for m in file_models()}
    for name, fn in list(EXTRA_SOURCES.items()):
        try:
            for m in fn() or []:
                if isinstance(m, dict) and m.get("model") == MODEL and m.get("key"):
                    by[m["key"]] = m
        except Exception:  # noqa: BLE001 - a source that fails never breaks the library
            continue
    return list(by.values())


class preview:
    """with preview(model): the model can be found with get() and is used by the creator code (a draft that is checked before it is approved)."""

    def __init__(self, model):
        self.model = model

    def __enter__(self):
        _PREVIEW[self.model["key"]] = self.model
        return self.model

    def __exit__(self, *a):
        _PREVIEW.pop(self.model["key"], None)


def library():
    """[{key, name, description, tags, match, source}] of every design model of the library (sorted by name)."""
    out = []
    for m in all_models():
        out.append({"key": m["key"], "name": m.get("name") or m["key"], "description": m.get("description", ""), "tags": m.get("tags") or [], "match": m.get("match") or [], "source": m.get("source", "")})
    return sorted(out, key=lambda x: x["name"].lower())


def get(key):
    """The design model with this key, or None."""
    key = str(key or "")
    if key in _PREVIEW:
        return _PREVIEW[key]
    for m in all_models():
        if m["key"] == key:
            return m
    return None


def match(brief):
    """The key of the design model that the customer asked for: its key in the brief, else a model whose name or match words are in the style/extra text of the brief (a design that he named), else ''."""
    b = brief or {}
    if b.get("design_model") and get(b["design_model"]):
        return b["design_model"]
    text = " ".join(str(b.get(k) or "") for k in ("style", "extra")).lower()
    best, hit = "", 0
    for m in library():
        words = [str(w).lower() for w in [m["name"], *m["match"]] if len(str(w)) >= 6]
        n = max((len(w) for w in words if w in text), default=0)
        if n > hit:
            best, hit = m["key"], n
    return best


LAYOUT_THEME_KEYS = ("header_layout", "header_style", "header_sticky", "header_width", "header_side", "header_side_unit", "header_side_pct", "header_side_px", "header_side_anchor", "header_side_v", "header_side_div",
                     "menu_style", "menu_numbers", "topbar", "topbar_items", "topbar_icon_1", "topbar_icon_2", "topbar_icon_3", "topbar_icon_4", "topbar_icon_5", "topbar_tools", "topbar_pos", "topbar_align", "topbar_width",
                     "footer_layout", "footer_tone")  # a design model is LAYOUT only: colours, fonts and photos belong to the site, so they are never in a model


SURFACE_ROLES = ("primary-dark", "primary-tint", "neutral-tint", "same")  # how the page background relates to the content background (never a colour: the colours come from the site)
PAGE_BG_LAYOUTS = ("sides", "grid")


def surfaces(model):
    """The role of the page background in a design: the background of the PAGE and the background of the CONTENT always differ (primary-dark = a dark shade of the brand colour around a light content, primary-tint = a soft tint
    of the brand colour, neutral-tint = a slightly darker neutral); 'same' only when a design says so."""
    r = ((model or {}).get("surfaces") or {}).get("page")
    return r if r in SURFACE_ROLES else "neutral-tint"


LAYOUT_TYPES = ("full", "boxed", "custom")  # A: 100% of the browser; B: a centred column (1100 px) with its own page background around it; C: another structure (sidebar, split, bento ...)
CONTAINER_KEYS = {"bg": "hex", "border_w": (0, 12), "border_c": "hex", "radius": (0, 60), "shadow": ("none", "soft", "strong"), "padding": (0, 120), "margin": (0, 120)}
# What the theme of easy2edit can store of a container today: nothing of these is lost in the creator (the static design), but a property that is not in this list is NOT carried to the live website.
CONTAINER_LIVE = ("bg", "border_w", "border_c", "radius", "shadow", "padding", "margin")  # all of them are theme settings now (Pagina en container): they also hold on the live website
CUSTOM_KINDS = ("sidebar", "split", "asymmetric", "bento", "floating", "overlap", "dashboard", "columns")


def layout_type(model):
    """full / boxed / custom: what the design says (`layout_type`), else derived from its width (0 = full, 1100 = boxed, another width or a side menu = custom)."""
    t = (model or {}).get("layout_type")
    if t in LAYOUT_TYPES:
        return t
    w = content_width(model)
    if w == 0:
        return "full"
    if w == 1100 or w is None:
        return "boxed"
    return "custom"


def container(model):
    """The settings of the content container of a boxed or custom design: {bg, border_w, border_c, radius, shadow, padding, margin} (only the valid ones)."""
    c = (model or {}).get("container")
    out = {}
    for k, rule in CONTAINER_KEYS.items():
        v = c.get(k) if isinstance(c, dict) else None
        if rule == "hex" and isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            out[k] = v.lower()
        elif isinstance(rule, tuple) and rule and isinstance(rule[0], int) and isinstance(v, int) and not isinstance(v, bool) and rule[0] <= v <= rule[1]:
            out[k] = v
        elif isinstance(rule, tuple) and rule and isinstance(rule[0], str) and v in rule:
            out[k] = v
    return out


def content_width(model):
    """The width of the content that the design shows, in px: 0 = the whole width of the page (a design whose bands and pictures run edge to edge), 960/1100/1280/1440 = a column; None = the design does not say
    (the choice of the customer or 1100). A design from a PDF that is page-wide says 0: the creator must not fix it to a column."""
    w = (model or {}).get("max_width")
    return w if w in (0, 960, 1100, 1280, 1440) and not isinstance(w, bool) else None


def page_photo(model):
    """{"overlay": 0-0.9} when the page background of the design is ONE photograph behind the whole page (darkened by a layer), as a boxed design shows next to its column; else {}."""
    pp = (model or {}).get("page_photo")
    if isinstance(pp, dict):
        try:
            return {"overlay": min(max(float(pp.get("overlay", 0.5)), 0), 0.9)}
        except (TypeError, ValueError):
            return {"overlay": 0.5}
    return {}


def page_background(model):
    """{"layout": "sides"|"grid", "places": 2|4|6|8} when the design has pictures or videos IN the page background (behind the content, left and right of it), else {}."""
    pb = (model or {}).get("page_background")
    if isinstance(pb, dict) and pb.get("layout") in PAGE_BG_LAYOUTS:
        return {"layout": pb["layout"], "places": pb.get("places") if pb.get("places") in (2, 4, 6, 8) else 4}
    return {}


def layout_theme(model):
    """The theme values of a model that the creator may apply: layout keys only."""
    return {k: v for k, v in (model.get("theme") or {}).items() if k in LAYOUT_THEME_KEYS}


KIND_TAGS = {"shop": ("shop",), "company": ("services",), "portfolio": ("services",), "community": ("dating",)}  # what kind of website fits which designs when the customer did not name one


def pick(brief, rnd=None):
    """A design model for this brief when the customer named none: one of the models whose tags fit the kind of website (a different one each time, so websites do not all look the same); '' when none fits."""
    import random

    want = KIND_TAGS.get(str((brief or {}).get("kind") or ""), ())
    fits = [m["key"] for m in library() if want and any(t in m["tags"] for t in want)]
    return (rnd or random).choice(fits) if fits else ""


def layout_library_text(limit=60):
    """The library as compact text for the designer: per design its tags and the ORDER of its start page (the structure and rhythm to learn from)."""
    def one(s):
        if s.get("layout") == "band":
            return "band " + str(s.get("cols")) + "[" + " | ".join("+".join([c.get("tag") or c.get("sysobject") or "?", *[a.get("tag", "?") for a in c.get("also") or []]]) for c in s.get("cells") or []) + "]"
        return s.get("tag") or s.get("sysobject") or "?"

    lines = []
    for m in library()[:limit]:
        full = get(m["key"])
        th = layout_theme(full)
        head = ", ".join(f"{k}={th[k]}" for k in ("header_layout", "header_side", "topbar", "topbar_items", "menu_numbers") if k in th)
        head += f"; layout: {layout_type(full)}" + (f" {full.get('custom')}" if full.get("custom") else "") + (", page-wide" if content_width(full) == 0 else f", content {content_width(full) or 1100}px") + (f", container {container(full)}" if container(full) else "")
        head += f"; page background: {surfaces(full)}" + (f", pictures {page_background(full)['layout']} in the page background" if page_background(full) else "") + (", one darkened photo as the page background" if page_photo(full) else "")
        lines.append(f"- {m['name']} ({', '.join(m['tags'])}): {m['description'][:140]} Header/menu: {head or 'standard'}. Start page: " + " -> ".join(one(s) for s in home_sections(full)))
    return "\n".join(lines)


def home_sections(model):
    """The sections of the first page of the model, as plan sections (bands with their cells and `also`)."""
    pages = model.get("pages") or []
    return [s for s in (pages[0].get("sections") or []) if not (isinstance(s, dict) and s.get("tag") in CHROME_TAGS)] if pages else []


# ── what the layout designer KNOWS: every component, plugin, module and widget of easy2edit (also those that are not on or not installed), the layout settings and the design library ──
KNOWLEDGE_FILE = LIB_DIR / "knowledge.json"

COMPONENT_ASK = {  # what a design needs from the customer to work well, per component (English intents: the designer asks them in the language of the customer's screen)
    "ui-location-cards": "Which locations (showrooms, offices, branches) must be shown: the cities and a short name or address of each one?",
    "ui-category-tiles": "Which 4 to 6 categories (products or services) must the tiles show, and what are they called?",
    "ui-category-panels": "Which 2 to 4 main categories get a tall photo panel, with a one-line description each?",
    "ui-usp-bar": "Which 3 to 5 short promises or core values must the strip show (for example delivery, return period, quality, rating)?",
    "ui-check-bar": "Which 3 to 5 short core values must the strip show (for example personal attention, clear communication)?",
    "ui-feature-bar": "Which 3 to 4 benefits with a second line must the bar show (for example 'free delivery' / 'from 499')?",
    "ui-hero-slider": "How many slides (messages or campaigns) must the opening have, and what is each one about?",
    "ui-hero-slider-split": "How many slides must the opening have (2 to 4), what is each one about, and do you have a photo of a model or the product for each slide?",
    "ui-story-card": "What is the story of your brand in two or three sentences, and do you have a group or team photo for the card?",
    "ui-media-tiles": "Do you have photos or videos for the tall tiles at the sides (about 4)? What must they show?",
    "ui-photo-tiles": "Do you have photos for the tall tiles at the sides (about 4)? What must they show (office, team, work ...)?",
    "ui-process-strip": "What are the 3 to 4 steps of your way of working, in one word each?",
    "ui-practice-cards": "Which 3 to 4 services or areas of expertise must be shown, each with one line of explanation?",
    "ui-practice-tint": "Which 3 to 4 services or areas of expertise must be shown, each with one line of explanation?",
    "ui-practice-list": "Which 3 to 6 services or areas of expertise must be shown, each with one line of explanation?",
    "ui-inspiration-band": "Is there inspiration, a lookbook, a blog or news that the band can link to, and with which three themes?",
    "ui-category-pills": "Which 5 to 6 product categories must the pills show, with a short name each?",
    "ui-hero-looks": "Do you have 3 photos for the tilted collage, and what must the script ribbon and the round badge say?",
    "ui-promo-card": "What is the promotion next to the products (a short heading and one line) and where does it link?",
    "ui-video-tiles": "Do you have 2 to 4 short videos or photos for the tiles at the sides, with a label each?",
    "ui-numbered-cards": "Which 3 themes or looks must the numbered cards show, each with a short heading and a line?",
    "ui-hero-promos": "Which 3 promotions must be shown next to the big photo, each with a colour or theme name and a short line?",
    "ui-hero-video": "Do you have a short video or a strong photo for the opening, and what must the heading say?",
    "ui-hero-bold": "Which 4 short words must stand next to the big heading, and what does the heading say?",
    "ui-hero-chapter": "How many chapters has the story (up to 4), and what is the title of the first one?",
    "ui-hero-profiles": "Which 2 example profiles must the opening show (a first name and a profession or short line each), and do you have portrait photos?",
    "ui-filter-bar": "Which 3 filters must visitors be able to use to find profiles (for example age, region, interests)?",
    "ui-steps-process": "What are the 3 steps of how it works, in a few words each?",
    "ui-featured-products": "Which 3 products must be featured, with a short line and the price?",
}


def ask_intents(model):
    """The questions that this design needs answered ([{id, intent}], unique, in the order of the page): from its components and its top bar."""
    out, seen = [], set()

    def add(tag):
        if tag in COMPONENT_ASK and tag not in seen:
            seen.add(tag)
            out.append({"id": "dm_" + tag.replace("ui-", "").replace("-", "_"), "intent": COMPONENT_ASK[tag]})

    for s in home_sections(model):
        for c in ([s] if s.get("layout") != "band" else list(s.get("cells") or [])):
            add(c.get("tag"))
            for a in c.get("also") or []:
                add(a.get("tag"))
    if str((model.get("theme") or {}).get("topbar_items")) == "5":
        out.append({"id": "dm_topbar", "intent": "Which 5 short messages must the strip above the header show (for example locations, delivery, service, return period, rating)?"})
    elif (model.get("theme") or {}).get("topbar") == "show":
        out.append({"id": "dm_topbar", "intent": "Which 3 short messages must the strip above the header show?"})
    return out


def ask_text(model):
    """The instruction for the designer: ask what this design needs, in the language of the customer's screen."""
    items = ask_intents(model)
    if not items:
        return ""
    return (f"DESIGN QUESTIONS for the chosen design \"{model.get('name')}\": the design only works well with the content below. Ask the ones that are still unknown (at most 4, as part of your questionnaire, never questions that were asked or that his files or website already answer). "
            "Use these ids, write each question, option and default in the language of the customer's screen, and make a sensible default from what you know about the business:\n" + "\n".join(f"- {i['id']}: {i['intent']}" for i in items))


def knowledge():
    """The names of everything that the designer knows (stable: no descriptions, nothing of the state of this website): the snapshot that `design_model_sync` keeps in knowledge.json."""
    from apps.sysobjects import widgets

    from . import modules as M
    from . import resources, sitecreator

    comps = sorted(c["easy2edit_tag"] for c in componentpacks.get(None)["components"])
    try:
        plugins = sorted(e["name"] for e in resources.catalog("plugins") if not e.get("bundle"))
    except Exception:  # noqa: BLE001
        plugins = []
    mods = sorted(m["key"] for m in M.MODULES if not m.get("core") and m["key"] not in sitecreator.IGNORE_MODULES)
    try:
        wids = sorted(m["slug"] if "slug" in m else m.get("key", m.get("name", "")) for m in widgets.library())
    except Exception:  # noqa: BLE001
        wids = []
    layout = sorted(k for k in theme.FIELDS if k in LAYOUT_THEME_KEYS)
    return {"components": comps, "plugins": plugins, "modules": mods, "widgets": wids, "layout_theme_keys": layout, "column_ratios": list(COLS), "menu_icons": list(MENU_ICONS), "models": [m["key"] for m in file_models()]}


def sync():
    """Bring the snapshot up to date and say what changed: {changed: {kind: {added, removed}}, uncovered: [components that no design uses yet]}. The designer reads the live system anyway; this keeps the record and the test honest."""
    import json

    now = knowledge()
    try:
        old = json.loads(KNOWLEDGE_FILE.read_text())
    except (OSError, ValueError):
        old = {}
    changed = {}
    for k, v in now.items():
        a, b = set(v), set(old.get(k) or [])
        if a != b:
            changed[k] = {"added": sorted(a - b), "removed": sorted(b - a)}
    KNOWLEDGE_FILE.write_text(json.dumps(now, indent=1, ensure_ascii=False) + "\n")
    used = set()
    for m in library():
        for s in home_sections(get(m["key"])):
            for c in ([s] if s.get("layout") != "band" else list(s.get("cells") or [])):
                used.update(x for x in [c.get("tag"), *[a.get("tag") for a in c.get("also") or []]] if x)
    return {"changed": changed, "first": not old, "uncovered": [c for c in now["components"] if c not in used]}


def knowledge_text(limit_plugins=40, limit_modules=60):
    """For the designer, live from the system: the plugins and modules that exist (also those that are not on or not installed: a design may use them, the customer switches them on) and the widgets."""
    from . import sitecreator

    lines = []
    try:
        pl = sitecreator.library_plugins()
    except Exception:  # noqa: BLE001
        pl = []
    if pl:
        lines.append("PLUGINS THAT EXIST (also when not installed or off: a design may use them): " + "; ".join(f"{p['name']} ({str(p.get('description') or p.get('title') or '')[:70]})" for p in pl[:limit_plugins]))
    try:
        mods = sitecreator.module_items()
    except Exception:  # noqa: BLE001
        mods = []
    if mods:
        lines.append("MODULES THAT EXIST (on or off): " + "; ".join(f"{m['key']} ({str(m.get('label') or '')[:40]})" for m in mods[:limit_modules]))
    return "\n".join(lines)



def overview():
    """Everything the designer LLM knows and offers, to READ (Admin -> Designer LLM, superadmin+ only): the library with the layout, width, container, backgrounds, header and the sections of every design (and what is missing),
    the options and their allowed values, the components, the questions that the designer asks, and the texts that the designer is given. Read-only."""
    from . import materialread, sitecreator

    th = {f["key"]: f for g in theme.SCHEMA for f in g["fields"]}
    models = []
    for m in library():
        full = get(m["key"])
        res = check(full)
        models.append({**m, "layout_type": layout_type(full), "custom": full.get("custom") or "", "max_width": content_width(full), "container": container(full), "surfaces": surfaces(full),
                       "page_background": page_background(full), "hero_concept": hero_concept_of(full), "navigation": nav_concept_of(full), "design_style": full.get("design_style") or "", "theme": layout_theme(full), "menu": [x.get("title") for x in full.get("menu") or [] if isinstance(x, dict)],
                       "pages": [{"file": p.get("file"), "title": p.get("title"), "sections": [(x.get("tag") or x.get("sysobject") or "band " + str(x.get("cols") or "")) for x in p.get("sections") or [] if isinstance(x, dict)]} for p in full.get("pages") or []],
                       "ok": res["ok"], "needs": [f"{n['kind']}: {n['what']} ({n['where']})" for n in res["needs"]], "notes": res.get("notes") or [], "errors": res["errors"], "questions": ask_text(full)})
    comps = [{"tag": c["easy2edit_tag"], "name": str(c.get("name") or ""), "category": str(c.get("category") or c.get("group") or ""), "description": str(c.get("description") or "")[:200]}
             for c in componentpacks.get(None)["components"] if c.get("easy2edit_tag")]
    used = {t for m in models for p in m["pages"] for t in [x for x in p["sections"]]}
    options = {"layout_types": list(LAYOUT_TYPES), "custom_kinds": list(CUSTOM_KINDS), "max_widths": [0, 960, 1100, 1280, 1440], "surfaces": list(SURFACE_ROLES), "page_background_layouts": list(PAGE_BG_LAYOUTS),
               "column_ratios": list(COLS), "menu_icons": list(MENU_ICONS), "container": {k: (list(v) if isinstance(v, tuple) else v) for k, v in CONTAINER_KEYS.items()},
               "theme": [{"key": k, "label": th[k]["label"], "type": th[k]["type"], "default": th[k].get("default"), "choices": [c["value"] for c in th[k].get("choices") or []]} for k in LAYOUT_THEME_KEYS if k in th]}
    try:
        ask = {k: v for k, v in COMPONENT_ASK.items()}
    except Exception:  # noqa: BLE001
        ask = {}
    return {"models": models, "components": [{**c, "in_design": c["tag"] in used} for c in comps], "options": options, "ask": ask, "knowledge": knowledge(),
            "master": {"parameters": [{"name": n, "values": v, "maps_to": m, "status": st} for n, v, m, st in GENERATION_PARAMETERS], "heroes": hero_concepts_status(),
                       "navigation": [{"id": k, "name": v[0], "theme": v[1], "status": v[2]} for k, v in NAV_CONCEPTS.items()], "styles": list(DESIGN_STYLES)},
            "texts": {"master_prompt": master_prompt(), "master_short": master_prompt_short(), "schema": schema_text(), "library": layout_library_text(), "knowledge": knowledge_text(), "material_rule": materialread.MATERIAL_RULE},
            "counts": {"models": len(models), "components": len(comps), "buildable": sum(1 for m in models if m["ok"])}}



# ── the MASTER PROMPT of the designer (design_models/master_prompt.md) and what it asks, checked against what easy2edit really has ──
HERO_CONCEPTS = {  # id: (name, the hero components of the set that make it, how well easy2edit can make it)
    "H01": ("Cinematic Hero", ("ui-hero-image", "ui-hero-image-center", "ui-hero-video", "ui-hero-slider"), "full"),
    "H02": ("Asymmetrical Split", ("ui-hero-offset", "ui-split-diagonal", "ui-hero-split-reverse", "ui-hero-slider-split"), "full"),
    "H03": ("Bento Grid", ("ui-hero-bento", "ui-hero-promos", "ui-media-tiles"), "full"),
    "H04": ("Typography First", ("ui-hero-type", "ui-hero-bold"), "full"),
    "H05": ("Editorial Collage", ("ui-hero-collage",), "full"),
    "H06": ("Product First", ("ui-featured-products", "ui-product-cards", "ui-category-tiles"), "full"),
    "H07": ("Organic Composition", ("ui-hero-organic", "ui-hero-arch"), "full"),
    "H08": ("Framed Editorial", ("ui-hero-card", "ui-hero-card-center", "ui-hero-wide"), "full"),
    "H09": ("Interactive Hero", ("ui-search-bar", "ui-booking", "ui-filter-bar"), "full"),
    "H10": ("Magazine Hero", ("ui-hero-magazine", "ui-hero-chapter", "ui-hero-looks"), "full"),
    "H11": ("Vertical Composition", ("ui-hero-vertical", "ui-hero-showcase"), "full"),
    "H12": ("Multi-Panel Storytelling", ("ui-hero-promos", "ui-hero-profiles", "ui-category-panels"), "full"),
    "H13": ("Minimal Statement", ("ui-hero-center", "ui-hero-type"), "full"),
    "H14": ("Layered Immersive Hero", ("ui-hero-layered", "ui-hero-showcase"), "full"),
    "H15": ("Graphic Hero", ("ui-hero-graphic",), "full"),
}
CONVENTIONAL_SPLIT = ("ui-hero-split", "ui-hero-split-dark")  # a headline on the left and a rectangular picture on the right: at most one of three designs
NAV_CONCEPTS = {  # id: (name, the theme values that make it, how well)
    "horizontal": ("Traditional horizontal navigation", {"header_layout": "classic"}, "full"),
    "centered-logo": ("Centered logo with navigation on both sides", {"header_layout": "centered"}, "full"),
    "transparent": ("Transparent navigation over photography", {"header_style": "glass"}, "full"),
    "floating": ("Floating navigation container", {"header_style": "floating"}, "full"),
    "two-level": ("Two-level navigation", {"topbar": "show"}, "partial"),
    "sidebar": ("Vertical sidebar", {"header_side": "left"}, "full"),
    "collapsible-sidebar": ("Collapsible sidebar", {"header_side": "left", "header_side_unit": "pct"}, "partial"),
    "minimal": ("Minimal navigation with expandable menu", {"header_layout": "minimal"}, "full"),
    "mega-menu": ("Category-based mega menu", {}, "full"),  # a setting of a menu item: Admin -> Pagina's -> Menu, submenu "mega" (a panel with columns)
    "utility": ("Utility navigation combined with primary navigation", {"topbar": "show", "topbar_tools": "yes"}, "full"),
    "editorial": ("Editorial navigation", {"header_layout": "editorial"}, "full"),
    "application": ("Application-style navigation", {"header_layout": "shop"}, "partial"),
}
DESIGN_STYLES = ("Scandinavian Minimalism", "Swiss Modernism", "Luxury Editorial", "Neo-Brutalism", "Japanese Minimalism", "Bauhaus", "Organic Design", "Glassmorphism", "Dark Cinematic", "Industrial", "Retro Modern",
                 "Bold Graphic", "Magazine Editorial", "Mediterranean", "Corporate Executive", "Soft Pastel", "Art Deco", "Monochrome", "Contemporary Classic", "Playful and Colourful", "Futuristic", "App First",
                 "Architectural Minimalism", "Artisan and Heritage")
GENERATION_PARAMETERS = [  # the parameters that the master prompt advises, and what they are in easy2edit today (checked against the code, not assumed)
    ("layout_type", "full | boxed | custom", "model.layout_type", "full"),
    ("container_max_width", "0 | 960 | 1100 | 1280 | 1440", "model.max_width (theme content_w)", "full"),
    ("design_style", "one of DESIGN_STYLES or a combination", "model.design_style (free text, a prompt and a tag; no theme setting)", "partial"),
    ("hero_type", "H01 - H15", "model.hero_concept; made with the hero components of HERO_CONCEPTS (all 15 have a component)", "partial"),
    ("navigation_type", "one of NAV_CONCEPTS", "model.navigation_type; theme header_layout, header_style, header_side, topbar (a mega menu is a setting of a menu item)", "partial"),
    ("page_background_type", "color | gradient | image", "theme page_bg_* (Instellingen -> Global, tab Pagina)", "full"),
    ("container_background_type", "color | gradient | image", "theme box_* (Instellingen -> Global, tab Container)", "full"),
    ("creative_diversity", "low | medium | high", "brief.creative_diversity (the planner prompt and the diversity check); no field in the theme", "partial"),
    ("section_composition", "free text (asymmetric, bento, ...)", "the order and kind of the sections in the model; no schema field", "partial"),
    ("typography_style", "free text (expressive_serif ...)", "theme font_heading and font_body (60 fonts); a style name is not a setting", "partial"),
    ("card_style", "free text (borderless ...)", "theme block_style (card, flat, outline, elevated); a card per component keeps its own style", "partial"),
    ("image_composition", "free text (layered ...)", "the components (collage, tiles, gallery); focal point per image: build prompt 03", "partial"),
    ("language", "en | nl | ...", "brief.lang and the languages of the site", "full"),
    ("nested_grid", "a grid of components inside one column", "a cell of a band is itself a band (cols 2-4), one level deep: the grid part of the page editor", "full"),
    ("block_width", "default | 50-100 % | px, left/centre/right, top/centre/bottom", "band width, balign and v: Block width in the Afmetingen tab of a block", "full"),
    ("live_block_size", "width, inner space and place of a live block", "options w, align, pad of a sysobject section: the panel of a system object", "full"),
]


def master_prompt():
    """The full Design LLM master prompt (design_models/master_prompt.md)."""
    try:
        return (LIB_DIR / "master_prompt.md").read_text(encoding="utf-8")
    except OSError:
        return ""


def master_prompt_short():
    """The master prompt in short, for a prompt of the planner (the full text is in Admin -> Designer LLM): the rules that keep the designs different and editable."""
    heroes = "; ".join(f"{k} {v[0]}" for k, v in HERO_CONCEPTS.items())
    return ("DESIGN DIRECTION (master prompt of the easy2edit design LLM): think like a creative director, not like a template generator; every design has its own identity and is built from independently editable components of easy2edit only "
            "(never invent a component or a field; report a gap instead of silently dropping a feature). Three designs for one customer are fundamentally different: layout A full width (100%), B boxed 1100 px with a clearly visible, "
            "separately editable page background around a container with its own background, C a creative custom layout (960, 1280 or 1440 px, a sidebar, asymmetric, magazine, bento, split-screen ...; not automatically a sidebar); "
            "different hero concepts (at most ONE conventional split hero with the headline left and a rectangular picture right), different navigation (at least two structures), typography, section order and rhythm, card and button style, "
            "footer; they must still differ in grayscale. HERO CONCEPTS: " + heroes + ". Do not repeat 'hero, benefits, three cards, about, testimonials, footer'; vary section height, alignment and column proportions; not every section is a card. "
            "FOUR BACKGROUND LEVELS, each independently editable: page, container, section, component. Photography is separate from editable text (never text in a picture); give alt text and a focal point. Responsive at 1920, 1440, 1280, 768 and 390 px "
            "without horizontal scrolling; WCAG 2.2 AA. Before delivering several designs compare them side by side and redesign the most repetitive one. "
            "LESSONS FROM REVIEWS: a design (mock-up) of the customer wins over every model: its header, top bar, hero type, section order, words and photo style; a design that shows the whole website as one centred column on a page background of its own (side photos, round corners) stays boxed: column width, page colour around it, side photos, round corners and shadow, and the space above the column when the page background shows above the header; its side photos fill the page background (each over half of the page, under the column); a page that a design overwrites is first made completely empty (no old theme, content block or background of the page stays); the pages of the setup that the design does not draw (products, cart, checkout, FAQ, sign up) get the same look when the pages are made: the page background of the design, no own theme or content block, the theme of the website; every sub page opens with its own page hero (another hero per page) and has its own structure for its content, never the same intro + split + call to action on every page; "
            "a shop shows its products with the products object of the webshop, never static cards without photos; a shop header has no contact button and no Home link (the logo is home); "
            "fashion photos show models wearing the items, never stacks of products or designers at work; one h1 per page; the header, footer and sections share ONE content width; "
            "headings are in the language of the website; serif or italic display headings with plain sans-serif text are a font pair (serif-sans). "
            "EDITOR TOOLS: read a design as the page editor builds it: one panel behind all the sections is the content block (width as the header, the column or the page; a theme colour or own colour; round corners; inner space); "
            "the width of the content column is measured (600-1800 px); promises with icons directly under the header are the top block (first section, ui-usp-bar); a strip above the header is the top bar; "
            "a section without a background in the design stays without one; the header and the footer follow the theme; "
            "a group of components side by side inside one column (feature boxes under the hero text, tiles next to a text) is a GRID INSIDE THE COLUMN (a cell that is a band with cols 2-4, one level deep); "
            "a band can be narrower than the page (Block width: 50-100 % or px) and stand left, centred or right with its content at the top, middle or bottom; a live block (system object) has its own width, inner space and place.")


def hero_concept_of(model):
    """The hero concept of a model: its own `hero_concept` (H01 - H15), else derived from the first section of the start page: an H-id, 'split' for a conventional split hero, or ''."""
    hc = (model or {}).get("hero_concept")
    if hc in HERO_CONCEPTS:
        return hc
    secs = home_sections(model) if model else []
    tag = (secs[0].get("tag") if secs and isinstance(secs[0], dict) else "") or ""
    if tag in CONVENTIONAL_SPLIT:
        return "split"
    for k, (_n, comps, _st) in HERO_CONCEPTS.items():
        if tag in comps:
            return k
    return ""


def nav_concept_of(model):
    """The navigation concept of a model (its own `navigation_type`, else from the theme values): a key of NAV_CONCEPTS or ''."""
    nt = (model or {}).get("navigation_type")
    if nt in NAV_CONCEPTS:
        return nt
    th = (model or {}).get("theme") or {}
    if th.get("header_side") in ("left", "right"):
        return "sidebar"
    for want in ("full", "partial"):
        for k, (_n, vals, st) in NAV_CONCEPTS.items():
            if vals and st == want and all(th.get(a) == b for a, b in vals.items()):
                return k
    return "horizontal" if (th.get("header_layout") or "classic") == "classic" else ""


def diversity_issues(models):
    """The diversity acceptance matrix of the master prompt for a set of designs (two or three): [what is too much alike]. Only what can be read from the models: width and layout, hero concepts (at most one conventional split),
    navigation (at least two structures when there are three), the order of the sections, the design style when it is given."""
    ms = [m for m in models if m]
    out = []
    if len(ms) < 2:
        return out
    lt = [layout_type(m) for m in ms]
    if len(set(lt)) < len(ms):
        out.append("layout: the designs do not have three different layout configurations (full, boxed, custom)")
    hero = [hero_concept_of(m) for m in ms]
    if hero.count("split") > 1:
        out.append(f"hero: {hero.count('split')} designs have a conventional split hero (at most one)")
    named = [h for h in hero if h and h != "split"]
    if len(named) != len(set(named)):
        out.append("hero: two designs have the same hero concept")
    nav = [nav_concept_of(m) for m in ms]
    if len(ms) >= 3 and len({n for n in nav if n}) < 2:
        out.append("navigation: at least two fundamentally different structures are needed")
    sig = [tuple((s.get("tag") or s.get("sysobject") or s.get("layout") or "?") for s in home_sections(m) if isinstance(s, dict)) for m in ms]
    if len(set(sig)) < len(ms):
        out.append("sections: two designs have exactly the same order of sections")
    styles = [str(m.get("design_style") or "").lower() for m in ms if m.get("design_style")]
    if len(styles) != len(set(styles)):
        out.append("design style: two designs have the same style")
    return out


def hero_concepts_status():
    """For the screens and the report: [{id, name, components (that exist in the set), status}]."""
    have = {c["easy2edit_tag"] for c in componentpacks.get(None)["components"]}
    return [{"id": k, "name": v[0], "components": [c for c in v[1] if c in have], "status": v[2] if any(c in have for c in v[1]) or v[2] == "gap" else "gap"} for k, v in HERO_CONCEPTS.items()]
