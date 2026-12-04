# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Blocks / grid of a page (edit mode): validation and the two endpoints."""
import re
import secrets

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import has_level
from apps.core import richtext
from apps.core.modules import module_required

from .models import PageLayout

ID_RE = re.compile(r"^[a-z0-9]{4,16}$")
KEY_RE = re.compile(r"^[a-z0-9_-]{1,80}$")
HALIGN, VALIGN, GAPS, TYPES = ("left", "center", "right"), ("top", "center", "bottom"), ("sm", "md", "lg"), ("text", "image", "object", "heading", "spacer", "line", "button", "widget", "grid")
MAX_ROWS, MAX_ITEMS = 40, 300


def _pct(v, lo, hi, default):
    """A width: the default word, or a whole percentage between lo and hi."""
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return str(max(lo, min(hi, n)))


MAX_SLIDES = 12
SLIDE_FX = ("fade", "slide", "zoom", "none")


def _int_in(v, lo, hi, default):
    try:
        return int(min(max(float(v), lo), hi))
    except (TypeError, ValueError):
        return default


def clean_bg(bg):
    """The background of a row or hero: {type: image|video, media: id of the media library, overlay 0-0.9}; {} = none."""
    from apps.medialib.models import MediaItem

    if not isinstance(bg, dict) or bg.get("type") not in ("image", "video"):
        return {}
    item = MediaItem.objects.filter(pk=bg.get("media")).first()
    if not item or item.kind != bg["type"]:
        return {}
    try:
        overlay = min(max(float(bg.get("overlay", 0.35)), 0), 0.9)
    except (TypeError, ValueError):
        overlay = 0.35
    out = {"type": bg["type"], "media": item.id, "overlay": round(overlay, 2)}
    try:
        zoom = int(min(max(float(bg.get("zoom", 100)), 30), 250))
    except (TypeError, ValueError):
        zoom = 100
    if zoom != 100:
        out["zoom"] = zoom  # the picture smaller or bigger than the block (percent)
    if bg.get("pos") in ("top", "bottom"):  # where the picture is held when the block is smaller than the picture (centre is the default)
        out["pos"] = bg["pos"]
    more = []  # more pictures and videos that take turns behind the block (the first one is the background itself): [{type, media}]
    for m in (bg.get("more") if isinstance(bg.get("more"), list) else [])[:MAX_SLIDES - 1]:
        o = MediaItem.objects.filter(pk=m.get("media") if isinstance(m, dict) else None, kind__in=("image", "video")).first()
        if o:
            more.append({"type": o.kind, "media": o.id})
    if more:
        out["more"] = more
        sl = bg.get("slide") if isinstance(bg.get("slide"), dict) else {}
        out["slide"] = {"sec": _int_in(sl.get("sec"), 2, 60, 5), "fx": sl.get("fx") if sl.get("fx") in SLIDE_FX else "fade", "ms": _int_in(sl.get("ms"), 200, 3000, 800)}  # seconds per picture, the way it changes, how long the change takes
    hv = bg.get("hover")
    if isinstance(hv, dict) and hv.get("mode") in ("opacity", "swap"):
        try:
            op = int(min(max(float(hv.get("opacity", 60)), 0), 100))
        except (TypeError, ValueError):
            op = 60
        h = {"mode": hv["mode"], "opacity": op}
        if hv["mode"] == "swap":
            other = MediaItem.objects.filter(pk=hv.get("media"), kind__in=("image", "video")).first()
            if not other:
                h = None
            else:
                h.update({"type": other.kind, "media": other.id})
        if h:
            out["hover"] = h
    return out


PLACEHOLDER_MARK = 'data-easy2edit-tag="placeholder"'


def is_placeholder(it):
    """A block that stands for a component that is missing (the creator puts it there): only the editor sees it, never a visitor."""
    d = (it.get("data") or {}) if isinstance(it, dict) and it.get("widget") == "code" else None
    return bool(d) and (d.get("tag") == "placeholder" or PLACEHOLDER_MARK in str(d.get("html") or ""))


def all_items(rows):
    """Every part of the rows, also the parts inside a grid part (one level deep)."""
    for r in rows or []:
        for c in r.get("cells", []) or []:
            for it in c.get("items", []) or []:
                yield it
                if it.get("type") == "grid":
                    for sr in it.get("rows", []) or []:
                        for sc in sr.get("cells", []) or []:
                            yield from (sc.get("items", []) or [])


