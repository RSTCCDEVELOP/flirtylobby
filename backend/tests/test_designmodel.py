# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The design model: a design is checked against the component set and the theme; what is missing is reported as needs."""
import json
from pathlib import Path

import pytest

from apps.core import designmodel

DIR = Path(designmodel.__file__).parent / "design_models"
pytestmark = pytest.mark.django_db


def load(name):
    return json.loads((DIR / f"{name}.json").read_text())


def kinds(r):
    return sorted({(n["kind"], n["what"]) for n in r["needs"]})


def test_a_document_that_is_not_a_model_is_refused():
    r = designmodel.check({"name": "x"})
    assert not r["ok"] and "model" in r["errors"]


def test_design_one_can_be_made_with_what_easy2edit_has():
    r = designmodel.check(load("shop-classic"))
    assert r["errors"] == {} and r["needs"] == [] and r["ok"] and r["sections"] == 4  # hero, promises, the live products of the webshop, the story


def test_design_two_can_be_made_with_the_new_components_and_icons_in_the_side_menu():
    r = designmodel.check(load("shop-sidebar"))
    assert r["errors"] == {} and r["needs"] == [] and r["ok"]


def test_design_three_can_be_made_with_three_columns_and_stacked_parts():
    r = designmodel.check(load("shop-editorial"))
    assert r["errors"] == {} and r["needs"] == [] and r["ok"] and r["sections"] == 3  # hero, promises, carousel: the content is 100% wide, the side pictures are the page background


def test_what_does_not_exist_is_reported():
    m = load("living-framed")
    m["pages"][0]["sections"][0]["cols"] = "1-1-3"
    m["pages"][0]["sections"][0]["cells"][1]["also"].append({"tag": "ui-nonsense", "options": {"shape": "arch"}})
    m["menu"] = [{"title": "x", "icon": "rocket"}]
    k = kinds(designmodel.check(m))
    assert ("columns", "column ratio '1-1-3'") in k and ("component", "ui-nonsense") in k and ("option", "shape") in k and ("menu icon", "rocket") in k


def test_the_menu_icons_of_the_model_are_the_icons_of_the_frontend():
    import re

    js = (Path(designmodel.__file__).parents[3] / "frontend" / "components" / "MenuIcons.js").read_text()
    assert tuple(re.findall(r"^  ([a-z]+): \[", js, re.M)) == designmodel.MENU_ICONS


def test_a_wrong_theme_value_is_an_error_and_the_plan_keeps_the_sections():
    m = load("shop-classic")
    m["theme"]["header_layout"] = "nonsense"
    r = designmodel.check(m)
    assert "theme.header_layout" in r["errors"]
    plan = designmodel.to_plan(load("shop-classic"))
    assert plan["brand"] == "Fashion Studio" and plan["pages"][0]["sections"][0]["tag"] == "ui-hero-slider"
    assert all("options" not in s for s in plan["pages"][0]["sections"])


def test_the_schema_text_lists_the_allowed_values():
    t = designmodel.schema_text()
    assert "header_layout: classic | centered | split" in t and "ui-usp-bar" in t and "show_heart" in t


def test_the_library_lists_every_model_and_each_one_can_be_built():
    keys = {m["key"] for m in designmodel.library()}
    assert {"shop-classic", "shop-sidebar", "shop-editorial"} <= keys
    for k in keys:
        r = designmodel.check(designmodel.get(k))
        assert r["errors"] == {} and r["needs"] == [], (k, r)


