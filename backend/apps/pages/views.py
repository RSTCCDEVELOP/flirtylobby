# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

import logging
import re

from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.access import level
from apps.accounts.permissions import has_level, has_level_for
from apps.core import modules
from apps.core.modules import module_required
from apps.security.words import find_forbidden

from . import service
from .models import Page

logger = logging.getLogger(__name__)
bad = lambda msg, code=status.HTTP_400_BAD_REQUEST: Response({"detail": msg}, status=code)  # noqa: E731
KEY_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,58}")
RESERVED = {"admin", "api", "login", "dashboard", "p", "static", "media"}
PRIVATE_RESERVED = {"admin", "community", "plugins", "profile", "subscriptions", "superadmin", "mijn-bestellingen", "mijn-donaties", "groep"}  # the folders of the dashboard itself: a private page cannot take their address


def _bg(p):
    """Background of a page from the media library: {type, media, name, url, overlay} (and {items, cells, cols, rows} for up to 8 items) or {} when none (see pagebg.py)."""
    from . import pagebg

    return pagebg.serialize(p.background)


def _out(p):
    return {"background": _bg(p), "id": p.id, "key": p.key, "kind": p.kind, "title": p.title, "path": p.path, "url": p.url, "module": p.module, "enabled": p.enabled,
            "scope": p.scope, "in_menu": p.in_menu, "new_tab": p.new_tab, "audience": p.audience, "parent": p.parent_id, "order": p.order,
            "setup": p.setup or {}, "topblock": p.topblock or {}, "slugs": p.slugs or {}, "has_slugs": service.has_slugs(p), "devices": p.devices or {}, "cta": p.cta, "icon": p.icon, "label_link": p.label_link, "available": service.available(p), "locked": p.key in service.ALWAYS_ON, "access": _access(p), "rights": _rights(p), "editable": p.kind == "content" or p.key in service.EDITABLE}


def _rights(p):
    from apps.accounts import rights

    return rights.entries_of(rights.of_page(p))


def _access(p):
    """Who may open the page: {users: [{id, name}], groups: [{id, name}]}; both empty = everybody."""
    from apps.accounts.models import User, UserGroup

    acc = p.access or {}
    return {"users": [{"id": u.id, "name": " ".join(filter(None, [u.first_name, u.last_name])) or u.email} for u in User.objects.filter(pk__in=acc.get("users") or [])],
            "groups": [{"id": g.id, "name": g.name} for g in UserGroup.objects.filter(pk__in=acc.get("groups") or [])]}


def _clean_access(raw, page=None):
    """The old list of who may open the page ({users, groups}); the lists for editing and deleting that the page has stay as they are."""
    from apps.accounts import rights

    old = rights.of_page(page) if page is not None else {}
    cur = rights.clean({"view": raw if isinstance(raw, dict) else {}})
    rules = {**{k: v for k, v in old.items() if k in ("edit", "delete")}, **cur}
    return rights.to_page_access(rules)


@api_view(["GET"])
@permission_classes([AllowAny])
def menu(request):
    """Public: the header menu (only what is switched on)."""
    return Response({"items": service.menu(request.user) if modules.enabled("pages") else service.default_menu(), "settings": service.menu_settings()})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def private_menu(request):
    """Members: the menu of the dashboard (private pages that are on)."""
    return Response({"items": service.private_menu(request.user)})


@api_view(["GET"])
@permission_classes([AllowAny])
def backgrounds(request):
    """Public: {path: {type, url, overlay}} of the pages that are on and have a background (picture or video from the media library)."""
    out = {}
    if modules.enabled("pages"):
        for p in Page.objects.exclude(background={}):
            if service.available(p) and (bg := _bg(p)) and p.path:
                out[p.path] = {k: bg[k] for k in ("type", "url", "overlay", "items", "cells", "cols", "rows", "gap", "padding", "border_width", "border_color", "layout") if k in bg}
    return Response(out)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_state(request):
    """Public: which built-in pages are on (the site routes use this to 404 pages that are off)."""
    service.ensure_defaults()
    return Response({"on": {p.key: (service.available(p) if modules.enabled("pages") else True) for p in Page.objects.all()}})


