# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Standard installations: ready-made sets of modules, plugins and the community theme for a kind of business. Choosing one switches everything for you
(Super admin → Systeem resetten, or right after a reset). The website texts, users and other data are never touched: only what is on or off, and the theme."""
import logging

from . import modules

logger = logging.getLogger(__name__)

BASE = ["pages", "edit_mode", "media", "branding", "theme", "languages", "privacy_pages", "cookies", "communication", "registration", "notifications", "help"]

# the parts of the admin itself (system settings, licence, plugins, storage, back-ups, and with them the page Standaard installaties): never switched off by an installation
ALWAYS_ON = ["admin_setup", "system", "plugins", "storage", "backups", "templates", "integrations", "twofa", "communication"]  # two-step verification (OTP) must be possible in every installation, so its module and the communication module (the code goes by e-mail) never go off; "integrations" = the API links module: the links of the superadmin (AI, Stripe, mail, storage) must keep working in every installation

DEFAULT_PLUGINS = ["siteimport", "designer-service"]  # in every standard installation from the start: Website ontwerpen (design a website, import one) is how a new website gets its pages; a superadmin can still take it out of an installation

PRESETS = [
    {"key": "standaard-website", "name": "Standaard website", "icon": "globe", "theme": "normal", "plugins": ["documents"],
     "desc": "Alleen een website: pagina's en menu, media en systeemobjecten, FAQ en SEO, en documentbeheer. Zonder community, abonnementen, donaties of webshop. Met demo-gegevens heb je meteen een complete site.",
     "modules": BASE + ["seo", "faq", "sysobjects", "siteimport", "integrations"]},
    {"key": "webshop", "name": "Webwinkel", "icon": "cart", "theme": "webshop", "plugins": ["webshop", "orders", "finance"],
     "desc": "Producten verkopen met winkelwagen, bestellingen en online betalen. Klantaccounts, e-mailmeldingen en een FAQ.",
     "modules": BASE + ["seo", "faq", "integrations", "sysobjects"]},
    {"key": "bedrijfswebsite", "name": "Bedrijfswebsite", "icon": "building", "theme": "normal", "plugins": ["documents"],
     "desc": "Een gewone website voor je bedrijf: pagina's, menu, bewerkmodus, SEO, FAQ en contact. Zonder community of webshop.",
     "modules": ["pages", "edit_mode", "media", "branding", "theme", "languages", "seo", "faq", "privacy_pages", "cookies", "communication", "help", "sysobjects"]},
    {"key": "zakelijk-netwerk", "name": "Zakelijk netwerk", "icon": "handshake", "theme": "business", "plugins": ["community", "profile-themes", "agenda", "marketplace", "documents"],
     "desc": "Een besloten netwerk voor ondernemers: profielen, zoeken, berichten en chat, een agenda voor afspraken, een marktplaats voor diensten en documentbeheer.",
     "modules": BASE + ["seo", "faq", "roles", "sysobjects"]},
    {"key": "intranet", "name": "Intranet", "icon": "lock", "theme": "business", "plugins": ["community", "profile-themes", "documents", "agenda"], "closed": True,
     "exclude_modules": ["discover", "directconnect"],
     "desc": "Een volledig besloten intranet voor je organisatie: zonder inloggen is er niets te zien. Eén startpagina, een smoelenboek van collega's, een documentensysteem (DMS) en een agenda, met berichten en chat, een interne kennisbank (FAQ), rollen en rechten, meldingen en twee-staps verificatie.",
     "modules": ["pages", "edit_mode", "media", "branding", "theme", "languages", "communication", "notifications", "help", "faq", "roles", "twofa", "word_filter", "sysobjects", "stats", "integrations"]},
    {"key": "datingplatform", "name": "Datingplatform", "icon": "heart", "theme": "dating", "plugins": ["community", "profile-themes", "subscriptions", "agenda", "games", "age-gates"],
     "desc": "Leden vinden elkaar met zoeken en swipen, chatten en videobellen. Met leeftijdscontrole, abonnementen en een agenda voor dates en spelletjes.",
     "modules": BASE + ["faq", "age_gate", "word_filter", "twofa", "geo", "sysobjects"]},
    {"key": "sportclub", "name": "Sportclub of vereniging", "icon": "medal", "theme": "sporters", "plugins": ["community", "profile-themes", "subscriptions", "agenda", "games", "documents"],
     "desc": "Een club met ledenprofielen, trainingsmaatjes zoeken, chat, een clubagenda met evenementen, lidmaatschappen en donaties.",
     "modules": BASE + ["seo", "faq", "sysobjects"]},
    {"key": "stichting", "name": "Stichting of goed doel", "icon": "ribbon", "theme": "normal", "plugins": ["subscriptions", "agenda", "documents"],
     "desc": "Donaties en vrienden-abonnementen, een agenda met evenementen op de website, nieuws, FAQ en meldingen aan leden.",
     "modules": BASE + ["seo", "faq", "integrations", "sysobjects"]},
    {"key": "marktplaats", "name": "Marktplaats", "icon": "tag", "theme": "webshop", "plugins": ["community", "profile-themes", "marketplace", "agenda", "orders"],
     "desc": "Leden zetten producten en diensten te koop, bieden of boeken een afspraak. Met berichten, zoeken en een agenda.",
     "modules": BASE + ["seo", "faq", "integrations", "sysobjects"]},
    {"key": "spelletjessite", "name": "Spelletjessite", "icon": "gamepad", "theme": "normal", "plugins": ["community", "profile-themes", "subscriptions", "games"],
     "desc": "Een community rond spelletjes: speel alleen of samen, met profielen, chat, ranglijsten en een abonnement voor extra spellen.",
     "modules": BASE + ["faq", "sysobjects"]},
    # for testing: everything is on (all modules and all plugins) and every part makes its demo data; the demo data is made from what the installation uses (apps/core/demo.py parts_for)
    {"key": "easy2edit-max", "name": "easy2edit max", "icon": "layers", "theme": "normal",
     "plugins": ["community", "profile-themes", "subscriptions", "agenda", "marketplace", "documents", "webshop", "orders", "finance", "games", "age-gates", "showcase", "statistics", "seo", "faq", "siteimport"],
     "desc": "Alles staat aan: alle modules en alle plugins, met demo-gegevens overal. Bedoeld om easy2edit te testen, niet voor een echte website.",
     "modules": [m["key"] for m in modules.MODULES]},
]
# (the parts that are plugins - Community, Abonnementen, Orders, Webshop, Financieel - are in the plugin list of an installation; plugins_for adds what they need, and _wanted_modules the modules that belong to them)
for _p in PRESETS:  # a part that became a plugin (SEO, FAQ, Statistieken, Site importeren, Leeftijd/land/gokken) is named in the modules above: it goes to the plugin list, where the screens show it
    _own = {m["key"]: m["plugin"] for m in modules.MODULES if m.get("plugin")}
    _p["plugins"] = list(dict.fromkeys([*_p.get("plugins", []), *[_own[k] for k in _p["modules"] if k in _own], *DEFAULT_PLUGINS]))
    _p["modules"] = [k for k in _p["modules"] if k not in _own]
for _p in PRESETS:  # what the entity of the site is called in this installation (module Entiteit): organisatie, bedrijf, vereniging, club or vrij (a free name); a superadmin changes it per installation
    _p.setdefault("entity_kind", "bedrijf")
BY_KEY = {p["key"]: p for p in PRESETS}
DEMO_PARTS = {"media": "Voorbeeldplaatjes", "heroes": "Hero-achtergronden", "users": "Gebruikers met profiel", "plans": "Abonnementen", "money": "Donatie-acties met giften", "faq": "FAQ-vragen", "pages": "Pagina's",
              "views": "Media-systeemobjecten"}
DEMO_DEFAULT = {"media": 16, "heroes": 6, "users": 8}


def edits(key):
    """What the superadmin changed in this standard installation (Super admin → Standaard installaties → Inhoud bekijken): {modules, plugins, pages: {add, remove}, demo: {drop, media, heroes, users}}."""
    return dict(((_data().get("preset_edits") or {}).get(key)) or {})


def get(key):
    """The standard installation as it is now: the built-in definition with the superadmin's changes (modules and plugins added or removed)."""
    base = BY_KEY.get(key)
    if not base:
        return None
    e = edits(key)
    out = dict(base)
    for field in ("modules", "plugins"):
        d = e.get(field) or {}
        out[field] = [x for x in [*base[field], *(d.get("add") or [])] if x not in (d.get("remove") or [])]
        out[field] = list(dict.fromkeys(out[field]))
    return out


