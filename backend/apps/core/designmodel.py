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
   "theme":  {<the real keys of the theme, for example "header_layout": "split", "header_style": "plain", "header_side": "left", "topbar": "show", "font_heading": "Fraunces", "radius": 14>},
   "menu":   [{"title": "Home", "icon": "home", "children": [{"title": "...", "icon": ""}]}]       the menu; an icon shows in the side menu (home, hanger, layers, grid, book, heart, user, search, bag, star, tag, gift, info, mail, calendar, leaf)
   "pages":  [{"file": "index.html", "title": "...", "description": "...", "sections": [ SECTION, ... ]}]}

  SECTION = {"tag": "ui-...", "id": "x", "goal": "what it says", "title": "", "eyebrow": "", "intro": "", "options": {...}}      one component of the component set
          | {"sysobject": "slug", "id": "x", "options": {...}}                                                                a live part (shop, media, widget)
          | {"layout": "band", "id": "x", "cols": "1|2|3|4|2-1|1-2|3-1|1-3|1-2-1", "bg": "none|soft", "valign": "top|center", "screen": false, "cells": [{"tag"|"sysobject": ..., "also": [more components in the same column, at most 3]}, ...]}
          | {"missing": {"naam": "...", "doel": "...", "voorbeeldinhoud": {...}}}                                          a part for which no component exists (a component request)

`check(model)` returns what is valid and what is missing (`needs`): a tag that is not in the component set, a column ratio, an option or a theme value that the system does not know. The creator
turns the needs into component requests (Admin -> Component requests), `to_plan(model)` gives the plan in the format that the creator uses."""
from . import componentpacks, theme

MODEL = "easy2edit-design"
VERSION = 1
COLS = ("1", "2", "3", "4", "2-1", "1-2", "3-1", "1-3", "1-2-1")  # the column ratios that a band of the creator knows
MENU_ICONS = ("home", "hanger", "layers", "grid", "book", "heart", "user", "search", "bag", "star", "tag", "gift", "info", "mail", "calendar", "leaf")  # the icons of a menu item (frontend/components/MenuIcons.js)
SUPPORTED_OPTIONS = {"layout", "style", "size", "ratio", "hover", "button", "show_sizes", "show_heart", "show_flag", "show_price", "show_summary", "show_stock", "filter_panel", "only", "autoplay"}  # settings of the shop object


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
    errors, needs = {}, []
    if not isinstance(model, dict) or model.get("model") != MODEL:
        return {"ok": False, "theme": {}, "errors": {"model": f'Not a design model (model must be "{MODEL}").'}, "needs": [], "sections": 0}
    tags = {c["easy2edit_tag"] for c in componentpacks.get(set_key or None)["components"]}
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
                if depth >= 1:
                    needs.append(_need("columns", here, "a band inside a column", "a column of a band holds ONE component; several parts stacked in one column (a card with a hero, a bar and a carousel) need a container component"))
                if s.get("cols") not in COLS:
                    needs.append(_need("columns", here, f"column ratio {s.get('cols')!r}", "a band knows: " + ", ".join(COLS)))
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
    return {"ok": not errors and not needs, "theme": clean, "errors": errors, "needs": needs, "sections": count}


def to_plan(model):
    """The plan in the format of the creator (`_site_plan`): pages with sections; a part that is missing becomes a {"missing": ...} section (the creator asks for the component)."""
    out = []
    for page in model.get("pages") or []:
        secs = []
        for s in page.get("sections") or []:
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


def library():
    """[{key, name, description, tags, match, source}] of every design model of the library (sorted by name)."""
    import json

    out = []
    for f in sorted(LIB_DIR.glob("*.json")):
        try:
            m = json.loads(f.read_text())
        except ValueError:
            continue
        if m.get("model") == MODEL and m.get("key"):
            out.append({"key": m["key"], "name": m.get("name") or m["key"], "description": m.get("description", ""), "tags": m.get("tags") or [], "match": m.get("match") or [], "source": m.get("source", "")})
    return sorted(out, key=lambda x: x["name"].lower())


def get(key):
    """The design model with this key, or None."""
    import json

    for f in LIB_DIR.glob("*.json"):
        try:
            m = json.loads(f.read_text())
        except ValueError:
            continue
        if m.get("model") == MODEL and m.get("key") == str(key or ""):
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
        head += f"; page background: {surfaces(full)}" + (f", pictures {page_background(full)['layout']} in the page background" if page_background(full) else "")
        lines.append(f"- {m['name']} ({', '.join(m['tags'])}): {m['description'][:140]} Header/menu: {head or 'standard'}. Start page: " + " -> ".join(one(s) for s in home_sections(full)))
    return "\n".join(lines)


def home_sections(model):
    """The sections of the first page of the model, as plan sections (bands with their cells and `also`)."""
    pages = model.get("pages") or []
    return list(pages[0].get("sections") or []) if pages else []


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
    return {"components": comps, "plugins": plugins, "modules": mods, "widgets": wids, "layout_theme_keys": layout, "column_ratios": list(COLS), "menu_icons": list(MENU_ICONS), "models": [m["key"] for m in library()]}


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
