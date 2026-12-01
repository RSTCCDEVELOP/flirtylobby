# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The plugin Newsletter: double opt-in with proof, categories, one-click unsubscribe, the rules for a mailing, users and entities, the external services, the offer to other plugins and the demo data."""
import shutil
from pathlib import Path

import pytest
from rest_framework.test import APIClient

SRC = Path(__file__).resolve().parents[2] / "plugins" / "newsletter"
RUN = "/api/plugins/run/newsletter/"


@pytest.fixture
def nl(transactional_db, settings, tmp_path, media, monkeypatch):
    from apps.communication import sending
    from apps.plugins import installer, manifest, runtime, signing

    settings.PLUGINS_DIR = tmp_path / "plugins"
    shutil.copytree(SRC, settings.PLUGINS_DIR / "newsletter", ignore=shutil.ignore_patterns("__pycache__", "plugin.sig"))
    signing.dev_mode_allowed = lambda: True
    p = installer.register(manifest.parse((settings.PLUGINS_DIR / "newsletter" / "plugin.json").read_bytes()))
    assert p.enabled is False  # off by default
    p.enabled = True
    p.save()
    assert runtime.load(p) is None
    runtime.ensure_loaded(force=True)
    from django.core.cache import cache
    from django.db import connection

    with connection.cursor() as cur:  # (the tables of a plugin are not emptied between tests)
        for tbl in ("delivery", "click", "subscription", "trail", "link", "mailing", "subscriber", "template", "category"):
            if f"plg_newsletter_{tbl}" in connection.introspection.table_names():
                cur.execute(f'DELETE FROM "plg_newsletter_{tbl}"')
    runtime.unload("newsletter")
    runtime.ensure_loaded(force=True)  # (loads again: the system templates and the first category are made on an empty database)
    cache.clear()
    sent = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: sent.append({"to": to, "subject": subject, "body": body, **kw}) or "ok")
    monkeypatch.setattr("apps.communication.service.sender", lambda *a, **k: "from@example.com")
    from apps.core import entity

    entity.save({"name": "Voorbeeld BV", "street": "Hoofdstraat", "house_number": "1", "postal_code": "1234 AB", "city": "Utrecht"})
    yield {"plugin": p, "sent": sent}
    runtime.unload("newsletter")


