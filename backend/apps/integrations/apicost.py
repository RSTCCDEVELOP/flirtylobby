# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The cost of the use of an API link (set by a superadmin+ per link): the purchase price per request in euros, for the input and for the output, counted in tokens (the unit of the AI use),
booked in the central tokens system (AiUsage) and taken from the credit of the person who asks. When that credit is gone (or the provider says that its balance is gone) the link is switched off and the superadmin+ users get one e-mail.
`track(provider, method)` is called after a request to an API; it never raises."""
import logging
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

logger = logging.getLogger(__name__)
WRITE = ("POST", "PUT", "PATCH", "DELETE")
DEFAULT_MARGIN = 35  # the standard margin of the products (percent on the purchase price; see pricing.json: hosting markup and share)
AI_PROVIDERS = ("anthropic", "openai", "gemini")  # these are priced per token in Admin -> AI, not per request
NO_CREDIT = "Geen tegoed"  # what the test of a provider says when its balance is empty (see providers.test_spryng)


def eur_per_million():
    """What 1 million tokens are worth in euros: the input price of the standard AI model (Claude Sonnet), at the rate of the AI settings. The tokens of the API use are counted at this value."""
    from . import aiusage
    from .models import AiSettings

    st = AiSettings.load()
    pin, _pout, _ = aiusage.price_of(st, "anthropic", "claude-sonnet-5-5")
    rate = float(st.rate or 1) if st.cost_currency != st.currency else 1.0
    return Decimal(str(pin * rate)).quantize(Decimal("0.0001"))


def tokens_for(eur):
    """Euros -> tokens at the value of a token (rounded up, so that a request that costs something is never 0 tokens). Raises ValueError when the AI prices are not set."""
    eur = Decimal(str(eur or 0))
    val = eur_per_million()
    if val <= 0:
        raise ValueError("De prijs van een AI-token is niet ingesteld (Admin → AI → prijzen).")
    if eur <= 0:
        return 0
    return int((eur / val * Decimal(1_000_000)).to_integral_value(rounding="ROUND_CEILING"))


def sell_prices(in_eur, out_eur, in_tokens, out_tokens, margin=DEFAULT_MARGIN):
    """The selling price: the purchase price with the margin, per request and per 1 million tokens, for the input and for the output. A price per million is 0 when there are no tokens."""
    m = 1 + Decimal(str(margin or 0)) / 100
    ein, eout = Decimal(str(in_eur or 0)) * m, Decimal(str(out_eur or 0)) * m
    per = lambda eur, tok: str((eur / Decimal(tok) * 1_000_000).quantize(Decimal("0.0001"))) if tok else "0"  # noqa: E731
    return {"margin": str(Decimal(str(margin or 0))), "in_eur": str(ein.quantize(Decimal("0.000001"))), "out_eur": str(eout.quantize(Decimal("0.000001"))),
            "in_per_million": per(ein, int(in_tokens or 0)), "out_per_million": per(eout, int(out_tokens or 0))}


def lookup_price(provider, label):
    """Ask Claude (with the web search) what the supplier of this API charges per request: the purchase price in euros -> {"in_eur", "out_eur", "note", "source"}.
    in_eur is the price of the request, out_eur only what is charged separately for the answer or data that comes back (mostly 0). Raises ValueError with a readable message."""
    import json
    import re

    from . import ai

    if provider in AI_PROVIDERS:
        raise ValueError("Een AI-aanbieder rekent per token: die prijzen staan bij Admin → AI (prijzen).")
    prompt = (f"What does the supplier of the {label} API (provider key: {provider}) charge for one request? I need our purchase price (what we pay as a customer, pay-as-you-go) in EUR, from the official price list on the internet. "
              "Reply with ONLY a JSON object: {\"in_eur\": number, \"out_eur\": number, \"note\": \"one short sentence in Dutch about what the price is for\", \"source\": \"url of the price list\"}. "
              "in_eur = the price of one request. out_eur = only what is charged separately for the answer or the data that comes back (almost always 0). If the supplier has tiers, take the standard price of one request at normal use; "
              "if the price is in another currency, convert it to EUR approximately; if there is no price per request but a bundle, divide it by the number of requests in the bundle. "
              "If you cannot find a price, use null for in_eur.")
    out = ai.claude("You research prices of web APIs. Reply with ONLY a JSON object, no other text.", prompt, max_tokens=800, timeout=120, web=True)
    m = re.search(r"\{.*\}", out, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except ValueError:
        d = {}
    try:
        ein, eout = Decimal(str(d.get("in_eur"))), Decimal(str(d.get("out_eur") or 0))
    except ArithmeticError:
        raise ValueError("Claude vond geen prijs voor deze API. Vul de inkoopprijs zelf in.")
    if ein < 0 or eout < 0 or ein > 5 or eout > 5:
        raise ValueError("Claude gaf een prijs die niet klopt. Vul de inkoopprijs zelf in.")
    return {"in_eur": ein.quantize(Decimal("0.000001")), "out_eur": eout.quantize(Decimal("0.000001")), "note": str(d.get("note") or "")[:300], "source": str(d.get("source") or "")[:300]}


def track(provider, method="GET", ok=True):
    """Count one request of the first link of this provider that is on, in the central tokens system: one line in the AI use (the input and the output tokens of the request; what it costs us, what is charged
    with the margin of the group) and the charge is taken from the credit of the person who asks (when credit is required for that person). When that credit is gone the link is switched off
    (when asked) and the superadmin+ users get one e-mail. Never raises."""
    try:
        from . import aiusage
        from .models import AiSettings, AiUsage, Integration

        obj = Integration.objects.filter(provider=provider, enabled=True).order_by("id").first()
        if not obj or not obj.cost_enabled:
            return
        write = str(method).upper() in WRITE
        tin, tout, ein, eout = obj.cost_in_tokens, obj.cost_out_tokens, Decimal(obj.cost_in_eur), Decimal(obj.cost_out_eur)
        user = aiusage.current_user()
        st = AiSettings.load()
        grp, billable, owner, margins, cfg = aiusage._billing(st, user)
        rate = Decimal(str(st.rate or 1)) if st.cost_currency != st.currency else Decimal(1)
        m = Decimal(str(obj.margin_pct)) if billable else Decimal(0)  # the margin of the link (35% as standard); a cost of the reseller himself has none
        charged = ((ein + eout) * (1 + m / 100)).quantize(Decimal("0.000001"))  # (the prices are in the currency that is charged)
        eur = ein + eout
        AiUsage.objects.create(user=user, user_label=(getattr(user, "email", "") or "")[:254], group=grp, billable=billable, owner=owner, source=f"API {obj.slug}", purpose=("POST" if write else "GET"),
                               provider="api", model=obj.slug[:60], tokens_in=tin, tokens_out=tout, ok=ok, cost=(eur / rate).quantize(Decimal("0.000001")), rate=rate, charged=charged)
        if cfg.credit_required and billable and aiusage.subject(user) and charged > 0:
            left = aiusage.credit(user, -charged, "usage", f"API {obj.slug}")
            if left <= 0:
                switch_off(obj, "Het AI-tegoed is op.")
    except Exception:  # noqa: BLE001
        logger.exception("API cost not counted")


def switch_off(obj, reason):
    """No credit: switch the link off (when the superadmin+ asked for that; never a link that has to stay on) and e-mail the superadmin+ users once. -> True when it was switched off."""
    from .models import Integration

    if not obj.off_when_empty or obj.always_on or not obj.enabled:
        return False
    Integration._base_manager.filter(pk=obj.pk).update(enabled=False, off_reason=reason[:200])
    logger.warning("API link %s switched off: %s", obj.slug, reason)
    if obj.mail_when_off and not obj.credit_mailed:
        if _mail_superplus(obj, reason):
            Integration._base_manager.filter(pk=obj.pk).update(credit_mailed=True)
    return True


def _mail_superplus(obj, reason):
    from django.contrib.auth import get_user_model

    try:
        from apps.communication import sending

        from apps.core import system

        site = system.site_name()
        text = (f"Hallo,\n\nDe API-koppeling \"{obj.name}\" ({obj.provider}) van {site} is uitgezet: {reason}\n\n"
                "Waardeer het tegoed op en zet de koppeling weer aan bij Admin → API keys. Je krijgt hierover pas weer een e-mail nadat het tegoed is aangevuld of de koppeling weer aan is gezet.")
        sent = 0
        for u in get_user_model().objects.filter(is_staff=True, is_superadmin_plus=True, is_active=True).exclude(email=""):
            try:
                sending.send_email(u.email, f"API {obj.name} is uitgezet: geen tegoed", text, purpose="security")
                sent += 1
            except Exception:  # noqa: BLE001
                logger.exception("mail about the API credit not sent to %s", u.email)
        return sent > 0
    except Exception:  # noqa: BLE001
        logger.exception("mail about the API credit not sent")
        return False


def after_test(obj, ok, message):
    """The test of a link: when the provider says that its balance is empty, handle it like an empty credit (off and one mail)."""
    if not ok and str(message or "").startswith(NO_CREDIT):
        return switch_off(obj, str(message)[:200])
    return False


def usage(obj, days=30):
    """What was used in the last days (the lines of the central AI use): {requests, tokens_in, tokens_out, eur}."""
    from datetime import timedelta

    from django.db.models import Count, Sum

    from .models import AiUsage

    qs = AiUsage.objects.filter(provider="api", model=obj.slug, created_at__gte=timezone.now() - timedelta(days=days))
    a = qs.aggregate(n=Count("id"), i=Sum("tokens_in"), o=Sum("tokens_out"), e=Sum("charged"))
    return {"requests": a["n"] or 0, "tokens_in": a["i"] or 0, "tokens_out": a["o"] or 0, "eur": str((a["e"] or Decimal(0)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))}
