# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Page settings passed on to other pages, and design templates (save, load, export, import)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.medialib.models import MediaItem
from apps.pages.models import Page

pytestmark = pytest.mark.django_db


@pytest.fixture
def ed():
    u = get_user_model().objects.create_user(username="ed", email="ed@x.nl", password="x", is_staff=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


@pytest.fixture
def pages():
    img = MediaItem.objects.create(key="site/a.jpg", name="a.jpg", kind="image", mime="image/jpeg")
    src = Page.objects.create(key="bron", kind="content", title={"nl": "Bron"}, setup={"header_space": 40, "footer": "hide"}, background={"type": "image", "media": img.id, "overlay": 0.4})
    a = Page.objects.create(key="doel-a", kind="content", title={"nl": "A"})
    b = Page.objects.create(key="doel-b", kind="content", title={"nl": "B"}, setup={"header_space": 8})
    return src, a, b


def test_settings_of_a_page_go_to_the_chosen_pages(ed, pages):
    src, a, b = pages
    r = ed.post(f"/api/pages/{src.id}/apply-settings/", {"pages": [a.id]}, format="json")
    assert r.status_code == 200 and r.json()["count"] == 1
    a.refresh_from_db(), b.refresh_from_db()
    assert a.setup == {"header_space": 40, "footer": "hide"} and a.background["media"] == src.background["media"]
    assert b.setup == {"header_space": 8}  # not chosen: unchanged
    assert ed.post(f"/api/pages/{src.id}/apply-settings/", {"pages": []}, format="json").status_code == 400


def test_what_is_on_the_screen_is_passed_on_without_saving_first(ed, pages):
    src, a, _ = pages
    ed.post(f"/api/pages/{src.id}/apply-settings/", {"pages": [a.id], "settings": {"setup": {"footer_space": 64}, "background": {}}}, format="json")
    a.refresh_from_db(), src.refresh_from_db()
    assert a.setup == {"footer_space": 64} and a.background == {} and src.setup["header_space"] == 40


def test_template_is_saved_with_the_page_name_loaded_and_renamed(ed, pages):
    src, a, b = pages
    t = ed.post("/api/pages/templates/", {"page": src.id}, format="json").json()
    assert t["name"] == "Bron" and t["has_background"]
    assert ed.patch(f"/api/pages/templates/{t['id']}/", {"name": "Mijn look"}, format="json").json()["name"] == "Mijn look"
    assert ed.post(f"/api/pages/templates/{t['id']}/apply/", {"pages": [a.id, b.id]}, format="json").json()["count"] == 2
    b.refresh_from_db()
    assert b.setup == {"header_space": 40, "footer": "hide"}
    assert [x["name"] for x in ed.get("/api/pages/templates/").json()] == ["Mijn look"]
    assert ed.delete(f"/api/pages/templates/{t['id']}/").status_code == 204


def test_template_goes_to_json_and_comes_back(ed, pages):
    src = pages[0]
    t = ed.post("/api/pages/templates/", {"page": src.id, "name": "Look"}, format="json").json()
    exp = ed.get(f"/api/pages/templates/{t['id']}/export/")
    assert exp.status_code == 200 and "attachment" in exp["Content-Disposition"]
    body = exp.json()
    assert body["format"] == "easy2edit-page-template" and body["setup"]["header_space"] == 40
    again = ed.post("/api/pages/templates/import/", body, format="json")
    assert again.status_code == 201 and again.json()["name"] == "Look"
    assert ed.post("/api/pages/templates/import/", {"name": "x"}, format="json").status_code == 400
    assert ed.post("/api/pages/templates/import/", {**body, "background": {"items": [{"type": "image", "media": 99999}]}}, format="json").status_code == 400


def test_a_page_without_rights_is_not_touched(pages):
    src, a, _ = pages
    u = get_user_model().objects.create_user(username="u", email="u@x.nl", password="x")
    c = APIClient()
    c.force_authenticate(u)
    assert c.post(f"/api/pages/{src.id}/apply-settings/", {"pages": [a.id]}, format="json").status_code in (401, 403)


def test_top_block_of_a_page_is_saved_cleaned_public_and_goes_with_templates(ed, pages):
    src, a, _ = pages
    tb = {"on": True, "align": "center", "items": [{"icon": "truck", "text": {"nl": " Gratis verzending vanaf 75 euro ", "en": "Free shipping"}}, {"icon": "bogus", "text": {}}, {"icon": "leaf", "text": {"nl": "Duurzaam"}}] + [{"icon": "star", "text": {"nl": "x"}}] * 5}
    r = ed.patch(f"/api/pages/{src.id}/", {"topblock": tb}, format="json")
    assert r.status_code == 200
    got = r.json()["topblock"]
    assert got["on"] and got["align"] == "center" and len(got["items"]) == 3 and got["items"][0]["text"]["nl"] == "Gratis verzending vanaf 75 euro"
    assert ed.patch(f"/api/pages/{src.id}/", {"topblock": {"on": True, "items": [], "bg": "javascript:x"}}, format="json").status_code == 400
    pub = APIClient().get(f"/api/pages/setup/{src.key}/").json()
    assert pub["topblock"]["items"][1]["icon"] == "leaf"
    assert APIClient().get(f"/api/pages/setup/{a.key}/").json()["topblock"] == {}  # off or none: nothing is shown
    ed.post(f"/api/pages/{src.id}/apply-settings/", {"pages": [a.id]}, format="json")
    a.refresh_from_db()
    assert a.topblock["align"] == "center"
    t = ed.post("/api/pages/templates/", {"page": src.id}, format="json").json()
    exp = ed.get(f"/api/pages/templates/{t['id']}/export/").json()
    assert exp["topblock"]["on"] and ed.post("/api/pages/templates/import/", exp, format="json").status_code == 201
