# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

import logging

from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.accounts.permissions import has_level, has_level_for
from apps.core import modules
from apps.core.modules import module_required
from rest_framework.response import Response

from . import lock, providers
from .models import Integration
from .serializers import IntegrationSerializer

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([AllowAny])
def active_integrations(request):
    """Public: only which integrations are switched on (no settings), so the UI can hide features."""
    if not modules.enabled("integrations"):
        return Response({"active": []})
    return Response({"active": list(Integration.objects.filter(enabled=True).values_list("slug", flat=True))})


@api_view(["GET"])
@permission_classes([has_level("integrations", "use"), module_required("integrations")])
def provider_catalog(request):
    return Response(providers.catalog())


class IntegrationViewSet(viewsets.ModelViewSet):
    queryset = Integration.objects.all()
    serializer_class = IntegrationSerializer
    permission_classes = [has_level_for("integrations", {"list": "use", "retrieve": "use", "create": "manage", "destroy": "manage"}, default="edit"), module_required("integrations")]

    def get_object(self):
        obj = super().get_object()
        # a link that is locked is closed to everything (change, test, sms test, delete) until it was opened with its password
        if obj.locked and self.action not in ("retrieve", "unlock", "lock") and not lock.is_open(self.request.user, obj):
            raise PermissionDenied("Open de koppeling eerst met het wachtwoord.")
        return obj

    @action(detail=True, methods=["post"])
    def unlock(self, request, pk=None):
        """Open a locked link with its password (30 minutes, only for this person)."""
        obj = self.get_object()
        if not obj.locked:
            return Response(self.get_serializer(obj).data)
        res = lock.try_open(request.user, obj, request.data.get("password"))
        if res == "blocked":
            return Response({"detail": "Te veel pogingen. Probeer het over 10 minuten opnieuw."}, status=429)
        if res != "ok":
            return Response({"detail": "Het wachtwoord is onjuist."}, status=400)
        logger.info("Link %s opened by %s", obj.slug, request.user.email)
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"])
    def lock(self, request, pk=None):
        """Close a locked link again (before the 30 minutes are over)."""
        obj = self.get_object()
        lock.close(request.user, obj)
        return Response(self.get_serializer(obj).data)

    def get_queryset(self):
        """A link of the superadmins is only seen and changed by superadmins."""
        qs = Integration.objects.all()
        return qs if self.request.user.is_staff else qs.filter(superadmin_only=False)

    @staticmethod
    def _capture_links(*objs):
        """A link "in every installation" was made, changed or removed: write the list of those links (default_links.json, part of the code) again, so that it goes with the next push
        and every installation makes the link at its start (entrypoint.sh: default_links apply), before anybody logs in."""
        if not any(o is not None and (o.in_installation or o.always_on) for o in objs):
            return
        from . import default_links

        try:
            default_links.capture()
        except OSError:  # (an installation whose code folder cannot be written)
            logger.warning("default_links.json could not be written")

    def perform_create(self, serializer):
        super().perform_create(serializer)
        self._capture_links(serializer.instance)

    def perform_update(self, serializer):
        before = Integration.objects.filter(pk=serializer.instance.pk).first()
        super().perform_update(serializer)
        self._capture_links(before, serializer.instance)

    def perform_destroy(self, instance):
        was = Integration(in_installation=instance.in_installation, always_on=instance.always_on)
        super().perform_destroy(instance)
        self._capture_links(was)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.enabled:
            return Response({"detail": "Zet de koppeling eerst uit (Wijzig) voordat je hem verwijdert."}, status=400)
        if (obj.always_on or obj.in_installation) and not getattr(request.user, "is_superplus", False):
            return Response({"detail": "Alleen een superadmin+ kan een systeemkoppeling verwijderen."}, status=403)
        if obj.provider == "s3":
            from apps.medialib.models import MediaItem

            if MediaItem.objects.filter(storage="s3").exists():
                return Response({"detail": "Er staan nog bestanden op S3. Verplaats ze eerst naar lokaal (Admin → Media)."},
                                status=400)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def test(self, request, pk=None):
        obj = self.get_object()
        from apps.sandbox import service as sandbox

        if sandbox.active("integrations"):
            ok, message = True, "Gesimuleerd (sandbox): er is geen echte verbinding gemaakt."
        else:
            ok, message = providers.PROVIDERS[obj.provider]["test"](obj.config)
        obj.last_test_ok, obj.last_test_message, obj.last_test_at = ok, message[:300], timezone.now()
        obj.save(update_fields=["last_test_ok", "last_test_message", "last_test_at"])
        logger.info("Integration test %s: %s", obj.slug, "ok" if ok else "failed")
        from . import apicost

        if apicost.after_test(obj, ok, message):  # the provider has no balance left: the link is off now (and the superadmin+ users got one e-mail)
            obj.refresh_from_db()
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"], url_path="cost-tokens")
    def cost_tokens(self, request, pk=None):
        """Superadmin+: the button "Calculate AI tokens". {lookup, in_eur, out_eur, margin} -> the purchase price (with lookup: asked to Claude, which reads the price list of the supplier), the tokens
        at the value of an AI token, and the selling price per request and per 1 million tokens with the margin (35% as standard). When the lookup fails the typed prices are calculated and the reason comes back."""
        from decimal import Decimal, InvalidOperation

        from . import apicost

        if not getattr(request.user, "is_superplus", False):
            return Response({"detail": "Alleen voor een superadmin+."}, status=403)
        obj = self.get_object()
        d = request.data
        if obj.provider in apicost.AI_PROVIDERS:  # an AI supplier is priced per token: show what that costs the end user (the price table and the margins of Admin -> AI)
            return Response({"ai": apicost.ai_prices(obj), "eur_per_million": str(apicost.eur_per_million())})
        try:
            ein, eout = Decimal(str(d.get("in_eur") or 0)), Decimal(str(d.get("out_eur") or 0))
            margin = Decimal(str(d.get("margin"))) if d.get("margin") not in (None, "") else apicost.effective_margin(obj)
            monthly = Decimal(str(d.get("monthly_eur") if d.get("monthly_eur") not in (None, "") else obj.monthly_fee_eur))
            reqs = int(d.get("requests_per_month") if d.get("requests_per_month") not in (None, "") else obj.requests_per_month)
        except (InvalidOperation, ValueError):
            return Response({"detail": "Dit bedrag is ongeldig."}, status=400)
        if ein < 0 or eout < 0 or monthly < 0 or reqs < 0 or not 0 <= margin <= 1000:
            return Response({"detail": "Dit bedrag is ongeldig."}, status=400)
        out = {}
        if d.get("lookup"):
            try:
                found = apicost.lookup_price(obj.provider, providers.PROVIDERS.get(obj.provider, {}).get("label", obj.provider))
                ein, eout, monthly = found["in_eur"], found["out_eur"], found["monthly_eur"]
                out.update({"note": found["note"], "source": found["source"]})
            except ValueError as e:
                out["lookup_error"] = str(e)
        # a fixed amount per month is spread over the requests of a month: the average of the real use (statistics), or what was set, or an assumption
        avg = apicost.monthly_requests(obj, reqs)
        fee = apicost.fee_per_request(monthly, avg["value"])
        label = providers.PROVIDERS.get(obj.provider, {}).get("label", obj.provider)
        if obj.provider not in apicost.AI_PROVIDERS:  # (an AI supplier is priced per token in Admin -> AI)
            ein, eout, monthly, est_note, estimated = apicost.ensure_cost(obj.provider, label, ein, eout, monthly, avg["value"])
            if estimated:  # a cost is never 0: an estimate was made and filled in
                out.update({"estimated": True, "note": est_note, "source": out.get("source", "")})
                fee = apicost.fee_per_request(monthly, avg["value"])
        total_in = ein + fee  # the price of a request with its share of the fixed amount
        try:
            tin, tout = apicost.tokens_for(total_in), apicost.tokens_for(eout)
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({**out, "monthly_eur": str(monthly), "fee_per_request": str(fee), "in_total_eur": str(total_in), "requests_per_month": avg["value"], "requests_source": avg["source"], "requests_counted": avg["counted"],
                         "in_eur": str(ein), "out_eur": str(eout), "in_tokens": tin, "out_tokens": tout, "margin": str(margin), "eur_per_million": str(apicost.eur_per_million()),
                         "sell": apicost.sell_prices(total_in, eout, tin, tout, margin)})

    # ── the SMS screens: send a test code to a phone and enter it (the same steps as a verification), for the SMS links ──
    SMS_SALT = "integration-sms-test"

    @action(detail=True, methods=["post"], url_path="sms-test")
    def sms_test(self, request, pk=None):
        """Step 1: send a test code by SMS through this link. {phone} -> {token, sandbox_code?}. The token (valid 10 minutes) goes back with the code in sms-verify."""
        import hashlib
        import secrets

        from django.core import signing
        from django.core.cache import cache

        from apps.sandbox import service as sandbox
        from apps.security import twofa

        from . import spryng

        obj = self.get_object()
        if obj.provider not in ("spryng", "seven", "bird"):
            return Response({"detail": "Deze koppeling verstuurt geen sms."}, status=400)
        if cache.get(f"smstest:{request.user.pk}"):
            return Response({"detail": "Wacht even voordat je opnieuw een code laat versturen."}, status=429)
        phone = str(request.data.get("phone") or "").strip()
        try:
            phone = spryng.number(phone)  # +31612345678
        except spryng.SpryngError as e:
            return Response({"detail": str(e)}, status=400)
        saved = ""
        if not str(getattr(request.user, "mobile", "") or "").strip():  # a number that is typed here is kept in the profile of the login (only when there is none yet), so it is filled in next time
            request.user.mobile = phone[:20]
            request.user.save(update_fields=["mobile"])
            saved = request.user.mobile
        code = (sandbox.get()["fixed_code"] if sandbox.active() else "") or f"{secrets.randbelow(10**6):06d}"
        shown = f"{code[:3]}-{code[3:]}" if len(code) == 6 and code.isdigit() else code
        text = f"easy2edit testcode: {shown}"
        out = {"phone_saved": saved} if saved else {}
        try:
            if sandbox.code_visible():
                out["sandbox_code"] = shown  # the sandbox is on: the screen shows the code and fills it in
            if sandbox.code_on_screen():
                pass  # nothing is sent
            else:
                sent = twofa.send_via(obj, phone, text)  # this very link (not the first one that is on)
                if obj.provider == "seven" and isinstance(sent, dict):
                    from . import seven

                    state, err_code = seven.delivery(obj.config, sent.get("id"))
                    if state in ("REJECTED", "FAILED", "EXPIRED", "NOTDELIVERED", "UNDELIVERED"):
                        raise twofa.DeliveryError(f"seven.io heeft het bericht aangenomen, maar de operator heeft het niet bezorgd ({state}, foutcode {err_code or '?'}). Het tegoed kan toch afgeschreven zijn. Neem contact op met seven.io (support@seven.io) en noem het nummer {phone}.")
        except (spryng.SpryngError, twofa.DeliveryError) as e:
            # the reason is kept on the link too: the card shows it (red dot and the message)
            obj.last_test_ok, obj.last_test_message, obj.last_test_at = False, f"Sms-test mislukt: {e}"[:300], timezone.now()
            obj.save(update_fields=["last_test_ok", "last_test_message", "last_test_at"])
            return Response({"detail": str(e), **({"phone_saved": saved} if saved else {})}, status=502)
        cache.set(f"smstest:{request.user.pk}", 1, 30)
        digest = hashlib.sha256(f"{pk}:{code}:{request.user.pk}".encode()).hexdigest()
        out["token"] = signing.dumps({"id": obj.pk, "h": digest}, salt=self.SMS_SALT)
        logger.info("SMS test code sent through %s", obj.slug)
        return Response(out)

    @action(detail=True, methods=["post"], url_path="sms-verify")
    def sms_verify(self, request, pk=None):
        """Step 2: the code that arrived. {token, code} -> {ok}. Marks the link as tested when the code is right."""
        import hashlib
        import hmac

        from django.core import signing

        obj = self.get_object()
        try:
            data = signing.loads(str(request.data.get("token") or ""), salt=self.SMS_SALT, max_age=600)
        except signing.BadSignature:
            return Response({"detail": "De code is verlopen. Vraag een nieuwe aan."}, status=400)
        code = str(request.data.get("code") or "").replace("-", "").replace(" ", "").strip()
        want = hashlib.sha256(f"{pk}:{code}:{request.user.pk}".encode()).hexdigest()
        if data.get("id") != obj.pk or not hmac.compare_digest(str(data.get("h")), want):
            return Response({"detail": "De code is onjuist."}, status=400)
        obj.last_test_ok, obj.last_test_message, obj.last_test_at = True, "Sms-test gelukt: de code kwam aan.", timezone.now()
        obj.save(update_fields=["last_test_ok", "last_test_message", "last_test_at"])
        return Response({"ok": True, **{"integration": self.get_serializer(obj).data}})


