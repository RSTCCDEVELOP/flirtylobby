# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""API of the entity module (see entity.py): the admin screen (GET and PUT) and the public data for the website."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.permissions import has_level_for
from apps.core.modules import module_required

from . import entity, entity_payments, payaccount
from .models import Entity


@api_view(["GET", "PUT"])
@permission_classes([has_level_for("entities", {"GET": "use"}, default="edit"), module_required("entities")])
def entity_admin(request):
    """GET = the entity with its kind, title and variables; PUT {name, legal_name, description, email, phone, website, street, house_number, postal_code, city, country, registration_no, vat_no}."""
    if request.method == "PUT":
        try:
            entity.save(request.data)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        from . import siteowners

        siteowners.push_async(force=True)  # the changed company also goes to the easy2edit master site
    else:
        entity.ensure_from_licence()  # an older licence: the company of the licence becomes the entity
    return Response(entity.public())


@api_view(["GET"])
@permission_classes([AllowAny])
def entity_public(request):
    """What the website needs to fill the text variables and to name the tile: no login needed."""
    return Response(entity.public())


PERM = [has_level_for("entities", {"GET": "use", "POST": "manage", "DELETE": "manage"}, default="edit"), module_required("entities")]


@api_view(["GET", "POST"])
@permission_classes(PERM)
def entities(request):
    """GET = the list (the entity of the website first; ?q= searches name, city and e-mail), POST = a new entity with its users and user groups."""
    if request.method == "POST":
        try:
            e = entity.save_other(Entity(), request.data, request.user)
        except ValueError as x:
            return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(entity.serialize(e, True, request.user), status=status.HTTP_201_CREATED)
    entity.ensure_from_licence()
    entity.own()
    q = (request.query_params.get("q") or "").strip()
    qs = Entity.objects.all()
    if q:
        from django.db.models import Q

        qs = qs.filter(Q(name__icontains=q) | Q(city__icontains=q) | Q(email__icontains=q))
    return Response([entity.serialize(e) for e in qs])


@api_view(["GET", "PUT", "DELETE"])
@permission_classes(PERM)
def entity_item(request, pk):
    """One entity with its users and user groups; PUT changes it (and the links when user_ids / group_ids are sent), DELETE removes it (never the entity of the website)."""
    e = Entity.objects.filter(pk=pk).first()
    if not e:
        return Response({"detail": "Deze entiteit bestaat niet."}, status=status.HTTP_404_NOT_FOUND)
    if request.method == "DELETE":
        if e.is_own:
            return Response({"detail": "De entiteit van de website zelf kun je niet verwijderen."}, status=status.HTTP_400_BAD_REQUEST)
        e.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if request.method == "PUT":
        try:
            entity.save_other(e, request.data, request.user)
        except ValueError as x:
            return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(entity.serialize(e, True, request.user))


PAY_PERM = [has_level_for("entities", {}, default="edit"), module_required("entities")]  # payment details: edit rights for everything, also for reading


def _pay_answer(e, items=None, locked=False, by=None):
    return Response({"account": payaccount.info(e, True), "account_manage": bool(by and by.is_staff), "items": entity_payments.masked(items or []), "locked": locked, "kinds": [{"key": k, "label": lb} for k, lb in entity_payments.KINDS], "max": entity_payments.MAX_ITEMS})


@api_view(["GET", "PUT"])
@permission_classes(PAY_PERM)
def entity_payments_item(request, pk):
    """The payment details of one company (encrypted in the database). GET = the list with the sensitive values masked, PUT {items} = replace the list."""
    e = Entity.objects.filter(pk=pk).first()
    if not e:
        return Response({"detail": "Deze entiteit bestaat niet."}, status=status.HTTP_404_NOT_FOUND)
    if request.method == "PUT":
        try:
            payaccount.set_fields(e, request.data, request.user)
            items = entity_payments.save(e, request.data.get("items"), request.user) if "items" in request.data else entity_payments.unseal(e)
        except ValueError as x:
            return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)
        except entity_payments.Locked:
            return _pay_answer(e, locked=True, by=request.user)
        return _pay_answer(e, items, by=request.user)
    try:
        return _pay_answer(e, entity_payments.unseal(e), by=request.user)
    except entity_payments.Locked:
        return _pay_answer(e, locked=True, by=request.user)


