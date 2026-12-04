# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net


"""Stripe sandbox mode: a switch in the Stripe link; when it is on, everything that uses the link talks to Stripe's test environment with the test keys."""
import pytest

from apps.core import license_stripe
from apps.integrations import providers
from apps.integrations.models import Integration
from apps.integrations.stripe_mode import effective, mode_of, sandbox_on

LIVE = {"secret_key": "sk_live_AAA", "webhook_secret": "whsec_live", "test_secret_key": "sk_test_BBB", "test_webhook_secret": "whsec_test", "descriptor": "SHOP"}


def test_the_switch_chooses_the_keys():
    assert effective(LIVE)["secret_key"] == "sk_live_AAA" and mode_of(LIVE) == "live" and not sandbox_on(LIVE)
    on = {**LIVE, "sandbox": "yes"}
    c = effective(on)
    assert c["secret_key"] == "sk_test_BBB" and c["webhook_secret"] == "whsec_test" and c["descriptor"] == "SHOP" and mode_of(on) == "test"
    assert effective({"sandbox": "yes", "secret_key": "sk_live_AAA"})["secret_key"] == ""  # never the live key in the sandbox mode


def test_the_test_button_wants_a_test_key_in_the_sandbox_mode():
    ok, msg = providers.test_stripe({"sandbox": "yes", "secret_key": "sk_live_AAA"})
    assert not ok and "Test secret key" in msg
    ok, msg = providers.test_stripe({"sandbox": "yes", "test_secret_key": "sk_live_AAA"})
    assert not ok and "testsleutel" in msg


def test_the_test_fields_only_show_in_the_sandbox_mode():
    fields = {f["key"]: f for f in providers.PROVIDERS["stripe"]["fields"]}
    assert fields["sandbox"]["type"] == "switch" and fields["sandbox"]["default"] == "no"
    assert fields["test_secret_key"]["when"] == {"key": "sandbox", "value": "yes"} and fields["test_secret_key"]["secret"]
    assert fields["secret_key"]["when"] == {"key": "sandbox", "value": "no"}


@pytest.mark.django_db
def test_the_licence_payments_use_the_test_keys(monkeypatch):
    o = Integration(name="Stripe", slug="stripe", provider="stripe", enabled=True, superadmin_only=True)
    o.config = {**LIVE, "sandbox": "yes"}
    o.save()
    c = license_stripe.config()
    assert c["secret_key"] == "sk_test_BBB" and c["webhook_secret"] == "whsec_test" and c["sandbox"] is True
    assert license_stripe.public()["mode"] == "test"
    calls = []

    def fake_call(method, path, data=None, l=None, key=None):
        calls.append((method, path, key))
        return {"data": []} if method == "GET" else {"id": "we_1", "secret": "whsec_new_test"}

    monkeypatch.setattr(license_stripe, "call", fake_call)
    license_stripe.setup_webhook("https://api.example.nl/api/license/stripe/webhook/")
    assert all(k == "sk_test_BBB" for _m, _p, k in calls)  # the webhook is made in the test environment
    o.refresh_from_db()
    assert o.config["test_webhook_secret"] == "whsec_new_test" and o.config["webhook_secret"] == "whsec_live"  # the live webhook stays as it was
    o.config = {**o.config, "sandbox": "no"}
    o.save()
    assert license_stripe.config()["secret_key"] == "sk_live_AAA"
