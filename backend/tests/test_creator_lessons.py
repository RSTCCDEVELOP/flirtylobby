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
