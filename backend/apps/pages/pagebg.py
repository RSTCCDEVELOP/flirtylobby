# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The background of a PAGE (Pagina's -> Instellingen -> Achtergrond): one picture or video, or up to 8 of them in a grid of 2, 4, 6 or 8 places.

Stored in `Page.background`: {"type", "media", "overlay"} is the first item (so everything that knows only one background keeps working), and for a grid also
{"items": [{"type": image|video, "media": id} or null, ...], "cells": 2 | 4 | 6 | 8}. The grid: 2 = 2 x 1, 4 = 2 x 2, 6 = 3 x 2, 8 = 4 x 2 places. `items` is a list of PLACES in order: a place that has no
picture or video is null and stays EMPTY (nothing is repeated). The number of places is never smaller than the number of places that are used (the last one that has an item).
A grid with one item is possible too (the other places stay empty)."""
STYLE = {"gap": (0, 48), "padding": (0, 96), "border_width": (0, 16)}  # the space between the tiles, the space around the grid (pixels) and the thickness of the border around every tile (pixels)
MAX_ITEMS = 8
CELLS = (2, 4, 6, 8)
GRID = {2: (2, 1), 4: (2, 2), 6: (3, 2), 8: (4, 2)}  # columns, rows


CORNERS = ("tl", "tr", "br", "bl")  # top left, top right, bottom right, bottom left


def radius_of(raw):
    """The rounded corners of ONE picture of the background: {tl, tr, br, bl} in pixels (0 to 120); only the corners that are rounded. {} = square."""
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k in CORNERS:
        try:
            v = int(min(max(float(raw.get(k) or 0), 0), 120))
        except (TypeError, ValueError):
            v = 0
        if v:
            out[k] = v
    return out


def style_of(raw):
    """The look of the background: {gap, padding, border_width (whole pixels in their range), border_color (#rrggbb)}; only what is set (0 and "no colour" are left out)."""
    import re

    out = {}
    raw = raw if isinstance(raw, dict) else {}
    for k, (lo, hi) in STYLE.items():
        try:
            v = int(min(max(float(raw.get(k) or 0), lo), hi))
        except (TypeError, ValueError):
            v = 0
        if v:
            out[k] = v
    c = str(raw.get("border_color") or "").strip()
    if out.get("border_width") and re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        out["border_color"] = c.lower()
    return out


def cells_for(n, wanted=None):
    """The number of places: what was asked when it is allowed and big enough, else the smallest that holds the items."""
    need = next((c for c in CELLS if c >= n), CELLS[-1])
    try:
        w = int(wanted)
    except (TypeError, ValueError):
        return need
    return w if w in CELLS and w >= n else need


def items_of(b):
    """The places of a stored background: [{type, media} or None, ...] (an older background of one item gives one place), trailing empty places are cut off."""
    b = b if isinstance(b, dict) else {}
    raw = b.get("items") if isinstance(b.get("items"), list) and b["items"] else ([{"type": b.get("type"), "media": b.get("media")}] if b.get("type") in ("image", "video") else [])
    out = [({"type": i.get("type"), "media": i.get("media"), **({"r": radius_of(i.get("r"))} if radius_of(i.get("r")) else {})} if isinstance(i, dict) and i.get("type") in ("image", "video") and i.get("media") else None) for i in raw][:MAX_ITEMS]
    while out and out[-1] is None:
        out.pop()
    return out


def clean(raw):
    """What the editor sends -> (the background to store, an error text). {} = none. Every item must be a picture or video of the media library (a picture where an image is said, a video where a video is said);
    an empty place (null) is allowed. With `cells` (or two or more places) it is a grid."""
    from apps.medialib.models import MediaItem

    if not isinstance(raw, dict) or not raw:
        return {}, ""
    if isinstance(raw.get("items"), list) and len(raw["items"]) > MAX_ITEMS:
        return None, f"Je kunt hooguit {MAX_ITEMS} afbeeldingen of video's als achtergrond kiezen."
    asked = items_of(raw)
    if not asked:
        return {}, ""
    items = []
    for i in asked:
        if i is None:
            items.append(None)
            continue
        item = MediaItem.objects.filter(pk=i.get("media")).first()
        if i.get("type") not in ("image", "video") or not item or item.kind != i["type"]:
            return None, "Kies een afbeelding of video uit de mediabibliotheek."
        items.append({"type": item.kind, "media": item.id, **({"r": radius_of(i.get("r"))} if radius_of(i.get("r")) else {})})
    try:
        overlay = min(max(float(raw.get("overlay", 0.35)), 0), 0.9)
    except (TypeError, ValueError):
        return None, "Ongeldige donkerte."
    first = next(i for i in items if i)
    out = {"type": first["type"], "media": first["media"], "overlay": round(overlay, 2), **style_of(raw)}
    try:
        wants_grid = int(raw.get("cells") or 0) in CELLS
    except (TypeError, ValueError):
        wants_grid = False
    if len(items) >= 2 or wants_grid:
        out["items"] = items
        out["cells"] = cells_for(len(items), raw.get("cells"))
        if out["cells"] == 4 and raw.get("layout") == "sides":
            out["layout"] = "sides"  # 4 places: two at the left and two at the right of the content, the middle stays free for the page
    return out, ""


def serialize(b):
    """For the screens: {type, media, name, url, overlay} of the first item, and for a grid {items: [{type, media, name, url} or null, ...], cells, cols, rows}, and the look when it is set: {gap, padding,
    border_width, border_color}. {} when there is nothing (left)."""
    from django.core.files.storage import default_storage

    from apps.medialib.models import MediaItem

    b = b if isinstance(b, dict) else {}
    got = []
    for i in items_of(b):
        item = MediaItem.objects.filter(pk=i["media"]).first() if i else None
        got.append({"type": item.kind, "media": item.id, "name": item.name, "url": default_storage.url(item.key), **({"r": i["r"]} if i.get("r") else {})} if item and item.kind == i["type"] else None)
    while got and got[-1] is None:
        got.pop()
    first = next((i for i in got if i), None)
    if not first:
        return {}
    out = {**first, "overlay": b.get("overlay", 0.35), **style_of(b)}
    if isinstance(b.get("items"), list) and (len(got) >= 2 or b.get("cells")):
        cells = cells_for(len(got), b.get("cells"))
        cols, rows = GRID[cells]
        out.update({"items": got, "cells": cells, "cols": cols, "rows": rows})
        if cells == 4 and b.get("layout") == "sides":
            out["layout"] = "sides"
    return out