def test_a_design_that_the_customer_names_is_matched_and_changes_the_start_page_and_theme():
    from apps.core import sitecreator

    assert designmodel.match({"style": "Follows design 02 Modern Sidebar: pink panel"}) == "shop-sidebar"
    assert designmodel.match({"extra": "Ik wil de Premium Editorial look"}) == "shop-editorial"
    assert designmodel.match({"style": "warm and calm"}) == ""
    b = sitecreator.clean_brief({"style": "Modern Sidebar"}, {"name": "X"})
    assert b["design_model"] == "shop-sidebar" and "colors" not in b  # only the layout: the colours stay the customer's
    assert sitecreator.theme_values(b)["header_side"] == "left"  # the vertical menu of that design
    assert sitecreator.theme_values({**b, "design_model": "shop-classic"})["header_layout"] == "shop"
    own = sitecreator.clean_brief({"style": "Modern Sidebar"}, {"name": "X", "colors": {"primary": "#111111"}})
    assert own["colors"]["primary"] == "#111111"  # the colours of the customer stay


def test_different_models_give_different_start_pages():
    tags = [[s.get("tag") or "band" for s in designmodel.home_sections(designmodel.get(k))] for k in ("shop-classic", "shop-sidebar", "shop-editorial")]
    assert len({tuple(t) for t in tags}) == 3


def test_the_plan_of_the_start_page_follows_the_chosen_model(monkeypatch):
    from apps.core import sitecreator
    from apps.core.models import SiteDesignJob

    monkeypatch.setattr(sitecreator, "_ask", lambda *a, **k: "{}")  # the designer gives nothing: the model decides the start page
    job = SiteDesignJob.objects.create(brief={"name": "X", "design_model": "shop-editorial", "chat": True})
    plan = sitecreator._site_plan(job.pk, job, [("index.html", "Home"), ("contact.html", "Contact")])
    home = plan["pages"][0]["sections"]
    assert [h.get("tag") for h in home[:3]] == ["ui-hero-arch", "ui-usp-bar", "ui-carousel"]  # flat: the content is 100% wide
    other = sitecreator._site_plan(job.pk, SiteDesignJob.objects.get(pk=job.pk), [("index.html", "Home")])
    assert other["pages"][0]["sections"][0]["tag"] == "ui-hero-arch"
    job2 = SiteDesignJob.objects.create(brief={"name": "X", "design_model": "shop-classic", "chat": True})
    classic = sitecreator._site_plan(job2.pk, job2, [("index.html", "Home")])["pages"][0]["sections"]
    assert [s.get("tag") for s in classic[:2]] == ["ui-hero-slider", "ui-usp-bar"]


def test_the_services_designs_are_in_the_library_and_are_told_apart():
    keys = {m["key"] for m in designmodel.library()}
    assert {"services-classic", "services-personal", "services-editorial"} <= keys
    assert designmodel.match({"style": "Follows Personal Modern: dark side menu"}) == "services-personal"
    assert designmodel.match({"style": "Klassiek & Vertrouwen"}) == "services-classic"
    assert designmodel.match({"extra": "Editorial Services look"}) == "services-editorial"
    assert designmodel.match({"style": "Premium Editorial"}) == "shop-editorial"  # (the shop design keeps its own name)


def test_the_sidebar_design_numbers_its_menu_and_has_its_own_colours():
    from apps.core import sitecreator

    b = sitecreator.clean_brief({"style": "Personal Modern"}, {"name": "X"})
    v = sitecreator.theme_values(b)
    assert v["menu_numbers"] == "yes" and v["header_side"] == "left" and "side_menu_bg" not in v
    assert sitecreator.theme_values({"design_model": "services-classic"}).get("menu_numbers", "no") == "no"


def test_the_living_designs_are_different_and_the_top_bar_can_have_five_texts():
    from apps.core import sitecreator, theme

    assert designmodel.match({"style": "Living Framed"}) == "living-framed" and designmodel.match({"extra": "woonwinkel zijmenu"}) == "living-sidebar"
    b = sitecreator.clean_brief({"style": "Living Framed"}, {"name": "X"})
    v = sitecreator.theme_values(b)
    assert v["topbar_items"] == "5" and v["topbar_icon_1"] == "pin" and v["topbar_icon_5"] == "star"
    clean, err = theme.validate({"topbar_items": "5", "topbar_icon_4": "tools"})
    assert clean == {"topbar_items": "5", "topbar_icon_4": "tools"} and not err
    first = [[s.get("tag") or "band" for s in designmodel.home_sections(designmodel.get(k))] for k in ("living-classic", "living-framed", "living-sidebar")]
    assert len({tuple(t) for t in first}) == 3
    comp = {c["easy2edit_tag"] for c in __import__("apps.core.componentpacks", fromlist=["get"]).get(None)["components"]}
    assert {"ui-category-tiles", "ui-category-panels", "ui-feature-bar", "ui-location-cards", "ui-inspiration-band", "ui-featured-products"} <= comp


