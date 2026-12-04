# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net


"""The easy2edit creator: the screens on the easy2edit server (options, orders, make, mail, cancel), the call of a new installation that uses its code (redeem), and that same step on
the new installation itself (setup_order: it asks the easy2edit server and fills in its onboarding)."""
import json
import logging
import urllib.error
import urllib.request

from django.http import FileResponse, Http404, HttpResponse
from rest_framework.decorators import api_view, authentication_classes, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import creator, sitemanager
from .models import InstallOrder

logger = logging.getLogger(__name__)
ORDER_KEY = "install_order"  # in SystemSettings.data of the new installation: the order it was set up with (licence, code, reseller): no payment is needed then


def _guard(request):
    if not sitemanager.server_enabled():
        raise Http404
    if not creator.may_use(request.user):
        return Response({"detail": "Je hebt hier geen rechten voor."}, status=403)
    return None


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def creator_index(request):
    """GET: the choices and the orders. POST: make an order ({..., send_mail, mail_to}) -> the order (with the code and the licence key)."""
    creator.use_origin(request)  # links in the e-mails: the local frontend while testing on a development computer
    refusal = _guard(request)
    if refusal:
        return refusal
    if request.method == "GET":
        return Response({**creator.options(request.user), "orders": [creator.brief(o) for o in creator.orders_for(request.user)], "people": creator.team_people(request.user),
                         "me": str(request.user.email or "").lower()})
    try:
        order = creator.create(request.data, request.user)
    except creator.CreatorError as e:
        return Response({"detail": str(e), "errors": getattr(e, "errors", {})}, status=400)
    mailed, mail_error = "", ""
    if request.data.get("send_mail") in (True, "true", "1", "yes"):
        try:
            mailed = creator.mail_quote(order, request.data.get("mail_to")) if order.status == "quote" else creator.mail(order, request.data.get("mail_to"))
        except Exception as e:  # noqa: BLE001 - the order is made; only the e-mail failed
            mail_error = str(e)[:300] or "De e-mail kon niet worden verstuurd."
    elif order.person_id:  # not mailed: the contact person still gets his login, to follow or change the order (or quote)
        try:
            mailed = creator.mail_account(order)
        except Exception as e:  # noqa: BLE001
            mail_error = str(e)[:300] or "De e-mail kon niet worden verstuurd."
    return Response({"order": creator.brief(order), "mailed": mailed, "mail_error": mail_error}, status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
def creator_design_upload(request):
    """A design proposal (picture or PDF) for the order that is being made, or for a quote that its customer changes: POST file -> {id, name, size, type}."""
    if not sitemanager.server_enabled():
        raise Http404
    if not (creator.may_use(request.user) or creator.has_quote(request.user)):
        return Response({"detail": "Je hebt hier geen rechten voor."}, status=403)
    upload = request.FILES.get("file")
    if not upload:
        return Response({"detail": "Kies een bestand."}, status=400)
    try:
        return Response(creator.design_upload(upload, request.user), status=201)
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_design_file(request, fid):
    """A design proposal to look at: for whoever uploaded it, may see the order that has it, or is its customer."""
    if not sitemanager.server_enabled():
        raise Http404
    found = creator.design_file(fid, request.user)
    if not found:
        return Response({"detail": "Niet gevonden."}, status=404)
    path, ctype, name = found
    resp = FileResponse(open(path, "rb"), content_type=ctype)
    resp["Content-Disposition"] = f'inline; filename="{name.replace(chr(34), "")}"'
    return resp


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_design_thumb(request, fid):
    """The small picture of a design file (the first page of a PDF, or the picture itself), for the same people as the file."""
    if not sitemanager.server_enabled():
        raise Http404
    found = creator.design_thumb(fid, request.user)
    if not found:
        return Response({"detail": "Niet gevonden."}, status=404)
    resp = FileResponse(open(found[0], "rb"), content_type=found[1])
    resp["Cache-Control"] = "private, max-age=3600"
    return resp


@api_view(["GET", "PUT", "POST"])
@permission_classes([IsAuthenticated])
def creator_quote(request, pk):
    """A quote (offerte), for its customer (on his dashboard) or for the creator. GET: the choices and the data (the wizard). PUT: change it.
    POST {action: accept}: approve it -> an order with an installation code and a licence key, mailed to the customer."""
    creator.use_origin(request)  # links in the e-mails: the local frontend while testing on a development computer
    if not sitemanager.server_enabled():
        raise Http404
    order = creator.quote_for(pk, request.user)
    if not order:
        return Response({"detail": "Deze offerte bestaat niet (meer)."}, status=404)
    if request.method == "GET":
        return Response(creator.quote_options(order, request.user))
    by_customer = not creator.may_use(request.user)  # the customer himself: his reseller hears what he changed or that he approved
    old = dict(order.data or {})
    try:
        if request.method == "PUT":
            creator.update_quote(order, request.data, request.user)
            if by_customer:
                _tell_reseller(order, old)
            return Response(creator.quote_options(order, request.user))
        if str(request.data.get("action") or "") != "accept":
            return Response({"detail": "Onbekende actie."}, status=400)
        if request.data.get("data"):
            creator.update_quote(order, request.data.get("data"), request.user)
        creator.accept(order, request.user)
    except creator.CreatorError as e:
        return Response({"detail": str(e), "errors": getattr(e, "errors", {})}, status=400)
    mailed, mail_error = "", ""
    try:
        mailed = creator.mail(order)
    except Exception as e:  # noqa: BLE001 - the order is made; only the e-mail failed
        mail_error = str(e)[:300] or "De e-mail kon niet worden verstuurd."
    if by_customer:
        _tell_reseller(order, old, accepted=True)
    return Response({"order": creator.brief(order), "mailed": mailed, "mail_error": mail_error})


def _tell_reseller(order, old, accepted=False):
    try:
        creator.mail_reseller(order, old, accepted=accepted)
    except Exception:  # noqa: BLE001 - the change is saved; only the message to the reseller failed
        logger.exception("Creator: the reseller of quote %s could not be told", order.pk)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_lookup(request):
    """?url=: is there already an easy2edit at this address (Site manager)? Then its installation, hosting, period and basic data, asked through its API."""
    refusal = _guard(request)
    if refusal:
        return refusal
    return Response(creator.lookup(str(request.query_params.get("url") or "")[:300]))


def _pdf_response(pdf, code, data=None):
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{creator.pdf_name(code, data)}"'
    return resp


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def creator_reserve(request):
    """The installation code and licence key of the next order (shown in the overview before the order is made)."""
    refusal = _guard(request)
    if refusal:
        return refusal
    return Response(creator.reserve(request.user))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def creator_preview_pdf(request):
    """The PDF of an order that is not made yet: POST the fields of the form (+ lang); with the reserved code and key."""
    from . import creator_pdf

    refusal = _guard(request)
    if refusal:
        return refusal
    data, reseller, _errors = creator.clean(request.data, request.user)
    if str(request.data.get("kind") or "") == "quote":  # a quote: no code and no key
        pdf = creator_pdf.build({**data, "note": ""}, "", "", "", str(request.data.get("lang") or "nl")[:2], creator.names_for(data, reseller))
        return _pdf_response(pdf, "", data)
    res = creator.reserve(request.user)
    pdf = creator_pdf.build({**data, "note": ""}, res["code"], res["licence"], res["expires_at"], str(request.data.get("lang") or "nl")[:2], creator.names_for(data, reseller))
    return _pdf_response(pdf, res["code"], data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def creator_mine_message(request, pk):
    """The customer writes a message to his reseller about his order (kept with the updates, mailed to the reseller)."""
    if not sitemanager.server_enabled():
        raise Http404
    creator.use_origin(request)
    order = InstallOrder.objects.filter(pk=pk).exclude(status="cancelled").first()
    if not order or not creator.customer_of(order, request.user):
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    try:
        creator.customer_message(order, request.user, request.data.get("text"), files=request.data.get("files") if isinstance(request.data.get("files"), list) else None, topic=str(request.data.get("topic") or ""))
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def creator_mine_task(request, pk):
    """The customer approves a task that the team asked him to ({stage, key}); remarks go in the chat."""
    if not sitemanager.server_enabled():
        raise Http404
    creator.use_origin(request)
    order = InstallOrder.objects.filter(pk=pk).exclude(status="cancelled").first()
    if not order or not creator.customer_of(order, request.user):
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    try:
        creator.answer_task(order, request.user, str(request.data.get("stage") or ""), str(request.data.get("key") or ""))
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def creator_mine_dashboard(request, pk):
    """The customer removes the tile of his order from his dashboard ({show: false}) or puts it back ({show: true})."""
    if not sitemanager.server_enabled():
        raise Http404
    order = InstallOrder.objects.filter(pk=pk).exclude(status="cancelled").first()
    if not order or not creator.customer_of(order, request.user):
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    creator.set_dashboard(order, request.user, request.data.get("show") in (True, "true", "1"))
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser])
def creator_talk_upload(request, pk):
    """A picture, video or PDF for a message of this order, by its team (reseller, superadmin) or its customer: POST file -> {id, name, size, type, thumb}."""
    if not sitemanager.server_enabled():
        raise Http404
    order, _team = creator.order_for_talk(pk, request.user)
    if not order:
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    upload = request.FILES.get("file")
    if not upload:
        return Response({"detail": "Kies een bestand."}, status=400)
    try:
        return Response(creator.message_upload(order, upload), status=201)
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_talk_file(request, pk, fid):
    """A file of a message of this order (?thumb=1: the small picture), for its team and its customer."""
    if not sitemanager.server_enabled():
        raise Http404
    order, _team = creator.order_for_talk(pk, request.user)
    found = creator.message_file(order, fid, thumb=str(request.query_params.get("thumb") or "") in ("1", "true")) if order else None
    if not found:
        return Response({"detail": "Niet gevonden."}, status=404)
    path, ctype, name = found
    resp = FileResponse(open(path, "rb"), content_type=ctype)
    resp["Content-Disposition"] = f'inline; filename="{name.replace(chr(34), "")}"'
    resp["Cache-Control"] = "private, max-age=3600"
    return resp


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_mine(request):
    """The orders of the person who is logged in (the customer): stage, status updates, code and key. Empty when this is not the easy2edit server."""
    if not sitemanager.server_enabled():
        return Response({"orders": []})
    out = {"orders": creator.mine(request.user, str(request.query_params.get("lang") or "nl")[:2])}
    if creator.may_use(request.user):  # the team (a reseller or a superadmin): the orders that are not delivered yet, as work on his dashboard
        out["work"] = creator.work_for(request.user)
    return Response(out)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def creator_pdf(request, pk):
    """The PDF of an order: for whoever manages it, or for the customer himself."""
    if not sitemanager.server_enabled():
        raise Http404
    lang = str(request.query_params.get("lang") or "nl")[:2]
    order = next((o for o in creator.orders_for(request.user) if o.pk == pk), None) if creator.may_use(request.user) else None
    if not order:
        mine = {o["id"] for o in creator.mine(request.user)}
        order = InstallOrder.objects.select_related("reseller").filter(pk=pk).first() if pk in mine else None
    if not order:
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    return _pdf_response(creator.pdf(order, lang), order.code, order.data)