def setup_of(key):
    """The set-up options of an installation (tab Setup): {users, entity}: whether Users and the Entiteit are shown on the dashboard (left menu and tile). Both are on unless the superadmin switched them off."""
    d = edits(key).get("setup") or {}
    return {"users": not d.get("users_off"), "entity": not d.get("entity_off")}


ACCESS_STEPS = ("roles", "groups", "grants", "enable_modules", "people")
ACCESS_DEFAULT = {"roles": True, "groups": True, "grants": True, "enable_modules": False, "people": True}


def access_of(key):
    """Roles, user groups with their rights and demo users of an installation (tab Gebruikers en rechten): {auto, steps}. auto: they are made when the installation is set up (default: yes; the superadmin can switch it off, and the question before an installation is set up can switch it off for that run);
    steps: which steps that follows (roles, groups, module access, switching on the modules that are needed, demo users), see apps/accounts/setups.py."""
    d = edits(key).get("access") or {}
    return {"auto": not d.get("auto_off"), "steps": {k: bool((d.get("steps") or {}).get(k, ACCESS_DEFAULT[k])) for k in ACCESS_STEPS}}


def access_summary(key):
    """What the set-up of this installation holds (for the tab): the groups with their roles and number of modules, the roles and the number of demo users. Never raises."""
    try:
        from apps.accounts import setups

        if key not in setups.GROUPS:
            return None
        d = setups.describe(key)
        return {"groups": [{"name": g["name"], "desc": g["desc"], "roles": g["roles"], "modules": len(g["modules"]), "people": len(g["people"])} for g in d["groups"]], "roles": [r["name"] for r in d["roles"]], "people": d["people"], "applied": d["applied"]}
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: the set-up of users and rights could not be read", key)
        return None


def access_brief(key):
    """For the list of installations and the question before an installation is set: is there a set of roles, groups and demo users, is it on by default, and how big is it."""
    try:
        from apps.accounts import setups

        if key not in setups.GROUPS:
            return {"available": False, "auto": False}
        g = setups.GROUPS[key]
        return {"available": True, "auto": access_of(key)["auto"], "groups": len(g), "roles": len({r for x in g for r in x["roles"]}), "people": sum(len(x["people"]) for x in g)}
    except Exception:  # noqa: BLE001
        return {"available": False, "auto": False}


def setup_flags():
    """The set-up options of the active installation (everything on when none is set)."""
    k = active()
    return setup_of(k) if k else {"users": True, "entity": True}


def demo_config(key):
    """The demo data of an installation: the parts that are left out and the numbers (pictures, backgrounds, users)."""
    d = dict(edits(key).get("demo") or {})
    return {"drop": [x for x in d.get("drop", []) if x in DEMO_PARTS or str(x).startswith("plugin:")], **{k: int(d.get(k, v)) for k, v in DEMO_DEFAULT.items()}}


def custom_page_keys(keys=None):
    """The keys of the custom pages (own pages, kind content, made by a person or an import): they are never part of a standard installation."""
    from apps.pages.models import Page

    qs = Page.objects.filter(kind="content")
    if keys is not None:
        qs = qs.filter(key__in=list(keys))
    return set(qs.exclude(source__startswith="preset:").values_list("key", flat=True))


def page_edits(key):
    d = edits(key).get("pages") or {}
    add = list(d.get("add") or [])
    gone = custom_page_keys(add) if add else set()  # a custom page of the website is not put in an installation
    return {"add": [k for k in add if k not in gone], "remove": list(d.get("remove") or [])}


def edit_options(key):
    """Everything the editor offers, with what is chosen now (and what the built-in definition has): modules, installed plugins, existing pages, demo parts."""
    from apps.plugins.models import Plugin
    from apps.pages.models import Page

    base, cur = BY_KEY[key], get(key)
    want = _wanted_modules(cur)
    core = {m["key"] for m in modules.MODULES if m.get("core")} | set(ALWAYS_ON)
    chosen = set(cur["modules"])
    needs = {}
    for m in modules.MODULES:
        if m["key"] in want:
            for r in m.get("requires", []):
                needs.setdefault(r, []).append(m["label"])
    mods = [{"key": m["key"], "label": m["label"], "group": m.get("group", ""), "desc": m.get("desc", ""), "on": m["key"] in chosen, "auto": m["key"] in want and m["key"] not in chosen, "base": m["key"] in base["modules"],
             "needed_by": needs.get(m["key"], []), "always": m["key"] in core} for m in modules.MODULES if m["key"] not in core and not m.get("hidden")]
    plugs_on = set(cur["plugins"])
    plugs = [{"name": p.name, "title": p.title or p.name, "enabled": p.enabled, "on": p.name in plugs_on, "base": p.name in base["plugins"], "requires": (p.manifest or {}).get("requires") or []} for p in Plugin.objects.order_by("name")]
    contents = _contents(cur) or {}
    in_now = {x["key"] for x in contents.get("pages", [])}
    pe = page_edits(key)
    custom = custom_page_keys()
    pages = [{"key": pg.key, "title": (pg.title or {}).get("nl") or (pg.title or {}).get("en") or pg.key, "on": pg.key in in_now, "kind": pg.kind, "module": pg.module or ""}
             for pg in Page.objects.filter(scope="public", kind__in=("system", "content")).exclude(source="demo").order_by("order", "id") if pg.key not in custom]  # (not the custom pages: own pages and imported pages are no part of an installation)
    dc = demo_config(key)
    parts = _demo_parts(key, ignore_drop=True)
    titles = {p.name: p.title or p.name for p in Plugin.objects.all()}
    from . import entity

    ent = entity.kind_setting() if active() == key else {"kind": (edits(key).get("entity") or {}).get("kind") or base.get("entity_kind", entity.DEFAULT_KIND), "name": (edits(key).get("entity") or {}).get("name", "")}
    ent_out = {"kind": ent["kind"], "name": ent["name"], "default": base.get("entity_kind", entity.DEFAULT_KIND), "kinds": [{"key": k, "label": lb} for k, lb in entity.KINDS]}
    return {"key": key, "name": base["name"], "setup": setup_of(key), "access": {**access_of(key), "summary": access_summary(key)}, "entity": ent_out, "modules": mods, "plugins": plugs, "pages": pages, "page_edits": pe, "edited": bool(edits(key)),
            "demo": {"parts": [{"key": x, "label": DEMO_PARTS.get(x) or ("Demo van " + titles.get(x[7:], x[7:]) if x.startswith("plugin:") else x), "on": x not in dc["drop"]} for x in parts], "media": dc["media"], "heroes": dc["heroes"], "users": dc["users"]}}


