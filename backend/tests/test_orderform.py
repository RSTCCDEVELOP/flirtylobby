# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The easy2edit order form on a page of a main site: a visitor confirms his address and asks for a quote."""
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.communication import sending
from apps.core import license_price, presets, sitemanager
from apps.core.models import Entity, InstallOrder, Reseller
from apps.sysobjects import service
from apps.sysobjects.models import SystemObject


@pytest.fixture
def main(monkeypatch, db):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: True)
    monkeypatch.setattr(license_price, "hosting_options", lambda: [{"key": "shared", "label": "Gedeeld", "price": "5.00"}])
    cache.clear()
    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append({"to": to, "subject": subject, "body": body, **kw}))
    Reseller.objects.create(name="Studio2", email="info@studio2.nl", is_default=True)
    service.sync()
    return mails


def form(**kw):
    return {"customer_type": "company", "site_name": "Bakkerij Jansen", "company_name": "Bakkerij Jansen BV", "frontend_url": "bakkerijjansen.nl", "street": "Dorpsstraat", "house_number": "1",
            "postal_code": "1234 AB", "city": "Utrecht", "country": "Nederland", "contact_first_name": "Piet", "contact_last_name": "Jansen", "contact_email": "piet@bakkerijjansen.nl",
            "mobile": "+31612345678", "kvk": "12345678", "preset": presets.PRESETS[0]["key"], "hosting": "shared", "renew_months": 12, "remark": "Graag snel.", **kw}


def token(c, mails, email="piet@bakkerijjansen.nl"):
    ch = c.post("/api/easy2edit/orderform/verify/", {"email": email}, format="json").json()["challenge"]
    code = mails[-1]["code"]
    return c.post("/api/easy2edit/orderform/verify/check/", {"email": email, "code": code, "challenge": ch}, format="json").json()["token"]


def test_only_on_a_main_site(monkeypatch, db):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: False)
    service.sync()
    assert not SystemObject.objects.filter(kind="orderform").exists()
    assert APIClient().get("/api/easy2edit/orderform/").status_code == 404


def test_a_visitor_asks_for_a_quote(main):
    assert SystemObject.objects.filter(kind="orderform", slug="easy2edit-orderform").exists()
    c = APIClient()
    assert "presets" in c.get("/api/easy2edit/orderform/").json()
    assert c.post("/api/easy2edit/orderform/", form(), format="json").status_code == 403  # without a confirmed address
    assert c.post("/api/easy2edit/orderform/verify/check/", {"email": "piet@bakkerijjansen.nl", "code": "XXXXXX", "challenge": "nope"}, format="json").status_code == 400
    t = token(c, main)
    assert c.post("/api/easy2edit/orderform/", form(token=t, contact_email="ander@x.nl"), format="json").status_code == 403  # the token is for another address
    r = c.post("/api/easy2edit/orderform/", form(token=t, design={"mode": "custom", "hours": 10}), format="json")
    assert r.status_code == 201, r.content
    o = InstallOrder.objects.get()
    assert o.status == "quote" and o.code is None and o.reseller and o.created_by is None and o.person.email == "piet@bakkerijjansen.nl"
    assert o.entity.name == "Bakkerij Jansen BV" and o.person in o.entity.users.all()
    assert o.data["design"]["mode"] == "later" and o.data["source"] == "orderform" and o.data["note"] == ""
    assert o.data["updates"][0]["from"] == "customer" and "Graag snel." in o.data["updates"][0]["text"]
    to = [m["to"] for m in main]
    assert "piet@bakkerijjansen.nl" in to and "info@studio2.nl" in to


def test_a_visitor_never_joins_a_company_that_exists(main):
    old = Entity.objects.create(kind="bedrijf", name="Bakkerij Jansen BV", registration_no="12345678")
    c = APIClient()
    r = c.post("/api/easy2edit/orderform/", form(token=token(c, main)), format="json")
    assert r.status_code == 201, r.content
    o = InstallOrder.objects.get()
    assert o.entity is None and not old.users.filter(pk=o.person.pk).exists()
    assert any("bestond al" in m["body"] for m in main if m["to"] == "info@studio2.nl")