def strip_placeholders(data):
    """The layout without the placeholders (for visitors). A block that only held placeholders goes away too, so no empty space is left."""
    rows = []
    for r in data.get("rows", []):
        cells, gone = [], False
        for c in r.get("cells", []):
            items = [i for i in c.get("items", []) if not is_placeholder(i)]
            gone = gone or len(items) != len(c.get("items", []))
            cells.append({**c, "items": items})
        if gone and not any(c["items"] for c in cells):
            continue
        rows.append({**r, "cells": cells})
    return {**data, "rows": rows}


def with_urls(data):
    """The layout for the page: every background gets its address (from the media library)."""
    from django.core.files.storage import default_storage

    from apps.medialib.models import MediaItem

    def one(bg):
        item = MediaItem.objects.filter(pk=(bg or {}).get("media")).first() if bg else None
        if not item:
            return {}
        out_bg = {**bg, "url": default_storage.url(item.key)}
        hv = bg.get("hover")
        other = MediaItem.objects.filter(pk=hv.get("media")).first() if isinstance(hv, dict) and hv.get("media") else None
        if other:
            out_bg["hover"] = {**hv, "url": default_storage.url(other.key)}
        if bg.get("more"):
            have = {i.pk: i for i in MediaItem.objects.filter(pk__in=[m.get("media") for m in bg["more"] if isinstance(m, dict)])}
            out_bg["more"] = [{**m, "url": default_storage.url(have[m["media"]].key)} for m in bg["more"] if m.get("media") in have]
        return out_bg

    out = {**data, "rows": [{**r, "bg": one(r.get("bg"))} for r in data.get("rows", [])]}
    out["bg"] = one(data.get("bg"))
    return out


PADS = ("none", "sm", "md", "lg", "xl")
FX_IN = ("none", "fade", "up", "down", "zoom", "left", "right", "blur", "flip", "rotate", "pop")  # how a block appears when it comes into view
FX_EASE = ("ease", "linear", "ease-in", "ease-out", "ease-in-out", "bounce")
FX_HOVER = ("none", "lift", "grow", "shrink", "glow", "tilt", "dim")  # the effect when the mouse is over a block
FX_LOOP = ("none", "float", "pulse", "sway")  # a movement that goes on by itself
HEIGHTS = ("px", "pct", "full")


TOKENS = ("primary", "secondary", "card", "page", "text", "muted", "ok", "danger", "white", "black")
FONTS = ("body", "heading", "serif", "mono")
HEX = re.compile(r"#[0-9a-fA-F]{6}")



COL_MIN, COL_MAX = 600, 1800


def _colw(data):
    """The width of the column of a page (Pagina -> Indeling -> In de kolom, slider), in px; {} = the content width of the website."""
    if (data or {}).get("page_width") == "full":
        return {}
    try:
        w = int(float((data or {}).get("col_width") or 0))
    except (TypeError, ValueError):
        return {}
    return {"col_width": min(max(w, COL_MIN), COL_MAX)} if w else {}

def _col(v):
    v = str(v or "")
    return v if v in TOKENS or HEX.fullmatch(v) else ""


def _style(st):
    """Look of a block or hero: background colour (a colour of the theme or an own colour) with transparency, text colour and font. Empty = what the theme says."""
    if not isinstance(st, dict):
        return {}
    out = {}
    if _col(st.get("bg")):
        out["bg"] = _col(st["bg"])
        try:
            out["bg_a"] = min(max(int(st.get("bg_a", 100)), 0), 100)
        except (TypeError, ValueError):
            out["bg_a"] = 100
    if out.get("bg") and _col(st.get("bg2")):  # a gradient from the background colour to a second colour
        out["bg2"] = _col(st["bg2"])
        try:
            out["bg_angle"] = min(max(int(st.get("bg_angle", 180)), 0), 360)
        except (TypeError, ValueError):
            out["bg_angle"] = 180
    if _col(st.get("color")):
        out["color"] = _col(st["color"])
    if st.get("font") in FONTS:
        out["font"] = st["font"]
    if st.get("radius") not in (None, ""):
        try:
            out["radius"] = min(max(int(st["radius"]), 0), 999)
        except (TypeError, ValueError):
            pass
    return out


