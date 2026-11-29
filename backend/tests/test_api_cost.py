# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The cost of an API link: price per request in euros -> tokens, counted per request, off when the credit is gone, one mail to the superadmin+ users."""
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.integrations import apicost
from apps.integrations.models import Integration

User = get_user_model()


def link(**kw):
    kw.setdefault("margin_pct", 0)  # (the tests count with the purchase price; the margin has its own test)
    o = Integration(name="KVK", slug="kvk", provider="kvk", enabled=True, **kw)
    o.config = {"api_key": "k", "omgeving": "production"}
    o.save()
    return o


@pytest.fixture
def mails(monkeypatch):
    sent = []
    from apps.communication import sending

    monkeypatch.setattr(sending, "send_email", lambda to, subject, text, **kw: sent.append((to, subject)))
    return sent


@pytest.fixture
def plus(db):
    return User.objects.create(username="sp", email="sp@x.nl", is_staff=True, is_superadmin_plus=True)


def client(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_euros_become_tokens_at_the_value_of_an_ai_token(db):
    val = apicost.eur_per_million()
    assert val > 0
    assert apicost.tokens_for(0) == 0
    one = apicost.tokens_for(Decimal("0.01"))
    assert one == int((Decimal("0.01") / val * 1_000_000).to_integral_value(rounding="ROUND_CEILING")) and one > 0
    assert apicost.tokens_for(Decimal("0.000000001")) == 1  # a request that costs something is never 0 tokens


@pytest.fixture
def asker(db, monkeypatch):
    """A plain user who asks: the AI credit is required for him."""
    from apps.integrations import aiusage

    u = User.objects.create(username="u1", email="u1@x.nl")
    monkeypatch.setattr(aiusage, "current_user", lambda: u)
    return u


def test_every_request_is_counted_in_the_central_tokens_system_and_paid_from_the_credit(db, asker):
    from apps.integrations import aiusage
    from apps.integrations.models import AiUsage

    o = link(cost_enabled=True, cost_in_tokens=10, cost_out_tokens=50, cost_in_eur=Decimal("0.001"), cost_out_eur=Decimal("0.005"))
    aiusage.credit(asker, Decimal("1"), "topup")
    apicost.track("kvk", "GET")
    apicost.track("kvk", "POST")
    rows = AiUsage.objects.filter(provider="api", model="kvk")
    assert rows.count() == 2 and sum(r.tokens_in for r in rows) == 20 and sum(r.tokens_out for r in rows) == 100 and {r.purpose for r in rows} == {"GET", "POST"} and rows[0].user == asker
    assert aiusage.credit(asker, 0, "adjust") == Decimal("0.988")  # 1 - 2 x (0.001 input + 0.005 output)
    u = apicost.usage(o)
    assert u["requests"] == 2 and u["tokens_in"] == 20 and u["tokens_out"] == 100 and u["eur"] == "0.0120"
    other = Integration.objects.create(name="X", slug="x", provider="unsplash", enabled=True)  # a link without counting does nothing
    apicost.track("unsplash", "GET")
    assert not AiUsage.objects.filter(model=other.slug).exists()


def test_the_system_itself_is_counted_but_pays_no_credit(db):
    from apps.integrations.models import AiAccount, AiUsage

    link(cost_enabled=True, cost_in_tokens=10, cost_in_eur=Decimal("0.001"))
    apicost.track("kvk", "GET")  # nobody is logged in
    assert AiUsage.objects.filter(provider="api").count() == 1 and not AiAccount.objects.exists()


def test_no_credit_switches_the_api_off_and_mails_the_superadmin_plus_once(db, plus, mails, asker):
    from apps.integrations import aiusage

    o = link(cost_enabled=True, cost_in_tokens=60, cost_in_eur=Decimal("0.6"), off_when_empty=True)
    aiusage.credit(asker, Decimal("1"), "topup")
    apicost.track("kvk", "GET")
    o.refresh_from_db()
    assert o.enabled and not mails  # 0.40 is left
    apicost.track("kvk", "GET")
    o.refresh_from_db()
    assert o.enabled is False and "tegoed" in o.off_reason and o.credit_mailed and mails == [("sp@x.nl", "API KVK is uitgezet: geen tegoed")]
    apicost.after_test(o, False, "Geen tegoed meer: waardeer op")  # (a second reason: no second mail)
    Integration.objects.filter(pk=o.pk).update(enabled=True)
    apicost.track("kvk", "GET")
    assert len(mails) == 1
    aiusage.credit(asker, Decimal("5"), "topup")  # credit was bought: the mail may come again
    o.refresh_from_db()
    assert o.credit_mailed is False
    c = client(plus)
    Integration.objects.filter(pk=o.pk).update(enabled=False, credit_mailed=True, off_reason="Het AI-tegoed is op.")
    r = c.patch(f"/api/admin/integrations/{o.pk}/", {"enabled": True}, format="json")
    assert r.status_code == 200, r.content
    o.refresh_from_db()
    assert o.enabled and o.credit_mailed is False and o.off_reason == ""


def test_the_switch_must_be_on_and_a_link_that_has_to_stay_on_is_never_switched_off(db, plus, mails, asker):
    a = link(cost_enabled=True, cost_in_tokens=10, cost_in_eur=Decimal("1"), off_when_empty=False)
    apicost.track("kvk", "GET")
    a.refresh_from_db()
    assert a.enabled and not mails  # the switch is off: only counted (the credit is below 0 now)
    Integration.objects.filter(pk=a.pk).update(off_when_empty=True, always_on=True)
    apicost.track("kvk", "GET")
    a.refresh_from_db()
    assert a.enabled and not mails


def test_a_provider_that_says_it_has_no_balance_switches_the_link_off(db, plus, mails):
    o = Integration(name="Spryng", slug="spryng", provider="spryng", enabled=True, off_when_empty=True)
    o.config = {"api_key": "k"}
    o.save()
    assert apicost.after_test(o, False, "Geen tegoed meer: waardeer het account op") is True
    o.refresh_from_db()
    assert o.enabled is False and len(mails) == 1
    o2 = Integration(name="Seven", slug="seven", provider="seven", enabled=True, off_when_empty=True)
    o2.config = {"api_key": "k"}
    o2.save()
    assert apicost.after_test(o2, False, "Toegang geweigerd") is False and apicost.after_test(o2, True, "Geen tegoed") is False


def test_only_a_superadmin_plus_sees_and_changes_the_costs(db, plus, monkeypatch):
    from apps.core import modules

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    sa = User.objects.create(username="sa", email="sa@x.nl", is_staff=True)
    r = client(sa).patch(f"/api/admin/integrations/{o.pk}/", {"cost_enabled": True, "cost_in_tokens": 5}, format="json")
    assert r.status_code == 200 and "cost_enabled" not in r.json() and "usage" not in r.json()
    o.refresh_from_db()
    assert o.cost_enabled is False
    r = client(plus).patch(f"/api/admin/integrations/{o.pk}/", {"cost_enabled": True, "cost_in_eur": "0.002", "cost_in_tokens": 5, "off_when_empty": True}, format="json")
    d = r.json()
    assert r.status_code == 200 and d["cost_enabled"] is True and d["off_when_empty"] is True and d["usage"]["requests"] == 0 and float(d["token_value_eur"]) > 0
    assert client(sa).post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0.01"}, format="json").status_code == 403
    r = client(plus).post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0.01", "out_eur": "0.02"}, format="json").json()
    assert r["in_tokens"] > 0 and r["out_tokens"] == pytest.approx(2 * r["in_tokens"], abs=1)


def test_the_selling_price_follows_from_the_purchase_price_and_the_margin_of_35_percent(db, asker):
    from apps.integrations import aiusage

    assert Integration._meta.get_field("margin_pct").get_default() == 35 == apicost.DEFAULT_MARGIN
    sp = apicost.sell_prices(Decimal("0.02"), Decimal("0.01"), 7000, 3500, 35)
    assert sp["in_eur"] == "0.027000" and sp["out_eur"] == "0.013500" and sp["in_per_million"] == "3.8571" and sp["out_per_million"] == "3.8571" and sp["margin"] == "35"
    assert apicost.sell_prices(0, 0, 0, 0)["in_per_million"] == "0"
    link(cost_enabled=True, cost_in_tokens=7000, cost_out_tokens=0, cost_in_eur=Decimal("0.02"), margin_pct=35)
    aiusage.credit(asker, Decimal("1"), "topup")
    apicost.track("kvk", "GET")
    assert aiusage.credit(asker, 0, "adjust") == Decimal("0.973")  # 0.02 + 35% = 0.027 off the credit


def test_the_button_asks_claude_for_the_purchase_price_and_calculates_tokens_and_selling_price(db, plus, monkeypatch):
    from apps.core import modules
    from apps.integrations import ai

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    seen = []
    monkeypatch.setattr(ai, "claude", lambda system, prompt, **kw: (seen.append((prompt, kw)) or 'Hier: {"in_eur": 0.02, "out_eur": 0, "note": "Per basisprofiel", "source": "https://developers.kvk.nl/prijzen"}'))
    c = client(plus)
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True, "margin": "35"}, format="json").json()
    assert r["in_eur"] == "0.020000" and r["out_eur"] == "0.000000" and r["in_tokens"] > 0 and r["out_tokens"] == 0 and r["note"] == "Per basisprofiel" and "kvk.nl" in r["source"]
    assert seen[0][1]["web"] is True and "KVK" in seen[0][0]
    assert r["sell"]["in_eur"] == "0.027000" and float(r["sell"]["in_per_million"]) > 0 and r["margin"] == "35"
    # the lookup fails: the typed prices are calculated and the reason comes back
    monkeypatch.setattr(ai, "claude", lambda *a, **k: "ik weet het niet")
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True, "in_eur": "0.01", "out_eur": "0.02"}, format="json").json()
    assert "lookup_error" in r and r["in_tokens"] > 0 and r["out_tokens"] > r["in_tokens"]
    monkeypatch.setattr(ai, "claude", lambda *a, **k: '{"in_eur": 99, "out_eur": 0}')  # not plausible
    assert "niet klopt" in c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True}, format="json").json()["lookup_error"]
    p = Integration(name="Claude", slug="a", provider="anthropic", enabled=True)
    p.config = {"api_key": "k"}
    p.save()
    assert "AI-aanbieder" in c.post(f"/api/admin/integrations/{p.pk}/cost-tokens/", {"lookup": True}, format="json").json()["lookup_error"]