def test_a_design_model_is_layout_only_and_nothing_of_a_site_is_in_it():
    import re

    for m in designmodel.library():
        full = designmodel.get(m["key"])
        assert "colors" not in full and "color_mode" not in full and set(full["theme"]) <= set(designmodel.LAYOUT_THEME_KEYS), m["key"]
        assert not re.search(r"#[0-9a-fA-F]{6}", json.dumps(full)), m["key"]  # no colour anywhere
    bad = {"model": "easy2edit-design", "theme": {"topbar_bg": "#ffffff", "font_heading": "Fraunces"}, "pages": []}
    assert {"theme.topbar_bg", "theme.font_heading"} <= set(designmodel.check(bad)["errors"])


def test_a_design_is_picked_for_the_kind_of_website_and_the_library_goes_to_the_designer():
    import random

    assert designmodel.pick({"kind": "shop"}, random.Random(1)).startswith(("shop-", "living-", "fashion-", "electronics-", "sports-", "florist-", "winedeli-", "jewellery-", "cardealer-"))
    assert designmodel.pick({"kind": "company"}, random.Random(1)).startswith("services-") and designmodel.pick({"kind": "blog"}) == ""
    seen = {designmodel.pick({"kind": "shop"}, random.Random(i)) for i in range(40)}
    assert len(seen) >= 6  # not always the same design
    t = designmodel.layout_library_text()
    assert "Living Sidebar" in t and "ui-hero-slider" in t and "band 1-2-1[" in t and "#" not in t.replace("band", "")


def test_an_automatic_pick_gives_layout_and_advice_but_the_designer_keeps_the_sections(monkeypatch):
    from apps.core import sitecreator
    from apps.core.models import SiteDesignJob

    seen = {}
    monkeypatch.setattr(sitecreator, "_ask", lambda s, p, **k: seen.update(p=p) or '{"pages": [{"file": "index.html", "sections": [{"tag": "ui-hero-split", "id": "h", "goal": "x"}]}]}')
    job = SiteDesignJob.objects.create(brief={"name": "X", "kind": "shop", "chat": True})
    plan = sitecreator._site_plan(job.pk, job, [("index.html", "Home")])
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert b["design_model"] and b["design_model_auto"] and "RECOMMENDED STRUCTURE" in seen["p"] and "LAYOUT LIBRARY" in seen["p"]
    assert plan["pages"][0]["sections"][0]["tag"] == "ui-hero-split"  # not replaced
    assert sitecreator.theme_values(b).get("header_layout") or sitecreator.theme_values(b).get("header_side")


def test_what_the_designer_knows_is_up_to_date_with_the_system():
    snap = json.loads(designmodel.KNOWLEDGE_FILE.read_text())
    now = designmodel.knowledge()
    stale = {k: sorted(set(now[k]) ^ set(snap.get(k) or [])) for k in now if set(now[k]) != set(snap.get(k) or [])}
    assert not stale, f"New or removed components, plugins, modules or designs: run `manage.py design_model_check` (it updates knowledge.json): {stale}"