def save_edits(key, body):
    """Save the superadmin's choices as changes against the built-in definition. Everything added must exist: modules in the system, plugins installed (on or off), pages in the website."""
    from apps.plugins.models import Plugin
    from apps.pages.models import Page

    base = BY_KEY[key]
    out = {}
    if "modules" in body:
        want = [str(x) for x in (body["modules"] or [])]
        unknown = [x for x in want if x not in modules.BY_KEY]
        if unknown:
            raise ValueError(f"Deze module bestaat niet: {unknown[0]}.")
        out["modules"] = {"add": [x for x in want if x not in base["modules"]], "remove": [x for x in base["modules"] if x not in want]}
    if "plugins" in body:
        want = [str(x) for x in (body["plugins"] or [])]
        have = set(Plugin.objects.values_list("name", flat=True))
        missing = [x for x in want if x not in have]
        if missing:
            raise ValueError(f"De plugin \"{missing[0]}\" is niet geïnstalleerd: installeer hem eerst bij Admin → Plugins (hij hoeft niet aan te staan).")
        out["plugins"] = {"add": [x for x in want if x not in base["plugins"]], "remove": [x for x in base["plugins"] if x not in want]}
    pages_on = None
    if "pages_on" in body:
        have = set(Page.objects.filter(scope="public", kind__in=("system", "content")).exclude(source="demo").values_list("key", flat=True))
        pages_on = [str(x) for x in (body["pages_on"] or [])]
        missing = [x for x in pages_on if x not in have]
        if missing:
            raise ValueError(f"Deze pagina bestaat niet: {missing[0]}.")
    elif isinstance(body.get("pages"), dict):
        have = set(Page.objects.filter(scope="public", kind__in=("system", "content")).exclude(source="demo").values_list("key", flat=True))
        add, rem = [str(x) for x in body["pages"].get("add", [])], [str(x) for x in body["pages"].get("remove", [])]
        missing = [x for x in add + rem if x not in have]
        if missing:
            raise ValueError(f"Deze pagina bestaat niet: {missing[0]}.")
        out["pages"] = {"add": list(dict.fromkeys(add)), "remove": [x for x in dict.fromkeys(rem) if x not in add]}
    if isinstance(body.get("demo"), dict):
        d = body["demo"]
        drop = [str(x) for x in d.get("drop", []) if x in DEMO_PARTS or str(x).startswith("plugin:")]
        num = lambda k, hi: max(0, min(hi, int(d.get(k, DEMO_DEFAULT[k]) or 0)))  # noqa: E731
        out["demo"] = {"drop": drop, "media": num("media", 80), "heroes": num("heroes", 24), "users": num("users", 200)}
    if isinstance(body.get("setup"), dict):  # only what is switched OFF is kept (the default is on)
        st = body["setup"]
        out["setup"] = {**({"users_off": True} if st.get("users") is False else {}), **({"entity_off": True} if st.get("entity") is False else {})}
    if isinstance(body.get("access"), dict):  # only what differs from the default is kept
        ac = body["access"]
        steps = {k: bool((ac.get("steps") or {}).get(k, ACCESS_DEFAULT[k])) for k in ACCESS_STEPS}
        out["access"] = {**({"auto_off": True} if ac.get("auto") is False else {}), **({"steps": {k: v for k, v in steps.items() if v != ACCESS_DEFAULT[k]}} if any(v != ACCESS_DEFAULT[k] for k, v in steps.items()) else {})}
    if isinstance(body.get("entity"), dict):
        from . import entity

        kind, name = str(body["entity"].get("kind") or ""), str(body["entity"].get("name") or "").strip()[:entity.FREE_MAX]
        if kind not in entity.KIND_KEYS:
            raise ValueError("Kies een soort: organisatie, bedrijf, vereniging, club of een vrije naam.")
        if kind == entity.FREE and not name:
            raise ValueError("Geef de vrije naam een naam.")
        base_kind = base.get("entity_kind", entity.DEFAULT_KIND)
        out["entity"] = {} if kind == base_kind and kind != entity.FREE else {"kind": kind, **({"name": name} if kind == entity.FREE else {})}
    data = _data()
    allx = dict(data.get("preset_edits") or {})
    cur = dict(allx.get(key) or {})
    cur.update(out)
    if pages_on is not None:  # the pages follow the modules and plugins as they are after this save: what differs becomes an addition or a removal
        data["preset_edits"] = {**allx, key: cur}
        _save_data(data)
        mine = {pg.key for pg in _module_pages(get(key))}
        cur["pages"] = {"add": [k for k in pages_on if k not in mine], "remove": [k for k in mine if k not in pages_on]}
        data = _data()
        allx = dict(data.get("preset_edits") or {})
    allx[key] = {k: v for k, v in cur.items() if v and not (isinstance(v, dict) and not any(v.values()) and k != "demo")}
    data["preset_edits"] = allx
    _save_data(data)
    return edit_options(key)


def reset_edits(key):
    data = _data()
    allx = dict(data.get("preset_edits") or {})
    allx.pop(key, None)
    data["preset_edits"] = allx
    _save_data(data)
    return edit_options(key)


def _wanted_modules(preset):
    """The modules of the preset plus the ones they need (and the always-on core)."""
    want = {m["key"] for m in modules.MODULES if m.get("core")} | set(ALWAYS_ON) | set(preset["modules"])
    try:
        plugs = set(plugins_for(preset)) if (preset.get("plugins") or preset.get("modules")) else set()
    except Exception:  # noqa: BLE001 - database not ready
        plugs = set(preset.get("plugins") or [])
    want |= {m["key"] for m in modules.MODULES if m.get("plugin") in plugs}  # the modules that belong to the plugins of the installation (Community: profiles, matching, messages, chat ...)
    changed = True
    while changed:
        changed = False
        for m in modules.MODULES:
            if m["key"] in want:
                for r in m.get("requires", []):
                    if r not in want:
                        want.add(r)
                        changed = True
    return want - set(preset.get("exclude_modules") or [])  # parts of a plugin this installation does not use (an intranet has no matching or direct connection)


def ensure_system_links():
    """The links of the superadmin (the easy2edit AI, Stripe, mail and storage links) go with every standard installation: the module API keys is on and those links are switched on (when they have a key), so they work."""
    from apps.integrations.models import Integration

    from .models import ModuleState

    ModuleState.objects.update_or_create(key="integrations", defaults={"enabled": True})
    modules.invalidate()
    from . import syslinks

    n = syslinks.ensure_from_env()  # links that do not exist yet are made from the environment of the server (keys never are in git)
    for i in Integration.objects.filter(superadmin_only=True, enabled=False):
        cfg = i.config or {}
        if any(str(v).strip() for k, v in cfg.items() if k in ("api_key", "secret_key", "server_token", "access_key", "access_key_id", "secret_access_key", "token")):
            Integration.objects.filter(pk=i.pk).update(enabled=True)
            n += 1
    return n


def ensure_home_logo():
    """A clean site has the standard start page (the title and text "Onze website is in aanbouw", the logo is in the header): a start page that only holds the big logo of an older
    version is taken away. A start page that was designed (by hand or by an installation) stays. Returns True when something was removed."""
    from apps.pages.models import PageLayout

    lay = PageLayout.objects.filter(key="home").first()
    if not lay:
        return False
    data = lay.data or {}
    items = [i for r in data.get("rows", []) for c in r.get("cells", []) for i in c.get("items", [])]
    if data.get("auto") or (len(items) == 1 and items[0].get("type") == "image" and items[0].get("ref") == "home.hero"):
        lay.delete()
        return True
    return False


def _module_pages(p):
    """The pages that belong to an installation by its modules and plugins (before the superadmin's additions and removals)."""
    from apps.pages.models import Page

    want, plugs = _wanted_modules(p), plugins_for(p)
    out = []
    for pg in Page.objects.filter(scope="public", kind__in=("system", "content")).exclude(source="demo").order_by("order", "id"):
        mods = [m for m in (pg.module or "").split("|") if m]
        if mods and not any((m in want) if not m.startswith("plugin:") else (m[7:] in plugs) for m in mods):
            continue
        out.append(pg)
    return out