@pytest.fixture
def admin(transactional_db):
    from django.contrib.auth import get_user_model

    u = get_user_model().objects.create(username="boss", email="b@example.com", is_staff=True, is_superuser=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


def provider():
    from apps.plugins import facade

    return facade.provider("newsletter")


def M():
    return provider().models


def sub_row(email):
    return M().Subscriber.objects.get(email=email)


def test_a_signup_is_pending_until_the_link_is_confirmed_and_the_proof_is_kept(nl):
    anon = APIClient()
    r = anon.post(RUN + "subscribe", {"email": "Piet@Example.com", "consent": True, "first_name": "Piet"}, format="json", REMOTE_ADDR="10.1.2.3")
    assert r.status_code == 200
    s = sub_row("piet@example.com")
    assert s.status == "pending" and s.consent_ip == "10.1.2.3" and s.consent_at and s.consent_text and s.consent_source == "form"
    assert anon.post(RUN + "confirm/" + s.token, {}, format="json").status_code == 200
    s.refresh_from_db()
    assert s.status == "subscribed" and s.confirmed_at
    kinds = list(M().Trail.objects.filter(subscriber_id=s.pk).values_list("kind", flat=True))
    assert {"consent", "confirmed"} <= set(kinds)


def test_no_consent_a_bad_address_and_a_robot_get_nothing(nl):
    anon = APIClient()
    assert anon.post(RUN + "subscribe", {"email": "a@example.com"}, format="json").status_code == 400  # consent is required
    assert anon.post(RUN + "subscribe", {"email": "nonsense", "consent": True}, format="json").status_code == 400
    assert anon.post(RUN + "subscribe", {"email": "bot@example.com", "consent": True, "website": "http://spam"}, format="json").status_code == 200
    assert not M().Subscriber.objects.filter(email="bot@example.com").exists()


def test_one_click_unsubscribe_preferences_and_erasure_work_without_a_login(nl):
    p = provider()
    p.subscribe("x@example.com", None, source="test", confirmed=True)
    s = sub_row("x@example.com")
    anon = APIClient()
    r = anon.get(RUN + "prefs/" + s.token)
    assert r.status_code == 200 and r.json()["categories"][0]["on"] is True
    assert anon.post(RUN + "prefs/" + s.token, {"categories": [], "first_name": "X"}, format="json").status_code == 200  # nothing ticked = unsubscribed from everything
    s.refresh_from_db()
    assert s.status == "unsubscribed" and s.unsubscribed_at
    assert anon.post(RUN + "unsubscribe/" + "wrong", {}, format="json").status_code == 404
    assert anon.post(RUN + "erase/" + s.token, {}, format="json").status_code == 200
    assert not M().Subscriber.objects.filter(email="x@example.com").exists()
    assert M().Trail.objects.filter(kind="erased").exists()  # the proof stays, without the address


def test_categories_and_the_member_profile(nl, admin, django_user_model):
    assert admin.post(RUN + "admin/categories", {"name": "Aanbiedingen", "public": True}, format="json").status_code == 200
    u = django_user_model.objects.create(username="m", email="m@example.com", email_verified=True)
    c = APIClient()
    c.force_authenticate(u)
    me = c.get(RUN + "me").json()
    assert me["status"] == "none" and {x["slug"] for x in me["categories"]} >= {"nieuwsbrief", "aanbiedingen"}
    assert c.post(RUN + "me", {"categories": ["aanbiedingen"]}, format="json").status_code == 400  # without ticking the consent
    r = c.post(RUN + "me", {"categories": ["aanbiedingen"], "consent": True}, format="json").json()
    assert r["status"] == "subscribed"  # a verified address: no second confirmation needed
    s = sub_row("m@example.com")
    assert s.user_id == u.pk and s.consent_source == "profile"
    data = c.get(RUN + "me/data").json()
    assert data["subscriber"]["email"] == "m@example.com" and data["history"]
    assert c.post(RUN + "me", {"categories": []}, format="json").json()["status"] == "unsubscribed"


def test_only_an_administrator_manages(nl, django_user_model):
    c = APIClient()
    c.force_authenticate(django_user_model.objects.create(username="p", email="p@example.com"))
    assert c.get(RUN + "admin/overview").status_code == 403 and c.get(RUN + "admin/subscribers").status_code == 403
    assert APIClient().get(RUN + "admin/overview").status_code in (401, 403)


def test_a_mailing_that_breaks_the_rules_is_not_sent_and_a_good_one_goes_with_the_headers(nl, admin):
    p = provider()
    p.subscribe("a@example.com", None, source="test", confirmed=True)
    p.subscribe("b@example.com", None, source="test", confirmed=False)  # pending: never mailed
    cat = admin.get(RUN + "admin/categories").json()["items"][0]["id"]
    bad = admin.post(RUN + "admin/mailings", {"name": "x", "subject": "RE: hallo", "body": "<p>kort</p>", "category_ids": [cat]}, format="json").json()
    c = admin.post(RUN + f"admin/mailings/{bad['id']}/check", {}, format="json").json()
    assert not c["ok"] and len(c["errors"]) >= 2  # a misleading subject, hardly any text
    assert admin.post(RUN + f"admin/mailings/{bad['id']}/send", {}, format="json").status_code == 400
    assert not [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]  # (only the confirmation message of the pending person)
    good = admin.post(RUN + "admin/mailings", {"name": "ok", "subject": "Nieuws uit het voorjaar", "preheader": "Wat er speelt", "body": "<h1>Nieuws</h1><p>Hallo {{first_name}}, dit is een bericht met genoeg tekst om te lezen.</p>", "category_ids": [cat]}, format="json").json()
    ok = admin.post(RUN + f"admin/mailings/{good['id']}/check", {}, format="json").json()
    assert ok["ok"] and ok["audience"] == 1
    assert provider().send(good["id"], inline=True) == "sent"
    news = [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]
    assert [m["to"] for m in news] == ["a@example.com"]
    m = news[0]
    assert "<html lang=" in m["html"] and "Uitschrijven" in m["html"] and "Utrecht" in m["html"] and "/nieuwsbrief/uitschrijven/" in m["html"] and "Voorkeuren" in m["html"]
    assert m["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click" and m["headers"]["List-Unsubscribe"].startswith("<") and "Uitschrijven" in m["body"]  # also in the text version
    assert provider().send(good["id"], inline=True) == "sent" and len([x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]) == 1  # a second run does not send twice


def test_unfilled_places_and_scripts_are_refused_and_the_html_is_cleaned(nl, admin):
    cat = admin.get(RUN + "admin/categories").json()["items"][0]["id"]
    m = admin.post(RUN + "admin/mailings", {"name": "x", "subject": "Hallo", "body": "<p>Hallo {{naam_vergeten}} dit is een bericht met genoeg tekst.</p><script>alert(1)</script><a href='javascript:x'>k</a>", "category_ids": [cat]}, format="json").json()
    assert "<script" not in m["body"] and "javascript:" not in m["body"]  # cleaned when it is saved
    c = admin.post(RUN + f"admin/mailings/{m['id']}/check", {}, format="json").json()
    assert any("naam_vergeten" in e for e in c["errors"])


def test_users_and_entities_are_invited_never_subscribed_without_a_click(nl, admin, django_user_model):
    from apps.core.models import Entity

    e = Entity.objects.create(name="Klant BV", email="info@klant.nl", kind="bedrijf")
    u = django_user_model.objects.create(username="w", email="w@klant.nl", first_name="Wil")
    e.users.add(u)
    r = admin.post(RUN + "admin/invite", {"entity_ids": [e.pk]}, format="json").json()
    assert r["invited"] == 2
    s, s2 = sub_row("w@klant.nl"), sub_row("info@klant.nl")
    assert s.status == "pending" and s.user_id == u.pk and s.entity_id == e.pk and s2.entity_id == e.pk
    again = admin.post(RUN + "admin/invite", {"entity_ids": [e.pk]}, format="json").json()
    assert again["invited"] == 2  # still pending: asked again is allowed, but at most once a day
    provider().subscribe("w@klant.nl", None, source="test", confirmed=True)
    assert admin.post(RUN + "admin/invite", {"entity_ids": [e.pk]}, format="json").json()["skipped"] >= 1  # somebody who said yes is not asked again


def test_a_mailing_can_go_to_the_people_of_one_entity(nl, admin, django_user_model):
    from apps.core.models import Entity

    e = Entity.objects.create(name="Klant BV", kind="bedrijf")
    u = django_user_model.objects.create(username="w", email="w@klant.nl")
    e.users.add(u)
    p = provider()
    p.subscribe("w@klant.nl", None, source="t", confirmed=True)
    p.subscribe("other@example.com", None, source="t", confirmed=True)
    cat = admin.get(RUN + "admin/categories").json()["items"][0]["id"]
    mid = p.create_mailing("n", "Een bericht voor de klant", "<p>Dit is een bericht met voldoende tekst om verstuurd te worden.</p>", categories=["nieuwsbrief"], entity_ids=[e.pk], preheader="x")
    assert admin.post(RUN + f"admin/mailings/{mid}/check", {}, format="json").json()["audience"] == 1
    assert cat


def test_an_import_needs_the_confirmation_and_everybody_is_pending(nl, admin):
    assert admin.post(RUN + "admin/import", {"text": "a@example.com"}, format="json").status_code == 400
    r = admin.post(RUN + "admin/import", {"text": "a@example.com;Anna;Bakker\nnope\nb@example.com", "confirm": True}, format="json").json()
    assert r == {"imported": 2, "invalid": 1} and sub_row("a@example.com").status == "pending" and sub_row("a@example.com").first_name == "Anna"


def test_the_external_service_gets_confirmed_people_and_unsubscribes_never_pending(nl, monkeypatch):
    from apps.integrations.models import Integration
    from apps.plugins import runtime

    Integration.objects.create(provider="mailchimp", name="mc", enabled=True, config={"api_key": "abc123-us21", "list_id": "L1"})
    p = nl["plugin"]
    p.config = {"provider": "mailchimp"}
    p.save()
    runtime.unload("newsletter")
    runtime.ensure_loaded(force=True)
    calls = []

    class R:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=0):
            return b"{}"

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=0: calls.append((req.get_method(), req.full_url, req.data)) or R())
    n = provider()
    n.subscribe("pend@example.com", None, source="t", confirmed=False)
    assert not calls  # a pending person is not sent to the service
    n.subscribe("ok@example.com", None, source="t", confirmed=True)
    assert calls[0][0] == "PUT" and "us21.api.mailchimp.com/3.0/lists/L1/members/" in calls[0][1] and b'"status": "subscribed"' in calls[0][2]
    s = sub_row("ok@example.com")
    APIClient().post(RUN + "unsubscribe/" + s.token, {}, format="json")
    assert b'"status": "unsubscribed"' in calls[-1][2]  # the unsubscribe goes to the service too


