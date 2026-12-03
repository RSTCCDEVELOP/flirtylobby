# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The content block of a page (Page -> Design): one background behind all the blocks, with a width like the header, a colour and/or an image."""
import pytest

from apps.pages import pagetemplates

pytestmark = pytest.mark.django_db


def test_the_content_block_is_stored_clean():
    setup, err = pagetemplates.clean_setup({"content": {"bg": "#fff", "image": "/media/a.jpg", "media": 5, "shade": "0.3", "padding": 999, "radius": 12, "width": "full"}})
    assert not err and setup["content"] == {"width": "full", "bg": "#fff", "image": "/media/a.jpg", "media": 5, "padding": 160, "radius": 12, "shade": 0.3}
    assert pagetemplates.clean_setup({"content": {"bg": "var(--card)", "width": "nonsense", "shade": 0.5}})[0]["content"] == {"width": "header", "bg": "var(--card)"}  # no image: no shade


def test_bad_colours_and_links_make_no_block():
    setup, _ = pagetemplates.clean_setup({"content": {"bg": "red;background:url(x)", "image": "javascript:alert(1)"}})
    assert "content" not in setup
    assert pagetemplates.clean_content({"image": "/m/a.jpg\" onload=\"x"}) == {}


def test_the_column_width_of_a_page_is_kept_between_600_and_1800_px():
    from apps.pages import layout

    assert layout._colw({"col_width": "1250"}) == {"col_width": 1250}
    assert layout._colw({"col_width": 50}) == {"col_width": 600} and layout._colw({"col_width": 9000}) == {"col_width": 1800}
    assert layout._colw({"page_width": "full", "col_width": 900}) == {} and layout._colw({}) == {}


def test_the_thema_menu_reads_all_settings_of_a_theme():
    from django.contrib.auth import get_user_model
    from rest_framework.test import APIClient

    from apps.core import themepacks

    u = get_user_model().objects.create(username="t", email="t@x.nl", is_staff=True, is_superuser=True)
    c = APIClient()
    c.force_authenticate(u)
    key = sorted(themepacks.BUILTIN_KEYS())[0]
    r = c.get(f"/api/theme/packs/{key}/values/")
    assert r.status_code == 200 and r.data["key"] == key and r.data["builtin"] and "primary" in r.data["values"] and r.data["schema"] and r.data["css"]
    assert c.get("/api/theme/packs/does-not-exist/values/").status_code == 404


def test_a_theme_colour_by_its_name_is_a_good_background():
    assert pagetemplates.clean_content({"bg": "ok"}) == {"width": "header", "bg": "ok"}
    assert pagetemplates.clean_content({"bg": "okay"}) == {}


def test_a_block_whose_background_was_deleted_keeps_no_background():
    from apps.pages import layout

    assert layout._row_extra({"bg_off": True})["bg_off"] is True
    assert "bg_off" not in layout._row_extra({"bg_off": False})