def _contents(p):
    """What an installation holds: its pages, modules and plugins (for the pop-up Inhoud en prijs)."""
    try:
        from apps.pages.models import Page
        from apps.plugins.models import Plugin

        want, plugs = _wanted_modules(p), plugins_for(p)
        titles = {x.name: x.title or x.name for x in Plugin.objects.all()}
        pages = []
        for pg in Page.objects.filter(scope="public", kind__in=("system", "content")).exclude(source="demo").order_by("order", "id"):
            mods = [m for m in (pg.module or "").split("|") if m]
            if mods and not any((m in want) if not m.startswith("plugin:") else (m[7:] in plugs) for m in mods):
                continue
            pages.append({"key": pg.key, "title": (pg.title or {}).get("nl") or (pg.title or {}).get("en") or pg.key, "url": pg.url or f"/p/{pg.key}"})
        pe = page_edits(p.get("key", "")) if p.get("key") else {"add": [], "remove": []}
        have = {x["key"] for x in pages}
        pages = [x for x in pages if x["key"] not in pe["remove"]]
        for pg in Page.objects.filter(scope="public", kind__in=("system", "content"), key__in=[k for k in pe["add"] if k not in have]).exclude(source="demo").order_by("order", "id"):
            pages.append({"key": pg.key, "title": (pg.title or {}).get("nl") or (pg.title or {}).get("en") or pg.key, "url": pg.url or f"/p/{pg.key}"})
        core = {m["key"] for m in modules.MODULES if m.get("core")}
        mods_out = [{"key": m["key"], "label": m["label"], "desc": m.get("desc", "")} for m in modules.MODULES if m["key"] in want and m["key"] not in core]
        return {"pages": pages, "modules": mods_out, "plugins": [{"name": n, "title": titles.get(n, n)} for n in plugs]}
    except Exception:  # noqa: BLE001
        logger.exception("contents of a preset")
        return None


def _price(p):
    """Price (per month, quarter, year) and the estimate for design and implementation of this installation."""
    try:
        from . import pricing

        return pricing.plan_of(_wanted_modules(p), plugins_for(p))
    except Exception:  # noqa: BLE001
        logger.exception("price of a preset")
        return None


def _demo_parts(key, ignore_drop=False):
    """What the demo data of this installation makes (see apps/core/demo.py)."""
    try:
        from . import demo

        return demo.parts_for(key, ignore_drop=ignore_drop)
    except Exception:  # noqa: BLE001
        return []


def listing():
    from apps.plugins.models import Plugin

    have = {p.name: p.title or p.name for p in Plugin.objects.all()}
    labels = {m["key"]: m["label"] for m in modules.MODULES}
    allowed = admin_allowed()
    act = active()
    dflt = set(default_keys())
    try:  # the system API (the Stripe account of the superadmin) belongs to every installation: setting an installation never touches it
        from apps.integrations import aiusage

        stripe_on = aiusage.pay_link() is not None
    except Exception:  # noqa: BLE001
        stripe_on = False
    out = []
    for base in PRESETS:
        p = get(base["key"])
        want = _wanted_modules(p)
        out.append({"system_api": {"stripe": stripe_on}, "access": access_brief(p["key"]), "ai": ai_config(p["key"]), "default": p["key"] in dflt, "edited": bool(edits(p["key"])), "demo_cfg": {k: v for k, v in demo_config(p["key"]).items() if k != "drop"}, "contents": _contents(p), "price": _price(p), "demo_parts": _demo_parts(p["key"]), "active": p["key"] == act, "saved_pages": sorted(saved_pages(p["key"])), "samples": _design_samples(p["key"]), "design_pages": _design_count(p["key"]), "theme_pack": _theme_pack(p["key"]), "widgets": __import__("apps.core.preset_design", fromlist=["widget_keys"]).widget_keys(p["key"]), "admin": p["key"] in allowed, "key": p["key"], "name": p["name"], "icon": p["icon"], "desc": p["desc"], "theme": p["theme"] if "profiles" in want else "normal",
                    "modules": [labels[k] for k in labels if k in want and k not in {m["key"] for m in modules.MODULES if m.get("core")} | set(ALWAYS_ON)],
                    "plugins": [{"name": n, "title": have.get(n, n), "installed": n in have} for n in p["plugins"]]})
    return out


def admin_allowed():
    """The keys of the standard installations that administrators (not only superadmins) may set; chosen by the superadmin."""
    from .models import SystemSettings

    data = SystemSettings.objects.filter(pk=1).values_list("data", flat=True).first() or {}
    return [k for k in (data.get("admin_presets") or []) if k in BY_KEY]


def set_admin_allowed(keys):
    from .models import SystemSettings

    obj, _ = SystemSettings.objects.get_or_create(pk=1)
    obj.data = {**(obj.data or {}), "admin_presets": [k for k in dict.fromkeys(keys) if k in BY_KEY]}
    obj.save()
    _save_data(dict(obj.data))  # (also writes installations.json on your own computer)
    return admin_allowed()


def ensure_plugin(name):
    """A plugin that the installation in use needs: installed from the library when it is not here yet, and switched on with the plugins it needs. Returns {"installed": [...], "enabled": [...]} (what was done)."""
    from apps.plugins import installer, runtime
    from apps.plugins.models import Plugin

    from . import modules as modules_mod

    done = {"installed": [], "enabled": [], "problem": ""}
    before = set(Plugin.objects.values_list("name", flat=True))
    if installer.needs_install(name):
        installer.install_from_library(name)
    p = Plugin.objects.filter(name=name).first()
    if not p:

        done["problem"] = f"De plugin {name} kon niet worden geïnstalleerd uit de bibliotheek: {installer.LAST_ERROR['text'] or 'onbekende reden'}."
        return done
    for need in runtime.requirement_chain(p)[1]:  # (needed plugins that are not installed yet)
        installer.install_from_library(need)
    for q in [p, *runtime.requirement_chain(p)[0]]:  # (and the ones whose folder is broken)
        if installer.needs_install(q.name):
            installer.install_from_library(q.name)
    done["installed"] = sorted(set(Plugin.objects.values_list("name", flat=True)) - before)
    todo, absent = runtime.requirement_chain(p)
    for q in [*todo, p]:
        if not q.enabled or q.error:
            Plugin.objects.filter(pk=q.pk).update(enabled=True, error="")
            done["enabled"].append(q.name)
    runtime.ensure_loaded(True)
    modules_mod.invalidate()
    import time

    for q in Plugin.objects.filter(name__in=[name, *[x.name for x in todo]]):  # what did not start: tried again (another process of the server may have found the folder half unpacked), else the reason
        for attempt in range(3):
            q.refresh_from_db()
            if not (q.error or not q.enabled):
                break
            Plugin.objects.filter(pk=q.pk).update(enabled=True, error="")
            q.refresh_from_db()
            err = runtime.load(q)
            if err:
                Plugin.objects.filter(pk=q.pk).update(enabled=False, error=err)
                time.sleep(1)
        q.refresh_from_db()
        if q.error or not q.enabled:
            done["problem"] = f"De plugin {q.title or q.name} kon niet worden gestart: {q.error or 'hij staat uit'}"
            break
    return done


def plugins_for(preset):
    """The plugins of a standard installation and the plugins those need (the webshop needs Orders and Payments): all of them must be on."""
    from apps.plugins.models import Plugin

    out, todo = [], list(preset.get("plugins") or [])
    todo += [m["plugin"] for m in modules.MODULES if m.get("plugin") and m["key"] in (preset.get("modules") or [])]  # (a set from the wizard that names a module that is a plugin now)
    while todo:
        n = todo.pop(0)
        if n in out:
            continue
        out.append(n)
        row = Plugin.objects.filter(name=n).first()
        todo += [r for r in ((row.manifest or {}).get("requires") or []) if r not in out] if row else []
    return out


def _data():
    from .models import SystemSettings

    return dict(SystemSettings.objects.filter(pk=1).values_list("data", flat=True).first() or {})