def test_a_design_asks_for_what_it_needs_in_the_language_of_the_customer():
    ids = {i["id"] for i in designmodel.ask_intents(designmodel.get("living-classic"))}
    assert {"dm_category_tiles", "dm_location_cards", "dm_inspiration_band", "dm_topbar"} <= ids
    assert "dm_practice_cards" in {i["id"] for i in designmodel.ask_intents(designmodel.get("services-classic"))}
    t = designmodel.ask_text(designmodel.get("living-classic"))
    assert "language of the customer's screen" in t and "dm_location_cards" in t and "Living Classic" in t
    from apps.core import sitecreator

    assert sitecreator._answered_ids([{"questions": [{"id": "dm_topbar"}]}], "dm_") and not sitecreator._answered_ids([{"questions": [{"id": "name"}]}], "dm_")


def test_the_designer_gets_plugins_and_modules_that_are_not_installed():
    t = designmodel.knowledge_text()
    assert "PLUGINS THAT EXIST" in t and "webshop" in t and "MODULES THAT EXIST" in t


def test_the_dating_designs_are_in_the_library_layout_only_and_told_apart():
    keys = {m["key"] for m in designmodel.library()}
    assert {"dating-signature", "dating-warm", "dating-digital"} <= keys
    assert designmodel.match({"style": "Follows Warm & Personal: side menu"}) == "dating-warm" and designmodel.match({"extra": "Digital First look"}) == "dating-digital"
    assert designmodel.match({"style": "Signature Premium"}) == "dating-signature"
    import random

    assert designmodel.pick({"kind": "community"}, random.Random(2)).startswith("dating-")
    from apps.core import sitecreator

    assert sitecreator.theme_values({"design_model": "dating-warm"})["header_side"] == "left" and sitecreator.theme_values({"design_model": "dating-signature"})["footer_layout"] == "minimal"
    ids = {i["id"] for i in designmodel.ask_intents(designmodel.get("dating-digital"))}
    assert {"dm_hero_profiles", "dm_filter_bar", "dm_steps_process"} <= ids
    for k in ("dating-signature", "dating-warm", "dating-digital"):
        assert "nexora" not in json.dumps(designmodel.get(k)).lower()  # no customer names in the library


def test_the_fashion_layouts_and_hero_concepts_are_in_the_library_and_can_be_built():
    keys = {m["key"] for m in designmodel.library()}
    pages = {"fashion-gradient", "fashion-pills", "fashion-promos", "fashion-numbered", "fashion-framed-video", "fashion-categories-first", "fashion-long-page"}
    heroes = {f"fashion-hero-{k}" for k in ("cinematic", "editorial", "minimal", "bold", "asymmetric", "chapter", "shopfirst", "romantic", "atelier", "runway")}
    assert pages | heroes <= keys
    for k in pages | heroes:
        r = designmodel.check(designmodel.get(k))
        assert r["errors"] == {} and r["needs"] == [], (k, r)
    tags = {c["easy2edit_tag"] for c in __import__("apps.core.componentpacks", fromlist=["get"]).get(None)["components"]}
    assert {"ui-category-pills", "ui-hero-looks", "ui-promo-card", "ui-video-tiles", "ui-numbered-cards", "ui-hero-promos", "ui-hero-video", "ui-hero-bold", "ui-hero-chapter"} <= tags
    assert designmodel.match({"style": "Bold Typographic"}) == "fashion-hero-bold" and designmodel.match({"extra": "Category Pills look"}) == "fashion-pills"
    from apps.core import sitecreator

    assert sitecreator.theme_values({"design_model": "fashion-pills"})["topbar_tools"] == "yes"
    assert designmodel.page_background(designmodel.get("fashion-framed-video"))["layout"] == "sides"