@api_view(["POST"])
@permission_classes([has_level("integrations", "edit"), module_required("integrations")])
def model_list(request):
    """The models of a provider: with the key typed in the form, or with the key of a saved link (id)."""
    provider = str(request.data.get("provider") or "")
    cfg = {}
    if request.data.get("id"):
        obj = Integration.objects.filter(pk=request.data["id"], provider=provider, **({} if request.user.is_staff else {"superadmin_only": False})).first()
        cfg = dict(obj.config) if obj and lock.is_open(request.user, obj) else {}  # (a locked link only gives its key once it was opened)
    typed = str(request.data.get("api_key") or "")
    if typed and not typed.startswith("•"):
        cfg["api_key"] = typed
    try:
        return Response({"models": providers.list_models(provider, cfg)})
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)


@api_view(["POST"])
@permission_classes([has_level("integrations", "manage"), module_required("integrations")])
def export_all(request):
    """All links including their keys, locked with a password."""
    from . import backup, transfer

    pw = str(request.data.get("password") or "")
    if len(pw) < 8:
        return Response({"detail": "Kies een wachtwoord van minstens 8 tekens om het bestand te beveiligen."}, status=400)
    rows = backup._export({"include_secrets": True, "hide_superadmin": not request.user.is_staff})
    closed = {o.slug for o in Integration.objects.filter(locked=True) if not lock.is_open(request.user, o)}  # a link that is locked is not exported before it was opened
    rows = [r for r in rows if r.get("slug") not in closed]
    logger.info("API links exported by %s (%s links)", request.user.email, len(rows))
    return Response(transfer.pack(rows, pw))