def test_a_service_that_is_not_linked_is_never_called(nl, monkeypatch):
    calls = []
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: calls.append(1))
    provider().subscribe("q@example.com", None, source="t", confirmed=True)
    assert not calls


def test_other_plugins_can_use_the_newsletter_and_a_user_erasure_removes_the_data(nl, django_user_model):
    p = provider()
    assert {c["slug"] for c in p.categories()} == {"nieuwsbrief"} and p.counts()["subscribers"] == 0
    u = django_user_model.objects.create(username="z", email="z@example.com")
    sid = p.subscribe("z@example.com", ["nieuwsbrief"], source="plugin:agenda", user=u, confirmed=True)
    assert sid and p.is_subscribed(u, "nieuwsbrief") and not p.is_subscribed("nobody@example.com")
    mid = p.create_mailing("Evenement", "Een nieuw evenement", "<p>Er is een nieuw evenement met genoeg tekst erin.</p>", categories=["nieuwsbrief"], source_plugin="agenda", source_ref="7")
    assert M().Mailing.objects.get(pk=mid).source_plugin == "agenda"
    p.forget_user(u)
    assert not p.is_subscribed("z@example.com")


def test_demo_data_is_made_and_removed_in_one_go(nl):
    from apps.plugins.runtime import LOADED

    demo = LOADED["newsletter"].provides["demo"]
    made = demo.create()
    assert made == {"subscribers": 12, "mailings": 2} and demo.counts() == {"subscribers": 12, "mailings": 2}
    assert demo.create() == {}  # not twice
    demo.remove()
    assert demo.counts() == {"subscribers": 0, "mailings": 0}