def test_every_design_has_a_page_background_that_differs_from_the_content_background():
    from apps.core import sitecreator

    colors = {"primary": "#7a1e33", "secondary": "#e7cbcb", "bg": "#f5e7e7", "card": "#ffffff", "text": "#3a1520"}
    for m in designmodel.library():
        b = {"design_model": m["key"], "colors": colors}
        v = sitecreator.theme_values(b)
        assert abs(sitecreator._lum(v["light_page"]) - sitecreator._lum(v["light_bg"])) >= 0.04, m["key"]  # page and content differ in every design
        assert abs(sitecreator._lum(v["dark_page"]) - sitecreator._lum(v["dark_bg"])) >= 0.04, m["key"]
    framed = sitecreator.theme_values({"design_model": "shop-editorial", "colors": colors})
    assert sitecreator._lum(framed["light_page"]) < 0.08 and sitecreator._lum(framed["light_bg"]) > 0.7  # a dark frame around a light content
    own = sitecreator.theme_values({"design_model": "shop-editorial", "colors": {**colors, "page": "#123456"}})
    assert own["light_page"] == "#123456"  # a page colour of the customer wins
    assert designmodel.surfaces({"surfaces": {"page": "nonsense"}}) == "neutral-tint"
    assert "page_background" in designmodel.check({"model": "easy2edit-design", "page_background": {"layout": "x"}, "pages": []})["errors"]


def test_the_pictures_at_the_sides_are_the_page_background_and_the_content_is_100_percent():
    from apps.core import sitecreator

    for k in ("shop-editorial", "services-editorial", "fashion-framed-video"):
        m = designmodel.get(k)
        assert designmodel.page_background(m) == {"layout": "sides", "places": 4}
        assert not any(s.get("layout") == "band" and s.get("cols") == "1-2-1" for s in designmodel.home_sections(m)), k  # no side columns in the content
        assert designmodel.check(m)["ok"], k
    b = {"design_model": "shop-editorial", "name": "X"}
    slots = sitecreator._side_slots(b)
    assert slots.count("<img") == 4 and "side-1.jpg" in slots and "pagebg-sides" in sitecreator.layout_css(b)
    assert sitecreator._side_slots({"design_model": "shop-classic"}) == "" and "pagebg-sides" not in sitecreator.layout_css({"design_model": "shop-classic"})
    assert "page background" in designmodel.layout_library_text()


def test_a_page_background_of_four_places_can_be_at_the_sides(db):
    from apps.pages import pagebg

    assert pagebg.serialize({}) == {}
    from apps.medialib.models import MediaItem

    ids = [MediaItem.objects.create(key=f"t{i}.jpg", name=f"t{i}", kind="image").id for i in range(4)]
    raw = {"items": [{"type": "image", "media": i} for i in ids], "cells": 4, "layout": "sides"}
    out, err = pagebg.clean(raw)
    assert not err and out["layout"] == "sides" and out["cells"] == 4
    assert pagebg.serialize(out)["layout"] == "sides"
    two, _e = pagebg.clean({"items": [{"type": "image", "media": ids[0]}, {"type": "image", "media": ids[1]}], "cells": 2, "layout": "sides"})
    assert "layout" not in two  # only for 4 places


def test_a_picture_of_the_page_background_has_its_own_rounded_corners(db):
    from apps.medialib.models import MediaItem
    from apps.pages import pagebg

    ids = [MediaItem.objects.create(key=f"c{i}.jpg", name=f"c{i}", kind="image").id for i in range(2)]
    out, err = pagebg.clean({"items": [{"type": "image", "media": ids[0], "r": {"tl": 40, "br": 999, "tr": "x", "bl": 0}}, {"type": "image", "media": ids[1]}], "cells": 2})
    assert not err and out["items"][0]["r"] == {"tl": 40, "br": 120} and "r" not in out["items"][1]  # only the corners that are rounded, at most 120 px
    ser = pagebg.serialize(out)
    assert ser["items"][0]["r"] == {"tl": 40, "br": 120} and "r" not in ser["items"][1]