@api_view(["GET"])
@permission_classes([AllowAny])
def public_page(request, key):
    """Public: one own page (title per language) if it is on."""
    p = Page.objects.filter(key=key, kind="content").first()
    if not p or not modules.enabled("pages") or not service.available(p) or (p.scope == "private" and not request.user.is_authenticated) or not service.can_see(request.user, p):
        return Response(status=status.HTTP_404_NOT_FOUND)
    from apps.plugins.facade import subs

    return Response({"key": p.key, "scope": p.scope, "title": p.title, "audience": p.audience, "locked": p.key in subs.locked_pages(), "access": subs.page_ok(request.user, p.key), "design": p.design or ""})


@api_view(["POST"])
@permission_classes([has_level_for("pages", {"POST": "edit"}), module_required("pages")])
def design_save(request, key):
    """The html design of a page after someone changed a text or a link of it in edit mode."""
    p = Page.objects.filter(key=key, kind__in=("content", "system"), scope="public").exclude(design="").first()
    html = request.data.get("design")
    if not p or not isinstance(html, str) or not html.strip():
        return bad("Pagina niet gevonden.", status.HTTP_404_NOT_FOUND)
    if not service.can_do(request.user, p, "edit"):
        return bad("Je hebt geen rechten voor deze pagina.", status.HTTP_403_FORBIDDEN)
    if len(html) > 3_000_000:
        return bad("De pagina is te groot.")
    p.design = html
    p.save(update_fields=["design", "updated_at"])
    return Response({"ok": True})


@api_view(["GET"])
@permission_classes([AllowAny])
def design_of(request, key):
    """Public: the html design of a page that was taken over from an html file (also the start page); empty when it has none."""
    p = Page.objects.filter(key=key, kind__in=("content", "system"), scope="public").first()
    if not p or not p.design or not modules.enabled("pages") or not service.available(p) or not service.can_see(request.user, p):
        return Response({"design": ""})
    return Response({"design": p.design})


@api_view(["GET"])
@permission_classes([AllowAny])
def by_url(request):
    """Public: the standard page (content page with an address of its own, like /community) at ?path=; 404 when there is none or its module is off."""
    path = "/" + str(request.query_params.get("path") or "").strip("/")
    p = next((x for x in Page.objects.filter(scope="public", kind__in=("content", "system", "link", "menu")) if path in x.all_paths()), None)  # the address in any language leads to the page
    if not p or not modules.enabled("pages") or not service.available(p):
        return Response(status=status.HTTP_404_NOT_FOUND)
    if (p.audience == "members" and not request.user.is_authenticated) or not service.can_see(request.user, p):  # the page is there but not for this person (members only, or guests only): the page "Content niet beschikbaar" instead of a 404
        return Response({"forbidden": True}, status=status.HTTP_403_FORBIDDEN)
    return Response({"key": p.key, "kind": p.kind, "canonical": p.path, "title": p.title})


@api_view(["GET"])
@authentication_classes([])  # public: a stale token in the browser must not break it (the maintenance page needs it to find the login page)
@permission_classes([AllowAny])
def aliases(request):
    """Public: the addresses of the standard pages in every language. {aliases: {address: canonical address}, pages: {key: {canonical, urls: {lang: address}}}}; only pages that are on."""
    out, pages = {}, {}
    if modules.enabled("pages"):
        for p in Page.objects.filter(scope="public", kind__in=("content", "system", "link", "menu")):
            if not p.slugs or not service.available(p) or p.key in ("notfound", "forbidden"):  # the error pages answer with a 404/403: their address never changes with the language (that made the screen flicker)
                continue
            urls = {l: p.path_in(l) for l in service.lang_codes()}
            pages[p.key] = {"canonical": p.path, "urls": urls}
            for a in p.all_paths()[1:]:
                out[a] = p.path
    return Response({"aliases": out, "pages": pages})