def _cell_style(st):
    """A cell as a card: background colour, rounded corners, space inside, a line around it and a shadow."""
    if not isinstance(st, dict):
        return {}
    out = {}
    if _col(st.get("bg")):  # a colour of the theme (it follows the light and the dark mode) or an own colour
        out["bg"] = st["bg"]
    if HEX.fullmatch(str(st.get("border") or "")):
        out["border"] = st["border"]
    for k, hi in (("radius", 60), ("pad", 80)):
        try:
            if st.get(k) not in (None, ""):
                out[k] = int(min(max(float(st[k]), 0), hi))
        except (TypeError, ValueError):
            pass
    if st.get("shadow"):
        out["shadow"] = True
    return out


TAGS = ("k1", "k2", "k3", "k4", "p")


def _item_style(st):
    """Look of one text: a text style of the theme (Kop 1-4, Alinea) and/or an own size, colour and font."""
    if not isinstance(st, dict):
        return {}
    out = {}
    if st.get("tag") in TAGS:
        out["tag"] = st["tag"]
    try:
        if st.get("size") not in (None, "", 0):
            out["size"] = round(min(max(float(st["size"]), 0.6), 6), 2)
    except (TypeError, ValueError):
        pass
    if _col(st.get("color")):
        out["color"] = _col(st["color"])
    if _col(st.get("qcolor")):  # a quote: the colour of the two big quotation marks
        out["qcolor"] = _col(st["qcolor"])
    if HEX.fullmatch(str(st.get("bg") or "")):
        out["bg"] = st["bg"]  # a text with a background (a label in a pill)
    for k in ("border", "accent"):  # a label with a line around it; the colour of a marked word (<em>) in a heading
        if HEX.fullmatch(str(st.get(k) or "")):
            out[k] = st[k]
    if st.get("font") in FONTS:
        out["font"] = st["font"]
    if st.get("align") in ("left", "center", "right"):
        out["align"] = st["align"]
    if st.get("talign") in ("left", "center", "right", "justify"):  # how the text inside a text box is aligned (the Position tab)
        out["talign"] = st["talign"]
    if st.get("valign") in ("top", "middle", "bottom"):  # the position of any part in its cell, up and down (the Position tab)
        out["valign"] = st["valign"]
    if str(st.get("weight") or "") in ("400", "500", "600", "700", "800"):
        out["weight"] = str(st["weight"])  # a heading: how bold
    if st.get("italic") in (True, 1, "1", "true", "yes"):
        out["italic"] = True  # the Lettertype tab: italic (off = the key is not there: the theme decides)
    for key in ("mb", "mt"):  # space below / above an item (rem): a heading, and every other item of an imported design
        try:
            if st.get(key) not in (None, ""):
                out[key] = round(min(max(float(st[key]), 0), 6), 2)
        except (TypeError, ValueError):
            pass
    if isinstance(st.get("pad"), dict):  # a text: the space inside it per side (px; the default is 10 on every side)
        pad = {}
        for side in ("t", "r", "b", "l"):
            try:
                if st["pad"].get(side) not in (None, ""):
                    pad[side] = int(min(max(float(st["pad"][side]), 0), 100))
            except (TypeError, ValueError):
                pass
        if pad:
            out["pad"] = pad
    if re.fullmatch(r"[1-9][0-9]{0,3}(px|%)", str(st.get("w") or "")):
        out["w"] = str(st["w"])
    for key, lo, hi in (("opacity", 0, 100), ("radius", 0, 999), ("minw", 0, 600), ("h", 0, 1000), ("th", 1, 20), ("lw", 5, 100)):  # h: height of a spacer (px), th: thickness and lw: width (%) of a line
        if st.get(key) not in (None, ""):
            try:
                out[key] = min(max(int(st[key]), lo), hi)
            except (TypeError, ValueError):
                pass
    if st.get("hu") == "pct":  # a spacer whose height is a percentage of the screen height (default: pixels)
        out["hu"] = "pct"
        if "h" in out:
            out["h"] = min(out["h"], 100)
    return out


WIDGETS = ("contact", "social", "map", "video", "quote", "stats", "logo", "hours", "code")