@api_view(["POST"])
@permission_classes(PAY_PERM)
def entity_payments_reveal(request, pk):
    """The full values of the payment details (the person pressed Tonen)."""
    e = Entity.objects.filter(pk=pk).first()
    if not e:
        return Response({"detail": "Deze entiteit bestaat niet."}, status=status.HTTP_404_NOT_FOUND)
    try:
        return Response({"items": entity_payments.reveal(e, request.user)})
    except entity_payments.Locked as x:
        return Response({"detail": str(x)}, status=status.HTTP_409_CONFLICT)


@api_view(["POST"])
@permission_classes(PAY_PERM)
def entity_account_settle(request, pk):
    """A superadmin marks what this company has open on account as paid."""
    e = Entity.objects.filter(pk=pk).first()
    if not e:
        return Response({"detail": "Deze entiteit bestaat niet."}, status=status.HTTP_404_NOT_FOUND)
    if not request.user.is_staff:
        return Response({"detail": "Alleen superadmins."}, status=status.HTTP_403_FORBIDDEN)
    return Response({"settled": payaccount.settle(e, True), "account": payaccount.info(e, True)})


@api_view(["GET", "POST"])
@permission_classes(PERM)
def entity_kvk(request, step):
    """The KVK Handelsregister in the entity screen (the link of Admin -> API keys has to be on and usable by this role). GET status -> {linked};
    POST search {q, plaats} -> {linked, results}; POST profile {kvk} -> {fields, persons, kind}. The key stays on this server; a person may search 60 times an hour."""
    from django.core.cache import cache

    from apps.integrations import kvk

    if step == "status":
        st = kvk.state()
        return Response({"linked": st == "ok", "state": st})
    if step == "web" and request.method == "POST":  # read a website: what it says about the company (no KVK link needed)
        from django.utils import timezone

        from apps.integrations import webfind

        key = f"kvk:rate:{request.user.pk}"
        n = (cache.get(key) or 0) + 1
        cache.set(key, n, 3600)
        if n > 60:
            return Response({"detail": "Even rustig: je zoekt te vaak. Probeer het over een uur opnieuw."}, status=429)
        url = str(request.data.get("url") or "").strip()
        if not url or webfind.classify(url)[0] not in ("site", "email"):
            return Response({"detail": "Vul een websiteadres in, bijvoorbeeld bakker.nl."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            r = webfind.scan(webfind.classify(url)[1])
        except ValueError as x:
            return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"fields": r["fields"], "content": {**r["content"], "scanned": timezone.now().isoformat()}})
    if step == "online" and request.method == "POST":  # look for the data of a company on the internet (its website): the update button of the KVK popup
        from django.utils import timezone

        from apps.integrations import webfind

        key = f"kvk:rate:{request.user.pk}"
        n = (cache.get(key) or 0) + 1
        cache.set(key, n, 3600)
        if n > 60:
            return Response({"detail": "Even rustig: je zoekt te vaak. Probeer het over een uur opnieuw."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        d = request.data
        site = str(d.get("website") or "").strip()
        if site and webfind.classify(site)[0] not in ("site", "email"):
            return Response({"detail": "Vul een websiteadres in, bijvoorbeeld bakker.nl."}, status=status.HTTP_400_BAD_REQUEST)
        names = [str(x or "").strip()[:120] for x in [d.get("name"), d.get("legal_name"), *(d.get("trade_names") or [])[:4]] if str(x or "").strip()]
        try:
            r = webfind.discover(kvk=str(d.get("kvk") or "")[:8], names=names, postal=str(d.get("postal_code") or "")[:10], city=str(d.get("city") or "")[:80], website=webfind.classify(site)[1] if site else "")
        except ValueError as x:
            return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)
        if r["content"]:
            r["content"] = {**r["content"], "scanned": timezone.now().isoformat()}
        return Response(r)
    if request.method != "POST" or step not in ("search", "profile"):
        return Response({"detail": "Onbekende stap."}, status=status.HTTP_404_NOT_FOUND)
    if not kvk.ready():
        return Response({"linked": False, "results": []} if step == "search" else {"detail": "De koppeling met de KVK is niet ingesteld."}, status=200 if step == "search" else 400)
    key = f"kvk:rate:{request.user.pk}"
    n = (cache.get(key) or 0) + 1
    cache.set(key, n, 3600)
    if n > 60:
        return Response({"detail": "Even rustig: je zoekt te vaak. Probeer het over een uur opnieuw."}, status=429)
    try:
        if step == "search":
            from apps.integrations import webfind

            q = request.data.get("q")
            kind, what = webfind.classify(q)
            if kind == "phone":
                raise ValueError("Zoeken op een telefoonnummer kan niet: er is geen gratis bron die een bedrijf bij een telefoonnummer geeft (ook de KVK heeft geen telefoonnummers). Zoek op de naam, het KVK-nummer, de website of het e-mailadres.")
            if kind in ("email", "site"):
                return Response({"linked": True, "results": web_results(kind, what)})
            return Response({"linked": True, "results": kvk.search(q, plaats=request.data.get("plaats"))})
        return Response(kvk.profile(request.data.get("kvk")))
    except ValueError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes(PERM)
def entity_kvk_persons(request, pk):
    """Make the contact persons from the KVK users and link them to this entity: {persons: [{first_name, last_name, email, phone}]}. Needs the right to manage users."""
    from apps.accounts.access import level

    e = Entity.objects.filter(pk=pk).first()
    if not e:
        return Response({"detail": "Niet gevonden."}, status=status.HTTP_404_NOT_FOUND)
    if not (request.user.is_staff or level(request.user, "users") >= 3):
        return Response({"detail": "Je hebt geen rechten om gebruikers aan te maken."}, status=status.HTTP_403_FORBIDDEN)
    try:
        return Response(entity.link_kvk_persons(e, request.data.get("persons"), request.user))
    except ValueError as x:
        return Response({"detail": str(x)}, status=status.HTTP_400_BAD_REQUEST)


def web_results(kind, what):
    """A search on an e-mail address or a website: the website is read (name, e-mail, phone, VAT, KVK number); when a KVK number or a name is found, the companies of the KVK come with it.
    Every row carries `web` (what the website gave), so that the phone, e-mail and VAT number can be added to the data of the KVK."""
    from apps.integrations import kvk, webfind

    if kind == "email" and what in webfind.FREE_MAIL:
        raise ValueError("Dit is een e-mailadres van een gratis maildienst: daar hoort geen bedrijfswebsite bij. Gebruik het e-mailadres van het bedrijf of de website.")
    scanned = webfind.scan(what)
    found = scanned["fields"]
    from django.utils import timezone

    content = {**scanned["content"], "scanned": timezone.now().isoformat()}
    web = {k: v for k, v in found.items() if k in ("company_name", "legal_name", "phone", "email", "website", "vat_no", "registration_no", "street", "house_number", "postal_code", "city", "country")}
    rows = []
    try:
        if web.get("registration_no"):
            rows = kvk.search(web["registration_no"], limit=1)
        if not rows and web.get("company_name"):
            rows = kvk.search(web["company_name"], limit=6, plaats=web.get("city") or "")
            if not rows:
                rows = kvk.search(web["company_name"], limit=6)
    except (ValueError, LookupError):
        rows = []
    out = [{**r, "web": web, "content": content} for r in rows]
    if not out:
        out = [{"kvk": "", "naam": web.get("company_name") or what, "straat": web.get("street", ""), "postcode": web.get("postal_code", ""), "plaats": web.get("city", ""), "type": "website", "web": web, "content": content}]
    return out
