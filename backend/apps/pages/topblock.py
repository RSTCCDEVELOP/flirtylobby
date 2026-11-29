# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The top block of a page: a row at the top of the page (under the header) with up to 4 short texts and an icon, like "Gratis verzending in Nederland vanaf 75 euro"."""
import re

ICONS = ("truck", "calendar", "leaf", "heart", "star", "shield", "gift", "return", "lock", "phone", "none")
MAX_ITEMS = 4
ALIGNS = ("between", "center", "left")
SIZES = ("compact", "normal", "roomy")
COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{6}|primary|secondary|card|page|text|muted)?$")


def clean(raw):
    """What the editor sends -> (the top block to store, an error text). {} = none."""
    if not isinstance(raw, dict) or not raw:
        return {}, ""
    items = []
    for it in (raw.get("items") if isinstance(raw.get("items"), list) else [])[:MAX_ITEMS]:
        if not isinstance(it, dict):
            continue
        text = {str(k)[:8]: str(v).strip()[:90] for k, v in (it.get("text") if isinstance(it.get("text"), dict) else {}).items() if str(v).strip()}
        icon = it.get("icon") if it.get("icon") in ICONS else "none"
        if text or icon != "none":
            items.append({"icon": icon, "text": text})
    for k in ("bg", "fg"):
        if not COLOR_RE.match(str(raw.get(k) or "")):
            return None, "Ongeldige kleur."
    out = {"on": bool(raw.get("on")), "items": items, "align": raw.get("align") if raw.get("align") in ALIGNS else "between",
           "size": raw.get("size") if raw.get("size") in SIZES else "normal", "divider": bool(raw.get("divider", True)), "bg": str(raw.get("bg") or ""), "fg": str(raw.get("fg") or "")}
    return (out if items or out["on"] else {}), ""
