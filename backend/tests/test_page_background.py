# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The background of a page: one picture or video, or up to 8 of them in a grid of 2, 4, 6 or 8 places."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.medialib.models import MediaItem
from apps.pages import pagebg
from apps.pages.models import Page

pytestmark = pytest.mark.django_db


@pytest.fixture
def ed():
    u = get_user_model().objects.create_user(username="ed", email="ed@x.nl", password="x", is_staff=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


@pytest.fixture
def media():
    imgs = [MediaItem.objects.create(key=f"site/{i}.jpg", name=f"{i}.jpg", kind="image", mime="image/jpeg") for i in range(9)]
    vid = MediaItem.objects.create(key="site/v.mp4", name="v.mp4", kind="video", mime="video/mp4")
    return imgs, vid


def test_the_places_follow_the_number_of_items_and_are_never_fewer():
    assert [pagebg.cells_for(n) for n in range(2, 9)] == [2, 4, 4, 6, 6, 8, 8]
    assert pagebg.cells_for(2, 6) == 6 and pagebg.cells_for(2, 8) == 8 and pagebg.cells_for(5, 4) == 6 and pagebg.cells_for(3, 5) == 4 and pagebg.cells_for(3, "x") == 4
    assert pagebg.GRID == {2: (2, 1), 4: (2, 2), 6: (3, 2), 8: (4, 2)}


def test_one_item_keeps_working_as_before(ed, media):
    imgs, _ = media
    p = Page.objects.create(key="bgpage", kind="content", title={"nl": "Home"})
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"type": "image", "media": imgs[0].id, "overlay": 0.5}}, format="json")
    assert r.status_code == 200, r.content
    p.refresh_from_db()
    assert p.background == {"type": "image", "media": imgs[0].id, "overlay": 0.5}  # no items, no places: one background
    out = r.json()["background"]
    assert out["type"] == "image" and out["url"] and "items" not in out


def test_up_to_eight_pictures_and_videos_in_a_grid(ed, media):
    imgs, vid = media
    p = Page.objects.create(key="bgpage", kind="content", title={"nl": "Home"})
    items = [{"type": "image", "media": imgs[0].id}, {"type": "video", "media": vid.id}, {"type": "image", "media": imgs[1].id}]
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "overlay": 0.4}}, format="json")
    assert r.status_code == 200, r.content
    p.refresh_from_db()
    assert p.background["items"] == items and p.background["cells"] == 4 and p.background["type"] == "image" and p.background["media"] == imgs[0].id  # (the first item is the older single background)
    bg = r.json()["background"]
    assert bg["cells"] == 4 and bg["cols"] == 2 and bg["rows"] == 2 and [i["type"] for i in bg["items"]] == ["image", "video", "image"] and all(i["url"] for i in bg["items"])
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "cells": 8}}, format="json")
    p.refresh_from_db()
    assert p.background["cells"] == 8 and r.json()["background"]["cols"] == 4
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "cells": 2}}, format="json")
    p.refresh_from_db()
    assert p.background["cells"] == 4  # not fewer places than items
    eight = [{"type": "image", "media": m.id} for m in imgs[:8]]
    assert ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": eight}}, format="json").status_code == 200 and Page.objects.get(pk=p.pk).background["cells"] == 8
    nine = [{"type": "image", "media": m.id} for m in imgs[:9]]
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": nine}}, format="json")
    assert r.status_code == 400 and "8" in r.json()["detail"]
    bad = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [{"type": "video", "media": imgs[0].id}, {"type": "image", "media": imgs[1].id}]}}, format="json")
    assert bad.status_code == 400  # a picture is not a video
    assert ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [{"type": "image", "media": 999999}, {"type": "image", "media": imgs[1].id}]}}, format="json").status_code == 400
    assert ed.patch(f"/api/pages/{p.pk}/", {"background": {}}, format="json").status_code == 200 and Page.objects.get(pk=p.pk).background == {}


def test_visitors_get_the_items_and_the_grid(ed, media):
    imgs, vid = media
    from apps.pages import service

    service.ensure_defaults()
    home = Page.objects.get(key="home")  # the home page of the website (a system page)
    r = ed.patch(f"/api/pages/{home.pk}/", {"background": {"items": [{"type": "image", "media": imgs[0].id}, {"type": "video", "media": vid.id}], "overlay": 0.3}}, format="json")
    assert r.status_code == 200, r.content
    b = APIClient().get("/api/pages/backgrounds/").json()["/"]
    assert b["cells"] == 2 and b["cols"] == 2 and b["rows"] == 1 and [i["type"] for i in b["items"]] == ["image", "video"] and b["overlay"] == 0.3 and b["type"] == "image"


def test_the_background_goes_through_the_settings_backup_and_the_portable_page(media):
    from apps.pages import backup, portable

    imgs, vid = media
    Page.objects.create(key="bgpage", kind="content", title={"nl": "Home"}, background={"type": "image", "media": imgs[0].id, "overlay": 0.3,
                        "items": [{"type": "image", "media": imgs[0].id}, {"type": "video", "media": vid.id}, {"type": "image", "media": imgs[2].id}], "cells": 6})
    rows = backup._export({})
    bg = next(r["background"] for r in rows if r["key"] == "bgpage")
    assert bg["file"] == imgs[0].key and [i["file"] for i in bg["places"]] == [imgs[0].key, vid.key, imgs[2].key] and bg["cells"] == 6
    Page.objects.filter(key="bgpage").delete()
    backup._apply(rows, None)
    back = Page.objects.get(key="bgpage").background
    assert [i["media"] for i in back["items"]] == [imgs[0].id, vid.id, imgs[2].id] and back["cells"] == 6 and back["type"] == "image"


