# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The easy2edit order form: a system object ("easy2edit-orderform") that an editor puts on a page of a main site (a site manager server).
A visitor fills it in without logging in: his website, his company (or he is a private person), the contact person, the standard installation,
the design (a web template or later) and the hosting. He confirms his e-mail address with a code; the form then becomes a quote of the standard
reseller (the creator): the customer gets an account and an e-mail to look at the quote, change it or approve it; the reseller gets a note."""
import hmac
import re
import secrets

from django.core import signing
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from . import creator, sales, sitemanager

SALT_CHALLENGE, SALT_TOKEN = "orderform-challenge", "orderform-verified"
TOKEN_AGE = 3600  # a confirmed address stays good for an hour
FIELDS = (*creator.FIELDS, *creator.EXTRA)


class VerifyThrottle(AnonRateThrottle):
    rate = "6/hour"
    scope = "orderform_verify"


class CheckThrottle(AnonRateThrottle):
    rate = "30/hour"
    scope = "orderform_check"


class SendThrottle(AnonRateThrottle):
    rate = "10/hour"
    scope = "orderform_send"


def live():
    """The form works on a main site, while its system object is on."""
    from apps.sysobjects.models import SystemObject

    return sitemanager.server_enabled() and SystemObject.objects.filter(kind="orderform", enabled=True).exists()


def _verified(token, email):
    try:
        return signing.loads(str(token or ""), salt=SALT_TOKEN, max_age=TOKEN_AGE).get("e") == email.lower()
    except signing.BadSignature:
        return False


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@throttle_classes([SendThrottle])
def index(request):
    """GET: what the form offers (installations, hosting, periods, templates). POST: the filled-in form with the token of the confirmed address -> a quote."""
    if not live():
        return Response({"detail": "Niet beschikbaar."}, status=status.HTTP_404_NOT_FOUND)
    if request.method == "GET":
        o = creator.options(None)
        return Response({k: o[k] for k in ("presets", "hosting", "periods", "templates")})
    raw = request.data if isinstance(request.data, dict) else {}
    email = str(raw.get("contact_email") or "").strip().lower()
    if not _verified(raw.get("token"), email):
        return Response({"detail": "Bevestig eerst je e-mailadres.", "verify": True}, status=status.HTTP_403_FORBIDDEN)
    design = raw.get("design") if isinstance(raw.get("design"), dict) else {}
    mode = design.get("mode") if design.get("mode") in ("template", "later") else "later"  # a visitor chooses a template, or later (custom work is agreed with the reseller)
    clean = {**{k: raw.get(k) for k in FIELDS if k in raw}, "contact_email": email, "customer_type": raw.get("customer_type"), "preset": raw.get("preset"), "hosting": raw.get("hosting"),
             "renew_months": raw.get("renew_months"), "design": {"mode": mode, **({"template": design.get("template")} if mode == "template" else {})},
             "kind": "quote", "make_account": True, "note": ""}
    creator.use_origin(request)
    try:
        order = creator.create(clean, None, public=True)
    except creator.CreatorError as e:
        return Response({"detail": str(e), "errors": getattr(e, "errors", {})}, status=status.HTTP_400_BAD_REQUEST)
    remark = re.sub(r"[ \t]+", " ", str(raw.get("remark") or "")).strip()[:2000]
    d = dict(order.data or {})
    by = f"{d.get('contact_first_name', '')} {d.get('contact_last_name', '')}".strip()
    from django.utils import timezone

    d["updates"] = [{"id": secrets.token_hex(6), "at": timezone.now().isoformat(timespec="minutes"), "by": by[:80], "stage": "offerte", "from": "customer", "files": [],
                     "text": "Aangevraagd via het orderformulier op de website." + (f"\n\n{remark}" if remark else "")}]
    d["source"] = "orderform"
    order.data = d
    order.save(update_fields=["data"])
    mailed, problem = "", ""
    try:
        mailed = creator.mail_quote(order)
    except Exception as e:  # noqa: BLE001 - the quote is made; only the e-mail failed
        problem = str(e)[:300]
    _tell_reseller(order, remark)
    return Response({"ok": True, "mailed": mailed, "mail_error": problem, "site_name": d.get("site_name", "")}, status=status.HTTP_201_CREATED)


def _tell_reseller(order, remark):
    from apps.communication import sending

    to = creator.reseller_address(order)
    if not to:
        return
    d = order.data or {}
    who = " ".join(x for x in (d.get("contact_first_name"), d.get("contact_last_name")) if x)
    body = (f"Er is een offerte aangevraagd via het orderformulier op de website.\n\n"
            f"Website: {d.get('site_name') or '-'} ({d.get('frontend_url') or '-'})\n"
            f"{'Bedrijf: ' + d['company_name'] + chr(10) if d.get('company_name') else 'Particulier' + chr(10)}"
            + ("" if order.entity_id or d.get("customer_type") == "private" else "Let op: dit bedrijf bestond al. De offerte is (nog) niet aan het bedrijf gekoppeld; controleer en koppel het zelf.\n")
            + f"Contactpersoon: {who} <{d.get('contact_email') or '-'}>, {d.get('mobile') or d.get('phone') or '-'}\n"
            + (f"\nOpmerking:\n{remark}\n" if remark else "")
            + f"\nDe offerte staat in easy2edit implementaties onder Projecten: {creator.site_url()}/dashboard/superadmin/creator\n")
    try:
        sending.send_email(to, f"Offerteaanvraag via de website: {d.get('site_name') or ''}", body, reply_to=d.get("contact_email") or None)
    except Exception:  # noqa: BLE001 - the quote is there; the note is a courtesy
        pass


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@throttle_classes([VerifyThrottle])
def verify(request):
    """Send a code of 6 letters and digits (valid 10 minutes) to the address -> the challenge that goes back with the code."""
    from apps.communication import sending

    if not live():
        return Response({"detail": "Niet beschikbaar."}, status=status.HTTP_404_NOT_FOUND)
    email = str((request.data or {}).get("email") or "").strip().lower()
    if not sales.EMAIL_RE.fullmatch(email):
        return Response({"detail": "Vul een geldig e-mailadres in."}, status=status.HTTP_400_BAD_REQUEST)
    code = "".join(secrets.choice(sales.CODE_CHARS) for _ in range(6))
    try:
        sending.send_email(email, "Je bevestigingscode", f"Je code om je e-mailadres te bevestigen voor je easy2edit-aanvraag: {code}\n\nDe code is 10 minuten geldig. Heb je dit niet aangevraagd? Dan kun je deze e-mail negeren.",
                           purpose="security", code=code)
    except sending.DeliveryError as e:
        return Response({"detail": str(e)}, status=status.HTTP_502_BAD_GATEWAY)
    return Response({"challenge": signing.dumps({"e": email, "h": sales._digest(email, code)}, salt=SALT_CHALLENGE)})


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@throttle_classes([CheckThrottle])
def verify_check(request):
    """The code and the challenge -> a token (valid an hour) that proves the address."""
    if not live():
        return Response({"detail": "Niet beschikbaar."}, status=status.HTTP_404_NOT_FOUND)
    d = request.data if isinstance(request.data, dict) else {}
    email, code = str(d.get("email") or "").strip().lower(), re.sub(r"[^A-Za-z0-9]", "", str(d.get("code") or "")).upper()
    try:
        ch = signing.loads(str(d.get("challenge") or ""), salt=SALT_CHALLENGE, max_age=600)
    except signing.SignatureExpired:
        return Response({"detail": "De code is verlopen. Vraag een nieuwe aan."}, status=status.HTTP_400_BAD_REQUEST)
    except signing.BadSignature:
        return Response({"detail": "Vraag eerst een code aan."}, status=status.HTTP_400_BAD_REQUEST)
    if ch.get("e") != email or not hmac.compare_digest(ch.get("h", ""), sales._digest(email, code)):
        return Response({"detail": "Deze code klopt niet."}, status=status.HTTP_400_BAD_REQUEST)
    return Response({"token": signing.dumps({"e": email}, salt=SALT_TOKEN)})