def _widget(raw):
    """A ready-made part for a page (contact data, social media, map, video, quote, figures, logo, opening hours): which one, and what it needs. {} = unknown."""
    if not isinstance(raw, dict) or raw.get("widget") not in WIDGETS:
        return {}
    kind, d = raw["widget"], raw.get("data") if isinstance(raw.get("data"), dict) else {}
    s = lambda k, n=300: str(d.get(k) or "").strip()[:n]  # noqa: E731
    data = {}
    if kind == "video":
        url = s("url", 300)
        if re.fullmatch(r"https://(www\.|m\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com|vimeo\.com|player\.vimeo\.com)/[^\s<>\"']+", url):
            data["url"] = url
    elif kind == "map":
        data["query"] = s("query", 200)
        try:
            data["height"] = int(min(max(float(d.get("height") or 320), 150), 800))
        except (TypeError, ValueError):
            data["height"] = 320
        try:
            data["zoom"] = int(min(max(float(d.get("zoom") or 15), 1), 21))
        except (TypeError, ValueError):
            data["zoom"] = 15
        data["type"] = d.get("type") if d.get("type") in ("m", "k", "h", "p") else "m"  # map, satellite, satellite with names, terrain
        for k in ("zoombar", "open", "round"):  # zoom buttons, "open in Google Maps", rounded corners (on by default)
            data[k] = d.get(k) is not False
        for k, dflt in (("zoompos", "right"), ("ctrlpos", "bottom")):  # on which side the zoom buttons and the route buttons stand
            data[k] = d.get(k) if d.get(k) in ("top", "bottom", "left", "right") else dflt
        data["route"] = d.get("route") is True  # the route form ("Jouw adres") for the visitor: only when it is switched on
    elif kind == "quote":
        data["text"], data["author"] = s("text", 500), s("author", 80)
        data["marks"] = d.get("marks") is not False  # the two big quotation marks (on by default)
    elif kind == "stats":
        data["items"] = [{"value": str(i.get("value") or "").strip()[:12], "label": str(i.get("label") or "").strip()[:40]} for i in (d.get("items") or [])[:4] if isinstance(i, dict) and (i.get("value") or i.get("label"))]
    elif kind == "contact":
        data = {k: d.get(k) is not False for k in ("address", "phone", "email")}
    elif kind == "logo":
        try:
            data["width"] = int(min(max(float(d.get("width") or 160), 40), 400))
        except (TypeError, ValueError):
            data["width"] = 160
    elif kind == "code":  # own html and css; it runs in a frame without rights (see DesignFrame), so no cleaning of the code is needed here
        data["html"], data["css"] = s("html", 60000), s("css", 30000)
        if d.get("kit"):  # a component of the easy2edit UI-kit: drawn with the kit and the colours of the theme (easy2edit_tag = which component)
            data["kit"] = True
            data["html"] = richtext.clean_kit(data["html"])  # drawn straight into the page (not in a frame): cleaned here as well as in the browser
            tag = str(d.get("tag") or "").strip()[:60]
            if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", tag):
                data["tag"] = tag
            cset = str(d.get("set") or "").strip()[:60]
            if re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,59}", cset):  # the component set it comes from (empty = the set in use)
                data["set"] = cset
    elif kind == "hours":
        data["lines"] = [{"day": str(i.get("day") or "").strip()[:30], "time": str(i.get("time") or "").strip()[:30]} for i in (d.get("lines") or [])[:10] if isinstance(i, dict) and (i.get("day") or i.get("time"))]
    return {"widget": kind, "data": data}


BTN_STYLES, BTN_SIZES = ("primary", "outline", "ghost"), ("sm", "md", "lg")


def _button(raw):
    """A button on a page: its text per language, where it goes (a page of the website or a link), its look. {} = nothing set yet."""
    from .models import Page

    if not isinstance(raw, dict):
        return {}
    out = {}
    labels = {}
    for code, text in (raw.get("labels") or {}).items() if isinstance(raw.get("labels"), dict) else []:
        if re.fullmatch(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})?", str(code)) and str(text).strip():
            labels[str(code)] = str(text).strip()[:80]
        if len(labels) >= 80:
            break
    if labels:
        out["labels"] = labels
    page = Page.objects.filter(key=str(raw.get("page") or "")).first()
    if page:  # a page of the website: its address in every language
        from apps.pages import service

        out["page"] = page.key
        out["url"] = page.path
        out["urls"] = {code: page.path_in(code) for code in service.lang_codes()}
    else:
        url = str(raw.get("url") or "").strip()
        if re.fullmatch(r"(https?://|mailto:|tel:|/)[^\s<>\"']{0,500}", url):
            out["url"] = url
    if raw.get("open") in ("tab", "window"):  # where the link opens: a new tab or a new window (empty = the same window)
        out["open"] = raw["open"]
    elif raw.get("new_tab") and raw.get("open") != "self":  # (an older button: yes/no new tab)
        out["new_tab"] = True
    if raw.get("style") in BTN_STYLES and raw["style"] != "primary":
        out["style"] = raw["style"]
    try:
        scale = int(min(max(float(raw.get("scale")), 50), 300))  # the size of the button in percent (100 = normal)
        if scale != 100:
            out["scale"] = scale
    except (TypeError, ValueError):
        if raw.get("size") in BTN_SIZES and raw["size"] != "md":
            out["scale"] = 80 if raw["size"] == "sm" else 140  # an older button with small or large
    try:
        out["radius"] = int(min(max(float(raw["radius"]), 0), 60))  # the roundness of the corners in px; without it the button follows the theme
    except (KeyError, TypeError, ValueError):
        pass
    for k in ("bg", "color", "border"):  # own colours of the button (a hex colour, or "transparent" for the background)
        v = str(raw.get(k) or "")
        if HEX.fullmatch(v) or (v == "transparent" and k == "bg"):
            out[k] = v
    if raw.get("full"):
        out["full"] = True
    return out


