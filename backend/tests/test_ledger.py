# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Costs, earnings and invoices live on the main server: a website reports its use and licence price, the main server works everything out."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core import invoicing, ledger, sitemanager
from apps.core.models import EasySite, Entity, Invoice, InvoiceLine, Reseller, ResellerLogin, SiteUsage

User = get_user_model()
BILLING = {"price_incl_month": "43.50", "hosting_incl_month": "12.04", "hosting_cost_ex_month": "5.00", "renew_months": 12, "vat_rate": "21"}


@pytest.fixture
def main(db, monkeypatch):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: True)


def make_site(reseller=None, **kw):
    return EasySite.objects.create(instance_id="a" * 20 + str(EasySite.objects.count()), name="Bakker", url="https://bakker.nl", status="active", license_state="active", reseller=reseller, billing=BILLING, **kw)


def client(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_a_website_reports_its_use_and_the_main_server_keeps_it_and_replaces_the_days(main):
    site = make_site()
    today = timezone.now().date().isoformat()
    n = ledger.store(site, {"rows": [{"day": today, "kind": "ai", "requests": 3, "tokens_in": 1000, "tokens_out": 200, "cost_eur": "0.5", "charged_eur": "1.0"},
                                    {"day": today, "kind": "bogus", "requests": 1}, {"day": "x", "kind": "ai"}, {"day": "2001-01-01", "kind": "ai"}],
                            "billing": {**BILLING, "price_incl_month": "99999999"}})
    assert n == 1 and SiteUsage.objects.get().requests == 3
    site.refresh_from_db()
    assert Decimal(site.billing["price_incl_month"]) <= Decimal("100000")  # (a silly number is cut off)
    ledger.store(site, {"rows": [{"day": today, "kind": "ai", "requests": 5, "tokens_in": 1, "tokens_out": 1, "cost_eur": "0.1", "charged_eur": "0.2"}]})
    assert SiteUsage.objects.count() == 1 and SiteUsage.objects.get().requests == 5  # the day is replaced, not added


def test_the_website_collects_what_it_used_to_send_to_the_main_server(db):
    from apps.integrations.models import AiUsage

    AiUsage.objects.create(provider="anthropic", model="sonnet", tokens_in=1000, tokens_out=500, cost=Decimal("1"), rate=Decimal("0.9"), charged=Decimal("2"), ok=True)
    AiUsage.objects.create(provider="api", model="kvk", tokens_in=100, cost=Decimal("0.02"), rate=Decimal("1"), charged=Decimal("0.027"), ok=True)
    AiUsage.objects.create(provider="anthropic", model="sonnet", tokens_in=9, cost=Decimal("9"), rate=Decimal("1"), charged=Decimal("9"), ok=False)  # a failed call is not counted
    rows = {r["kind"]: r for r in ledger.usage_rows()}
    assert rows["ai"]["requests"] == 1 and Decimal(rows["ai"]["cost_eur"]) == Decimal("0.9") and Decimal(rows["ai"]["charged_eur"]) == 2 and rows["ai"]["tokens_out"] == 500
    assert rows["api"]["requests"] == 1 and Decimal(rows["api"]["charged_eur"]) == Decimal("0.027")
    b = ledger.billing_snapshot()
    assert set(b) == {"price_incl_month", "hosting_incl_month", "hosting_cost_ex_month", "renew_months", "vat_rate"}


def test_the_costs_and_the_earnings_are_worked_out_per_website_on_the_main_server(main, monkeypatch):
    reseller = Reseller.objects.create(name="Studio2")
    site = make_site(reseller)
    today = timezone.now().date()
    SiteUsage.objects.create(site=site, day=today, kind="ai", requests=2, cost_eur=Decimal("6"), charged_eur=Decimal("10"))
    SiteUsage.objects.create(site=site, day=today - timedelta(days=100), kind="ai", requests=1, cost_eur=Decimal("1"), charged_eur=Decimal("100"))  # (only in the year)
    r = ledger.site_report(site)
    assert r["costs"]["ai"]["week"] == Decimal("12.10") and r["costs"]["ai"]["year"] > r["costs"]["ai"]["quarter"] == Decimal("12.10")  # 10 + 21% VAT
    assert r["product"]["ai"]["week"] == Decimal("4.00") and r["reseller"]["ai"]["week"] == Decimal("0.00")  # the producer margins: the reseller margin is 0, the product has the whole margin
    assert r["costs"]["fixed"]["month"] == Decimal("43.50") and r["costs"]["fixed"]["year"] < r["costs"]["fixed"]["month"] * 12
    ex = Decimal("43.50") / Decimal("1.21")
    assert abs(r["reseller"]["fixed"]["month"] + r["product"]["fixed"]["month"] - (ex - Decimal("5.00"))) < Decimal("0.05") and r["product"]["fixed"]["month"] > 0  # (what the host charges is for the host)
    off = make_site()
    EasySite.objects.filter(pk=off.pk).update(license_state="expired")
    off.refresh_from_db()
    assert ledger.site_report(off)["costs"]["fixed"]["month"] == 0  # no licence, no licence costs


def test_a_reseller_sees_his_own_websites_and_a_superadmin_plus_sees_everything(main):
    mine, other = Reseller.objects.create(name="Mijn"), Reseller.objects.create(name="Ander")
    a, b = make_site(mine), make_site(other)
    SiteUsage.objects.create(site=a, day=timezone.now().date(), kind="api", requests=1, cost_eur=Decimal("1"), charged_eur=Decimal("2"))
    res_user = User.objects.create(username="r", email="r@mijn.nl")
    ResellerLogin.objects.create(reseller=mine, email="r@mijn.nl", host=True, active=True)
    plus = User.objects.create(username="p", email="p@x.nl", is_staff=True, is_superadmin_plus=True)
    plain = User.objects.create(username="n", email="n@x.nl")
    r = client(res_user).get("/api/earnings/").json()
    assert r["role"] == "reseller" and [s["id"] for s in r["sites"]] == [a.pk] and "product" not in r["totals"] and "product_earnings" not in r["sites"][0]
    p = client(plus).get("/api/earnings/").json()
    assert p["role"] == "superadmin+" and {s["id"] for s in p["sites"]} == {a.pk, b.pk} and "product" in p["totals"] and "product_earnings" in p["sites"][0]
    assert {s["id"] for s in client(plus).get(f"/api/earnings/?reseller={other.pk}").json()["sites"]} == {b.pk}
    assert client(plain).get("/api/earnings/").status_code == 404 and client(plain).get("/api/system/pricing/enduser/").status_code == 403


def test_on_a_website_there_are_no_costs_or_earnings_only_the_pointer_to_the_main_server(db, monkeypatch):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: False)
    plus = User.objects.create(username="p", email="p@x.nl", is_staff=True, is_superadmin_plus=True)
    assert client(plus).get("/api/earnings/").status_code == 404
    assert client(plus).get("/api/system/pricing/enduser/").json()["main_only"] is True