def test_importer_takes_side_pictures_as_page_background(db):
    """The 4 pictures of <div class="pagebg-sides"> become the page background (layout sides), not a section of the content."""
    import sys

    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "plugins" / "siteimport"))
    from siteimport_lib import importer
    from apps.medialib.models import MediaItem

    html = '<body><div class="pagebg-sides">' + "".join(f'<img src="__MEDIA__/img/side-{n}.jpg">' for n in range(1, 5)) + "</div><main>x</main></body>"
    out, rels = importer.take_sides(html)
    assert "pagebg-sides" not in out and "<main>x</main>" in out and len(rels) == 4
    assert importer.sides_background(rels) == {}  # not in the media library yet
    for r in rels:
        MediaItem.objects.create(key=r, name=r, kind="image", mime="image/jpeg", size=1, storage="local")
    bg = importer.sides_background(rels)
    assert bg["layout"] == "sides" and bg["cells"] == 4 and len(bg["items"]) == 4


def test_page_wide_design_sets_the_content_width_to_the_whole_page():
    from apps.core import designmodel, sitecreator

    assert designmodel.content_width(designmodel.get("shop-classic")) == 0
    assert sitecreator.max_width_of({"design_model": "shop-classic", "max_width": 1100}) == 0  # the design is page-wide: not fixed to 1100
    assert sitecreator.max_width_of({"design_model": "shop-classic", "max_width": 960, "locked": ["max_width"]}) == 960  # the customer's own width stays
    assert sitecreator.max_width_of({"design_model": "shop-editorial", "max_width": 1280}) == 1100  # a boxed design has its own column
    assert "max_width" in designmodel.check({**designmodel.get("shop-classic"), "max_width": 777})["errors"]


def test_photo_as_page_background():
    from apps.core import sitecreator

    b = {"photos": [{"id": 7, "file": "wall.jpg"}], "page_photo": 7}
    assert "url(img/wall.jpg)" in sitecreator.layout_css(b) and "url(img/" not in sitecreator.layout_css({"photos": b["photos"]})


def test_three_layout_types_container_and_notes():
    from apps.core import designmodel as dm, sitecreator

    types = {m["key"]: dm.layout_type(dm.get(m["key"])) for m in dm.library()}
    assert {"full", "boxed", "custom"} <= set(types.values())  # A full width, B boxed 1100, C custom
    assert dm.layout_type(dm.get("shop-sidebar")) == "custom" and dm.get("shop-sidebar")["custom"] == "sidebar"
    box = dm.get("shop-editorial")
    assert dm.content_width(box) == 1100 and dm.container(box)["shadow"] == "soft"
    res = dm.check(box)
    assert res["ok"] and res["notes"] == []  # the container settings are theme settings now: nothing is left unsupported
    v = sitecreator.theme_values({"design_model": "shop-editorial"})
    assert v["layout_box"] == "boxed" and v["box_shadow"] == "soft" and v["box_radius"] == 16 and v["content_w"] == 1100  # the model reaches the theme (and so the live website)
    assert sitecreator.theme_values({"design_model": "shop-classic"})["layout_box"] == "full"
    assert "box-shadow: 0 8px 30px" in sitecreator.layout_css({"design_model": "shop-editorial"})
    assert "layout_type" in dm.check({**box, "layout_type": "wide"})["errors"] and "container.radius" in dm.check({**box, "container": {"radius": 999}})["errors"]


def test_designer_llm_overview_is_for_superplus_only(client, django_user_model):
    from rest_framework.test import APIClient

    plain = django_user_model.objects.create_user(username="plainadmin", email="p@x.nl", password="pw-12345-Zz", is_staff=True)
    c = APIClient()
    c.force_authenticate(plain)
    assert c.get("/api/designer-llm/").status_code == 403  # a superadmin without the plus
    plus = django_user_model.objects.create_user(username="plus1", email="plus@x.nl", password="pw-12345-Zz", is_staff=True, is_superuser=True, is_superadmin_plus=True)
    c.force_authenticate(plus)
    r = c.get("/api/designer-llm/")
    assert r.status_code == 200 and r.json()["counts"]["models"] >= 29 and "texts" in r.json() and r.json()["options"]["layout_types"] == ["full", "boxed", "custom"]


def test_design_llm_check_report_every_model_makes_pages_with_right_layout_values(tmp_path):
    from django.core.management import call_command

    out = tmp_path / "report.md"
    call_command("design_llm_check", report=str(out))
    text = out.read_text()
    assert "ATTENTION" not in text and "| full |" in text and "| boxed |" in text and "| custom |" in text


