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
    kw.setdefault("margin_pct", Decimal("0"))  # (the tests count with the purchase price; the margin has its own test)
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
    other = Integration.objects.create(name="X", slug="x", provider="unsplash", enabled=True)  # a link without counting of the costs: only the request is noted
    apicost.track("unsplash", "GET")
    row = AiUsage.objects.get(model=other.slug)
    assert row.tokens_in == 0 and row.charged == 0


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

    assert apicost.DEFAULT_MARGIN == 35 and apicost.default_margin() == Decimal("35")  # (the standard margin of the system)
    sp = apicost.sell_prices(Decimal("0.02"), Decimal("0.01"), 7000, 3500, 35)
    assert sp["in_eur"] == "0.027000" and sp["out_eur"] == "0.013500" and sp["in_per_million"] == "3.8571" and sp["out_per_million"] == "3.8571" and sp["margin"] == "35"
    assert apicost.sell_prices(0, 0, 0, 0)["in_per_million"] == "0"
    o = link(cost_enabled=True, cost_in_tokens=7000, cost_out_tokens=0, cost_in_eur=Decimal("0.02"), margin_pct=None)  # no own margin: the standard margin of the system
    aiusage.credit(asker, Decimal("1"), "topup")
    apicost.track("kvk", "GET")
    assert aiusage.credit(asker, 0, "adjust") == Decimal("0.973")  # 0.02 + 35% = 0.027 off the credit
    Integration.objects.filter(pk=o.pk).update(margin_pct=Decimal("50"))
    apicost.track("kvk", "GET")
    assert aiusage.credit(asker, 0, "adjust") == Decimal("0.943")  # an own margin wins: 0.02 + 50% = 0.030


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
    assert "ai" in c.post(f"/api/admin/integrations/{p.pk}/cost-tokens/", {"lookup": True}, format="json").json()  # (an AI supplier shows its price per token, there is no price per request to look up)


def test_a_superadmin_plus_is_never_stopped_by_the_ai_credit(db, monkeypatch, plus):
    from apps.integrations import aiusage
    from apps.integrations.models import AiSettings

    AiSettings.load()
    monkeypatch.setattr(aiusage, "current_user", lambda: plus)
    assert aiusage.subject(plus) is False
    aiusage.gate("claude-sonnet-5-5", ("hallo",), 100, 0)  # no credit at all, and no NoCredit
    sa = User.objects.create(username="sa2", email="sa2@x.nl", is_staff=True)
    assert aiusage.subject(sa) is True  # a plain superadmin still needs credit (unless the bypass switch is on)


def test_a_fixed_monthly_amount_is_spread_over_the_requests_by_statistics_or_an_assumption(db, plus, monkeypatch):
    from datetime import timedelta

    from django.utils import timezone

    from apps.core import modules
    from apps.integrations import ai
    from apps.integrations.models import AiUsage

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    assert apicost.monthly_requests(o) == {"value": apicost.FALLBACK_REQUESTS, "source": "aanname", "counted": 0}
    assert apicost.monthly_requests(o, 250) == {"value": 250, "source": "ingesteld", "counted": 0}
    assert apicost.fee_per_request(Decimal("6.40"), 800) == Decimal("0.008000")
    # statistics: 60 requests in the last 30 days = 60 a month
    for i in range(60):
        AiUsage.objects.create(provider="api", model="kvk", source="API kvk", purpose="GET")
    AiUsage.objects.filter(provider="api").update(created_at=timezone.now() - timedelta(days=29))
    st = apicost.monthly_requests(o)
    assert st["source"] == "statistiek" and st["counted"] == 60 and 55 <= st["value"] <= 70
    monkeypatch.setattr(ai, "claude", lambda *a, **k: '{"in_eur": 0, "out_eur": 0, "monthly_eur": 6.40, "note": "Zoeken is gratis, vast bedrag per maand", "source": "https://developers.kvk.nl/nl/pricing"}')
    c = client(plus)
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True}, format="json").json()
    assert r["monthly_eur"] == "6.40" and r["requests_source"] == "statistiek" and Decimal(r["fee_per_request"]) == apicost.fee_per_request(Decimal("6.40"), r["requests_per_month"])
    assert r["in_eur"] == "0.000000" and Decimal(r["in_total_eur"]) == Decimal(r["fee_per_request"]) and r["in_tokens"] > 0 and float(r["sell"]["in_per_million"]) > 0
    # typed: 6.40 over 1000 requests; clicking again does not add the share twice
    r2 = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0", "monthly_eur": "6.40", "requests_per_month": 1000}, format="json").json()
    assert r2["fee_per_request"] == "0.006400" and r2["in_total_eur"] == "0.006400" and r2["requests_source"] == "ingesteld"
    r3 = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0", "monthly_eur": "6.40", "requests_per_month": 1000}, format="json").json()
    assert r3["in_total_eur"] == r2["in_total_eur"]
    # the share is part of what a request costs
    Integration.objects.filter(pk=o.pk).update(cost_enabled=True, cost_in_tokens=100, cost_in_eur=Decimal("0"), fee_per_request_eur=Decimal("0.0064"))
    AiUsage.objects.all().delete()
    apicost.track("kvk", "GET")
    row = AiUsage.objects.get(provider="api", model="kvk")
    assert row.tokens_in == 100 and row.charged == Decimal("0.006400")


