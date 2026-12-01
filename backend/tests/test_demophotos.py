# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The wizard of "Alles aanmaken": the installation that fits the design and the drawn demo pictures replaced by free photos."""
import io

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image

from apps.core import demophotos, sitecreator
from apps.core.models import SiteDesignJob
from apps.medialib.models import MediaItem

pytestmark = pytest.mark.django_db


def _png():
    b = io.BytesIO()
    Image.new("RGB", (8, 8), "#c33").save(b, "PNG")
    return b.getvalue()


def _job(**brief):
    return SiteDesignJob.objects.create(brief={"name": "X", **brief})


def test_the_installation_follows_the_choice_then_the_kind_then_the_functions():
    assert demophotos.suggest_installation({"installation": "Webwinkel"}) == ("webshop", "gekozen in de vragen")
    assert demophotos.suggest_installation({"kind": "shop"})[0] == "webshop"
    assert demophotos.suggest_installation({"extras": ["webshop", "contact"]})[0] == "webshop"
    key, why = demophotos.suggest_installation({})
    assert key in ("bedrijfswebsite", "standaard-website") and why


def test_the_overview_shows_the_chosen_installation_and_what_its_demo_data_makes(monkeypatch):
    monkeypatch.setattr(sitecreator, "photo_source", lambda job: "")
    r = demophotos.overview(_job(installation="webshop"))
    assert r["installation"]["chosen"] and r["installation"]["key"] == "webshop" and "plugin:webshop" in [p["part"] for p in r["parts"]]
    assert {k["kind"] for k in r["kinds"]} == {"products", "media", "users"} and not r["ready"] and "API keys" in r["hint"]
    assert next(k for k in r["kinds"] if k["kind"] == "products")["will_exist"]
    none = demophotos.overview(_job())
    assert not none["installation"]["chosen"] and none["suggested"]["key"]  # nothing chosen: one is suggested


def test_without_a_free_photo_source_nothing_is_replaced(monkeypatch):
    monkeypatch.setattr(sitecreator, "photo_source", lambda job: "istock")
    with pytest.raises(ValueError):
        demophotos.replace(_job(), "products")


def test_a_drawn_article_picture_gets_a_free_photo_in_the_same_media_row(monkeypatch):
    key = default_storage.save("library/shop-demo/linnen-overhemd-1.png", ContentFile(_png()))
    item = MediaItem.objects.get(key=key)
    item.name, item.source, item.tags = "Linnen overhemd 1.png", "shop-demo", ["demo"]
    item.save()
    pk, old = item.pk, item.key
    monkeypatch.setattr(sitecreator, "photo_source", lambda job: "pexels")
    seen = []
    monkeypatch.setattr(sitecreator, "search_pexels", lambda q, skip=(), video=False: seen.append(q) or [{"id": "42", "full": "https://images.pexels.com/photos/42/x.jpeg", "title": "shirt", "source": "pexels"}])
    monkeypatch.setattr(demophotos, "_download", lambda url, src: (_png(), "png"))
    r = demophotos.replace(_job(), "products")
    item.refresh_from_db()
    assert r["done"] == 1 and r["left"] == 0 and item.pk == pk and item.key != old and item.source == "shop-demo"  # the row (and so the article) stays
    assert seen[0] == "Linnen overhemd" and item.name.startswith("pexels-42") and "id:42" in item.tags and "pexels" in item.tags
    assert MediaItem.objects.filter(key=item.key).count() == 1 and not default_storage.exists(old)
    again = demophotos.replace(_job(), "products")
    assert again["done"] == 0  # a picture that is a free photo already is left alone


def test_a_picture_without_a_result_is_marked_and_not_asked_again(monkeypatch):
    key = default_storage.save("library/shop-demo/zzz-1.png", ContentFile(_png()))
    MediaItem.objects.filter(key=key).update(name="Zzz 1.png", source="shop-demo")
    monkeypatch.setattr(sitecreator, "photo_source", lambda job: "pexels")
    monkeypatch.setattr(sitecreator, "search_pexels", lambda q, skip=(), video=False: [])
    r = demophotos.replace(_job(), "products")
    assert r["done"] == 0 and r["left"] == 0 and r["errors"] and "free-none" in MediaItem.objects.get(key=key).tags


def test_only_the_picture_servers_of_the_free_sources_are_downloaded():
    with pytest.raises(ValueError):
        demophotos._download("https://example.com/x.jpg", "pexels")
    with pytest.raises(ValueError):
        demophotos._download("https://images.pexels.com/x.jpg", "istock")


def test_the_search_is_made_from_the_name_of_the_picture():
    assert demophotos._query("Linnen overhemd 2.png") == "Linnen overhemd" and demophotos._query("Hero achtergrond 3.jpg") == "Hero achtergrond"