def test_theme_page_and_container_settings_become_css_layers(db):
    from apps.core import theme

    v = theme.merged({"layout_box": "boxed", "box_bg": "#ffffff", "box_bg_to": "#eeeeee", "box_radius": 20, "box_shadow": "strong", "box_border_w": 2, "box_border_c": "#111111", "page_bg_to": "#223344", "page_bg_attach": "scroll"})
    css, _ = theme.build(v)
    assert "--page-layers:linear-gradient(180deg,var(--page),#223344)" in css and "--page-attach:scroll" in css
    assert "--box-layers:linear-gradient(180deg,#ffffff,#eeeeee)" in css and "--box-radius:20px" in css and "--box-border:2px solid #111111" in css
    plain, _ = theme.build(theme.merged({}))
    assert "--page-layers" not in plain and "--box-radius" not in plain  # nothing set = the theme looks as before
    assert theme.validate({"page_bg_image": 999999})[1] and not theme.validate({"box_radius": 16, "layout_box": "boxed"})[1]


def test_the_six_industry_pdfs_give_three_designs_each_with_the_right_layout_values():
    """Real estate, restaurant, salon, dental, physiotherapy and construction: full width, boxed 1100 on a photographic page background, 1440 with a sidebar."""
    from apps.core import designmodel as dm, sitecreator

    for ind in ("realestate", "restaurant", "salon", "dental", "physio", "construction"):
        mods = [dm.get(m["key"]) for m in dm.library() if m["key"].startswith(ind + "-")]
        assert len(mods) == 3, ind
        by = {dm.layout_type(m): m for m in mods}
        assert set(by) == {"full", "boxed", "custom"}, ind
        assert dm.content_width(by["full"]) == 0 and dm.content_width(by["boxed"]) == 1100 and dm.content_width(by["custom"]) == 1440 and by["custom"]["custom"] == "sidebar"
        assert dm.page_photo(by["boxed"]) and not dm.page_photo(by["full"]) and dm.container(by["boxed"])["shadow"] == "strong"
        assert all(dm.check(m)["ok"] for m in mods), ind
        assert by["custom"]["theme"]["header_side"] == "left" and by["boxed"]["theme"]["header_width"] == "content"
    boxed = "realestate-luxury-editorial"
    css = sitecreator.layout_css({"design_model": boxed})
    assert ".pagebg-photo" in css and "max-width: 1100px" in css and "img/page-photo.jpg" in sitecreator._side_slots({"design_model": boxed})
    assert sitecreator._side_slots({"design_model": "realestate-scandinavian"}) == ""
    assert sitecreator.theme_values({"design_model": "construction-robust"})["layout_box"] == "boxed"


def test_importer_takes_one_page_photo_as_the_page_background(db):
    import sys
    import pathlib

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "plugins" / "siteimport"))
    from siteimport_lib import importer
    from apps.medialib.models import MediaItem

    html = '<body><div class="pagebg-photo"><img src="__MEDIA__/img/page-photo.jpg"></div><main>x</main></body>'
    out, rel = importer.take_photo(html)
    assert "pagebg-photo" not in out and rel == "img/page-photo.jpg"
    assert importer.photo_background(rel) == {}
    MediaItem.objects.create(key=rel, name="page-photo.jpg", kind="image", mime="image/jpeg", size=1, storage="local")
    bg = importer.photo_background(rel, 0.5)
    assert bg["type"] == "image" and bg["overlay"] == 0.5