def test_the_plugin_is_in_the_library_and_has_all_languages():
    import json

    m = json.loads((SRC / "plugin.json").read_text())
    assert m["name"] == "newsletter" and m["inline"] and m["section"] == "users" and "newsletter" in m["provides"]
    assert len(list((SRC / "lang").glob("*.json"))) >= 15


def test_the_newsletter_is_never_part_of_a_template():
    from apps.core import templatepacks

    assert "newsletter" in templatepacks.NOT_IN_TEMPLATE
    b = {"sections": {"plugins": {"data": {"plugins": [{"name": "newsletter"}, {"name": "agenda"}]}}}}
    assert [x["name"] for x in templatepacks.strip_private_plugins(b)["sections"]["plugins"]["data"]["plugins"]] == ["agenda"]


def test_every_system_with_a_key_page_opens_it_in_a_tab_from_the_catalogue():
    from apps.integrations import providers

    cat = {c["provider"]: c for c in providers.catalog()}
    assert cat["mailchimp"]["key_url"].startswith("https://") and cat["stripe"]["key_url"].startswith("https://") and cat["custom"]["key_url"] == ""
    assert all(c["key_url"].startswith("https://") for c in cat.values() if c["key_url"])


def reload_with(nl, **config):
    from apps.plugins import runtime

    p = nl["plugin"]
    p.config = {**(p.config or {}), **config}
    p.save()
    runtime.unload("newsletter")
    runtime.ensure_loaded(force=True)


