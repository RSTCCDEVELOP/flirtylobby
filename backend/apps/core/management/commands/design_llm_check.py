# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The check and the report of the design LLM learning (CONTENT/design LLM learning.md): per design model of the library: can its pages be made with the objects, elements, components and plugins of easy2edit,
and are its layout values right (type, width, container, page background versus content background, pictures at the sides)? Prints a report; --report FILE also writes it as markdown.

  manage.py design_llm_check [--report md/updates/design-llm-report.md] [--only key,key]"""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.core import designmodel as dm
from apps.core import sitecreator


def layout_problems(key):
    """[problem] of the layout values of one model (empty = right): type, width, container, backgrounds, and what the creator writes for them."""
    m = dm.get(key)
    out = []
    lt, w = dm.layout_type(m), dm.content_width(m)
    css = sitecreator.layout_css({"design_model": key})
    if lt == "full":
        if w != 0 or "max-width: none" not in css:
            out.append("full width must be max_width 0 and the css must not limit the width")
    elif lt == "boxed":
        if w not in (960, 1100, 1280, 1440) or f"max-width: {w}px" not in css:
            out.append(f"boxed must have a column width and the css must set it (got {w})")
        if dm.container(m) and "box-shadow" not in css:
            out.append("the container is described but the css does not write it")
    else:
        if not m.get("custom"):
            out.append("custom layout without a name (sidebar, split, asymmetric, bento ...)")
        if w is None or (w != 0 and f"max-width: {w}px" not in css):
            out.append("custom layout needs its width (0, 960, 1280 or 1440)")
    v = sitecreator.theme_values({"design_model": key})
    page, content = str(v.get("light_page") or "").lower(), str(v.get("light_bg") or "").lower()
    if dm.surfaces(m) != "same" and (not page or page == content):
        out.append("the page background and the content background are the same colour")
    pb = dm.page_background(m)
    if pb and pb["layout"] == "sides" and ".pagebg-sides" not in css:
        out.append("pictures at the sides are described but the css for them is missing")
    if dm.page_photo(m) and (".pagebg-photo" not in css or "img/page-photo.jpg" not in sitecreator._side_slots({"design_model": key})):
        out.append("a photograph as the page background is described but the creator does not write it")
    if not dm.home_sections(m):
        out.append("the start page has no sections")
    return out


def native_coverage(model):
    """(objects, components): the tags of a model that the importer takes apart into separate objects, and those that stay a component (a navbar, slider, shop cards ...)."""
    try:
        import sys

        from django.conf import settings

        sys.path.insert(0, str(Path(settings.BASE_DIR).parent / "plugins" / "siteimport"))
        from siteimport_lib import designrows as DR
        native = set(DR.NATIVE_BUILDERS) | {"ui-hero-split", "ui-split", "ui-hero-image", "ui-hero-image-center", "ui-hero-card", "ui-hero-wide", "ui-hero-collage", "ui-hero-type", "ui-hero-split-reverse", "ui-hero-center", "ui-hero-dark", *DR.HERO_EXTRA}
    except Exception:  # noqa: BLE001 - only a report
        return [], []
    tags = [s.get("tag") for p in model.get("pages") or [] for s in p.get("sections") or [] if isinstance(s, dict) and s.get("tag")]
    return sorted({t for t in tags if t in native}), sorted({t for t in tags if t not in native})


class Command(BaseCommand):
    help = "Check and report: can the pages of every design model be made, and are the layout values right (full / boxed / custom, width, container, backgrounds)."

    def add_arguments(self, p):
        p.add_argument("--report", default="", help="write the report as markdown to this file")
        p.add_argument("--only", default="", help="only these model keys (comma separated)")

    def handle(self, *a, **o):
        only = {x.strip() for x in o["only"].split(",") if x.strip()}
        rows, bad = [], 0
        for m in dm.library():
            if only and m["key"] not in only:
                continue
            full = dm.get(m["key"])
            res = dm.check(full)
            plan = dm.to_plan(full)
            probs = layout_problems(m["key"])
            if not plan["pages"] or not all(p["sections"] for p in plan["pages"]):
                probs.append("the plan has a page without sections")
            notes = list(res.get("notes") or [])
            if dm.layout_type(full) == "custom" and full.get("custom") == "sidebar" and dm.content_width(full) != 1440:
                notes.append("the standard Creative layout is a sidebar with a content width of 1440 px; this design has " + ("a page-wide content" if dm.content_width(full) == 0 else f"{dm.content_width(full)} px"))
            objs, comps = native_coverage(full)
            ok = res["ok"] and not probs and not res["errors"]
            bad += 0 if ok else 1
            rows.append({"key": m["key"], "type": dm.layout_type(full), "width": dm.content_width(full), "ok": ok, "needs": [f"{n['kind']}: {n['what']}" for n in res["needs"]], "errors": [f"{k}: {v}" for k, v in res["errors"].items()],
                         "problems": probs, "notes": notes, "objects": len(objs), "components": comps, "pages": len(plan["pages"]), "sections": res["sections"]})
        sets = {}
        for r in rows:  # the sets of three designs of one source (a full, a boxed and a custom design with the same start of the key): the diversity matrix of the master prompt
            sets.setdefault(r["key"].split("-")[0], []).append(r)
        diversity = {}
        for k, grp in sets.items():
            if len(grp) == 3 and {g["type"] for g in grp} == {"full", "boxed", "custom"}:
                diversity[k] = dm.diversity_issues([dm.get(g["key"]) for g in grp])
        if not rows:
            raise CommandError("No design model found.")
        lines = ["# Design LLM check", "", f"{len(rows)} designs, {len(rows) - bad} can be made with the layout values right, {bad} need attention.", "",
                 "| Design | Layout | Width | Pages | Sections | Result | Components that stay a component |", "|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(f"| {r['key']} | {r['type']} | {'page-wide' if r['width'] == 0 else r['width'] or '-'} | {r['pages']} | {r['sections']} | {'OK' if r['ok'] else 'ATTENTION'} | {', '.join(r['components']) or '-'} |")
        for r in rows:
            for kind, items in (("missing", r["needs"]), ("error", r["errors"]), ("layout", r["problems"]), ("note", r["notes"])):
                for i in items:
                    lines.append(f"- {r['key']} ({kind}): {i}")
        lines.append("")
        lines.append("## Diversity of the sets of three (master prompt, section 19; a note, not a blocker)")
        for k, issues in diversity.items():
            lines.append(f"- {k}: " + ("; ".join(issues) if issues else "different enough"))
        text = "\n".join(lines)
        self.stdout.write(text)
        if o["report"]:
            Path(o["report"]).write_text(text + "\n", encoding="utf-8")
            self.stdout.write(f"\nReport written: {o['report']}")
