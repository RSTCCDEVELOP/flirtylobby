# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Design templates of pages: what a page looks like (its own setup and its background), copied to other pages, saved as a template and exported to / imported from json."""
from apps.core import themepacks

from . import pagebg, topblock

FORMAT = "easy2edit-page-template"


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

    out = {"theme": key, "header": raw.get("header") if raw.get("header") in ("show", "hide") else "", "footer": raw.get("footer") if raw.get("footer") in ("show", "hide") else "",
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