def test_space_padding_and_border_of_the_background(ed, media):
    imgs, _ = media
    p = Page.objects.create(key="bgpage", kind="content", title={"nl": "Home"})
    items = [{"type": "image", "media": imgs[0].id}, {"type": "image", "media": imgs[1].id}]
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "gap": 12, "padding": 40, "border_width": 3, "border_color": "#FF8800"}}, format="json")
    assert r.status_code == 200, r.content
    p.refresh_from_db()
    assert p.background["gap"] == 12 and p.background["padding"] == 40 and p.background["border_width"] == 3 and p.background["border_color"] == "#ff8800"
    b = r.json()["background"]
    assert b["gap"] == 12 and b["padding"] == 40 and b["border_width"] == 3 and b["border_color"] == "#ff8800"
    # out of range, nonsense and zero are cut back or left out; a colour without a thickness is left out
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "gap": 999, "padding": -5, "border_width": 0, "border_color": "#ff8800"}}, format="json")
    p.refresh_from_db()
    assert p.background["gap"] == 48 and "padding" not in p.background and "border_width" not in p.background and "border_color" not in p.background
    ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "border_width": 4, "border_color": "red; background:url(x)"}}, format="json")
    p.refresh_from_db()
    assert p.background["border_width"] == 4 and "border_color" not in p.background  # (only a #rrggbb colour is accepted)
    # one picture can have the space and the border too
    ed.patch(f"/api/pages/{p.pk}/", {"background": {"type": "image", "media": imgs[0].id, "padding": 24, "border_width": 2, "border_color": "#112233"}}, format="json")
    one = ed.get(f"/api/pages/{p.pk}/") if False else None
    p.refresh_from_db()
    assert p.background["padding"] == 24 and "items" not in p.background and one is None
    from apps.pages import backup

    rows = backup._export({})
    assert next(r["background"] for r in rows if r["key"] == "bgpage")["padding"] == 24


def test_a_place_without_a_picture_stays_empty_and_a_grid_can_have_one_picture(ed, media):
    imgs, vid = media
    p = Page.objects.create(key="bgpage", kind="content", title={"nl": "Home"})
    # 6 places: picture, empty, video, empty, empty, picture (nothing is repeated)
    items = [{"type": "image", "media": imgs[0].id}, None, {"type": "video", "media": vid.id}, None, {}, {"type": "image", "media": imgs[1].id}]
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "cells": 6}}, format="json")
    assert r.status_code == 200, r.content
    p.refresh_from_db()
    assert p.background["items"] == [{"type": "image", "media": imgs[0].id}, None, {"type": "video", "media": vid.id}, None, None, {"type": "image", "media": imgs[1].id}] and p.background["cells"] == 6
    out = r.json()["background"]
    assert out["cells"] == 6 and out["cols"] == 3 and len(out["items"]) == 6 and out["items"][1] is None and out["items"][4] is None and out["items"][5]["type"] == "image"
    # the last used place decides the least number of places: place 6 is used, so not 4
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": items, "cells": 4}}, format="json")
    p.refresh_from_db()
    assert p.background["cells"] == 6
    # trailing empty places are cut off; a grid of 4 with one picture on place 3 keeps its place
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [None, None, {"type": "image", "media": imgs[2].id}, None], "cells": 4}}, format="json")
    p.refresh_from_db()
    assert p.background["items"] == [None, None, {"type": "image", "media": imgs[2].id}] and p.background["cells"] == 4 and p.background["media"] == imgs[2].id
    # one picture in a grid of 2: the other place stays empty
    r = ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [{"type": "image", "media": imgs[0].id}], "cells": 2}}, format="json")
    assert r.status_code == 200
    out = r.json()["background"]
    assert out["cells"] == 2 and out["items"] == [out["items"][0]] and out["items"][0]["type"] == "image" and out["cols"] == 2
    # without cells one picture is a plain background
    ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [{"type": "image", "media": imgs[0].id}]}}, format="json")
    assert "items" not in Page.objects.get(pk=p.pk).background
    # only empty places is no background
    assert ed.patch(f"/api/pages/{p.pk}/", {"background": {"items": [None, None], "cells": 2}}, format="json").status_code == 200 and Page.objects.get(pk=p.pk).background == {}
    from apps.pages import backup

    Page.objects.filter(pk=p.pk).update(background={"type": "image", "media": imgs[0].id, "overlay": 0.3, "items": [{"type": "image", "media": imgs[0].id}, None, {"type": "video", "media": vid.id}], "cells": 4})
    rows = backup._export({})
    places = next(r["background"] for r in rows if r["key"] == "bgpage")["places"]
    assert places[1] is None and places[2]["file"] == vid.key
    Page.objects.filter(key="bgpage").delete()
    backup._apply(rows, None)
    back = Page.objects.get(key="bgpage").background
    assert back["items"][1] is None and back["items"][2]["media"] == vid.id and back["cells"] == 4


def test_space_above_the_header_and_below_the_footer_of_a_page(ed):
    from apps.pages import service

    service.ensure_defaults()
    home = Page.objects.get(key="home")
    r = ed.patch(f"/api/pages/{home.pk}/", {"setup": {"theme": "", "header_space": 40, "footer_space": 999}}, format="json")
    assert r.status_code == 200, r.content
    home.refresh_from_db()
    assert home.setup == {"header_space": 40, "footer_space": 300}  # (cut back to 300; empty things are left out)
    pub = APIClient().get("/api/pages/setup/home/").json()
    assert pub["header_space"] == 40 and pub["footer_space"] == 300 and pub["header"] is True
    ed.patch(f"/api/pages/{home.pk}/", {"setup": {"header_space": -5, "footer_space": "x"}}, format="json")
    home.refresh_from_db()
    assert home.setup == {}
    assert APIClient().get("/api/pages/setup/home/").json()["header_space"] == 0