def _row_extra(r):
    """Extra settings of a row: a hero (a banner: its name or "custom"), the height of a hero (px, % of the screen or the full screen) and the space (padding) above and below."""
    out = {}
    if r.get("hero"):
        out["hero"] = str(r["hero"])[:20]
    if r.get("h_mode") in HEIGHTS:  # the height: any block can have one (not only a hero)
        out["h_mode"] = r["h_mode"]
        try:
            out["h"] = min(max(int(r.get("h") or 0), 10 if r["h_mode"] == "pct" else 80), 100 if r["h_mode"] == "pct" else 1600) if r["h_mode"] != "full" else 100
        except (TypeError, ValueError):
            out["h"] = 50 if r["h_mode"] == "pct" else 400
    pd = r.get("padding")
    if isinstance(pd, dict):  # the space inside the block per side, in pixels: top (t), right (r), bottom (b), left (l)
        clean = {}
        for k in ("t", "r", "b", "l"):
            try:
                if pd.get(k) is not None and pd.get(k) != "":
                    clean[k] = min(max(int(pd[k]), 0), 400)
            except (TypeError, ValueError):
                pass
        if clean:
            out["padding"] = clean
    if r.get("pad") in PADS:
        out["pad"] = r["pad"]
    if r.get("fx") in FX_IN:
        out["fx"] = r["fx"]  # the scroll effect of this block ("" = what the theme says)
    for k, lo, hi in (("fx_ms", 100, 3000), ("fx_delay", 0, 2000)):  # animation: how long it takes and how long it waits (ms)
        try:
            if r.get(k) not in (None, ""):
                out[k] = int(min(max(float(r[k]), lo), hi))
        except (TypeError, ValueError):
            pass
    if r.get("fx_ease") in FX_EASE:
        out["fx_ease"] = r["fx_ease"]  # the speed curve of the animation
    if r.get("hover") in FX_HOVER:
        out["hover"] = r["hover"]  # what the block does when the mouse is over it
    if r.get("loop") in FX_LOOP:
        out["loop"] = r["loop"]  # a movement that goes on by itself
    if r.get("bgpar"):
        out["bgpar"] = True  # the background picture or video moves slower than the page (parallax)
    if r.get("inner"):
        out["inner"] = True  # a block that runs edge to edge: its content stands in the width of the page content (theme: content width)
    if r.get("screen"):
        out["screen"] = True  # the width is a share of the whole browser window, not of the page column
    if r.get("top") in ("touch", "prev"):
        out["top"] = r["top"]  # touch: directly against the header (no space above it); prev: directly against the block above it
    try:
        if r.get("mt") not in (None, ""):
            out["mt"] = min(max(int(r["mt"]), 0), 300)  # the space between this block and the one above it, in pixels
    except (TypeError, ValueError):
        pass
    title = str(r.get("title") or "").strip()[:80]
    if title:
        out["title"] = title  # the name of the block (shown in edit mode and usable as a link)
    anchor = re.sub(r"[^a-z0-9-]+", "-", str(r.get("anchor") or "").lower()).strip("-")[:40]
    if anchor:
        out["anchor"] = anchor  # the block can be opened with page-address#anchor
    try:  # a fixed width of the block in pixels (Afmetingen > Blokbreedte > Pixels); it goes before the width in %
        if r.get("wpx") not in (None, "", 0) and not r.get("screen"):
            out["wpx"] = min(max(int(float(r["wpx"])), 120), 4000)
    except (TypeError, ValueError):
        pass
    if r.get("balign") in ("left", "center", "right"):
        out["balign"] = r["balign"]  # where the block stands on the page when it is narrower than the page (centre is the default)
    if r.get("glow") is False:
        out["glow"] = False  # a hero without the glow under it (and without the round shapes)
    if r.get("bg_off"):
        out["bg_off"] = True  # the background was deleted: no picture, no gradient of the hero and no colour
    if r.get("sq_mobile"):
        out["sq_mobile"] = True  # no rounded corners on a phone (the corners are square there)
    if r.get("v") in ("top", "center", "bottom"):
        out["v"] = r["v"]
    if _style(r.get("style")):
        out["style"] = _style(r["style"])
    return out