@api_view(["GET", "POST", "DELETE"])
@permission_classes([IsAuthenticated])
def creator_order(request, pk):
    """POST {action: mail (default) | renew | cancel | update, mail_to, stage, text, notify}: send the code (again), a new code and key (and mail them),
    cancel an open order, or a status update of the implementation. DELETE ?people=1|0: remove the order; people=1 also the contact person and the company, else the person is made inactive."""
    creator.use_origin(request)  # links in the e-mails: the local frontend while testing on a development computer
    refusal = _guard(request)
    if refusal:
        return refusal
    order = next((o for o in creator.orders_for(request.user) if o.pk == pk), None)
    if not order:
        return Response({"detail": "Deze order bestaat niet."}, status=404)
    if request.method == "GET":  # the order as the customer sees it (to follow it and to talk with the customer)
        return Response(creator.detail(order, str(request.query_params.get("lang") or "nl")[:2]))
    if request.method == "DELETE":
        return Response(creator.remove(order, people=str(request.query_params.get("people") or "") in ("1", "true", "yes")))
    action = str(request.data.get("action") or "mail")
    try:
        if action == "cancel":
            if order.status != "open":
                return Response({"detail": "Alleen een open order kan worden ingetrokken."}, status=400)
            order.status = "cancelled"
            order.save(update_fields=["status"])
            return Response(creator.brief(order))
        if action == "login":  # the login (and the link to choose a password) to the customer again; the account is made when there is none
            return Response({**creator.brief(order), "mailed": creator.send_login(order)})
        if action == "accept":  # the creator turns the quote into an order (as if the customer approved it), and mails the code
            creator.accept(order, request.user)
        elif order.status == "quote" and action == "mail":
            return Response({**creator.brief(order), "mailed": creator.mail_quote(order, request.data.get("mail_to"))})
        if action == "update":
            creator.add_update(order, request.user, str(request.data.get("stage") or ""), request.data.get("text"), request.data.get("notify") in (True, "true", "1", "yes"),
                               files=request.data.get("files") if isinstance(request.data.get("files"), list) else None, topic=str(request.data.get("topic") or ""), finished=bool(request.data.get("finished")))
            return Response(creator.brief(order))
        if action == "invoice":  # the invoice: easy2edit invoices, an own invoice (a file uploaded for the messages) or later; easy2edit/upload tick the task off
            creator.send_invoice(order, request.user, request.data.get("files") if isinstance(request.data.get("files"), list) else [], request.data.get("text"), str(request.data.get("mode") or "upload"), own=request.data.get("own") in (True, "true", "1"))
            return Response(creator.brief(order))
        if action == "team":  # the people (of the reseller, the staff) linked to the project
            creator.set_team(order, request.user, request.data.get("team"))
            return Response({**creator.brief(order), "people": creator.team_people(request.user, order)})
        if action == "design":  # the design picture: the newest picture or PDF of the messages (how=latest, fid) or a picture of the live website (how=screenshot)
            if request.data.get("how") == "screenshot":
                creator.design_screenshot(order)
            else:
                creator.design_from_message(order, str(request.data.get("fid") or ""))
            return Response(creator.brief(order))
        if action == "complete":  # the project is finished: it goes to the list of finished orders
            creator.complete(order, request.user)
            return Response(creator.brief(order))
        if action == "task":  # a standard task of a stage ticked off (or on again)
            creator.set_task(order, str(request.data.get("stage") or ""), str(request.data.get("key") or ""),
                             done=bool(request.data["done"]) if "done" in request.data else None, ask=bool(request.data["ask"]) if "ask" in request.data else None)
            return Response(creator.brief(order))
        if action == "mail_update":  # one update (a message of the team) to the customer by e-mail
            return Response({**creator.brief(order), "mailed": creator.mail_update(order, str(request.data.get("update") or ""))})
        if action == "renew":
            creator.renew(order)
            if request.data.get("send_mail") in (False, "false", "0", "no"):
                return Response(creator.brief(order))
        sent = creator.mail(order, request.data.get("mail_to"))
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)
    except Exception as e:  # noqa: BLE001
        return Response({"detail": str(e)[:300] or "De e-mail kon niet worden verstuurd."}, status=502)
    return Response({**creator.brief(order), "mailed": sent})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def creator_redeem(request):
    """A new installation uses its licence key and installation code ({licence, code}; its key in X-Easy2edit-Key when it is known here)."""
    if not sitemanager.server_enabled():
        raise Http404
    ip = (request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or "").split(",")[0].strip()
    try:
        return Response(creator.redeem(request.data.get("licence"), request.data.get("code"), request.META.get("HTTP_X_EASY2EDIT_KEY", ""), ip))
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=getattr(e, "status", 400))