def test_the_use_is_noted_even_when_the_costs_are_not_counted(db):
    from apps.integrations.models import AiUsage

    link()  # cost_enabled off
    apicost.track("kvk", "GET")
    row = AiUsage.objects.get(provider="api", model="kvk")
    assert row.tokens_in == 0 and row.charged == 0


def test_the_margins_of_the_producer_are_set_in_the_license_screen_and_are_the_standard_for_the_apis(db, plus, monkeypatch, tmp_path):
    from apps.core import pricing

    import shutil

    real = pricing.PATH
    monkeypatch.setattr(pricing, "PATH", tmp_path / "pricing.json")  # (the real price list is never written by a test)
    shutil.copy(real, pricing.PATH)
    p = pricing.producer()
    assert p["token_margin"] == 35 and p["reseller_margin"] == 0 and p["product_margin"] == 35 and p["rst_share"] == 35 and p["reseller_discount"] == 65  # no reseller margin: the product has all of it
    c = client(plus)
    r = c.post("/api/system/pricing/", {"producer": {"token_margin": 40, "reseller_margin": 10}, "rst_share": 30}, format="json")
    assert r.status_code == 200, r.content
    d = r.json()["producer"]
    assert d["token_margin"] == 40 and d["reseller_margin"] == 10 and d["product_margin"] == 30 and d["reseller_discount"] == 70 and d["token_margin_on_price"] == round(40 / 140 * 100, 2)
    assert apicost.default_margin() == Decimal("40")  # the standard margin of an API follows
    link()  # (margin 0 in the helper) ... a link without its own margin uses the 40
    o = Integration.objects.get(slug="kvk")
    Integration.objects.filter(pk=o.pk).update(margin_pct=None)
    o.refresh_from_db()
    assert apicost.effective_margin(o) == Decimal("40")
    assert c.post("/api/system/pricing/", {"producer": {"token_margin": 20, "reseller_margin": 30}}, format="json").status_code == 400  # the reseller part cannot be more than the whole
    r = c.post("/api/system/pricing/", {"producer": {"reseller_margin": 0}}, format="json").json()["producer"]
    assert r["product_margin"] == r["token_margin"] == 40  # reseller margin 0: the product margin is higher (the whole margin)