def _moved(data):
    """The fixed elements of a page (logo, title, intro) that were dragged into a block: their content keys (they are hidden at their old place)."""
    m = [str(k) for k in ((data or {}).get("moved") or []) if re.fullmatch(r"[a-z0-9._-]{1,80}", str(k))][:30]
    return {"moved": m} if m else {}


def _list(v):
    """How the lists on a page (games, products, subscriptions ...) are shown: as a grid or in rows, centred or not."""
    if not isinstance(v, dict):
        return {}
    out = {"view": "rows" if v.get("view") == "rows" else "grid", "center": bool(v.get("center"))}
    return {"list": out} if out != {"view": "grid", "center": False} else {}


BACK_POS = ("left", "center", "right")
BACK_PLACE = ("page", "float")
BACK_SIZE = ("sm", "md", "lg")


def _back(v):
    """The back button of a page (off unless the editor switched it on): where it stands (left, centre, right; in the page or floating under the header) and how large it may be."""
    if not isinstance(v, dict) or not v.get("on"):
        return {}
    return {"back": {"on": True, "pos": v.get("pos") if v.get("pos") in BACK_POS else "left", "place": v.get("place") if v.get("place") in BACK_PLACE else "page", "size": v.get("size") if v.get("size") in BACK_SIZE else "md"}}