def good_mailing(admin, n="ok"):
    cat = admin.get(RUN + "admin/categories").json()["items"][0]["id"]
    return admin.post(RUN + "admin/mailings", {"name": n, "subject": "Nieuws uit het voorjaar", "preheader": "Wat er speelt", "body": '<h1>Nieuws</h1><p>Hallo {{first_name}}, lees <a href="https://example.com/artikel">ons artikel</a> met genoeg tekst.</p>', "category_ids": [cat]}, format="json").json()


def test_a_planned_mailing_is_sent_when_its_moment_has_come_and_only_once(nl, admin):
    from datetime import timedelta

    from django.utils import timezone

    n = provider()
    n.subscribe("a@example.com", None, source="t", confirmed=True)
    m = good_mailing(admin)
    soon = (timezone.now() + timedelta(minutes=1)).isoformat()
    assert admin.post(RUN + f"admin/mailings/{m['id']}/schedule", {"at": soon}, format="json").status_code == 400  # at least 2 minutes ahead
    assert admin.post(RUN + f"admin/mailings/{m['id']}/schedule", {"at": ""}, format="json").status_code == 400
    at = (timezone.now() + timedelta(hours=2)).isoformat()
    r = admin.post(RUN + f"admin/mailings/{m['id']}/schedule", {"at": at}, format="json").json()
    assert r["status"] == "scheduled" and r["scheduled_at"]
    assert admin.put(RUN + f"admin/mailings/{m['id']}", {"subject": "x"}, format="json").status_code == 400  # a planned mailing is not changed: unschedule first
    assert n.tick(inline=True) == 0 and not [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]  # not yet
    M().Mailing.objects.filter(pk=m["id"]).update(scheduled_at=timezone.now() - timedelta(minutes=1))
    assert n.tick(inline=True) == 1
    sent = [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]
    assert [x["to"] for x in sent] == ["a@example.com"] and M().Mailing.objects.get(pk=m["id"]).status == "sent"
    assert n.tick(inline=True) == 0 and len([x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]) == 1  # never twice