def test_the_main_server_makes_the_invoice_lines_of_a_month_once(main):
    company = Entity.objects.create(name="Bakker BV", legal_name="Bakker B.V.", vat_no="NL123456789B01", email="fin@bakker.nl", domains=["bakker.nl"], kind="bedrijf")
    site = make_site()
    SiteUsage.objects.create(site=site, day=timezone.now().date().replace(day=1), kind="ai", requests=4, cost_eur=Decimal("1"), charged_eur=Decimal("10"))
    SiteUsage.objects.create(site=site, day=timezone.now().date().replace(day=1), kind="api", requests=7, cost_eur=Decimal("0.1"), charged_eur=Decimal("0.5"))
    period = timezone.now().strftime("%Y-%m")
    assert ledger.bill_month(period) == 3  # the licence, the tokens and the APIs
    assert ledger.bill_month(period) == 0  # once per website and month
    inv = Invoice.objects.get()
    kinds = {l.kind: l for l in InvoiceLine.objects.filter(invoice=inv)}
    assert inv.entity_id == company.pk and inv.bill_name == "Bakker B.V." and inv.site_id == site.pk
    assert kinds["licence"].amount_incl == Decimal("43.50") and kinds["ai"].amount_incl == Decimal("12.10") and kinds["other"].amount_incl == Decimal("0.61")
    assert invoicing.totals(inv)["incl"] == pytest.approx(56.21)


def test_a_paid_charge_gets_its_own_invoice_marked_paid(main):
    site = make_site()
    payer = {"kind": "company", "name": "Bakker B.V.", "vat": "", "email": "", "is_own": False, "address": {}}
    n1 = invoicing.add_charge(site, {"ref": "x-1", "kind": "ai", "description": "AI-tegoed", "amount_incl": "20.00", "payer": payer})
    n2 = invoicing.add_charge(site, {"ref": "x-2", "kind": "ai", "description": "AI-tegoed betaald", "amount_incl": "10.00", "payer": payer, "paid": True})
    assert n1 != n2
    assert Invoice.objects.get(number=n1).status == "open" and Invoice.objects.get(number=n2).status == "paid" and Invoice.objects.get(number=n2).paid_at
    assert invoicing.add_charge(site, {"ref": "x-2", "kind": "ai", "description": "x", "amount_incl": "10.00", "payer": payer, "paid": True}) == n2  # the same charge twice is one line


def test_after_a_paid_top_up_the_user_is_asked_for_an_invoice_only_with_a_company(db, monkeypatch):
    from apps.integrations.models import AiTopup

    monkeypatch.setattr(sitemanager, "server_enabled", lambda: False)
    sent = []
    monkeypatch.setattr(invoicing, "send_pending", lambda limit=20: sent.append(1) or 0)
    u = User.objects.create(username="u", email="u@x.nl")
    t = AiTopup.objects.create(user=u, amount=Decimal("25.00"), payment_ref="ref1", status="paid")
    c = client(u)
    assert c.get("/api/ai/me/topup/invoice/?ref=ref1").json()["ask"] is False  # no company: not asked
    e = Entity.objects.create(name="Bakker BV", kind="bedrijf")
    e.users.add(u)
    r = c.get("/api/ai/me/topup/invoice/?ref=ref1").json()
    assert r["ask"] is True and r["company"] == "Bakker BV" and r["amount"] == 25.0
    open_t = AiTopup.objects.create(user=u, amount=Decimal("5"), payment_ref="ref2", status="open")
    assert c.get("/api/ai/me/topup/invoice/?ref=ref2").json()["ask"] is False and open_t  # not paid yet: not asked
    r = c.post("/api/ai/me/topup/invoice/", {"ref": "ref1"}, format="json").json()
    assert r["ask"] is False and r["queued"] is True  # it is made on the main server (here: waiting in the outbox)
    from apps.core.models import ChargeOutbox

    row = ChargeOutbox.objects.get(ref="topup-ref1")
    assert row.payload["paid"] is True and row.payload["amount_incl"] == "25.00" and row.payload["payer"]["kind"] == "company" and row.payload["payer"]["name"] == "Bakker BV"
    assert c.get("/api/ai/me/topup/invoice/?ref=ref1").json()["ask"] is False  # once
    assert t.pk