def clean(data):
    """Returns the cleaned layout or raises ValueError with a readable message."""
    rows, out, n_items, seen = (data or {}).get("rows") or [], [], 0, set()

    def uid(v):
        v = str(v or "")
        if not ID_RE.match(v) or v in seen:
            raise ValueError("Ongeldig of dubbel nummer in de indeling.")
        seen.add(v)
        return v

    def new_id():
        while True:
            v = secrets.token_hex(4)
            if v not in seen:
                seen.add(v)
                return v

    def clean_item(it, nested=False):
        """One part of a cell. A grid (type "grid") holds its own rows of columns with parts; a grid is not put inside a grid."""
        nonlocal n_items
        t = it.get("type")
        if t not in TYPES or (t == "grid" and nested):
            raise ValueError("Onbekend soort onderdeel.")
        n_items += 1
        if t == "grid":
            sub = []
            for sr in (it.get("rows") or [])[:6]:
                scs = [clean_cell(sc, True) for sc in (sr.get("cells") or [])[:4]]
                if scs:
                    sub.append({"id": uid(sr.get("id")), "cells": scs})
            if not sub:
                sub = [{"id": new_id(), "cells": [{"id": new_id(), "width": "auto", "halign": "left", "valign": "top", "items": []}]}]
            st = _item_style(it.get("style"))
            return {"id": uid(it.get("id")), "type": "grid", "ref": "", "gap": it.get("gap") if it.get("gap") in GAPS else "md", "rows": sub, **({"style": st} if st else {})}
        return {"id": uid(it.get("id")), "type": t, "ref": (str(it.get("ref") or "")[:80] if t == "object" or re.fullmatch(r"[a-z0-9._-]{1,80}", str(it.get("ref") or "")) else ""), **({"style": _item_style(it.get("style"))} if t in ("text", "image", "heading", "spacer", "line", "button", "widget", "object") and _item_style(it.get("style")) else {}), **({"widget": _widget(it)["widget"], "data": _widget(it)["data"]} if t == "widget" and _widget(it) else {}), **({"btn": _button(it.get("btn"))} if t == "button" and _button(it.get("btn")) else {}), **({"layout": str(it.get("layout"))} if t == "object" and str(it.get("layout")) in ("2", "3", "4") else {})}

    def clean_cell(c, nested=False):
        items = [clean_item(it, nested) for it in c.get("items") or []]
        return {"id": uid(c.get("id")), "width": _pct(c.get("width"), 5, 100, "auto"), "halign": c.get("halign") if c.get("halign") in HALIGN else "left", "valign": c.get("valign") if c.get("valign") in VALIGN else "top", "items": items, **({"style": _cell_style(c.get("style"))} if _cell_style(c.get("style")) else {}), **({"gap": round(min(max(float(c["gap"]), 0), 4), 2)} if isinstance(c.get("gap"), (int, float)) and not isinstance(c.get("gap"), bool) else {})}

    if len(rows) > MAX_ROWS:
        raise ValueError("Te veel rijen op één pagina.")
    for r in rows:
        cols = int(r.get("cols") or 1)
        if not 1 <= cols <= 4:
            raise ValueError("Een rij heeft 1 tot 4 kolommen.")
        cells = [clean_cell(c) for c in (r.get("cells") or [])[:cols]]
        while len(cells) < cols:
            cells.append({"id": new_id(), "width": "auto", "halign": "left", "valign": "top", "items": []})
        out.append({"bg": clean_bg(r.get("bg")), "id": uid(r.get("id")), "cols": cols, "width": _pct(r.get("width"), 30, 100, "default"), "gap": r.get("gap") if r.get("gap") in GAPS else "md", "cells": cells, **_row_extra(r)})
    if n_items > MAX_ITEMS:
        raise ValueError("Te veel onderdelen op één pagina.")
    seen = set()
    for row in out:  # an anchor is used once on a page
        a = row.get("anchor")
        if a:
            base, n = a, 2
            while a in seen:
                a, n = f"{base}-{n}", n + 1
            seen.add(a)
            row["anchor"] = a
    return {"rows": out, "bg": clean_bg((data or {}).get("bg")), "preset": (data or {}).get("preset") if (data or {}).get("preset") in PRESETS else "", **({"hero_off": True} if (data or {}).get("hero_off") else {}), **({"title_off": True} if (data or {}).get("title_off") else {}), **_list((data or {}).get("list")), **_back((data or {}).get("back")), **({"header_off": True} if (data or {}).get("header_off") else {}), **({"footer_off": True} if (data or {}).get("footer_off") else {}), **_moved(data), **({"pad": (data or {}).get("pad")} if (data or {}).get("pad") in PADS else {}), **({"page_width": "full"} if (data or {}).get("page_width") == "full" else {}), **_colw(data), **({"page_size": str((data or {}).get("page_size"))} if str((data or {}).get("page_size")) in ("5", "10", "25", "100") else {})}


PRESETS = ("auto", "single", "two", "three", "four", "hero", "split")  # the layouts ("Opmaak") a page can be given; "auto" = the layout of the community theme (standard pages only)


def reflow(data, preset):
    """The same items (text, pictures, system objects) in another grid. The ids of the items stay (so their texts stay); rows and cells are new."""
    old = (data or {}).get("rows", [])
    heroes = [r for r in old if r.get("hero")]  # the heroes stay at the top of every layout
    items = [it for r in old if not r.get("hero") for c in r.get("cells", []) for it in c.get("items", [])]
    n = [0]

    def cell(its, halign="left", width="auto"):
        n[0] += 1
        return {"id": secrets.token_hex(4), "width": width, "halign": halign, "valign": "top", "items": its}

    def row(cells, gap="md"):
        return {"id": secrets.token_hex(4), "cols": len(cells), "width": "default", "gap": gap, "cells": cells, "bg": {}}

    def grid(its, cols, gap="md"):
        return [row([cell([x]) for x in its[i:i + cols]] + [cell([]) for _ in range(cols - len(its[i:i + cols]))], gap) for i in range(0, len(its), cols)]

    if preset == "single":
        rows = [row([cell([x])]) for x in items]
    elif preset in ("two", "three", "four"):
        rows = grid(items, {"two": 2, "three": 3, "four": 4}[preset], "md")
    elif preset == "hero":  # the first item across the whole width, the rest in three columns
        rows = ([row([cell([items[0]], "center")], "lg")] if items else []) + grid(items[1:], 3, "lg")
    elif preset == "split":  # a wide column and a narrow one
        half = (len(items) + 1) // 2
        rows = [row([cell(items[:half], "left", "66"), cell(items[half:], "left", "33")], "lg")] if items else []
    else:
        rows = [r for r in old if not r.get("hero")]
    rows = heroes + rows
    return {"rows": rows, "bg": (data or {}).get("bg", {}), **({"hero_off": True} if (data or {}).get("hero_off") else {}), **({"title_off": True} if (data or {}).get("title_off") else {}), **_list((data or {}).get("list")), **_back((data or {}).get("back")), **({"header_off": True} if (data or {}).get("header_off") else {}), **({"footer_off": True} if (data or {}).get("footer_off") else {}), **_moved(data), **({"pad": (data or {}).get("pad")} if (data or {}).get("pad") in PADS else {}),  **({"page_width": "full"} if (data or {}).get("page_width") == "full" else {}), **_colw(data), **({"page_size": str((data or {}).get("page_size"))} if str((data or {}).get("page_size")) in ("5", "10", "25", "100") else {})}