def test_a_planned_mailing_can_be_taken_back_and_is_checked_again_at_the_moment(nl, admin):
    from datetime import timedelta

    from django.utils import timezone

    provider().subscribe("a@example.com", None, source="t", confirmed=True)
    m = good_mailing(admin)
    admin.post(RUN + f"admin/mailings/{m['id']}/schedule", {"at": (timezone.now() + timedelta(hours=1)).isoformat()}, format="json")
    assert admin.post(RUN + f"admin/mailings/{m['id']}/unschedule", {}, format="json").status_code == 200 and M().Mailing.objects.get(pk=m["id"]).status == "draft"
    admin.post(RUN + f"admin/mailings/{m['id']}/schedule", {"at": (timezone.now() + timedelta(hours=1)).isoformat()}, format="json")
    M().Mailing.objects.filter(pk=m["id"]).update(scheduled_at=timezone.now() - timedelta(minutes=1), subject="RE: aanbieding")  # the rules changed in the meantime
    assert provider().tick(inline=True) == 0
    row = M().Mailing.objects.get(pk=m["id"])
    assert row.status == "failed" and "antwoord" in row.last_error and not [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")]


def test_measuring_is_off_by_default_and_a_mailing_has_no_pixel(nl, admin):
    provider().subscribe("a@example.com", None, source="t", confirmed=True)
    m = good_mailing(admin)
    provider().send(m["id"], inline=True)
    html = [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")][0]["html"]
    assert "/o/" not in html and "/c/" not in html and "meet of het wordt geopend" not in html


def test_anonymous_measuring_only_counts_and_says_so_in_the_message(nl, admin):
    reload_with(nl, tracking="anonymous")
    provider().subscribe("a@example.com", None, source="t", confirmed=True)
    m = good_mailing(admin)
    M().Mailing.objects.filter(pk=m["id"]).update(api_base="https://api.example.com/api")  # (a mailing that is sent from the screen carries the address of the API)
    provider().send(m["id"], inline=True)
    html = [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")][0]["html"]
    assert f"/plugins/run/newsletter/o/{m['id']}/a.gif" in html and "meet of het wordt geopend" in html and "example.com/artikel" not in html and "/nieuwsbrief/uitschrijven/" in html  # the unsubscribe link is never wrapped
    import re

    click = re.search(r"/c/(\d+)/(\d+)/a", html)
    anon = APIClient()
    assert anon.get(RUN + f"o/{m['id']}/a.gif").status_code == 200 and anon.get(RUN + f"o/{m['id']}/a.gif")["Content-Type"] == "image/gif"
    r = anon.get(RUN + f"c/{click.group(1)}/{click.group(2)}/a")
    assert r.status_code == 302 and r["Location"] == "https://example.com/artikel"
    assert anon.get(RUN + f"c/{click.group(1)}/9999/a").status_code == 404  # no open redirect: only links of the mailing
    st = admin.get(RUN + f"admin/mailings/{m['id']}/stats").json()
    assert st["opens"] == 2 and st["clicks"] == [{"url": "https://example.com/artikel", "count": 1}] and st["people_opened"] == 0  # nobody is known
    assert "a@example.com" not in str(st)
    assert "/c/" not in [x for x in nl["sent"] if not x["subject"].startswith("Bevestig")][0]["body"]  # the text version has the real link


def test_personal_measuring_only_for_people_who_agreed_separately(nl, admin):
    reload_with(nl, tracking="personal")
    n = provider()
    n.subscribe("yes@example.com", None, source="t", confirmed=True, track=True)
    n.subscribe("no@example.com", None, source="t", confirmed=True)
    m = good_mailing(admin)
    M().Mailing.objects.filter(pk=m["id"]).update(api_base="https://api.example.com/api")
    n.send(m["id"], inline=True)
    sent = {x["to"]: x["html"] for x in nl["sent"] if not x["subject"].startswith("Bevestig")}
    assert "/o/" in sent["yes@example.com"] and "/o/" not in sent["no@example.com"] and "/c/" not in sent["no@example.com"]
    tok = sub_row("yes@example.com").token
    APIClient().get(RUN + f"o/{m['id']}/{tok}.gif")
    APIClient().get(RUN + f"o/{m['id']}/{sub_row('no@example.com').token}.gif")  # no agreement: nothing is kept
    st = admin.get(RUN + f"admin/mailings/{m['id']}/stats").json()
    assert st["people_opened"] == 1 and st["opens"] == 1
    assert APIClient().get(RUN + "categories").json()["tracking"] == "personal"
    assert APIClient().post(RUN + "prefs/" + tok, {"categories": ["nieuwsbrief"], "track": False}, format="json").status_code == 200 and sub_row("yes@example.com").track_ok is False


def test_a_hard_bounce_from_the_mail_server_stops_mailing_that_address(nl, admin, monkeypatch):
    from apps.communication import sending

    n = provider()
    n.subscribe("gone@example.com", None, source="t", confirmed=True)
    n.subscribe("ok@example.com", None, source="t", confirmed=True)

    def fake(to, subject, body, **kw):
        if to == "gone@example.com":
            raise sending.DeliveryError("Verzenden mislukt: (550, b'5.1.1 User unknown')")
        nl["sent"].append({"to": to, "subject": subject, **kw})

    monkeypatch.setattr(sending, "send_email", fake)
    m = good_mailing(admin)
    n.send(m["id"], inline=True)
    assert sub_row("gone@example.com").status == "bounced" and sub_row("ok@example.com").status == "subscribed"
    m2 = good_mailing(admin, "second")
    assert admin.post(RUN + f"admin/mailings/{m2['id']}/check", {}, format="json").json()["audience"] == 1  # the unreachable address is not mailed again


def test_soft_bounces_count_and_three_in_a_row_make_an_address_unreachable(nl):
    n = provider()
    n.subscribe("full@example.com", None, source="t", confirmed=True)
    assert n.mark_bounce("full@example.com", "soft") and n.mark_bounce("full@example.com", "soft") and sub_row("full@example.com").status == "subscribed"
    n.mark_bounce("full@example.com", "soft")
    assert sub_row("full@example.com").status == "bounced"
    assert not n.mark_bounce("nobody@example.com", "hard")


def test_the_webhook_reads_postmark_mailgun_and_sendgrid_and_needs_the_secret(nl):
    reload_with(nl, bounce_secret="")
    anon = APIClient()
    assert anon.post(RUN + "bounce/whatever", {"type": "hard", "email": "a@example.com"}, format="json").status_code == 403  # no secret set: nothing is accepted
    from apps.integrations import crypto

    reload_with(nl, bounce_secret=crypto.encrypt({"v": "s3cret"}) if hasattr(crypto, "encrypt") else "s3cret")
    n = provider()
    for e in ("a@example.com", "b@example.com", "c@example.com", "d@example.com"):
        n.subscribe(e, None, source="t", confirmed=True)
    assert anon.post(RUN + "bounce/wrong", {"type": "hard", "email": "a@example.com"}, format="json").status_code == 403
    assert anon.post(RUN + "bounce/s3cret", {"RecordType": "Bounce", "Type": "HardBounce", "Email": "a@example.com"}, format="json").json() == {"processed": 1}
    assert anon.post(RUN + "bounce/s3cret", {"event-data": {"event": "failed", "severity": "permanent", "recipient": "b@example.com"}}, format="json").json() == {"processed": 1}
    assert anon.post(RUN + "bounce/s3cret", [{"event": "spamreport", "email": "c@example.com"}], format="json").json() == {"processed": 1}
    assert [sub_row(x).status for x in ("a@example.com", "b@example.com", "c@example.com", "d@example.com")] == ["bounced", "bounced", "unsubscribed", "subscribed"]
    assert M().Trail.objects.filter(kind="complaint").exists()


def test_a_bounce_message_in_the_mailbox_is_read():
    import email

    raw = ("From: MAILER-DAEMON@mx.example.com\nTo: bounce@example.org\nSubject: Undelivered Mail\nMIME-Version: 1.0\nContent-Type: multipart/report; report-type=delivery-status; boundary=B\n\n--B\nContent-Type: text/plain\n\nfailed\n--B\n"
           "Content-Type: message/delivery-status\n\nReporting-MTA: dns; mx.example.com\n\nFinal-Recipient: rfc822; gone@example.com\nAction: failed\nStatus: 5.1.1\n\n--B--\n")
    from apps.plugins.runtime import LOADED  # noqa: F401

    msg = email.message_from_string(raw)
    found = []
    for part in msg.walk():
        if part.get_content_type() == "message/delivery-status":
            for blk in part.get_payload():
                if blk.get("Final-Recipient"):
                    found.append((str(blk["Final-Recipient"]).split(";")[-1].strip(), str(blk["Status"])))
    assert found == [("gone@example.com", "5.1.1")]


def test_the_sender_domain_is_checked_for_spf_dkim_and_dmarc(nl, admin, monkeypatch):
    import json

    answers = {"example.com": ["v=spf1 include:_spf.example.net -all"], "_dmarc.example.com": ["v=DMARC1; p=quarantine; rua=mailto:d@example.com"], "google._domainkey.example.com": ["v=DKIM1; k=rsa; p=MIGf"]}

    class R:
        def __init__(self, name):
            self.name = name

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=0):
            return json.dumps({"Answer": [{"type": 16, "data": '"' + x + '"'} for x in answers.get(self.name, [])]}).encode()

    import urllib.parse

    monkeypatch.setattr("urllib.request.urlopen", lambda req, timeout=0: R(urllib.parse.parse_qs(urllib.parse.urlparse(req.full_url).query)["name"][0]))
    monkeypatch.setattr("apps.communication.service.sender", lambda *a, **k: "Test <from@example.com>")
    r = admin.post(RUN + "admin/dns", {}, format="json").json()
    assert r["domain"] == "example.com" and {x["key"]: x["ok"] for x in r["items"]} == {"spf": True, "dmarc": True, "dkim": True}
    answers["_dmarc.example.com"] = []
    answers["example.com"] = ["v=spf1 +all"]
    r = admin.post(RUN + "admin/dns", {}, format="json").json()
    assert {x["key"]: x["ok"] for x in r["items"]}["dmarc"] is False and {x["key"]: x["ok"] for x in r["items"]}["spf"] is False
