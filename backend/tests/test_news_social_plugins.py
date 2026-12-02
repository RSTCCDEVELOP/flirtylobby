# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The plugins Nieuws (news) and Social media: posts and the public news, accounts from Publer, planning and sending (Publer is replaced by a fake), the AI content with credit,
the post that is added to the news as well, and the system objects."""
import shutil
from datetime import timedelta
from pathlib import Path

import pytest
from rest_framework.test import APIClient

ROOT = Path(__file__).resolve().parents[2] / "plugins"
NEWS = "/api/plugins/run/nieuws/"
SOC = "/api/plugins/run/social-media/"


@pytest.fixture
def both(transactional_db, settings, tmp_path, media):
    from apps.plugins import installer, manifest, runtime, signing
    from django.core.cache import cache
    from django.db import connection

    settings.PLUGINS_DIR = tmp_path / "plugins"
    signing.dev_mode_allowed = lambda: True
    rows = {}
    for name in ("nieuws", "social-media"):
        shutil.copytree(ROOT / name, settings.PLUGINS_DIR / name, ignore=shutil.ignore_patterns("__pycache__", "plugin.sig"))
        p = installer.register(manifest.parse((settings.PLUGINS_DIR / name / "plugin.json").read_bytes()))
        p.enabled = True
        p.save()
        rows[name] = p
    installer.save_config(rows["social-media"], {"provider": "Publer", "api_key": "key123", "workspace_id": "ws1"})
    for name in ("nieuws", "social-media"):
        assert runtime.load(rows[name]) is None, name
    runtime.ensure_loaded(force=True)
    with connection.cursor() as cur:
        for t in ("plg_nieuws_post", "plg_social_media_post", "plg_social_media_account"):
            if t in connection.introspection.table_names():
                cur.execute(f'DELETE FROM "{t}"')
    cache.clear()
    yield rows
    runtime.unload("social-media")
    runtime.unload("nieuws")


@pytest.fixture
def admin(transactional_db):
    from django.contrib.auth import get_user_model

    u = get_user_model().objects.create(username="boss", email="b@example.com", is_staff=True, is_superuser=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


class Fake:
    """A fake Publer: remembers the calls, answers like the API."""

    def __init__(self):
        self.calls, self.job = [], {"data": {"status": "complete", "result": {"payload": {"failures": {}}}}}

    def __call__(self, method, path, body=None, files=None, timeout=60):
        self.calls.append((method, path, body, bool(files)))
        if path == "/workspaces":
            return [{"id": "ws1", "name": "Main", "plan": "business"}]
        if path == "/accounts":
            return [{"id": "a1", "provider": "instagram", "name": "shop_nl", "type": "ig_business"}, {"id": "a2", "provider": "instagram", "name": "shop_be", "type": "ig_business"}, {"id": "a3", "provider": "linkedin", "name": "Shop BV", "type": "in_page"}]
        if path == "/media":
            return {"id": "m1", "type": "photo"}
        if path.startswith("/posts/schedule"):
            return {"job_id": "job1"}
        if path.startswith("/job_status/"):
            return self.job
        raise AssertionError(path)


@pytest.fixture
def fake(both):
    from apps.plugins import runtime

    f = Fake()
    runtime.provider("social").http = f
    return f


def a_picture():
    from apps.medialib.models import MediaItem
    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage

    key = default_storage.save("social-test.png", ContentFile(b"\x89PNG\r\n\x1a\n" + b"0" * 40))
    return MediaItem.objects.get_or_create(key=key, defaults={"name": "social-test.png", "kind": "image"})[0]


def test_the_news_has_posts_a_public_list_and_a_future_date_hides_a_post(both, admin):
    r = admin.post(NEWS + "admin/posts", {"title": "Eerste bericht", "body": "<p>Hallo <script>x()</script>wereld</p>", "status": "published", "tags": "nieuws, nieuws, actie"}, format="json")
    assert r.status_code == 200, r.content
    p = r.json()
    assert p["slug"] == "eerste-bericht" and "<script" not in p["body"] and p["tags"] == ["nieuws", "actie"] and p["visible"]
    future = (p and __import__("django.utils.timezone", fromlist=["now"]).now() + timedelta(days=3)).isoformat()
    admin.post(NEWS + "admin/posts", {"title": "Later", "status": "published", "publish_at": future}, format="json")
    admin.post(NEWS + "admin/posts", {"title": "Concept", "status": "draft"}, format="json")
    resp = APIClient().get(NEWS + "posts")
    pub = resp.json()
    assert [x["title"] for x in pub["items"]] == ["Eerste bericht"] and pub["total"] == 1 and "nieuws" in pub["tags"]
    assert APIClient().get(NEWS + "posts/eerste-bericht").json()["body"].startswith("<p>")
    assert APIClient().get(NEWS + "posts/later").status_code == 404  # not yet
    assert len(admin.get(NEWS + "admin/posts").json()["items"]) == 3
    assert APIClient().post(NEWS + "admin/posts", {"title": "x"}, format="json").status_code in (401, 403)  # only an administrator
    assert admin.post(NEWS + "admin/posts", {"title": ""}, format="json").status_code == 400


def test_the_two_plugins_offer_system_objects(both):
    from apps.plugins import runtime

    keys = {p["key"] for _, pr in runtime.providers("parts") for p in (pr() if callable(pr) else pr)}
    assert {"nieuws-latest", "nieuws-all", "nieuws-magazine", "nieuws-feature", "nieuws-list", "nieuws-headlines", "nieuws-slider", "nieuws-timeline", "nieuws-ticker", "social-latest", "social-all"} <= keys


def test_accounts_come_from_publer_and_several_per_platform_are_kept(both, admin, fake):
    assert admin.post(SOC + "admin/test").json()["workspaces"][0]["id"] == "ws1"
    assert admin.post(SOC + "admin/accounts/sync").json()["count"] == 3
    items = admin.get(SOC + "admin/accounts").json()["items"]
    assert sorted(a["name"] for a in items if a["provider"] == "instagram") == ["shop_be", "shop_nl"]  # two Instagram accounts
    first = items[0]["id"]
    assert admin.patch(SOC + f"admin/accounts/{first}", {"label": "Winkel NL", "active": False}, format="json").json()["active"] is False
    ov = admin.get(SOC + "admin/overview").json()
    assert ov["configured"] and ov["accounts"] == 2 and ov["news"] is True


def test_a_post_is_planned_at_publer_with_media_and_a_text_per_network(both, admin, fake):
    admin.post(SOC + "admin/accounts/sync")
    ids = [a["id"] for a in admin.get(SOC + "admin/accounts").json()["items"]]
    pic = a_picture()
    when = (__import__("django.utils.timezone", fromlist=["now"]).now() + timedelta(days=2)).isoformat()
    p = admin.post(SOC + "admin/posts", {"text": "Nieuwe collectie!", "texts": {"linkedin": "Zakelijk bericht"}, "media": [{"id": pic.id}], "targets": ids, "scheduled_at": when}, format="json").json()
    assert p["status"] == "draft" and len(p["accounts"]) == 3 and p["media"][0]["kind"] == "image"
    r = admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "schedule"}, format="json")
    from apps.plugins.models import Plugin
    assert r.status_code == 200, (r.content, Plugin.objects.get(name="social-media").error)
    assert r.json()["status"] == "scheduled"  # the job was ready at once
    sent = [c for c in fake.calls if c[1] == "/posts/schedule"][0][2]["bulk"]["posts"][0]
    assert sent["networks"]["linkedin"]["text"] == "Zakelijk bericht" and sent["networks"]["instagram"]["text"] == "Nieuwe collectie!"
    assert sent["networks"]["instagram"]["type"] == "photo" and sent["networks"]["instagram"]["media"][0]["id"] == "m1"
    assert {a["id"] for a in sent["accounts"]} == {"a1", "a2", "a3"} and all(a["scheduled_at"].endswith("Z") for a in sent["accounts"])
    assert any(c[1] == "/media" and c[3] for c in fake.calls)  # the file went up
    assert admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json").status_code == 409  # not twice
    assert admin.patch(SOC + f"admin/posts/{p['id']}", {"text": "x"}, format="json").status_code == 409  # a planned post is changed at Publer


def test_rules_before_sending(both, admin, fake):
    admin.post(SOC + "admin/accounts/sync")
    ig = [a["id"] for a in admin.get(SOC + "admin/accounts").json()["items"] if a["provider"] == "instagram"][:1]
    p = admin.post(SOC + "admin/posts", {"text": "Alleen tekst", "targets": ig}, format="json").json()
    assert admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "schedule"}, format="json").status_code == 400  # no time
    r = admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json")
    assert r.status_code == 502 and "afbeelding" in r.json()["detail"]  # Instagram needs a picture
    assert admin.get(SOC + "admin/posts").json()["items"][0]["status"] == "failed"
    q = admin.post(SOC + "admin/posts", {"text": "Zonder account"}, format="json").json()
    assert admin.post(SOC + f"admin/posts/{q['id']}/send", {"mode": "now"}, format="json").status_code == 400


def test_publishing_now_waits_for_the_job_and_a_failure_is_shown(both, admin, fake):
    admin.post(SOC + "admin/accounts/sync")
    li = [a["id"] for a in admin.get(SOC + "admin/accounts").json()["items"] if a["provider"] == "linkedin"]
    fake.job = {"data": {"status": "working"}}
    p = admin.post(SOC + "admin/posts", {"text": "Nu!", "targets": li}, format="json").json()
    r = admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json").json()
    assert r["status"] == "publishing" and any(c[1] == "/posts/schedule/publish" for c in fake.calls)
    fake.job = {"data": {"status": "complete", "result": {"payload": {"failures": {"a3": "Token expired"}}}}}
    assert admin.post(SOC + "admin/refresh").json()["changed"] == 1
    got = admin.get(SOC + "admin/posts").json()["items"][0]
    assert got["status"] == "failed" and "Token expired" in got["results"]["error"]


def test_a_post_can_be_added_to_the_news_as_well(both, admin, fake):
    admin.post(SOC + "admin/accounts/sync")
    li = [a["id"] for a in admin.get(SOC + "admin/accounts").json()["items"] if a["provider"] == "linkedin"]
    p = admin.post(SOC + "admin/posts", {"text": "Groot nieuws", "targets": li, "to_news": True, "news": {"title": "Groot nieuws op het nieuws", "summary": "Kort", "body": "<p>Lang verhaal</p>", "tags": ["nieuws"]}}, format="json").json()
    assert admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json").status_code == 200
    got = admin.get(SOC + "admin/posts").json()["items"][0]
    assert got["news"]["url"] == "/nieuws/groot-nieuws-op-het-nieuws"
    pub = APIClient().get(NEWS + "posts/groot-nieuws-op-het-nieuws").json()
    assert pub["title"] == "Groot nieuws op het nieuws" and pub["tags"] == ["nieuws"]
    feed = APIClient().get(SOC + "feed").json()["items"]
    assert feed and feed[0]["text"] == "Groot nieuws" and feed[0]["news_url"] == "/nieuws/groot-nieuws-op-het-nieuws"


def test_the_ai_writes_a_text_per_platform_and_a_news_post_and_credit_is_respected(both, admin, fake, monkeypatch):
    from apps.integrations import ai

    admin.post(SOC + "admin/accounts/sync")
    answer = '{"posts": {"instagram": "Hoi #zomer", "linkedin": "Zakelijk", "pinterest-x": "nee"}, "title": "Zomer", "news": {"title": "Zomer is er", "summary": "s", "html": "<p>Tekst</p><script>x()</script>", "tags": ["zomer"]}}'
    monkeypatch.setattr(ai, "claude", lambda *a, **k: answer)
    r = admin.post(SOC + "admin/ai", {"topic": "Zomercollectie", "networks": ["instagram", "linkedin"], "with_news": True}, format="json")
    assert r.status_code == 200, r.content
    j = r.json()
    assert set(j["texts"]) == {"instagram", "linkedin"} and j["news"]["title"] == "Zomer is er" and "<script" not in j["news"]["body"]
    assert admin.post(SOC + "admin/ai", {"topic": ""}, format="json").status_code == 400

    def no_credit(*a, **k):
        raise ValueError("Je AI-tegoed is op.")

    monkeypatch.setattr(ai, "claude", no_credit)
    assert admin.post(SOC + "admin/ai", {"topic": "x"}, format="json").status_code == 402  # the credit gate stops it
    monkeypatch.setattr(ai, "claude", lambda *a, **k: "geen json")
    assert admin.post(SOC + "admin/ai", {"topic": "x"}, format="json").status_code == 502


def test_without_a_key_nothing_goes_to_publer(both, admin):
    from apps.plugins import installer

    row = both["social-media"]
    row.config = {}
    row.save()
    assert admin.get(SOC + "admin/overview").json()["configured"] is False
    r = admin.post(SOC + "admin/test")
    assert r.status_code == 502 and "API-sleutel" in r.json()["detail"]
    assert APIClient().get(SOC + "admin/posts").status_code in (401, 403)


def test_the_news_has_standard_presentations_that_can_be_changed_reset_and_made(both, admin):
    items = admin.get(NEWS + "admin/designs").json()
    layouts = {d["layout"] for d in items["items"]}
    assert {"grid", "list", "magazine", "feature", "headlines", "slider", "timeline", "ticker"} <= layouts and all(d["preset"] for d in items["items"])
    mag = [d for d in items["items"] if d["slug"] == "magazine"][0]
    r = admin.patch(NEWS + f"admin/designs/{mag['id']}", {"layout": "feature", "columns": 4, "limit": 3, "fields": ["image", "date", "nonsense"], "title": "Wat is er nieuw", "more_url": "/nieuws"}, format="json")
    assert r.status_code == 200 and r.json()["layout"] == "feature" and r.json()["fields"] == ["image", "date"] and r.json()["columns"] == 4
    assert admin.patch(NEWS + f"admin/designs/{mag['id']}", {"layout": "kaleidoscope"}, format="json").status_code == 400
    assert admin.patch(NEWS + f"admin/designs/{mag['id']}", {"more_url": "javascript:alert(1)"}, format="json").status_code == 400
    assert admin.post(NEWS + f"admin/designs/{mag['id']}/reset").json()["layout"] == "magazine"  # back to how it was made
    own = admin.post(NEWS + "admin/designs", {"name": "Zomernieuws", "layout": "timeline", "tag": "zomer", "limit": 2, "sort": "old"}, format="json").json()
    assert own["slug"] == "zomernieuws" and not own["preset"]
    assert admin.delete(NEWS + f"admin/designs/{mag['id']}").status_code == 409  # a standard form is not deleted
    assert admin.delete(NEWS + f"admin/designs/{own['id']}").status_code == 200
    from apps.plugins import runtime

    keys = {p["key"] for _, pr in runtime.providers("parts") for p in (pr() if callable(pr) else pr)}
    assert "nieuws-zomernieuws" not in keys and "nieuws-magazine" in keys
    admin.patch(NEWS + f"admin/designs/{mag['id']}", {"active": False}, format="json")
    keys = {p["key"] for _, pr in runtime.providers("parts") for p in (pr() if callable(pr) else pr)}
    assert "nieuws-magazine" not in keys  # off = not available as an object


def test_a_presentation_selects_by_tag_sorts_and_limits(both, admin):
    for title, tag, day in (("A", "zomer", 1), ("B", "winter", 2), ("C", "zomer", 3)):
        admin.post(NEWS + "admin/posts", {"title": title, "status": "published", "tags": tag, "publish_at": f"2020-01-0{day}T10:00:00Z"}, format="json")
    admin.post(NEWS + "admin/designs", {"name": "Zomer", "layout": "headlines", "tag": "zomer", "limit": 1, "sort": "old"}, format="json")
    r = APIClient().get(NEWS + "posts?design=zomer").json()
    assert [x["title"] for x in r["items"]] == ["A"] and r["design"]["layout"] == "headlines" and r["paged"] is False and r["total"] == 2
    allp = APIClient().get(NEWS + "posts?design=all").json()
    assert [x["title"] for x in allp["items"]] == ["C", "B", "A"] and allp["design"]["search"] is True and allp["paged"] is True  # newest first, with a search field
    assert APIClient().get(NEWS + "posts?design=bestaatniet").json()["design"]["slug"] == ""  # an unknown presentation: the default form


def use_service(name, **extra):
    from apps.plugins import installer
    from apps.plugins.models import Plugin

    row = Plugin.objects.get(name="social-media")
    installer.save_config(row, {"provider": name, "api_key": "k", **extra})


class FakePostiz:
    def __init__(self):
        self.calls = []

    def __call__(self, method, path, body=None, files=None, timeout=60):
        self.calls.append((method, path, body, bool(files)))
        if path == "/integrations":
            return [{"id": "i1", "identifier": "instagram", "name": "shop_nl", "picture": "", "disabled": False}, {"id": "i2", "identifier": "linkedin-page", "name": "Shop BV", "disabled": False},
                    {"id": "i3", "identifier": "x", "name": "shop", "disabled": False}, {"id": "i4", "identifier": "discord", "name": "chat", "disabled": False}, {"id": "i5", "identifier": "facebook", "name": "off", "disabled": True},
                    {"id": "i6", "identifier": "youtube", "name": "tube", "disabled": False}]
        if path == "/upload":
            return {"id": "up1", "path": "https://cdn.example/p.png"}
        if path == "/posts":
            return [{"postId": "pz1", "integration": "i1"}]
        raise AssertionError(path)


class FakeAyr:
    def __init__(self):
        self.calls = []

    def __call__(self, method, path, body=None, files=None, timeout=60):
        self.calls.append((method, path, body, bool(files)))
        if path == "/user":
            return {"title": "Shop", "displayNames": [{"platform": "instagram", "displayName": "shop_nl", "userImage": ""}, {"platform": "twitter", "username": "shop"}, {"platform": "gmb", "displayName": "Winkel"}]}
        if path == "/media/upload":
            return {"id": "m", "url": "https://images.ayrshare.com/x.png"}
        if path == "/post":
            return {"status": "success", "id": f"ay{len(self.calls)}", "postIds": []}
        raise AssertionError(path)


def test_postiz_lists_channels_and_posts_with_the_settings_of_each_network(both, admin):
    from apps.plugins import runtime

    use_service("Postiz")
    fake = FakePostiz()
    runtime.provider("social").http = fake
    assert admin.get(SOC + "admin/overview").json()["service"] == "postiz"
    assert admin.get(SOC + "admin/overview").json()["configured"] is True  # Postiz needs no workspace
    assert admin.post(SOC + "admin/test").json()["workspaces"][0]["name"] == "Postiz"
    assert admin.post(SOC + "admin/accounts/sync").json()["count"] == 4  # discord is no network of this plugin and one channel is switched off at Postiz
    accs = admin.get(SOC + "admin/accounts").json()["items"]
    assert sorted(a["provider"] for a in accs) == ["instagram", "linkedin", "twitter", "youtube"]  # linkedin-page and x are normalised
    ids = [a["id"] for a in accs if a["provider"] in ("instagram", "twitter")]
    pic = a_picture()
    p = admin.post(SOC + "admin/posts", {"text": "Hallo", "media": [{"id": pic.id}], "targets": ids}, format="json").json()
    r = admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["status"] == "published" and r.json()["results"]["error"] == ""  # answered at once
    sent = [c for c in fake.calls if c[1] == "/posts"][0][2]
    assert sent["type"] == "now" and {x["settings"]["__type"] for x in sent["posts"]} == {"instagram", "x"}
    assert [x for x in sent["posts"] if x["settings"]["__type"] == "x"][0]["settings"]["who_can_reply_post"] == "everyone"
    assert sent["posts"][0]["value"][0]["image"][0] == {"id": "up1", "path": "https://cdn.example/p.png"}
    assert admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "now"}, format="json").status_code == 409
    yt = [a["id"] for a in accs if a["provider"] == "youtube"]
    q = admin.post(SOC + "admin/posts", {"text": "Film", "media": [{"id": pic.id}], "targets": yt}, format="json").json()
    r2 = admin.post(SOC + f"admin/posts/{q['id']}/send", {"mode": "now"}, format="json")
    assert r2.status_code == 502 and "Publer" in r2.json()["detail"]  # YouTube needs settings that this plugin does not give Postiz


def test_ayrshare_groups_the_networks_by_text_and_sends_public_media_urls(both, admin):
    from apps.plugins import runtime

    use_service("Ayrshare")
    fake = FakeAyr()
    runtime.provider("social").http = fake
    assert admin.post(SOC + "admin/test").json()["workspaces"][0]["name"] == "Shop"
    assert admin.post(SOC + "admin/accounts/sync").json()["count"] == 3
    accs = admin.get(SOC + "admin/accounts").json()["items"]
    assert sorted(a["provider"] for a in accs) == ["google", "instagram", "twitter"]
    pic = a_picture()
    when = (__import__("django.utils.timezone", fromlist=["now"]).now() + timedelta(days=2)).isoformat()
    p = admin.post(SOC + "admin/posts", {"text": "Algemeen", "texts": {"twitter": "Kort"}, "media": [{"id": pic.id}], "targets": [a["id"] for a in accs], "scheduled_at": when}, format="json").json()
    r = admin.post(SOC + f"admin/posts/{p['id']}/send", {"mode": "schedule"}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["status"] == "scheduled"
    posts = [c[2] for c in fake.calls if c[1] == "/post"]
    assert len(posts) == 2  # two texts = two calls
    by = {x["post"]: x for x in posts}
    assert by["Kort"]["platforms"] == ["twitter"] and sorted(by["Algemeen"]["platforms"]) == ["gmb", "instagram"]
    assert by["Algemeen"]["mediaUrls"] == ["https://images.ayrshare.com/x.png"] and by["Algemeen"]["scheduleDate"].endswith("Z")


def test_the_service_is_chosen_in_the_settings_and_errors_are_readable(both, admin):
    from apps.plugins import runtime

    use_service("Postiz", base_url="javascript:alert(1)")
    r = admin.post(SOC + "admin/test")
    assert r.status_code == 502 and "https://" in r.json()["detail"]
    use_service("Nonsense")
    assert admin.get(SOC + "admin/overview").json()["service"] == "publer"  # an unknown choice = Publer
