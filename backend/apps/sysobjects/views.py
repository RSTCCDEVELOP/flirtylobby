# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import has_level, has_level_for
from apps.core.modules import module_required

from . import service
from .models import SystemObject

ADMIN = [has_level_for("sysobjects", {"GET": "use"}, default="edit"), module_required("sysobjects")]


def _row(o, public=False):
    from apps.plugins import facade

    sv = facade.mod("subscriptions", "views")

    src = service.source_of(o)
    if not src:
        return None
    if o.kind == "calculator":
        data, names, button = {"title": "Prijsberekening", "enabled": True}, {"": "Prijsberekening"}, {}
    elif o.kind == "installation":
        from apps.core import pricelist as pl

        data = pl.installation(o.ref_key)
        if not data:
            return None
        names, button = {"": data["name"]}, {}
    elif o.kind == "pricelist":
        data, names, button = {"title": "Prijslijst", "enabled": True}, {"": "Prijslijst"}, {}
    elif o.kind == "orderform":
        from apps.core import sitemanager

        if not sitemanager.server_enabled():  # only on a main site
            return None
        data, names, button = {"title": "Easy2edit orderform", "enabled": True}, {"": "Easy2edit orderform"}, {}
    elif o.kind == "ai":
        from apps.integrations import aiblocks

        b = aiblocks.BLOCKS.get(o.ref_key)
        if not b:
            return None
        data, names, button = {"block": o.ref_key, "title": "AI: " + b["label"], "enabled": True}, {"": "AI: " + b["label"]}, {}
    elif o.kind == "energy":
        from apps.core import modules as mods
        from apps.energy.layouts import LAYOUTS

        lay = LAYOUTS.get(o.ref_key)
        if not lay or (o.ref_key == "network" and not mods.enabled("energy_network")):
            return None
        data, names, button = {"layout": o.ref_key, "title": "Energie: " + lay["label"], "enabled": True}, {"": "Energie: " + lay["label"]}, {}
    elif o.kind == "widget":
        from . import widgets

        m = widgets.manifest(src.key)
        if not m:
            return None
        names, button = {"": m["name"]}, {}
        data = {"key": src.key, "title": m["name"], "description": m["description"], "category": m["category"], "subcategory": m["subcategory"], "height": m["height"], "popup": m["popup"], "enabled": src.enabled,
                "doc": widgets.doc(src.key, src.options), "example_doc": widgets.doc(src.key, example=True)}
    elif o.kind == "variable":
        from apps.core import entity as ent

        label = ent.VARIABLES.get(o.ref_key)
        if not label:
            return None
        data, names, button = {"variable": o.ref_key, "title": "Variabele: " + label, "enabled": True}, {"": "Variabele: " + label}, {}
    elif o.kind == "marketing":
        from apps.core import modules as mods

        from apps.core import marketing as mk

        mod = mk._mod(o.ref_key)
        if not mod:
            return None
        data, names, button = {"module": o.ref_key, "label": mod["label"], "title": "Marketing: " + mod["label"], "enabled": True}, {"": "Marketing: " + mod["label"]}, {}
    elif o.kind == "plugin_item":
        from apps.plugins import installer

        it = next((i for i in installer.content_items(src) or [] if i["name"] == o.ref_key), None)
        if not it or not it["object"]:
            return None
        data, names, button = {"name": src.name, "plugin_title": src.title, "admin_web": src.manifest.get("admin_web", ""), "item": it["name"], "title": it["title"], "enabled": src.enabled and it["enabled"], "public": it["public"]}, {"": it["title"], **it["meta"]["titles"]}, {}
    elif o.kind == "plugin_part":
        part = next((x for x in __import__("apps.plugins.installer", fromlist=["all_parts"]).all_parts(src) if x["key"] == o.ref_key), None)
        if not part:
            return None
        data, names, button = {"name": src.name, "plugin_title": src.title, "admin_web": src.manifest.get("admin_web", ""), "part": part["key"], "file": part["file"], "query": part.get("query") or {}, "title": part["title"], "enabled": src.enabled}, {"": part["title"]}, {}
    elif o.kind == "media":
        from apps.medialib import mediaviews

        data, names, button = {"name": src.name, "type": src.type, "type_label": mediaviews.LABEL[src.type], "settings": mediaviews.clean_settings(src.type, src.settings), "items": mediaviews.items(src), "enabled": True}, {"": src.name}, {}
    elif o.kind == "plugin":
        data, names, button = {"name": src.name, "title": src.title, "admin_web": src.manifest.get("admin_web", ""), "enabled": src.enabled}, {"": src.title}, {}
    elif o.kind == "donation":
        data = sv._campaign_public(src, detail=False)
        names, button = src.names or {"": src.name}, src.button or {}
    else:
        data = sv._plan_public(src, {})
        names, button = {"": src.name}, src.button or {}
    row = {"id": o.id, "slug": o.slug, "kind": o.kind, "enabled": o.enabled, "names": names, "button": button, "data": data}
    if not public:
        row.update(kind_label=dict(SystemObject.KINDS)[o.kind], used_on=service.usage(o.slug), source_id=o.ref_id,
                   edit_url={"variable": "/dashboard/admin/entity", "donation": "/dashboard/admin/donations", "plan": "/dashboard/admin/subscriptions", "media": "/dashboard/admin/media", "calculator": "/dashboard/superadmin/prijzen", "marketing": "/dashboard/superadmin/prijzen", "ai": "/dashboard/superadmin/ai", "pricelist": "/dashboard/superadmin/prijzen", "installation": "/dashboard/superadmin/prijzen", "energy": "/dashboard/admin/energy", "widget": "/dashboard/admin/theme", "orderform": "/dashboard/superadmin/creator"}.get(o.kind) or f"/dashboard/admin/plugins/{getattr(src, 'name', '')}")
    return row