def _save_data(data):
    from .models import SystemSettings

    obj, _ = SystemSettings.objects.get_or_create(pk=1)
    obj.data = data
    obj.save()
    try:  # on your own computer the basis of the standard installations (installations.json) follows every change, so it goes into git
        from . import installations_config

        installations_config.sync_file()
    except Exception:  # noqa: BLE001 - never stop a save for this
        logger.exception("installations.json could not be updated")


def default_keys():
    """The standard installations that are offered when nothing is installed yet (several can be ticked; the first one until the superadmin chooses)."""
    d = _data()
    keys = [k for k in dict.fromkeys(d.get("default_presets") or ([d["default_preset"]] if d.get("default_preset") else [])) if k in BY_KEY]
    return keys or [PRESETS[0]["key"]]


AI_DEFAULT = {"on": True, "credit_required": True, "topup_min": 5, "topup_max": 100, "topup_step": 5}


def ai_config(key):
    """The AI of a standard installation: whether the AI is part of it, whether users must buy credit, and the smallest and the biggest amount of a top-up. {configured: False} until the superadmin saved it."""
    saved = (_data().get("preset_ai") or {}).get(key)
    return {**AI_DEFAULT, **(saved or {}), "configured": bool(saved)}


def set_ai(key, cfg):
    if key not in BY_KEY:
        raise ValueError("Onbekende installatie.")
    try:
        lo, hi, step = float(cfg.get("topup_min", 5)), float(cfg.get("topup_max", 100)), float(cfg.get("topup_step", 5))
    except (TypeError, ValueError):
        raise ValueError("Controleer de bedragen.")
    if not (0 < lo <= hi <= 100000) or not (0 < step <= hi):
        raise ValueError("Controleer de bedragen: het grootste bedrag is minstens het kleinste, en de stap past erin.")
    new = {"on": bool(cfg.get("on", True)), "credit_required": bool(cfg.get("credit_required")) and bool(cfg.get("on", True)), "topup_min": lo, "topup_max": hi, "topup_step": step}
    data = _data()
    _save_data({**data, "preset_ai": {**(data.get("preset_ai") or {}), key: new}})
    return ai_config(key)


def apply_ai(key):
    """Setting an installation also sets its AI (credit and top-up amounts), when the superadmin saved those for it."""
    cfg = ai_config(key)
    if not cfg["configured"]:
        return False
    from apps.integrations.models import AiSettings

    st = AiSettings.load()
    st.credit_required = bool(cfg["on"] and cfg["credit_required"])
    st.topup_min, st.topup_max, st.topup_step = cfg["topup_min"], cfg["topup_max"], cfg["topup_step"]
    st.save()
    return True


def set_default(key, on=True):
    """Tick or untick one installation as offered. At least one always stays ticked."""
    if key not in BY_KEY:
        raise ValueError("Onbekende installatie.")
    keys = default_keys()
    keys = [k for k in PRESETS_ORDER if k in set(keys) | {key}] if on else [k for k in keys if k != key] or keys
    _save_data({**_data(), "default_presets": keys})
    return keys


PRESETS_ORDER = [p["key"] for p in PRESETS]


def active():
    """The standard installation that was set last (or None)."""
    k = _data().get("active_preset")
    return k if k in BY_KEY else None


def update_installation(key):
    """Check the active installation and switch on what was switched off, so everything keeps working: the plugins of the installation (installed from the library when they are gone),
    its modules and the pages of its plugins. Nothing is switched off and no content, page or text is changed. Returns what was done."""
    from apps.plugins import installer, runtime
    from apps.plugins.models import Plugin

    from .models import ModuleState

    preset = get(key)
    if not preset:
        raise KeyError(key)
    installed, plugins_on, modules_on = [], [], []
    for n in plugins_for(preset):
        if installer.needs_install(n) and installer.install_from_library(n):
            installed.append(n)
    need = plugins_for(preset)  # (what the plugins that were just installed need themselves)
    for n in need:
        if installer.needs_install(n):
            installer.install_from_library(n)
    for p in Plugin.objects.filter(name__in=need):
        if not p.enabled:
            plugins_on.append(p.name)
        if not p.enabled or p.error:
            Plugin.objects.filter(pk=p.pk).update(enabled=True, error="")
    runtime.ensure_loaded(True)
    want = _wanted_modules(preset)
    for m in modules.MODULES:
        if m.get("core") or m["key"] not in want:
            continue
        st = ModuleState.objects.filter(key=m["key"]).first()
        if st is None or not st.enabled:
            ModuleState.objects.update_or_create(key=m["key"], defaults={"enabled": True})
            modules_on.append(m["key"])
    modules.invalidate()
    try:
        from apps.pages.models import Page

        for pg in Page.objects.filter(module__startswith="plugin:", enabled=False):
            if pg.module[7:] in need:
                Page.objects.filter(pk=pg.pk).update(enabled=True)
    except Exception:  # noqa: BLE001
        logger.exception("Installation %s: pages of plugins could not be switched on", key)
    try:
        ensure_objects(preset)
        from apps.sysobjects import service as so

        so.sync()
    except Exception:  # noqa: BLE001
        logger.exception("Installation %s: system objects could not be checked", key)
    pages = []
    try:
        from . import preset_pages

        refresh_pristine_pages(key)  # a page nobody changed follows the standard by itself
        pages = preset_pages.outdated(key)  # what is left (changed by hand, or gone): the person is asked first
    except Exception:  # noqa: BLE001
        logger.exception("Installation %s: pages could not be compared with the standard", key)
    return {"installed": installed, "plugins_on": plugins_on, "modules_on": modules_on, "pages": pages}


def refresh_pristine_pages(key):
    """Pages of the installation that nobody changed but that do not follow the standard (a older version of it) are put right at once, without asking. Returns their keys."""
    from . import preset_pages

    try:
        wrong = preset_pages.pristine_wrong(key)
        if wrong:
            update_pages(key, wrong, with_design=False)
            logger.warning("Installation %s: pages put back as the standard has them: %s", key, ", ".join(wrong))
        return wrong
    except Exception:  # noqa: BLE001 - never stop the system for this
        logger.exception("Installation %s: pages could not be refreshed", key)
        return []


def update_pages(key, page_keys, with_design=True):
    """Put the chosen pages of this installation back as the standard has them (the designed pages and the pages saved in the installation file). Other pages stay as they are."""
    from . import preset_pages

    preset = get(key)
    if not preset:
        raise KeyError(key)
    from . import preset_design

    dsn = set(preset_design.keys(key))
    chosen = {k for k in page_keys if k in preset_pages.standard_layouts(key) or k in dsn}
    keep = set(preset_pages.standard_layouts(key)) - chosen
    done = sorted(chosen)
    if chosen & set(preset_pages.standard_layouts(key)):
        preset_pages.install(key, skip=keep or {""})  # (a skip that is not empty keeps pages of another installation and the pages that are not chosen)
        _apply_saved_pages(key, skip=keep | {k for k in chosen if k not in saved_pages(key)})
    if with_design and chosen & dsn:  # (only when the person agreed: the automatic refresh never puts a design page back, that would overwrite a design that was made since)
        preset_design.install(key, skip=dsn - chosen)  # the design pages come back exactly as they were kept (with their pictures); the other ones stay as they are
    return {"pages": done}


def wanted_plugins():
    """The plugins of the installation that is active (empty when there is none)."""
    key = active()
    return set(plugins_for(get(key))) if key and get(key) else set()


