# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Lessons from comparing a creator design with the design (mock-up) of the customer: his design wins over a named model,
product rows are the live webshop object, one h1 per page, one section heading, the current year."""
import json

import pytest
from django.utils import timezone

from apps.core import sitecreator
from apps.core.models import SiteDesignJob

pytestmark = pytest.mark.django_db


def test_a_page_has_one_h1_and_the_section_heading_shows_one_heading():
    html = ('<main><h1>Opening</h1><div data-easy2edit-tag="ui-section-heading">\n<div class="e2e-stack" style="gap:2.5rem"><header class="e2e-sechead"><h2>Populair</h2></header>\n'
            '<header class="e2e-sechead e2e-sechead--left"><span class="e2e-eyebrow">Bekijk</span><h2>Bekijk de collectie</h2><hr class="e2e-rule"></header></div>\n</div>'
            '<section><h1 class="x">Ons verhaal</h1></section><footer><span>© 2024 {{organisatie.naam}}</span></footer></main>')
    out = sitecreator.mend_page(html)
    assert out.count("<h1") == 1 and '<h2 class="x">Ons verhaal</h2>' in out
    assert "Bekijk de collectie" not in out and "Populair" in out
    assert f"© {timezone.now().year} {{{{organisatie.naam}}}}" in out


def test_product_rows_become_the_live_products_of_the_webshop():
    pages = [{"file": "index.html", "sections": [
        {"tag": "ui-hero-slider", "id": "hero"},
        {"layout": "band", "id": "fav", "cols": "1-3", "cells": [{"tag": "ui-section-heading", "goal": "ONZE FAVORIETEN / 'Populaire items' / text"}, {"tag": "ui-product-cards", "goal": "cards"}]},
        {"tag": "ui-featured-products", "id": "nieuw", "title": "Nieuw binnen"},
    ]}]
    assert sitecreator.shop_products(pages, {"plugin-webshop-products"}) == 2
    fav, new = pages[0]["sections"][1], pages[0]["sections"][2]
    assert fav["sysobject"] == "plugin-webshop-products" and fav["title"] == "Populaire items" and not fav.get("cells")
    assert new["sysobject"] == "plugin-webshop-products" and new["title"] == "Nieuw binnen"
    untouched = [{"file": "index.html", "sections": [{"tag": "ui-product-cards", "id": "p"}]}]
    assert sitecreator.shop_products(untouched, set()) == 0 and untouched[0]["sections"][0]["tag"] == "ui-product-cards"  # no webshop: the cards stay


def test_the_header_of_the_customers_design_wins_over_the_named_model():
    assert sitecreator.design_layout({"topbar": "show", "topbar_tools": "yes", "header_layout": "shop", "primary": "#ff0000", "footer_tone": "nonsense"}) == {"topbar": "show", "topbar_tools": "yes", "header_layout": "shop"}
    v = sitecreator.theme_values({"design_model": "shop-classic", "layout_theme": {"topbar": "show", "topbar_tools": "yes"}})
    assert v["topbar"] == "show" and v["topbar_tools"] == "yes"  # the model hides the top bar, the customer's design shows it
    assert sitecreator.theme_values({"design_model": "shop-classic"})["topbar"] == "hide"


def test_with_designs_of_the_customer_the_plan_follows_them_and_not_the_model(monkeypatch):
    answer = {"pages": [{"file": "index.html", "sections": [{"tag": "ui-hero-split", "id": "hero", "goal": "Traditie, modern gedragen"}, {"tag": "ui-usp-bar", "id": "usp", "goal": "x"}]}],
              "layout": {"topbar": "show", "topbar_tools": "yes", "header_layout": "shop"}, "look": "Split hero with a pink panel."}
    seen = {}
    monkeypatch.setattr(sitecreator, "_ask", lambda s, p, **k: seen.update(p=p, images=k.get("images")) or json.dumps(answer))
    monkeypatch.setattr(sitecreator, "upload_shots", lambda b, limit=6: [("image/jpeg", "AAAA")])
    job = SiteDesignJob.objects.create(brief={"name": "X", "kind": "shop", "chat": True, "design_model": "shop-classic"})
    plan = sitecreator._site_plan(job.pk, job, [("index.html", "Home")])
    assert [s.get("tag") for s in plan["pages"][0]["sections"]] == ["ui-hero-split", "ui-usp-bar"]  # the customer's design, not the model
    assert "RECOMMENDED STRUCTURE" in seen["p"] and "DESIGNS OF THE CUSTOMER" in seen["p"] and '"topbar"' in seen["p"] and seen["images"]
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert b["layout_theme"] == {"topbar": "show", "topbar_tools": "yes", "header_layout": "shop"}
    without = SiteDesignJob.objects.create(brief={"name": "X", "kind": "shop", "chat": True, "design_model": "shop-classic"})
    monkeypatch.setattr(sitecreator, "upload_shots", lambda b, limit=6: [])
    home = sitecreator._site_plan(without.pk, without, [("index.html", "Home")])["pages"][0]["sections"]
    assert home[0]["tag"] == "ui-hero-slider"  # no designs of the customer: the named model builds the start page


def test_the_prompts_ask_for_the_current_year_and_photos_of_people_wearing_fashion():
    sysm = sitecreator._section_system({})
    assert str(timezone.now().year) in sysm and "@YEAR@" not in sysm and "WEARING" in sysm and "NEVER invent markup" in sysm
    assert "WEARING" in sitecreator.PROPS_SYSTEM


def test_the_sets_have_the_split_slider_the_story_card_and_readable_accents():
    import zipfile

    from apps.core import componentpacks, pageformat as pf, pagevalidate as pv

    from pathlib import Path

    lib = Path(componentpacks.__file__).resolve().parents[3] / "resource" / "components"
    zips = sorted(lib.glob("easy2edit-ui-*.zip"))
    assert len(zips) == 5
    for z in zips:
        zf = zipfile.ZipFile(z)
        tags = {c["easy2edit_tag"] for c in json.loads(zf.read("components.json"))["components"]}
        css, js = zf.read("components.css").decode(), zf.read("components.js").decode()
        assert {"ui-hero-slider-split", "ui-story-card"} <= tags, z.name
        assert ".e2e-hero--image h1 span,.e2e-hero--card h1 span{color:#fff" in css and ".e2e-footer .e2e-nav__brand b{opacity" in css and "data-e2e-prev" in js, z.name
    _pack, comps = pv.registry(None)
    for tag, pic in (("ui-hero-slider-split", 3), ("ui-story-card", 1)):
        html = pf.render(comps[tag], pf.sample_props(comps[tag]))
        assert html.count('role="img"') == pic and "<span>" in html
    assert "data-e2e-next" in pf.render(comps["ui-hero-slider-split"], pf.sample_props(comps["ui-hero-slider-split"]))


def test_the_split_shop_model_and_the_models_are_layout_only():
    from apps.core import designmodel

    r = designmodel.check(designmodel.get("shop-split"))
    assert r["ok"] and r["sections"] == 4 and designmodel.match({"style": "Follows Split Shop: text panel"}) == "shop-split"
    v = sitecreator.theme_values({"design_model": "shop-split"})
    assert v["topbar"] == "show" and v["topbar_tools"] == "yes" and v["header_layout"] == "shop"
    for key in ("shop-classic", "shop-sidebar", "shop-editorial", "shop-split"):
        assert "Tijdloze" not in json.dumps(designmodel.get(key), ensure_ascii=False), key
    assert "ui-hero-slider-split" in designmodel.HERO_CONCEPTS["H02"][1] and "ui-story-card" in designmodel.COMPONENT_ASK


def test_quoted_words_of_a_model_are_examples():
    s = {"layout": "band", "goal": "x", "cells": [{"tag": "ui-section-heading", "goal": "ONZE FAVORIETEN / 'Populaire items'", "also": [{"tag": "ui-cta", "goal": "button 'Bekijk'"}]}]}
    out = sitecreator.example_words(s)
    assert sitecreator.EXAMPLE_NOTE in out["cells"][0]["goal"] and sitecreator.EXAMPLE_NOTE in out["cells"][0]["also"][0]["goal"] and out["goal"] == "x"
    assert sitecreator.example_words({"tag": "ui-usp-bar", "goal": "Three promises"})["goal"] == "Three promises"
    assert len(sitecreator.example_words({"tag": "x", "goal": "'abc' " + "y" * 400})["goal"]) <= 300


def test_pictures_of_the_chat_are_kept_as_designs_and_read_back(tmp_path, settings):
    import base64

    settings.MEDIA_ROOT = str(tmp_path)
    png = base64.b64encode(b"\x89PNG fake").decode()
    b = sitecreator.keep_design_shots(1, {}, [("image/png", png)] * (sitecreator.DESIGN_SHOTS_MAX + 2))
    assert len(b["design_shots"]) == sitecreator.DESIGN_SHOTS_MAX and b["design_shots"][0].endswith(".png")
    shots = sitecreator.upload_shots(b, 3)
    assert len(shots) == 3 and shots[0] == ("image/png", png)


def test_a_model_heading_is_in_the_language_of_the_site():
    s = {"id": "fav", "title": "Favourites"}
    assert sitecreator.model_heading(s, {"fav": "Onze favorieten"}, {"lang": "Nederlands"})["title"] == "Onze favorieten"
    assert sitecreator.model_heading(s, {}, {"lang": "Nederlands"})["title"] == ""
    assert sitecreator.model_heading(s, {}, {"lang": "English"})["title"] == "Favourites"


def test_one_content_width_for_header_footer_and_sections_and_the_customer_width_wins():
    css = sitecreator.layout_css({"max_width": 0})
    assert f"--e2e-container: {sitecreator.CONTENT_CAP}px" in css
    assert sitecreator.max_width_of({"design_model": "shop-split", "max_width": 1280, "design_shots": ["x.png"]}) == 1280
    assert sitecreator.max_width_of({"design_model": "shop-split", "max_width": 1280}) == 0


def test_the_elegant_font_pair_and_no_cta_button_in_a_shop_nav():
    v = sitecreator.theme_values({"font": "serif-sans"})
    assert v.get("font_heading") and "Georgia" in str(v["font_heading"])
    html = '<nav><a href="/">Home</a><a class="e2e-btn e2e-nav__cta" href="/shop">Shop nu</a></nav>'
    assert sitecreator.NAV_CTA_RE.sub("", html) == '<nav><a href="/">Home</a></nav>'


def test_the_designer_reads_a_content_block_and_a_column_width_from_the_design(monkeypatch):
    answer = {"pages": [{"file": "index.html", "sections": [{"tag": "ui-usp-bar", "id": "usp", "goal": "Gratis verzending"}]}],
              "content_block": {"width": "header", "bg": "muted", "radius": 24, "padding": 40, "image": "javascript:x"}, "column_width": 1240}
    seen = {}
    monkeypatch.setattr(sitecreator, "_ask", lambda s, p, **k: seen.update(p=p) or json.dumps(answer))
    monkeypatch.setattr(sitecreator, "upload_shots", lambda b, limit=6: [("image/jpeg", "AAAA")])
    job = SiteDesignJob.objects.create(brief={"name": "X", "kind": "shop", "chat": True})
    sitecreator._site_plan(job.pk, job, [("index.html", "Home")])
    assert "CONTENT BLOCK" in seen["p"] and "column_width" in seen["p"] and "TOP BLOCK" in seen["p"]
    b = SiteDesignJob.objects.get(pk=job.pk).brief
    assert b["content_block"] == {"width": "header", "bg": "muted", "padding": 40, "radius": 24} and b["col_width"] == 1240
    css = sitecreator.layout_css(b)
    assert "Contentblok" in css and "border-radius: 24px" in css and "max-width: 1240px" in css
    assert sitecreator.content_block_of({"bg": "red;x"}) == {} and sitecreator.col_width_of(9000) == 1800


def test_the_master_prompts_know_the_editor_tools():
    from pathlib import Path

    from apps.core import designmodel

    assert "EDITOR TOOLS" in designmodel.master_prompt_short()
    assert "## 19c. The page editor tools" in (Path(designmodel.__file__).parent / "design_models" / "master_prompt.md").read_text()