def test_a_cost_is_never_zero_claude_estimates_it_and_a_minimum_is_filled_in_when_that_fails(db, plus, monkeypatch):
    from apps.core import modules
    from apps.integrations import ai

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    c = client(plus)
    calls = []

    def claude(system, prompt, **kw):
        calls.append("ESTIMATE yourself" in prompt)
        if "ESTIMATE yourself" in prompt:
            return '{"in_eur": 0.004, "out_eur": 0, "monthly_eur": 0, "note": "Schatting: vergelijkbare API\'s rekenen rond een halve cent.", "source": ""}'
        return '{"in_eur": 0, "out_eur": 0, "monthly_eur": 0, "note": "Gratis per request", "source": "https://x.nl"}'

    monkeypatch.setattr(ai, "claude", claude)
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True}, format="json").json()
    assert calls == [False, True] and r["estimated"] is True and Decimal(r["in_eur"]) == Decimal("0.004") and r["in_tokens"] > 0 and "Schatting" in r["note"]
    # nothing works: the minimum
    monkeypatch.setattr(ai, "claude", lambda *a, **k: "geen idee")
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"lookup": True}, format="json").json()
    assert r["estimated"] is True and Decimal(r["in_eur"]) == apicost.FLOOR_EUR and r["in_tokens"] > 0 and "minimum" in r["note"]
    # typed zeros are not accepted either
    monkeypatch.setattr(ai, "claude", lambda *a, **k: "geen idee")
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0", "out_eur": "0"}, format="json").json()
    assert Decimal(r["in_eur"]) == apicost.FLOOR_EUR
    # a good price (or a monthly amount) is left alone
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0.02"}, format="json").json()
    assert Decimal(r["in_eur"]) == Decimal("0.02") and "estimated" not in r
    r = c.post(f"/api/admin/integrations/{o.pk}/cost-tokens/", {"in_eur": "0", "monthly_eur": "6.40", "requests_per_month": 1000}, format="json").json()
    assert Decimal(r["in_eur"]) == 0 and Decimal(r["fee_per_request"]) == Decimal("0.0064") and "estimated" not in r


def test_saving_a_link_with_counted_costs_never_leaves_the_costs_at_zero(db, plus, monkeypatch):
    from apps.core import modules

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    c = client(plus)
    r = c.patch(f"/api/admin/integrations/{o.pk}/", {"cost_enabled": True}, format="json")
    assert r.status_code == 200, r.content
    o.refresh_from_db()
    assert o.cost_in_eur == apicost.FLOOR_EUR and o.cost_in_tokens > 0
    c.patch(f"/api/admin/integrations/{o.pk}/", {"cost_in_eur": "0.02", "cost_in_tokens": 0}, format="json")
    o.refresh_from_db()
    assert o.cost_in_eur == Decimal("0.02") and o.cost_in_tokens == apicost.tokens_for(Decimal("0.02"))  # tokens follow the euros
    ai = Integration(name="Claude", slug="a", provider="anthropic", enabled=True)
    ai.config = {"api_key": "k"}
    ai.save()
    c.patch(f"/api/admin/integrations/{ai.pk}/", {"cost_enabled": True}, format="json")
    ai.refresh_from_db()
    assert ai.cost_in_eur == 0  # (an AI supplier is priced per token in Admin -> AI)


def test_an_ai_supplier_shows_what_a_million_tokens_cost_the_end_user(db, plus, monkeypatch):
    from apps.core import modules

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    ai = Integration(name="Claude", slug="a", provider="anthropic", enabled=True)
    ai.config = {"api_key": "k", "model": "claude-sonnet-5-5"}
    ai.save()
    r = client(plus).post(f"/api/admin/integrations/{ai.pk}/cost-tokens/", {"lookup": True}, format="json").json()
    a = r["ai"]
    assert a["model"] == "claude-sonnet-5-5" and Decimal(a["purchase"]["in"]) > 0 and Decimal(a["purchase"]["out"]) > Decimal(a["purchase"]["in"])
    assert [g["key"] for g in a["groups"]] == ["user", "admin", "super"] and "lookup_error" not in r
    g = a["groups"][0]
    vat = Decimal(a["vat"]) / 100
    assert Decimal(g["incl"]["in"]) == (Decimal(g["ex"]["in"]) * (1 + vat)).quantize(Decimal("0.0001"), rounding="ROUND_HALF_UP") or abs(Decimal(g["incl"]["in"]) - Decimal(g["ex"]["in"]) * (1 + vat)) < Decimal("0.0002")
    assert Decimal(g["ex"]["in"]) >= Decimal(a["purchase"]["in"])
    Integration.objects.filter(pk=ai.pk).update(margin_pct=Decimal("50"))
    b = client(plus).post(f"/api/admin/integrations/{ai.pk}/cost-tokens/", {}, format="json").json()["ai"]["groups"][0]
    assert abs(Decimal(b["ex"]["in"]) - Decimal(a["purchase"]["in"]) * Decimal("1.5")) < Decimal("0.0002")  # an own margin wins