@api_view(["GET"])
@permission_classes(ADMIN)
def admin_list(request):
    service.sync()
    return Response([r for r in (_row(o) for o in SystemObject.objects.all()) if r])


@api_view(["PATCH"])
@permission_classes([has_level("sysobjects", "edit"), module_required("sysobjects")])
def admin_toggle(request, pk):
    o = SystemObject.objects.filter(pk=pk).first()
    if not o:
        return Response(status=status.HTTP_404_NOT_FOUND)
    o.enabled = bool(request.data.get("enabled"))
    o.save(update_fields=["enabled"])
    return Response(_row(o))


@api_view(["GET"])
@permission_classes([AllowAny, module_required("sysobjects")])
def public_list(request):
    """What a page may show (enabled objects whose own module is on). The editor uses the same list for its picker."""
    from apps.core import modules

    out = []
    for o in SystemObject.objects.filter(enabled=True):
        if not modules.enabled({"donation": "donations", "plan": "subscriptions", "plugin": "plugins", "plugin_item": "plugins", "plugin_part": "plugins", "media": "media", "calculator": "sysobjects", "marketing": "sysobjects", "pricelist": "sysobjects", "ai": "ai", "installation": "sysobjects", "energy": "energy", "widget": "sysobjects", "variable": "sysobjects", "orderform": "sysobjects"}.get(o.kind, "sysobjects")):
            continue
        r = _row(o, public=True)
        if r and o.kind in ("plugin", "plugin_item", "plugin_part") and not r["data"]["enabled"]:
            continue
        if r:
            out.append(r)
    return Response(out)


@api_view(["GET"])
@permission_classes([AllowAny])
def widget_names(request):
    """The names of the widgets of the library by slug (widget-<key>): a page shows an inactive widget with its name, for the people who edit the page."""
    from . import widgets

    return Response({f"widget-{w['key']}": {"name": w["name"], "description": w.get("description", "")} for w in widgets.library()})


# ── the library of the widgets (Admin > Thema > Widgets) ──
WIDGET_PERM = [has_level("theme", "edit"), module_required("theme")]


@api_view(["GET"])
@permission_classes(WIDGET_PERM)
def widget_library(request):
    """Every widget of the library (<source>/widgets/) with its example, and whether it is installed on this website."""
    from . import widgets

    return Response({"widgets": widgets.admin_listing(), "folder": "source/widgets"})


@api_view(["POST", "DELETE"])
@permission_classes(WIDGET_PERM)
def widget_install(request, key):
    """POST: install the widget (it is a system object now: the editor can put it on a page). DELETE: remove it from this website (pages that show it lose it)."""
    from . import widgets

    try:
        if request.method == "POST":
            widgets.install(key)
        else:
            widgets.uninstall(key)
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"widgets": widgets.admin_listing()})


@api_view(["PUT"])
@permission_classes(WIDGET_PERM)
def widget_options(request, key):
    from . import widgets

    try:
        widgets.set_options(key, request.data.get("options") if isinstance(request.data, dict) else {})
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"widgets": widgets.admin_listing()})
