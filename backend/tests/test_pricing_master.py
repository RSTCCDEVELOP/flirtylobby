# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The prices come from the master site; the tab Eindgebruiker: what the end user costs and what the reseller and the product earn."""
import json
import shutil
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.core import pricing, sitemanager

User = get_user_model()


@pytest.fixture
def own_prices(monkeypatch, tmp_path):
    real = pricing.PATH
    monkeypatch.setattr(pricing, "PATH", tmp_path / "pricing.json")  # (a test never writes the real price list)
    shutil.copy(real, pricing.PATH)
    pricing._master.update(t=0.0, v=None)
    yield
    pricing._master.update(t=0.0, v=None)


@pytest.fixture
def plus(db):
    u = User.objects.create(username="pp", email="pp@x.nl", is_staff=True, is_superadmin_plus=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_the_master_gives_only_prices_never_costs_shares_or_margins(db):
    d = pricing.public_config()
    assert d["base_price"] and d["items"] and "hosting_prices" in d and d["periods"]["year"]["discount"] is not None
    flat = json.dumps(d)
    assert "rst_share" not in flat and "producer" not in flat and "do_usd" not in flat and '"cost"' not in flat and "reseller" not in flat


def test_a_website_takes_the_prices_of_the_master_and_never_saves_them_in_its_own_list(db, own_prices, monkeypatch):
    from apps.core import resources

    own_base = pricing.load()["base_price"]
    cfg = {**pricing.public_config(), "base_price": own_base + 5, "vat_rate": 9, "periods": {"year": {"discount": 33}}}
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: False)
    monkeypatch.setattr(sitemanager, "disabled", lambda: False)
    monkeypatch.setattr(resources, "_remote_call", lambda path, params, prefix="": json.dumps({"pricing": cfg}).encode())
    r = pricing.master_sync()
    assert r["ok"] and r["source"] == "master" and r["at"]
    now = pricing.load()
    assert now["base_price"] == own_base + 5 and now["vat_rate"] == 9 and now["periods"]["year"]["discount"] == 33 and now["periods"]["month"]["discount"] == 0
    assert now["rst_share"] == pricing.load_file()["rst_share"]  # the share of RST is not the master's to change
    pricing.save({"base_price": 20})  # the own list is saved, not what the master said
    assert pricing.load_file()["base_price"] == 20 and pricing.load_file()["vat_rate"] != 9
    # the master does not answer: what was fetched stays, and it says so
    def down(*a, **k):
        raise resources.SourceUnavailable("unreachable", "De easy2edit-server is niet bereikbaar.")

    monkeypatch.setattr(resources, "_remote_call", down)
    r = pricing.master_sync()
    assert r["ok"] is False and "niet bereikbaar" in r["error"] and r["at"] and pricing.load()["vat_rate"] == 9
    # a wrong answer is never taken
    monkeypatch.setattr(resources, "_remote_call", lambda *a, **k: b'{"pricing": {"x": 1}}')
    assert pricing.master_sync()["ok"] is False


def test_the_master_itself_keeps_its_own_prices(db, own_prices, monkeypatch):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: True)
    assert pricing.master_sync() == {"source": "own", "ok": True, "error": "", "at": ""}
    assert pricing.master_prices() is None


def test_only_a_superadmin_plus_sees_the_end_user_tab_and_the_master_tab(db, plus):
    sa = User.objects.create(username="sa", email="sa@x.nl", is_staff=True)
    c = APIClient()
    c.force_authenticate(sa)
    assert c.get("/api/system/pricing/enduser/").status_code == 403 and c.get("/api/system/pricing/master/").status_code == 403
    r = plus.get("/api/system/pricing/enduser/")
    assert r.status_code == 200 and r.json()["periods"] == ["week", "month", "quarter", "year"]


def test_the_end_user_costs_and_what_the_reseller_and_the_product_earn(db, plus, own_prices):
    from datetime import timedelta

    from django.utils import timezone

    from apps.core.models import License
    from apps.integrations.models import AiUsage

    License.objects.update_or_create(pk=1, defaults={"number": "123-456", "client": "Bakker"})
    d = plus.get("/api/system/pricing/enduser/").json()
    cost = {c["key"]: c["values"] for c in d["costs"]}
    vat = Decimal(str(d["vat_rate"])) / 100
    month = Decimal(cost["fixed"]["month"])
    assert month > 0 and Decimal(cost["fixed"]["quarter"]) <= month * 3 and Decimal(cost["fixed"]["year"]) <= month * 12  # a longer period is cheaper
    assert abs(Decimal(cost["fixed"]["week"]) - month * 12 / 52) < Decimal("0.02")
    res = {c["key"]: c["values"] for c in d["reseller"]}
    prod = {c["key"]: c["values"] for c in d["product"]}
    ex = month / (1 + vat)
    assert abs(Decimal(res["fixed"]["month"]) + Decimal(prod["fixed"]["month"]) - ex) < Decimal("0.05")  # software + hosting profit: together not more than the price ex VAT
    assert Decimal(prod["fixed"]["month"]) > 0
    # usage: 10 euro of tokens charged (ex VAT), bought for 6 euro: margin 4, split by the producer margins (35% total, 0% reseller: all for the product)
    AiUsage.objects.create(provider="anthropic", model="sonnet", cost=Decimal("6"), rate=Decimal("1"), charged=Decimal("10"), tokens_in=1000, ok=True)
    AiUsage.objects.create(provider="api", model="kvk", cost=Decimal("0"), rate=Decimal("1"), charged=Decimal("1"), tokens_in=10, ok=True)
    old = AiUsage.objects.create(provider="anthropic", model="sonnet", cost=Decimal("1"), rate=Decimal("1"), charged=Decimal("100"), tokens_in=1, ok=True)
    AiUsage.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=100))  # (not in a week, a month or a quarter; wel in the year)
    d = plus.get("/api/system/pricing/enduser/").json()
    cost = {c["key"]: c["values"] for c in d["costs"]}
    prod = {c["key"]: c["values"] for c in d["product"]}
    res = {c["key"]: c["values"] for c in d["reseller"]}
    assert Decimal(cost["ai"]["week"]) == (Decimal("10") * (1 + vat)).quantize(Decimal("0.01")) and Decimal(cost["ai"]["year"]) > Decimal(cost["ai"]["quarter"])
    assert Decimal(cost["api"]["month"]) == (Decimal("1") * (1 + vat)).quantize(Decimal("0.01"))
    assert Decimal(prod["ai"]["week"]) == Decimal("4.00") and Decimal(res["ai"]["week"]) == Decimal("0.00")  # reseller margin 0: the product has the whole margin
    assert Decimal(prod["api"]["week"]) == Decimal("1.00")
    assert Decimal(cost["total"]["week"]) == sum(Decimal(cost[k]["week"]) for k in ("fixed", "ai", "api"))


def test_the_master_endpoint_gives_the_prices_to_approved_websites_only(db, monkeypatch):
    from apps.core import sitemanager_views

    monkeypatch.setattr(sitemanager, "server_enabled", lambda: True)
    c = APIClient()
    assert c.get("/api/easy2edit/pricing/").status_code in (403, 404)  # an unknown website gets nothing
    monkeypatch.setattr(sitemanager_views, "_approved", lambda request: (object(), None))
    r = c.get("/api/easy2edit/pricing/")
    assert r.status_code == 200 and r.json()["pricing"]["base_price"]