def repair_active():
    """The standard installation that is active keeps existing, with its plugins: after an update (a new container: the plugin folders are gone and their rows were switched off)
    the plugins of the installation come back from the library and are switched on again. Only when there is no active installation (it was removed) the standard settings apply.
    A plugin that somebody switched off by hand (its folder is there) stays off. Returns the plugins that were repaired."""
    from apps.plugins import installer, runtime
    from apps.plugins.models import Plugin

    key = active()
    preset = get(key) if key else None
    if not preset:
        return []
    fixed = []
    for n in plugins_for(preset):
        row = Plugin.objects.filter(name=n).first()
        new = row is None
        if new or installer.needs_install(n):
            installer.install_from_library(n)
            row = Plugin.objects.filter(name=n).first()
        if row is None:
            continue
        if not row.enabled and (new or "ontbreekt" in (row.error or "")):
            Plugin.objects.filter(pk=row.pk).update(enabled=True, error="")
            fixed.append(n)
    from .models import ModuleState

    if not ModuleState.objects.filter(enabled=True).exists():  # every module is off (the settings were reset by an update): the modules of the installation come back
        want = _wanted_modules(preset)
        for m in modules.MODULES:
            if not m.get("core"):
                ModuleState.objects.update_or_create(key=m["key"], defaults={"enabled": m["key"] in want})
        modules.invalidate()
        fixed.append("modules")
    if fixed:
        runtime.ensure_loaded(True)
        modules.invalidate()
        logger.warning("Installation %s: plugins put back: %s", key, ", ".join(fixed))
    refresh_pristine_pages(key)  # pages nobody changed follow the standard of this version
    return fixed


def _theme_pack(key):
    from . import preset_design

    try:
        return preset_design.theme_info(key)
    except Exception:  # noqa: BLE001
        return None


def _design_count(key):
    from . import preset_design, preset_pages

    try:
        return len(set(preset_design.keys(key)) | set(preset_pages.layout_keys(key)) | set(saved_pages(key)))
    except Exception:  # noqa: BLE001
        return 0


def _design_samples(key):
    from . import preset_design

    try:
        return preset_design.samples_of(key)
    except Exception:  # noqa: BLE001 - a presentation picture must never break the list
        return []


def saved_pages(key):
    d = dict((_data().get("preset_pages") or {}).get(key) or {})
    gone = custom_page_keys(d) if d else set()  # (a custom page that was saved in an installation earlier is not used any more)
    return {k: v for k, v in d.items() if k not in gone}


def save_page(key, page_key):
    """Keep the page as it is now (blocks and their texts) in this standard installation: setting the installation puts it back."""
    from apps.core.models import ContentBlock
    from apps.pages.models import PageLayout

    if page_key in custom_page_keys([page_key]):
        raise ValueError("Een eigen pagina hoort niet bij een standaard installatie. Alleen de pagina's van het systeem kun je hier opslaan.")
    lay = PageLayout.objects.filter(key=page_key).first()
    if not lay:
        raise ValueError("Deze pagina heeft nog geen blokken om op te slaan.")
    keys = set()
    for r in (lay.data or {}).get("rows", []):
        for c in r.get("cells", []):
            for it in c.get("items", []):
                if it.get("type") != "object":
                    keys.add(it.get("ref") or f"layout.{page_key}.{it.get('id')}")
    blocks = {}
    for b in ContentBlock.objects.filter(key__in=keys):
        blocks.setdefault(b.key, {})[b.lang] = b.text
    data = _data()
    pages = dict(data.get("preset_pages") or {})
    mine = dict(pages.get(key) or {})
    mine[page_key] = {"layout": lay.data, "blocks": blocks, "media": _media_names(lay.data), "block_media": _block_media(blocks), "objects": _object_defs(lay.data)}
    pages[key] = mine
    data["preset_pages"] = pages
    _save_data(data)
    return sorted(mine)


def _media_ids(layout):
    """The pictures a layout uses: the backgrounds of its rows (and their mouse-over)."""
    ids = set()
    for r in (layout or {}).get("rows", []):
        for bg in (r.get("bg") or {}, (r.get("bg") or {}).get("hover") or {}):
            if isinstance(bg, dict) and bg.get("media"):
                ids.add(int(bg["media"]))
    return ids


def _media_names(layout):
    """{id: {name, source}}: a picture is found again by its name (the id differs per installation)."""
    from apps.medialib.models import MediaItem

    return {str(m.id): {"name": m.name, "source": m.source} for m in MediaItem.objects.filter(pk__in=_media_ids(layout))}


# the system objects that belong to the installation itself (not to the demo data): made when the installation is set, so its start page can show them from the first moment
NEW_IN_SLUG = "nieuw-binnen"  # webshop: the overview "Nieuw binnen" with the 3 newest products
NEW_IN = {"layout": "grid", "size": "lg", "ratio": "1/1", "style": "outline", "align": "center", "title": "Nieuw binnen", "sort": "new", "limit": 3, "search": False, "chips": False, "pager": False, "switch": False}


def ensure_objects(preset):
    """Make the system objects of the installation when they are not there yet (an object that is there stays as the administrator set it). Returns the names of what was made."""
    made = []
    Design = _plugin_model("plugin_webshop", "Design")
    if Design is not None and "webshop" in plugins_for(preset) and not Design.objects.filter(slug=NEW_IN_SLUG).exists():
        Design.objects.create(slug=NEW_IN_SLUG, name="Nieuw binnen", data=dict(NEW_IN), active=True, order=0, demo=False)
        made.append("webshop: Nieuw binnen")
    return made


def _plugin_model(label, name):
    """A model of a plugin that is on (found by its app label), else None."""
    from django.apps import apps

    return apps.all_models.get(label, {}).get(name.lower())  # (the models of a plugin are registered here, not as an app)


def _object_refs(layout):
    for r in (layout or {}).get("rows", []):
        for c in r.get("cells", []):
            for it in c.get("items", []):
                if it.get("type") == "object" and it.get("ref"):
                    yield str(it["ref"])


def _object_defs(layout):
    """The settings of the system objects on a page (a product overview, a picture view): they belong to the page. {ref: {kind, slug, fields}}; the pictures a view shows (ids of this site) stay out."""
    from apps.medialib.models import MediaView

    Design = _plugin_model("plugin_webshop", "Design")
    out = {}
    for ref in _object_refs(layout):
        if ref.startswith("plugin-webshop-producten-") and Design is not None:
            d = Design.objects.filter(slug=ref[len("plugin-webshop-producten-"):]).first()
            if d:
                out[ref] = {"kind": "webshop.design", "slug": d.slug, "fields": {"name": d.name, "data": d.data, "active": d.active, "order": d.order}}
        elif ref.startswith("media-"):
            v = MediaView.objects.filter(slug=ref[6:]).first()
            if v:
                out[ref] = {"kind": "media.view", "slug": v.slug, "fields": {"name": v.name, "type": v.type, "settings": v.settings}}
    return out


def _apply_object_defs(row):
    """Put the settings of the objects of a saved page on the objects that exist here (the demo data makes them; this is done again when it is made)."""
    from apps.medialib.models import MediaView

    Design = _plugin_model("plugin_webshop", "Design")
    for d in (row.get("objects") or {}).values():
        try:
            if d.get("kind") == "webshop.design" and Design is not None:
                if Design.objects.filter(slug=d["slug"]).update(**d["fields"]) == 0:  # not there yet: made now (the start page shows it from the first moment, also without demo data); it stays with the installation
                    Design.objects.create(slug=d["slug"], demo=False, **d["fields"])
            elif d.get("kind") == "media.view":
                MediaView.objects.filter(slug=d["slug"]).update(**d["fields"])
        except Exception:  # noqa: BLE001 - one object that cannot be set must not stop the installation
            logger.exception("The settings of object %s could not be put back", d.get("slug"))


def _block_media(blocks):
    """{block key: {name, source}} for the pictures that stand in blocks of the page (an image item holds "media:<id>"): the id differs per installation, the name does not."""
    from apps.medialib.models import MediaItem

    out = {}
    for bk, texts in blocks.items():
        for text in texts.values():
            if isinstance(text, str) and text.startswith("media:") and text[6:].isdigit():
                m = MediaItem.objects.filter(pk=int(text[6:])).first()
                if m:
                    out[bk] = {"name": m.name, "source": m.source}
    return out


