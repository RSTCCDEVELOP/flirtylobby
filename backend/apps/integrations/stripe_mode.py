# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net


"""Stripe sandbox mode: a switch in the Stripe API link (Admin -> API keys -> Stripe -> Settings). When it is on, everything that uses that link (licence payments, AI credit,
the shop, donations, the webhook) talks to Stripe's own test environment with the test keys (sk_test_/rk_test_ and the test webhook secret): real Stripe screens and
webhooks, but no real money. When it is off, the live keys are used. Not the same as the sandbox of easy2edit itself (Admin -> Sandbox), which only simulates payments."""

TEST_PREFIX = ("sk_test_", "rk_test_")


def sandbox_on(cfg):
    return str((cfg or {}).get("sandbox") or "").lower() in ("yes", "true", "1", "on")


def effective(cfg):
    """The settings of a Stripe link as they are used now: in sandbox mode the test keys take the place of the live keys. Other settings stay as they are."""
    c = dict(cfg or {})
    if sandbox_on(c):
        c["secret_key"] = str(c.get("test_secret_key") or "").strip()
        c["webhook_secret"] = str(c.get("test_webhook_secret") or "").strip()
    return c


def key_of(cfg):
    return str(effective(cfg).get("secret_key") or "").strip()


def mode_of(cfg):
    """"test" or "live": what the key in use is (a live link can also hold a test key)."""
    return "test" if key_of(cfg).startswith(TEST_PREFIX) else "live"


def webhook_field(cfg):
    """Where a new webhook secret is kept: the test webhook belongs to the test environment."""
    return "test_webhook_secret" if sandbox_on(cfg) else "webhook_secret"