@api_view(["POST"])
@permission_classes([AllowAny])
def preset(request, key):
    """Edit mode: give a page another layout ("Opmaak"). The items stay, only their grid changes."""
    from apps.accounts.access import level
    from apps.core import modules

    if not KEY_RE.match(key):
        return Response(status=status.HTTP_404_NOT_FOUND)
    if not (request.user.is_authenticated and modules.enabled("edit_mode") and level(request.user, "edit_mode") >= 2):
        return Response({"detail": "Je hebt hier geen rechten voor."}, status=status.HTTP_403_FORBIDDEN)
    name = request.data.get("preset")
    if name not in PRESETS:
        return Response({"detail": "Onbekende opmaak."}, status=status.HTTP_400_BAD_REQUEST)
    if name == "auto":  # the layout of the community theme (the standard pages have one)
        from . import defaults
        from apps.plugins import facade

        try:
            theme = facade.community.get()["profiles"]["theme"]
        except Exception:  # noqa: BLE001 - without the plugin Community: the normal theme
            theme = "normal"
        if key in defaults.SHOP_PAGES:
            data = defaults.shop_layout(key, theme)
        elif key in {k for k, *_ in defaults.CONTENT} | set(defaults.SCREEN_BLOCKS):
            data = defaults.layout_for(key, theme)
        else:
            return Response({"detail": "Automatisch geldt alleen voor de standaardpagina's."}, status=status.HTTP_400_BAD_REQUEST)
        defaults._seed_blocks(key, theme)
    else:
        obj = PageLayout.objects.filter(key=key).first()
        data = {**reflow(obj.data if obj else {}, name), "preset": name}
    PageLayout.objects.update_or_create(key=key, defaults={"data": data})
    return Response(with_urls(data))


@api_view(["GET", "PUT"])
@permission_classes([AllowAny])
def layout(request, key):
    if not KEY_RE.match(key):
        return Response(status=status.HTTP_404_NOT_FOUND)
    if request.method == "PUT":
        from apps.accounts.access import level
        from apps.core import modules

        if not (request.user.is_authenticated and modules.enabled("edit_mode") and level(request.user, "edit_mode") >= 2):
            return Response({"detail": "Je hebt hier geen rechten voor."}, status=status.HTTP_403_FORBIDDEN)
        from . import service as page_service
        from .models import Page

        pg = Page.objects.filter(key=key).first()
        if pg and not page_service.can_do(request.user, pg, "edit"):
            return Response({"detail": "Je hebt geen rechten voor deze pagina."}, status=status.HTTP_403_FORBIDDEN)  # the rights of this page narrow down the rights of editing
        try:
            data = clean(request.data)
        except (ValueError, TypeError) as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        PageLayout.objects.update_or_create(key=key, defaults={"data": data})
        return Response(with_urls(data))
    obj = PageLayout.objects.filter(key=key).first()
    from apps.plugins import facade

    from . import service as page_service
    from .models import Page

    pg = Page.objects.filter(key=key).first()
    if pg and not page_service.can_see(request.user, pg):
        obj = None  # a page for chosen users / groups: the blocks stay on the server
    try:
        theme = facade.community.get()["profiles"]["theme"]
    except Exception:  # noqa: BLE001
        theme = "normal"
    from apps.accounts.access import level
    from apps.core import modules

    data = with_urls(obj.data) if obj else {"rows": [], "bg": {}}
    if not (request.user.is_authenticated and modules.enabled("edit_mode") and level(request.user, "edit_mode") >= 2):
        data = strip_placeholders(data)  # a visitor never sees a "component missing" block
    return Response({**data, "theme": theme, "can_edit": page_service.can_do(request.user, pg, "edit") if pg else True})  # (the rights of the page: see apps/accounts/rights.py)