def _find_media(info):
    from apps.medialib.models import MediaItem

    qs = MediaItem.objects.filter(name=info.get("name"))
    return qs.filter(source=info.get("source")).first() or qs.first()


def _link_media(layout, names, only_missing=False):
    """Put the pictures of a saved layout (found by name) back in its rows; a picture that cannot be found leaves the background empty (it comes when the demo data is made)."""
    from apps.medialib.models import MediaItem

    for r in (layout or {}).get("rows", []):
        bg = r.get("bg")
        if not isinstance(bg, dict) or not bg.get("media"):
            continue
        info = names.get(str(bg["media"]))
        if info:
            item = _find_media(info)
            if item:
                bg["media"] = item.id
            else:
                r["bg"] = {}
        elif not MediaItem.objects.filter(pk=bg["media"]).exists():
            r["bg"] = {}
    return layout


def relink_saved_pages(key):
    """After demo data was made: the backgrounds that could not be linked when the installation was set are linked now (by the name of the picture)."""
    from apps.pages.models import PageLayout

    for page_key, row in saved_pages(key).items():
        names, saved = row.get("media") or {}, row.get("layout") or {}
        lay = PageLayout.objects.filter(key=page_key).first()
        if not lay or not names:
            continue
        data = dict(lay.data or {})
        by_id = {r.get("id"): r for r in saved.get("rows", [])}
        changed = False
        for r in data.get("rows", []):
            was = (by_id.get(r.get("id")) or {}).get("bg") or {}
            if was.get("media") and not (r.get("bg") or {}).get("media"):
                item = _find_media(names.get(str(was["media"])) or {})
                if item:
                    r["bg"] = {**was, "media": item.id}
                    changed = True
        if changed:
            PageLayout.objects.filter(pk=lay.pk).update(data=data)
    from apps.core.models import ContentBlock

    for page_key, row in saved_pages(key).items():  # the settings of the objects (product overview, picture views) that the demo data has made now
        _apply_object_defs(row)
    for page_key, row in saved_pages(key).items():  # the pictures in the blocks of the saved pages
        for bk, info in (row.get("block_media") or {}).items():
            item = _find_media(info)
            if not item:
                continue
            for lang in (row.get("blocks") or {}).get(bk, {}):
                cur = ContentBlock.objects.filter(key=bk, lang=lang).first()
                now = cur.text[6:] if cur and cur.text.startswith("media:") else ""
                from apps.medialib.models import MediaItem

                if not (now.isdigit() and MediaItem.objects.filter(pk=int(now)).exists()):
                    ContentBlock.objects.update_or_create(key=bk, lang=lang, defaults={"text": f"media:{item.id}"})


def page_has_content(page_key):
    """Has this page content of its own (a design with parts on it, or texts in its blocks)? Then an installation does not replace it."""
    from apps.core.models import ContentBlock
    from apps.pages.models import PageLayout

    lay = PageLayout.objects.filter(key=page_key).first()
    d = (lay.data if lay else {}) or {}
    if not d.get("auto") and any(c.get("items") for r in d.get("rows") or [] for c in r.get("cells") or []):
        return True
    return ContentBlock.objects.filter(key__startswith=f"layout.{page_key}.").exclude(text="").exists()


def conflicts(key):
    """The pages that applying this installation would replace and that already have content: [{key, title}]. Empty = nothing to lose."""
    from apps.pages.models import Page

    from . import preset_pages

    from . import preset_design

    keys = sorted(set(saved_pages(key)) | set(preset_pages.layout_keys(key)) | set(preset_design.keys(key)))
    out = []
    for k in keys:
        if page_has_content(k):
            pg = Page.objects.filter(key=k).first()
            title = (pg.title.get("nl") or next(iter(pg.title.values()), k)) if pg and isinstance(pg.title, dict) and pg.title else k
            out.append({"key": k, "title": title})
    return out


def _apply_saved_pages(key, skip=()):
    from apps.core.models import ContentBlock, Language
    from apps.pages.models import PageLayout

    have = set(Language.objects.values_list("code", flat=True))
    for page_key, row in saved_pages(key).items():
        if page_key in skip:
            continue  # a page with content of its own stays
        import copy

        layout = _link_media(copy.deepcopy(row.get("layout") or {}), row.get("media") or {})
        if page_key == "home":  # the start page of an installation is its own design: the standard logo, title and text ("Onze website is in aanbouw") are taken away first, then the design comes
            from . import preset_pages

            layout["moved"] = sorted({*(layout.get("moved") or []), *preset_pages.HOME_FIXED})
        PageLayout.objects.update_or_create(key=page_key, defaults={"data": layout})
        from apps.medialib.models import MediaItem

        _apply_object_defs(row)
        for bk, texts in (row.get("blocks") or {}).items():
            for lang, text in texts.items():
                if isinstance(text, str) and text.startswith("media:"):  # a picture in a block: found by its name here (the id of another installation is not ours); not there yet = empty until the demo pictures are made
                    info = (row.get("block_media") or {}).get(bk)
                    item = _find_media(info) if info else (MediaItem.objects.filter(pk=int(text[6:])).first() if text[6:].isdigit() else None)
                    if not item:
                        continue
                    text = f"media:{item.id}"
                if lang in have:
                    ContentBlock.objects.update_or_create(key=bk, lang=lang, defaults={"text": text})


def unapply(key):
    """Take the installation away: its modules and plugins go off (what the always-on core needs stays), its pages of plugins leave the menu, and it is no longer the installation in use. No data is removed."""
    from apps.plugins import runtime
    from apps.plugins.models import Plugin

    from .models import ModuleState

    preset = BY_KEY.get(key)
    if not preset:
        raise KeyError(key)
    if preset.get("closed"):
        set_closed(False)  # without the installation the website is open again
    keep = {m["key"] for m in modules.MODULES if m.get("core")} | set(ALWAYS_ON)
    for m in modules.MODULES:
        if not m.get("core"):
            ModuleState.objects.update_or_create(key=m["key"], defaults={"enabled": m["key"] in keep})
    modules.invalidate()
    Plugin.objects.filter(enabled=True).exclude(name__in=("siteimport", "designer-service")).update(enabled=False)  # (Website ontwerpen stays on)
    runtime.ensure_loaded(True)
    try:
        from apps.pages.models import Page

        Page.objects.filter(module__startswith="plugin:").update(enabled=False, in_menu=False)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: pages of plugins could not be switched off", key)
    try:
        from . import preset_pages

        preset_pages.remove(key)  # the designed pages of this installation go with it
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its pages could not be removed", key)
    try:
        from . import preset_design

        preset_design.remove(key)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its design pages could not be removed", key)
    data = _data()
    data.pop("active_preset", None)
    _save_data(data)
    try:
        from apps.sysobjects import service as so

        so.sync()
    except Exception:  # noqa: BLE001
        pass
    logger.warning("Standard installation %s removed", key)
    return {"preset": key, "removed": True}


def set_closed(on):
    """Closed website on/off (Beveiliging -> Algemeen). Self sign-up goes off with it: in a closed website people are invited."""
    from apps.security import service

    from apps.security.models import SecuritySettings

    obj, _ = SecuritySettings.objects.get_or_create(pk=1)
    data = dict(obj.data or {})
    data["basic"] = {**(data.get("basic") or {}), "closed_site": bool(on)}
    if on:
        data["registration"] = {**(data.get("registration") or {}), "enabled": False}
    obj.data = data
    obj.save()
    service.invalidate()


def bump_epoch():
    """A new start of the site (an installation was set, or the system was reset): browsers begin again with the left menu open. The number is in the system settings."""
    import time

    from .models import SystemSettings

    obj, _ = SystemSettings.objects.get_or_create(pk=1)
    obj.data = {**(obj.data or {}), "ui_epoch": int(time.time())}
    obj.save()