@api_view(["GET", "POST"])
@permission_classes([has_level_for("pages", {"GET": "use", "POST": "manage"}), module_required("pages")])
def pages(request):
    service.ensure_defaults()
    if request.method == "POST":
        d = request.data
        kind = d.get("kind")
        if kind not in ("content", "link", "menu"):
            return bad("Kies een eigen pagina, een link of een menu-item.")
        title = _titles(d.get("title"))
        if not title:
            return bad("Geef de pagina een naam.")
        if (w := find_forbidden(" ".join(title.values()))):
            return bad(f"Bevat niet toegestane woorden: {', '.join(w)}.")
        key = str(d.get("key") or "").strip().lower() or re.sub(r"[^a-z0-9]+", "-", next(iter(title.values())).lower()).strip("-")[:58]
        scope = "private" if d.get("scope") == "private" else "public"
        if not KEY_RE.fullmatch(key) or key in RESERVED or (scope == "private" and key in PRIVATE_RESERVED):
            return bad("Het adres mag alleen a-z, 0-9 en - bevatten (minimaal 2 tekens).")
        base, n = key, 2
        while Page.objects.filter(key=key).exists():
            key, n = f"{base}-{n}", n + 1
        url = ""
        if kind == "link":
            url = str(d.get("url") or "").strip()
            if not service.URL_RE.match(url):
                return bad("Geef een geldige link (https://… of /pad).")
        last = Page.objects.order_by("-order").first()
        p = Page.objects.create(key=key, kind=kind, title=title, url=url, scope=scope, audience="members" if scope == "private" else "all", in_menu=bool(d.get("in_menu", True)), order=(last.order + 1) if last else 0)
        service.fill_slugs(p)
        if "rights" in d:  # the rights can be set when the page is made (the same lists as in the settings of the page)
            from apps.accounts import rights as _rights_mod

            p.access = _rights_mod.to_page_access(_rights_mod.rules_of_entries(d["rights"]))
        p.save()
        logger.info("Page '%s' created by %s", key, request.user.email)
        return Response(_out(p), status=status.HTTP_201_CREATED)
    scope = "private" if request.query_params.get("scope") == "private" else "public"
    from apps.integrations import ai

    from . import standard

    std = standard._standard_texts()
    rows = [{**_out(p), "resettable": standard.has_default(p.key), "modified": standard.modified(p, std)} for p in Page.objects.filter(scope=scope)]  # a standard page that was changed can go back to its first setup
    return Response({"pages": rows, "can_manage": level(request.user, "pages") >= 3, "ai": ai.available()})


@api_view(["POST"])
@permission_classes([has_level_for("pages", {"POST": "edit"}), module_required("pages")])
def translate(request):
    """The name of a menu item or page in EVERY language of the system (also the ones that are off), translated by Claude from the default language."""
    import json

    from apps.core import themeimport
    from apps.core.models import Language
    from apps.integrations import ai

    default = Language.objects.filter(is_default=True).values_list("code", flat=True).first() or "nl"
    if request.data.get("list"):  # every language of the system (also the ones that are off), so the screen can translate them one by one with a progress bar
        return Response({"default": default, "languages": [{"code": l.code, "name": l.name} for l in Language.objects.all() if l.code != default]})
    text = str(request.data.get("text") or "").strip()[:80]
    if not text:
        return bad("Vul eerst de naam in.")
    if not ai.available():
        return bad("Claude is niet gekoppeld. Vul de namen zelf in of koppel Claude bij Admin → API keys.")
    codes = request.data.get("codes")  # only these languages (default: all of them)
    todo = [(l.code, l.name) for l in Language.objects.all() if l.code != default and (not isinstance(codes, list) or l.code in codes)]
    system = ("You translate the short name of a website menu item (one or two words). Keep it short, natural and neutral. "
              "Answer with ONE JSON object only, no text around it: {\"titles\": {code: translation}} with an entry for every requested language code.")
    prompt = json.dumps({"text": text, "source_language": default, "languages": [{"code": c, "name": n} for c, n in todo]}, ensure_ascii=False)
    try:
        out = themeimport._parse_json(ai.claude(system, prompt, max_tokens=1500, timeout=60), need=("titles",))
    except (ValueError, KeyError) as e:
        return bad(f"Vertalen mislukt: {e}")
    got = out.get("titles") or {}
    titles = {default: text, **{c: str(got.get(c) or "").strip()[:80] for c, _n in todo if str(got.get(c) or "").strip()}}
    return Response({"titles": titles})


def _titles(raw):
    if not isinstance(raw, dict):
        return {}
    return {str(k)[:5]: str(v).strip()[:80] for k, v in raw.items() if re.fullmatch(r"[a-z]{2,5}", str(k)) and str(v).strip()}