@api_view(["POST"])
@permission_classes([has_level("integrations", "manage"), module_required("integrations")])
def import_all(request):
    """Load an export file: new links are created, existing ones (same name) are updated, keys included."""
    from . import backup, transfer

    try:
        rows = transfer.unpack(request.data.get("bundle"), str(request.data.get("password") or ""))
    except ValueError as e:
        return Response({"detail": str(e)}, status=400)
    if not request.user.is_staff:  # a non-superadmin cannot touch the links of the superadmins
        locked = set(Integration.objects.filter(superadmin_only=True).values_list("slug", flat=True))
        rows = [{k: v for k, v in r.items() if k != "superadmin_only"} for r in rows if r.get("slug") not in locked]
    msg = backup._apply(rows, None)
    logger.info("API links imported by %s (%s links)", request.user.email, len(rows))
    return Response({"detail": msg, "count": len(rows)})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def links_check(request):
    """Superadmin only. Before anything with the keys of the easy2edit server a code by e-mail or SMS is needed (the gate, 15 minutes open):
    GET = the gate state, or (gate open) the comparison with the easy2edit server (keys are never shown); POST {gate: send, method} | {gate: verify, code} | {check} | {seal, password} | {password} (update)."""
    if not request.user.is_staff:
        return Response({"detail": "Alleen voor een superadmin."}, status=403)
    from . import default_links, keygate

    d = request.data if request.method == "POST" else {}
    if d.get("gate") == "send":
        try:
            return Response(keygate.send(request.user, str(d.get("method") or "email")))
        except keygate.GateError as e:
            return Response({"detail": str(e)}, status=400)
    if d.get("gate") == "master_login":
        try:
            return Response(keygate.master_login(request.user, d.get("email"), d.get("password")))
        except keygate.GateError as e:
            return Response({"detail": str(e)}, status=400)
    if d.get("gate") == "master_verify":
        try:
            keygate.master_verify(request.user, d.get("challenge"), d.get("code"))
        except keygate.GateError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({"granted": True})
    if d.get("gate") == "verify":
        try:
            keygate.verify(request.user, d.get("code"))
        except keygate.GateError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({"granted": True})
    if not keygate.granted(request.user):
        return Response({"gate": True, "granted": False, "methods": keygate.methods(request.user), "detail": "Eerst een code bevestigen."}, status=403)
    pw = str(d.get("password") or "") if request.method == "POST" else ""
    if request.method == "POST":
        if d.get("check"):
            return Response(default_links.check(pw or None))
        if d.get("seal"):  # make the installation file (links with keys, locked with this password)
            try:
                slugs = default_links.seal_file(pw)
            except ValueError as e:
                return Response({"detail": str(e)}, status=400)
            return Response({"sealed": slugs})
        done = default_links.apply(refresh_keys=True, password=pw or None)
        return Response({**default_links.check(pw or None), "results": done})
    return Response(default_links.check())
