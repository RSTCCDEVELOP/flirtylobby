# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Design templates of pages: what a page looks like (its own setup and its background), copied to other pages, saved as a template and exported to / imported from json."""
import re

from apps.core import themepacks

from . import pagebg, topblock

FORMAT = "easy2edit-page-template"


CONTENT_WIDTHS = ("header", "column", "full")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}|var\(--[a-z0-9-]{1,40}\)|rgba?\([0-9., %]{5,40}\)|transparent|primary|secondary|card|page|text|muted|ok|danger|white|black")  # (a theme colour by its name, as the colour field of the editor keeps it)
URL_RE = re.compile(r"(/|https?://)[^\s\"'()<>\\]{1,500}")


def _num(v, hi, digits=0):
    try:
        return round(min(max(float(v or 0), 0), hi), digits) if digits else int(min(max(float(v or 0), 0), hi))
    except (TypeError, ValueError):
        return 0


def clean_content(raw):
    """The content block of a page (tab Design): one background behind all the blocks of the page, as wide as the header, the content column or the whole page,
    with a colour and/or an image (with a shade over it), inner space and round corners. {} = no block."""
    raw = raw if isinstance(raw, dict) else {}
    bg, image = str(raw.get("bg") or "").strip(), str(raw.get("image") or "").strip()
    out = {"width": raw.get("width") if raw.get("width") in CONTENT_WIDTHS else "header", "bg": bg if COLOR_RE.fullmatch(bg) else "",
           "image": image if URL_RE.fullmatch(image) else "", "media": _num(raw.get("media"), 10**9), "padding": _num(raw.get("padding"), 160), "radius": _num(raw.get("radius"), 60),
           "shade": _num(raw.get("shade"), 0.9, 2)}
    if not out["image"]:
        out["media"], out["shade"] = 0, 0
    if not (out["bg"] or out["image"]):
        return {}  # no colour and no image: no block
    return {k: v for k, v in out.items() if v not in ("", 0)}


def clean_setup(raw):
    """What the editor sends -> (the setup to store, an error text). The same rules as in the page settings."""
    raw = raw if isinstance(raw, dict) else {}
    key = str(raw.get("theme") or "")
    if key and not themepacks.manifest_of(key):
        return None, "Dit thema bestaat niet."

    def space(v):  # the space above the header / below the footer: whole pixels, 0-300
        try:
            return int(min(max(float(v or 0), 0), 300))
        except (TypeError, ValueError):
            return 0

    out = {"theme": key, "content": clean_content(raw.get("content")), "header": raw.get("header") if raw.get("header") in ("show", "hide") else "", "footer": raw.get("footer") if raw.get("footer") in ("show", "hide") else "",
           "header_space": space(raw.get("header_space")), "footer_space": space(raw.get("footer_space"))}
    return {k: v for k, v in out.items() if v}, ""


def clean(raw):
    """A template as it may be stored: ({"setup", "background"}, error)."""
    raw = raw if isinstance(raw, dict) else {}
    setup, err = clean_setup(raw.get("setup"))
    if err:
        return None, err
    bg, err = pagebg.clean(raw.get("background"))
    if err:
        return None, err
    tb, err = topblock.clean(raw.get("topblock"))
    if err:
        return None, err
    return {"setup": setup, "background": bg, "topblock": tb}, ""


def snapshot(page):
    """The design of a page, as stored in a template."""
    return {"setup": dict(page.setup or {}), "background": dict(page.background or {}), "topblock": dict(page.topblock or {})}


def apply(data, pages):
    """Give these pages the design of the template. Returns the pages that were changed."""
    for p in pages:
        p.setup = dict(data.get("setup") or {})
        p.background = dict(data.get("background") or {})
        p.topblock = dict(data.get("topblock") or {})
        p.save(update_fields=["setup", "background", "topblock", "updated_at"])
    return pages


def export(t):
    return {"format": FORMAT, "version": 1, "name": t.name, "setup": (t.data or {}).get("setup") or {}, "background": (t.data or {}).get("background") or {}, "topblock": (t.data or {}).get("topblock") or {}}