# ── on the new installation ─────────────────────────────────────────────────
def order_of_site():
    from .models import SystemSettings

    return dict((SystemSettings.objects.filter(pk=1).values_list("data", flat=True).first() or {}).get(ORDER_KEY) or {})


def _ask_server(licence, code):
    from . import global_settings

    api = (global_settings.get().get("api_url") or "").rstrip("/")
    if not api:
        raise creator.CreatorError("Er is geen easy2edit-server ingesteld.")
    req = urllib.request.Request(f"{api}/api/easy2edit/creator/redeem/", data=json.dumps({"licence": licence, "code": code}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "easy2edit-site", "X-Easy2edit-Key": sitemanager._state().get("token") or ""})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read(500_000).decode("utf-8", "ignore") or "{}")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8", "ignore") or "{}").get("detail")
        except Exception:  # noqa: BLE001
            msg = ""
        raise creator.CreatorError(msg or f"De easy2edit-server antwoordde met HTTP {e.code}.")
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise creator.CreatorError(f"Geen verbinding met de easy2edit-server: {e}")


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def setup_order(request):
    """The first step of the onboarding: 'I have an installation code'. POST {licence, code}: asks the easy2edit server and keeps the order here (no payment is needed, the licence
    gets that key, the reseller is set) -> the fields for the form. GET: the order this installation was set up with ({} when none)."""
    from django.core.cache import cache

    from apps.accounts.access import can_admin

    from .models import License, SystemSettings
    from .views import RESERVED_KEY, _license_exists

    if not can_admin(request.user):
        return Response({"detail": "Je hebt hier geen rechten voor."}, status=403)
    if request.method == "GET":
        o = order_of_site()
        return Response({"order": {k: o.get(k) for k in ("licence", "code", "reseller", "data")} if o else None})
    if _license_exists():
        return Response({"detail": "Deze website heeft al een licentie."}, status=400)
    licence, code = creator.norm_licence(request.data.get("licence")), creator.norm_code(request.data.get("code"))
    if not licence or not code:
        return Response({"detail": "Vul de licentiesleutel (XXXX-XXXX-XXXX-XXXX) en de installatiecode (000-000) in."}, status=400)
    try:
        res = creator.redeem(licence, code, sitemanager._state().get("token") or "") if sitemanager.server_enabled() else _ask_server(licence, code)
    except creator.CreatorError as e:
        return Response({"detail": str(e)}, status=400)
    row, _ = SystemSettings.objects.get_or_create(pk=1)
    row.data = {**(row.data or {}), ORDER_KEY: {"licence": res["licence"], "code": res["code"], "reseller": res.get("reseller"), "data": res.get("data") or {}}}
    row.save()
    cache.set(RESERVED_KEY, res["licence"], 90 * 24 * 3600)  # the licence that is made at the end of the onboarding gets this number
    rs = res.get("reseller") or {}
    if rs:
        lic, _ = License.objects.get_or_create(pk=1)
        lic.reseller_name, lic.reseller_email, lic.reseller_url = str(rs.get("name") or "")[:120], str(rs.get("email") or "")[:254], str(rs.get("url") or "")[:300]
        lic.save(update_fields=["reseller_name", "reseller_email", "reseller_url"])
    d = res.get("data") or {}
    return Response({"licence": res["licence"], "fields": {k: d.get(k, "") for k in creator.FIELDS}, "preset": d.get("preset", ""), "hosting": d.get("hosting", ""),
                     "renew_months": d.get("renew_months") or 12, "license_until": d.get("license_until", ""), "reseller": rs or None})