@api_view(["PATCH", "DELETE"])
@permission_classes([has_level_for("pages", {"PATCH": "edit", "DELETE": "manage"}), module_required("pages")])
def page(request, pk):
    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    if not service.can_do(request.user, p, "delete" if request.method == "DELETE" else "edit"):
        return bad("Je hebt geen rechten voor deze pagina.", status.HTTP_403_FORBIDDEN)
    if request.method == "DELETE":
        if p.kind == "system":
            return bad("Een systeempagina kun je niet verwijderen. Zet hem uit.")
        p.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    d = request.data
    if "enabled" in d:
        if p.key in service.ALWAYS_ON and not d["enabled"]:
            return bad("De homepage kan niet worden uitgezet.")
        p.enabled = bool(d["enabled"])
    for f in ("in_menu", "new_tab"):
        if f in d:
            setattr(p, f, bool(d[f]))
    if "audience" in d:
        if d["audience"] not in ("all", "members", "guests"):
            return bad("Ongeldige doelgroep.")
        p.audience = d["audience"]
    if "title" in d:
        title = _titles(d["title"])
        if not title:
            return bad("Geef de pagina een naam.")
        if (w := find_forbidden(" ".join(title.values()))):
            return bad(f"Bevat niet toegestane woorden: {', '.join(w)}.")
        p.title = title
    if "url" in d and p.kind == "link":
        url = str(d["url"]).strip()
        if not service.URL_RE.match(url):
            return bad("Geef een geldige link (https://… of /pad).")
        p.url = url
    if "background" in d:
        from . import pagebg

        newbg, err = pagebg.clean(d["background"])
        if err:
            return bad(err)
        p.background = newbg
    if "slugs" in d or "title" in d:
        if isinstance(d.get("slugs"), dict) or not p.slugs:
            err = service.fill_slugs(p, d.get("slugs") if isinstance(d.get("slugs"), dict) else None)
            if err:
                return bad(err)
    if "rights" in d or "access" in d:
        from apps.accounts import rights as _rights_mod

        if not (request.user.is_staff or level(request.user, "pages") >= 3):
            return bad("Alleen wie de pagina's beheert mag de rechten van een pagina wijzigen.", status.HTTP_403_FORBIDDEN)
        p.access = _rights_mod.to_page_access(_rights_mod.rules_of_entries(d["rights"])) if "rights" in d else _clean_access(d["access"], p)
    if "setup" in d:  # the setup of this page: its own theme, header and footer on or off (empty = follow the theme in use)
        from . import pagetemplates

        p.setup, err = pagetemplates.clean_setup(d["setup"])
        if err:
            return bad(err)
    if "topblock" in d:
        from . import topblock

        p.topblock, err = topblock.clean(d["topblock"])
        if err:
            return bad(err)
    if "cta" in d:
        p.cta = bool(d["cta"])
    if "icon" in d:
        p.icon = re.sub(r"[^a-z0-9-]", "", str(d["icon"] or "").lower())[:24]
    if "label_link" in d:
        p.label_link = bool(d["label_link"])
    if isinstance(d.get("devices"), dict):
        p.devices = {k: bool(d["devices"].get(k, True)) for k in service.DEVICES}
    if "parent" in d:
        par = Page.objects.filter(pk=d["parent"]).first() if d["parent"] else None
        if par and (par.pk == p.pk or par.parent_id):
            return bad("Een menu-item kan maximaal één niveau diep.")
        if par and p.children.exists():
            return bad("Een item met subitems kan niet zelf onder een ander item komen.")
        p.parent = par
    p.save()
    return Response(_out(p))