def test_master_prompt_parameters_are_checked_against_the_system_and_the_diversity_matrix_works():
    from apps.core import designmodel as dm

    assert "H15" in dm.master_prompt() and "Design diversity acceptance matrix" in dm.master_prompt() and "DESIGN DIRECTION" in dm.master_prompt_short()
    status = {h["id"]: h["status"] for h in dm.hero_concepts_status()}
    assert status["H01"] == "full" and status["H15"] == "full" and len(status) == 15  # what easy2edit can really make (all fifteen have a component)
    assert {p[0] for p in dm.GENERATION_PARAMETERS} >= {"layout_type", "hero_type", "navigation_type", "page_background_type", "container_background_type"}
    assert dm.check({**dm.get("shop-classic"), "hero_concept": "H99"})["errors"].get("hero_concept") and dm.check({**dm.get("shop-classic"), "navigation_type": "nope"})["errors"].get("navigation_type")
    same = [dm.get(k) for k in ("realestate-scandinavian", "realestate-luxury-editorial", "realestate-urban-modern")]
    issues = dm.diversity_issues(same)
    assert issues == []  # the PDF sets are different designs: one split hero at most, other hero concepts and navigation
    assert dm.diversity_issues([{**m, "hero_concept": None, "pages": same[0]["pages"], "theme": same[0]["theme"]} for m in same])  # (and the matrix does find designs that are too much alike)
    varied = [{**same[0], "hero_concept": "H01"}, {**same[1], "hero_concept": "H05", "theme": {**same[1]["theme"], "header_layout": "centered"}}, {**same[2], "hero_concept": "H04"}]
    for v, secs in zip(varied, (["ui-hero-image", "ui-cards"], ["ui-hero-collage", "ui-cta", "ui-cards"], ["ui-hero-type", "ui-gallery"])):
        v["pages"] = [{**v["pages"][0], "sections": [{"tag": t, "id": t} for t in secs]}]
    assert dm.diversity_issues(varied) == []
    assert dm.overview()["master"]["parameters"] and "master_prompt" in dm.overview()["texts"]


def test_the_nine_newer_industry_pdfs_give_three_different_designs_each():
    """Installation, car dealership, accounting, funeral, wine, jewellery, sports, florist, electronics: three layout types, different hero concepts and navigation (master prompt)."""
    from apps.core import designmodel as dm

    for ind in ("installation", "cardealer", "accounting", "funeral", "winedeli", "jewellery", "sports", "florist", "electronics"):
        mods = [dm.get(m["key"]) for m in dm.library() if m["key"].startswith(ind + "-")]
        assert len(mods) == 3, ind
        by = {dm.layout_type(m): m for m in mods}
        assert set(by) == {"full", "boxed", "custom"} and dm.content_width(by["full"]) == 0 and dm.content_width(by["boxed"]) == 1100 and dm.page_photo(by["boxed"]), ind
        assert dm.content_width(by["custom"]) in (960, 1280, 1440) and by["custom"].get("custom"), ind
        assert all(dm.check(m)["ok"] for m in mods) and dm.diversity_issues(mods) == [], ind
    assert dm.content_width(dm.get("florist-chic-typography")) == 960 and dm.content_width(dm.get("sports-urban-bento")) == 1280  # the creative PDFs have their own widths


def test_one_header_and_one_footer_never_a_section():
    """The system adds ONE header and ONE footer to every page: a model with a ui-footer or ui-navbar section is wrong, and the plan never holds one."""
    from apps.core import designmodel as dm

    base = {"model": dm.MODEL, "version": 1, "name": "x", "pages": [{"file": "index.html", "title": "Home", "sections": [{"tag": "ui-hero", "id": "a"}, {"tag": "ui-footer", "id": "footer"}]}]}
    res = dm.check(base)
    assert any("ONE footer" in v for v in res["errors"].values()) and not res["ok"]
    assert [s["tag"] for s in dm.to_plan(base)["pages"][0]["sections"]] == ["ui-hero"]
    assert [s["tag"] for s in dm.home_sections(base)] == ["ui-hero"]
    for m in dm.all_models():  # the whole library is clean
        assert not any(s.get("tag") in dm.CHROME_TAGS for p in m.get("pages") or [] for s in p.get("sections") or [] if isinstance(s, dict)), m["key"]