def apply(key, preset=None, overwrite_pages=False, install_design=True, use_theme=True, theme_choice="standard", access=None):
    """Switch everything for this standard installation (or for a set made by the wizard: preset = {modules, plugins, theme}). Returns what happened.
    theme_choice: "standard" (the theme that is kept in the installation, tab Design; else only the community theme), "keep" (the colours stay as they are) or the key of a theme package of this website (another colour theme).
    access: True / False = roles, groups and demo users of the installation are made / not made in this run (the question before the installation); None = what the installation says (tab Gebruikers en rechten).
    install_design=False: the pages of the installation (designed pages, saved pages and the pages of the tab Design) are not put in; use_theme=False: the community theme (colours) is not set.
    Pages that already have content are NOT replaced (overwrite_pages=True replaces them: only when the person said so, or on a site that is reset)."""
    from apps.plugins import runtime
    from apps.plugins.models import Plugin

    from .models import ModuleState

    preset = preset or get(key)
    if not preset:
        raise KeyError(key)
    try:
        bump_epoch()
    except Exception:  # noqa: BLE001
        logger.exception("ui_epoch could not be set")
    if key in BY_KEY:
        try:
            apply_ai(key)  # the AI of this installation: credit required or not, and the amounts of a top-up
        except Exception:  # noqa: BLE001
            logger.exception("Preset %s: the AI settings could not be set", key)
    protected = set() if overwrite_pages else {c["key"] for c in conflicts(key)}
    want = _wanted_modules(preset)
    for m in modules.MODULES:
        if not m.get("core"):
            ModuleState.objects.update_or_create(key=m["key"], defaults={"enabled": m["key"] in want})
    modules.invalidate()
    try:
        ensure_system_links()  # the API module and the links of the superadmin work in every installation
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: the links of the superadmin could not be switched on", key)
    from apps.plugins import installer

    need = plugins_for(preset)
    before = set(Plugin.objects.values_list("name", flat=True))
    for n in need:  # a plugin of the installation that is in the library but not installed yet (SEO, FAQ ...), or whose folder is broken: installed now, without asking
        if installer.needs_install(n):
            installer.install_from_library(n)
    installed = sorted(set(Plugin.objects.values_list("name", flat=True)) - before)  # (with the plugins they needed)
    need = plugins_for(preset)  # again: what the plugins that were just installed need themselves (Abonnementen needs Orders and Financieel) is known now
    for p in Plugin.objects.all():
        on = p.name in need
        if p.enabled != on or (on and p.error):
            Plugin.objects.filter(pk=p.pk).update(enabled=on, **({"error": ""} if on else {}))
    missing = [n for n in need if not Plugin.objects.filter(name=n).exists()]
    runtime.ensure_loaded(True)
    try:
        ensure_objects(preset)  # (the system objects of this installation, e.g. "Nieuw binnen" of the webshop)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its system objects could not be made", key)
    theme = preset["theme"]
    from apps.plugins import facade

    social, themes = facade.mod("community", "service"), facade.mod("community", "themes")  # (the plugin Community)
    try:
        if use_theme and "profiles" in want and social and themes:  # the community theme: switched on for this website, with its fields and the layout of the standard pages
            on = set(themes.enabled()) | {theme}
            themes.set_enabled(sorted(on))
            social.save({"profiles": themes.theme_payload(theme)}, ["profiles"])
            from apps.pages import defaults as page_defaults

            page_defaults.apply_theme(theme)
    except Exception:  # noqa: BLE001 - the modules and plugins are done; the theme can be set by hand
        logger.exception("Preset %s: community theme could not be set", key)
    try:  # the pages of a plugin (Producten, Winkelwagen ...) belong to the installations that use that plugin: the others do not have them in the menu
        from apps.pages.models import Page

        for pg in Page.objects.filter(module__startswith="plugin:"):
            on = pg.module[7:] in need
            if on and not pg.enabled:
                Page.objects.filter(pk=pg.pk).update(enabled=True, in_menu=pg.key == "products" or pg.in_menu)
            elif not on and (pg.enabled or pg.in_menu):
                Page.objects.filter(pk=pg.pk).update(enabled=False, in_menu=False)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: pages of plugins could not be switched", key)
    try:
        from apps.pages import service as pages_service

        pages_service.ensure_defaults()
    except Exception:  # noqa: BLE001
        pass
    try:
        if "home" not in protected:
            ensure_home_logo()
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: the logo in the home design could not be set", key)
    try:  # the logos of the theme in use also go into the media library
        from . import themepacks

        themepacks.logos_to_library()
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: logos could not be put in the media library", key)
    try:  # the colours of the website: the theme of the installation, another theme that was chosen, or what is there now
        if theme_choice == "standard":
            from . import preset_design as _pd

            _pd.install_theme(key)
        elif theme_choice not in ("keep", "", None):
            from . import themepacks

            themepacks.use(theme_choice, with_files=True)
    except Exception:  # noqa: BLE001 - the installation is done; the theme can be chosen by hand
        logger.exception("Preset %s: its colour theme could not be set", key)
    try:  # the widgets of the installation are installed (active): they are standard parts of it
        from . import preset_design as _pdw

        _pdw.install_widgets(key)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its widgets could not be installed", key)
    try:  # the designed pages of this installation (start page, community pages) go in; those of another installation go out
        from . import preset_pages

        if install_design:
            preset_pages.install(key, skip=protected)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its pages could not be installed", key)
    try:
        if install_design:
            _apply_saved_pages(key, skip=protected)  # the pages that were saved in this installation come back as they were (except pages that have content of their own)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: saved pages could not be put back", key)
    try:  # the design of the installation (the pages chosen on the tab Design, with all their pictures): exactly as it was saved
        from . import preset_design

        if install_design:
            preset_design.install(key, skip=protected)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: its design pages could not be installed", key)
    try:  # pages the superadmin added to or took out of this installation: on or off (they must exist; they need not be active now)
        from apps.pages.models import Page

        pe = page_edits(key)
        Page.objects.filter(key__in=pe["add"]).update(enabled=True)
        Page.objects.filter(key__in=pe["remove"]).update(enabled=False, in_menu=False)
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: the edited pages could not be set", key)
    try:  # an installation can be closed (an intranet): nothing is shown or answered without logging in; the others are open again
        set_closed(bool(preset.get("closed")))
    except Exception:  # noqa: BLE001
        logger.exception("Preset %s: the closed website setting could not be set", key)
    data = _data()
    data["active_preset"] = key
    _save_data(data)
    if key != "wizard":  # (the wizard sets the name of the website itself, right after this)
        try:
            from . import system as _system

            _system.set_installation_name(str(preset.get("name") or ""))
        except Exception:  # noqa: BLE001
            logger.exception("Preset %s: the name of the installation could not be saved", key)
    try:
        from apps.sysobjects import service as so

        so.sync()
    except Exception:  # noqa: BLE001
        pass
    access_made = None
    if key in BY_KEY:
        try:  # roles, groups with their rights and demo users of this installation, when the superadmin switched that on (tab Gebruikers en rechten); the modules are on by now
            ac = access_of(key)
            if (ac["auto"] if access is None else bool(access)):
                from apps.accounts import setups

                if key in setups.GROUPS:
                    access_made = setups.apply(key, ac["steps"])
        except Exception:  # noqa: BLE001
            logger.exception("Preset %s: its roles, groups and demo users could not be made", key)
    logger.warning("Standard installation %s applied", key)
    return {"preset": key, "access": access_made, "modules_on": sorted(want), "plugins_on": [n for n in need if n not in missing], "plugins_missing": missing, "plugins_installed": installed, "payments_warning": __import__("apps.core.payments_notice", fromlist=["x"]).notice_for(need), "theme": theme if "profiles" in want else None}