@api_view(["PUT"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def menu_order(request):
    """Save the whole menu structure at once: items = [{id, parent, order}] (two levels)."""
    items = request.data.get("items")
    if not isinstance(items, list):
        return bad("Ongeldige volgorde.")
    ids = {p.id for p in Page.objects.all()}
    parents = {}
    for i in items:
        if not isinstance(i, dict) or i.get("id") not in ids:
            return bad("Ongeldig menu-item.")
        parents[i["id"]] = i.get("parent") or None
    for pid, par in parents.items():
        if par and (par not in ids or parents.get(par)):
            return bad("Een menu-item kan maximaal één niveau diep.")
    for n, i in enumerate(items):
        Page.objects.filter(pk=i["id"]).update(parent_id=parents[i["id"]], order=n)
    return Response({"pages": [_out(p) for p in Page.objects.all()]})


@api_view(["GET", "PUT"])
@permission_classes([AllowAny])
def menu_settings(request):
    """The look of the header menu: GET for everyone (the site needs it), PUT for those who manage the pages."""
    from .models import MenuSettings

    if request.method == "PUT":
        if not request.user.is_authenticated or level(request.user, "pages") < 3 or not modules.enabled("pages"):
            return Response({"detail": "Je hebt hier geen rechten voor."}, status=status.HTTP_403_FORBIDDEN)
        MenuSettings.objects.update_or_create(pk=1, defaults={"data": service.clean_menu_settings(request.data)})
    return Response(service.menu_settings())


@api_view(["GET"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def export_page(request, pk):
    """The page with its blocks, linked content and pictures as a zip (a copy is also kept in site/pages/<key>.zip)."""
    from django.http import HttpResponse

    from . import portable

    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    try:
        data = portable.as_zip(p)
    except portable.PortableError as e:
        return bad(str(e))
    r = HttpResponse(data, content_type="application/zip")
    r["Content-Disposition"] = f'attachment; filename="page-{p.key}.zip"'
    return r


@api_view(["POST"])
@permission_classes([has_level("pages", "manage"), module_required("pages")])
@parser_classes([MultiPartParser, FormParser])
def import_page(request):
    """A page (or several, selected_pages.zip) from a zip that was made with the export. inspect=1: only say what is in it (and which pages exist already).
    mode: copy | replace | skip for pages that exist already; menus=1: also place them in the menu as the package says."""
    from . import portable

    f = request.FILES.get("file")
    if not f or not f.name.lower().endswith(".zip"):
        return bad("Kies een zipbestand met een pagina.")
    try:
        if str(request.data.get("inspect") or "") in ("1", "true"):
            return Response(portable.inspect(f.read()))
        out = portable.import_any(f.read(), request.user, request.data.get("scope"), str(request.data.get("mode") or "copy"), str(request.data.get("menus") or "") in ("1", "true"))
    except portable.PortableError as e:
        return bad(str(e))
    logger.info("Pages imported by %s (%s replaced, %s skipped)", request.user.email, len(out["replaced"]), len(out["skipped"]))
    return Response({"page": _out(out["page"]) if out["page"] else None, "notes": out["notes"], "warnings": out["warnings"], "media": out["media"], "blocks": out["blocks"], "pages": out["pages"],
                     "replaced": out["replaced"], "skipped": out["skipped"], "menu_items": out["menu_items"]}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def export_pages(request):
    """A package (zip) for every selected page, written to site/pages/<key>.zip: {"ids": [...]}."""
    from . import portable

    ids = [int(i) for i in (request.data.get("ids") or []) if str(i).isdigit()][:200]
    pages = list(Page.objects.filter(pk__in=ids, kind="content"))
    if not pages:
        return bad("Kies eerst één of meer eigen pagina's.")
    done, failed, bundle = portable.export_many(pages, bool(request.data.get("bundle")), bool(request.data.get("menus")))
    return Response({"folder": str(portable.pages_dir()), "files": [{"key": k, "file": f} for k, f in done.items()], "failed": failed, "bundle": bundle})



@api_view(["POST"])
@permission_classes([has_level("edit_mode", "edit"), module_required("edit_mode")])
def improve_page(request, key):
    """AI in the editor (derived from the page creator): improve the page itself (layout and look), suggest pictures and videos, search stock, apply (with the way back for undo).
    action: check | suggest | apply | stock | use (| texts: the older proposal for the words)."""
    from apps.integrations import ai

    from . import ai_improve, ai_texts

    d = request.data
    act = str(d.get("action") or "suggest")
    try:
        if act == "check":
            return Response({"ai": ai.available()})
        if act == "stock":
            return Response({"items": ai_improve.stock(str(d.get("query") or "")[:80], "video" if d.get("kind") == "video" else "image")})
        if act == "start":
            return Response(ai_improve.start(key, d.get("instruction"), request.user))
        if act == "status":
            return Response(ai_improve.status(str(d.get("job") or "")))
        if act == "apply":
            return Response(ai_improve.apply(key, d.get("ops")))
        if act == "use":
            return Response(ai_improve.use_stock(key, d.get("id"), d.get("item") if isinstance(d.get("item"), dict) else {}, request.user))
        if not ai.available():
            return bad("Claude is niet gekoppeld. Koppel Claude bij Admin → API keys.")
        if act == "texts":
            p = Page.objects.filter(key=key).first()
            if not p:
                return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
            return Response(ai_texts.improve(p, d.get("instruction")))
        return Response(ai_improve.suggest(key, d.get("instruction")))
    except (ai_improve.ImproveError, ai_texts.AiTextError, ValueError) as e:
        return bad(str(e))


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def translate_page(request, pk):
    """Claude makes or updates all texts of this page and its SEO in every language: {"list": true} gives the languages, {"lang": "de"} does one language."""
    from apps.integrations import ai

    from . import ai_texts

    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    if request.data.get("list"):
        default, langs = ai_texts.languages()
        src = ai_texts.source_blocks(p)[0]
        langs = [l for l in [{"code": default, "name": default}, *langs] if l["code"] != src] + [{"code": src, "name": src}]  # the source language only gets its SEO (its texts are the source)
        return Response({"default": default, "languages": langs, "texts": len(ai_texts.source_blocks(p)[1]), "source": ai_texts.source_blocks(p)[0], "ai": ai.available()})
    if not ai.available():
        return bad("Claude is niet gekoppeld. Koppel Claude bij Admin → API keys.")
    code = str(request.data.get("lang") or "")
    seo_ok = modules.enabled("seo") and level(request.user, "seo") >= 2
    try:
        return Response(ai_texts.run(p, code, seo=seo_ok))
    except ai_texts.AiTextError as e:
        return bad(str(e))


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def page_setup(request, key):
    """Public: how a page is built: with a header and a footer or not, and its own theme (css limited to the page). What the page does not set follows the theme in use."""
    from apps.core import theme, themepacks
    from apps.core.models import SiteSettings
    from apps.core.views import _theme_payload

    p = Page.objects.filter(key=key).first()
    setup = (p.setup if p else None) or {}
    active = theme.merged(SiteSettings.load().theme if modules.enabled("theme") else {})
    chosen = themepacks.manifest_of(setup.get("theme") or "") if setup.get("theme") else None
    values = theme.merged(chosen["values"]) if chosen else active
    out = {"topblock": (p.topblock if p and (p.topblock or {}).get("on") else {}), "header": (setup.get("header") or values.get("page_header") or "show") != "hide", "footer": (setup.get("footer") or values.get("page_footer") or "show") != "hide", "theme": None, "css": "", "fonts_url": "", "header_space": int(setup.get("header_space") or 0), "footer_space": int(setup.get("footer_space") or 0), "content": setup.get("content") or {}}  # (the content block: tab Design; the space above the header and below the footer, pixels)
    if chosen and modules.enabled("theme"):
        payload = _theme_payload(values)
        css = payload["css"].replace('html:root,html:root[data-theme="light"]', ".page-scope").replace('html:root[data-theme="dark"]', 'html[data-theme="dark"] .page-scope').replace("html:root", ".page-scope")
        out.update({"theme": setup["theme"], "css": css, "fonts_url": payload.get("fonts_url") or ""})
    return Response(out)


@api_view(["POST"])
@permission_classes([has_level("pages", "manage"), module_required("pages")])
def reset_page(request, pk):
    """A standard page goes back to its first setup: its name, menu place, rights, background, blocks and texts are what the system made."""
    from . import standard

    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    if not standard.has_default(p.key):
        return bad("Deze pagina heeft geen standaard om naar terug te gaan.")
    standard.reset(p)
    logger.info("Page '%s' reset to its standard by %s", p.key, request.user.email)
    return Response({**_out(p), "resettable": True, "modified": False})


@api_view(["GET"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def sample_layouts(request):
    """The example layouts that a new page can start with."""
    from . import samples

    return Response({"samples": samples.listing()})


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def apply_sample(request, pk):
    """Gives a page the blocks of an example layout, in the style of the theme. Only a page without blocks yet."""
    from . import defaults, samples
    from .models import PageLayout

    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    if not service.can_do(request.user, p, "edit"):
        return bad("Je hebt geen rechten voor deze pagina.", status.HTTP_403_FORBIDDEN)
    name = request.data.get("sample")
    if name not in samples.SAMPLES:
        return bad("Onbekende indeling.")
    old = PageLayout.objects.filter(key=p.key).first()
    if old and (old.data or {}).get("rows"):
        return bad("Deze pagina heeft al blokken.")
    return Response(samples.build(p.key, name, defaults._theme()))


# ---- design templates and passing the settings of a page on to other pages ----
def _targets(request, ids):
    """The pages (own pages and standard pages of the website) that this person may edit."""
    if not isinstance(ids, list):
        return [], "Kies de pagina's."
    pages = [p for p in Page.objects.filter(pk__in=[i for i in ids if isinstance(i, int)], scope="public", kind__in=("content", "system")) if service.can_do(request.user, p, "edit")]
    return pages, "" if pages else "Kies de pagina's."


def _tpl_out(t):
    return {"id": t.id, "name": t.name, "has_background": bool((t.data or {}).get("background")), "theme": ((t.data or {}).get("setup") or {}).get("theme", ""), "created_at": t.created_at}


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def apply_settings(request, pk):
    """The page settings (setup and background) of this page to the chosen pages. `settings` = what is on the screen now (not saved yet), else what the page has."""
    from . import pagetemplates

    p = Page.objects.filter(pk=pk).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    data, err = pagetemplates.clean(request.data["settings"]) if isinstance(request.data.get("settings"), dict) else (pagetemplates.snapshot(p), "")
    if err:
        return bad(err)
    pages, err = _targets(request, request.data.get("pages"))
    if err:
        return bad(err)
    pagetemplates.apply(data, pages)
    return Response({"count": len(pages)})


@api_view(["GET", "POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def templates(request):
    """GET: the saved templates. POST {name, page, settings?}: save the design of a page as a template (name = the page name when empty)."""
    from . import pagetemplates
    from .models import PageTemplate

    if request.method == "GET":
        return Response([_tpl_out(t) for t in PageTemplate.objects.all()])
    p = Page.objects.filter(pk=request.data.get("page")).first()
    if not p:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    data, err = pagetemplates.clean(request.data["settings"]) if isinstance(request.data.get("settings"), dict) else (pagetemplates.snapshot(p), "")
    if err:
        return bad(err)
    name = str(request.data.get("name") or "").strip()[:120] or next((v for v in (p.title or {}).values() if v), p.key)
    return Response(_tpl_out(PageTemplate.objects.create(name=name, data=data)), status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def template(request, pk):
    from .models import PageTemplate

    t = PageTemplate.objects.filter(pk=pk).first()
    if not t:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    if request.method == "DELETE":
        t.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    name = str(request.data.get("name") or "").strip()[:120]
    if not name:
        return bad("Geef de template een naam.")
    t.name = name
    t.save(update_fields=["name"])
    return Response(_tpl_out(t))


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def template_apply(request, pk):
    from . import pagetemplates
    from .models import PageTemplate

    t = PageTemplate.objects.filter(pk=pk).first()
    if not t:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    data, err = pagetemplates.clean(t.data)  # pictures that are gone from the media library are dropped
    if err:
        data = {"setup": (t.data or {}).get("setup") or {}, "background": {}}
    pages, err = _targets(request, request.data.get("pages"))
    if err:
        return bad(err)
    pagetemplates.apply(data, pages)
    return Response({"count": len(pages), "pages": [{"id": x.id, "setup": x.setup or {}, "background": _bg(x), "topblock": x.topblock or {}} for x in pages]})


@api_view(["GET"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def template_export(request, pk):
    from django.http import JsonResponse

    from . import pagetemplates
    from .models import PageTemplate

    t = PageTemplate.objects.filter(pk=pk).first()
    if not t:
        return bad("Niet gevonden.", status.HTTP_404_NOT_FOUND)
    r = JsonResponse(pagetemplates.export(t), json_dumps_params={"indent": 2})
    r["Content-Disposition"] = f'attachment; filename="page-template-{re.sub(r"[^a-z0-9]+", "-", t.name.lower()).strip("-") or t.id}.json"'
    return r


@api_view(["POST"])
@permission_classes([has_level("pages", "edit"), module_required("pages")])
def template_import(request):
    """A template from json (what the export made)."""
    from . import pagetemplates
    from .models import PageTemplate

    raw = request.data
    if not isinstance(raw, dict) or raw.get("format") != pagetemplates.FORMAT:
        return bad("Dit is geen pagina-template (json van easy2edit).")
    data, err = pagetemplates.clean(raw)
    if err:
        return bad(err)
    name = str(raw.get("name") or "").strip()[:120] or "Template"
    return Response(_tpl_out(PageTemplate.objects.create(name=name, data=data)), status=status.HTTP_201_CREATED)
