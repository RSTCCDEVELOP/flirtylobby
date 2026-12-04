# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The licence payments use the Stripe API link (Admin -> API keys); the webhook is set up in Stripe through the API."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.core import license_stripe
from apps.integrations.models import Integration

User = get_user_model()


def stripe_link(**kw):
    o = Integration(name="Stripe easy2edit", slug="stripe-e2e", provider="stripe", enabled=True, **kw)
    o.config = {"secret_key": "sk_test_abcd1234", "payment_methods": "card,ideal,bogus", "descriptor": "EASY2EDIT LICENTIE VOOR EEN LANGE TEKST"}
    o.save()
    return o


@pytest.fixture
def plus(db):
    u = User.objects.create(username="pp", email="pp@x.nl", is_staff=True, is_superadmin_plus=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_the_licence_uses_the_stripe_link_and_has_no_keys_of_its_own(db, plus):
    assert license_stripe.link() is None and license_stripe.public()["from_link"] is False
    lic = license_stripe.lic()
    license_stripe.save_config({"secret_key": "sk_live_old", "enabled": True, "webhook_secret": "whsec_old"}, lic)  # an older own setting
    assert license_stripe.config()["secret_key"] == "sk_live_old"
    o = stripe_link()
    c = license_stripe.config()
    assert c["secret_key"] == "sk_test_abcd1234" and c["payment_methods"] == ["card", "ideal"] and c["descriptor"] == "EASY2EDIT LICENTIE VOOR E"[:22] and c["enabled"] is True
    assert c["webhook_secret"] == "whsec_old"  # (the link has none yet: the old secret keeps working)
    pub = plus.get("/api/system/license/stripe/").json()
    assert pub["from_link"] is True and pub["link"]["name"] == "Stripe easy2edit" and pub["mode"] == "test" and "sk_test" not in str(pub) and pub["has_secret_key"]
    assert license_stripe.active() is True
    Integration.objects.filter(pk=o.pk).update(enabled=False)
    assert license_stripe.link() is None and license_stripe.config()["secret_key"] == "sk_live_old"


def test_the_stripe_link_of_the_superadmins_goes_before_another_one(db):
    other = stripe_link()
    mine = Integration(name="Stripe reseller", slug="stripe-reseller", provider="stripe", enabled=True, superadmin_only=True)
    mine.config = {"secret_key": "sk_live_reseller"}
    mine.save()
    assert license_stripe.link().pk == mine.pk and other.pk != mine.pk


def test_the_api_sets_up_the_webhook_in_stripe_and_keeps_the_secret_in_the_link(db, plus, monkeypatch):
    o = stripe_link()
    calls = []

    def fake(method, path, data=None, l=None, key=None):
        calls.append((method, path, data, key))
        if method == "GET":
            return {"data": [{"id": "we_old", "url": "https://api.example.com/api/system/license/stripe-webhook/"}, {"id": "we_other", "url": "https://other.example.com/x"}]}
        if method == "DELETE":
            return {"deleted": True}
        return {"id": "we_new", "secret": "whsec_new123"}

    monkeypatch.setattr(license_stripe, "call", fake)
    url = "https://api.example.com/api/system/license/stripe-webhook/"
    r = license_stripe.setup_webhook(url)
    assert r["id"] == "we_new" and r["events"] == license_stripe.EVENTS
    assert [c[:2] for c in calls] == [("GET", "webhook_endpoints"), ("DELETE", "webhook_endpoints/we_old"), ("POST", "webhook_endpoints")]  # only the endpoint of this address is replaced
    post = calls[-1][2]
    assert post["url"] == url and post["enabled_events"] == ["checkout.session.completed", "invoice.paid", "invoice.payment_failed", "customer.subscription.deleted"]
    o.refresh_from_db()
    assert o.config["webhook_secret"] == "whsec_new123" and license_stripe.config()["webhook_secret"] == "whsec_new123" and o.config["secret_key"] == "sk_test_abcd1234"
    with pytest.raises(license_stripe.StripeError):
        license_stripe.setup_webhook("https://127.0.0.1:8001/api/system/license/stripe-webhook/")  # Stripe cannot reach this
    with pytest.raises(license_stripe.StripeError):
        license_stripe.setup_webhook("http://api.example.com/x")


def test_a_key_without_the_right_gets_a_clear_message_and_the_screen_api_works(db, plus, monkeypatch):
    stripe_link()

    def denied(method, path, data=None, l=None, key=None):
        raise license_stripe.StripeError("The provided key does not have the required permissions for this endpoint")

    monkeypatch.setattr(license_stripe, "call", denied)
    monkeypatch.setattr("apps.core.system.get", lambda: {"backend_url": "https://api.example.com"})
    r = plus.post("/api/system/license/stripe/", {"setup_webhook": True}, format="json")
    assert r.status_code == 400 and "Webhook Endpoints" in r.json()["detail"]
    monkeypatch.setattr(license_stripe, "call", lambda m, p, d=None, l=None, key=None: ({"data": []} if m == "GET" else {"id": "we_1", "secret": "whsec_zzz"}))
    r = plus.post("/api/system/license/stripe/", {"setup_webhook": True}, format="json")
    assert r.status_code == 200 and r.json()["ok"] and r.json()["has_webhook_secret"] is True


def test_the_payment_methods_and_the_descriptor_are_settings_of_the_stripe_link(db):
    from apps.integrations import providers

    keys = [f["key"] for f in providers.PROVIDERS["stripe"]["fields"]]
    assert keys == ["sandbox", "secret_key", "webhook_secret", "test_secret_key", "test_webhook_secret", "payment_methods", "descriptor"]
    pm = next(f for f in providers.PROVIDERS["stripe"]["fields"] if f["key"] == "payment_methods")
    assert pm["type"] == "multi" and [o["value"] for o in pm["options"]] == ["card", "ideal", "sepa_debit", "bancontact"] and not pm["required"]
