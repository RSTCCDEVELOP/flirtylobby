# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net


"""The easy2edit creator (on the easy2edit server, Super admin -> easy2edit creator): a new easy2edit website, made with the steps of the onboarding (website, address, contact,
installation, hosting and period) but without paying. Finishing makes an order (InstallOrder) with an installation code (000-000) and a licence key, the customer (a company,
Entity), the contact person (a user) and the link with the reseller. A superadmin+ chooses the reseller; anyone else gets his own reseller (his reseller login), else the
standard reseller.
The new installation fills in the licence key and the code in the first step of its onboarding (`redeem`): it gets everything of the order, needs no payment, its licence gets that
key, and this server approves the website and links it to the reseller and the customer."""
import contextvars
import hmac
import re
import secrets
from datetime import date, timedelta
from pathlib import Path

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from .models import Entity, EasySite, InstallOrder, Reseller

# The address of the site in the e-mails (dashboard, account link). On a development computer (DEBUG) the request comes from a local
# frontend (localhost or a local network address): the links then point there, so they can be tested. Never on a live server.
_ORIGIN = contextvars.ContextVar("creator_origin", default="")
_LOCAL = re.compile(r"^https?://(localhost|127\.0\.0\.1|10(\.\d{1,3}){3}|192\.168(\.\d{1,3}){2}|172\.(1[6-9]|2\d|3[01])(\.\d{1,3}){2})(:\d{1,5})?$", re.I)


def use_origin(request):
    """Called by the views: remember the local frontend this request came from (only with DEBUG and a local address)."""
    from django.conf import settings as dj_settings

    o = ""
    if dj_settings.DEBUG and request is not None:
        o = str(request.headers.get("Origin") or "").rstrip("/")
        if not o:
            m = re.match(r"^(https?://[^/]+)", str(request.headers.get("Referer") or ""))
            o = m.group(1) if m else ""
        if not _LOCAL.match(o):
            o = ""
    _ORIGIN.set(o)


def site_url():
    """The address of the site for links in e-mails: the local frontend while testing (see use_origin), else the frontend address from the settings."""
    from . import system

    return _ORIGIN.get() or system.origin(system.get()["frontend_url"]).rstrip("/")

DAYS_VALID = 90  # an order that is not used within this time is no longer accepted
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # (as the licence numbers: no 0/O/1/I)
FIELDS = ("site_name", "company_name", "frontend_url", "street", "house_number", "postal_code", "city", "country", "contact_first_name", "contact_last_name", "contact_email", "mobile", "phone")
REQUIRED = ("site_name", "company_name", "frontend_url", "street", "house_number", "postal_code", "city", "country", "contact_first_name", "contact_last_name", "contact_email", "mobile")
EXTRA = ("kvk", "vat_id")  # of the company (not required)
# the design of the new website: custom made (a number of hours), a web template, a proposal of the customer (pictures or PDFs), or no choice yet (later)
DESIGN_MODES = ("custom", "template", "proposal", "later")
DESIGN_EXT = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
DESIGN_MAX = 20 * 1024 * 1024  # bytes per file
DESIGN_FILES = 10  # files per order


class CreatorError(ValueError):
    pass


# ── who may ─────────────────────────────────────────────────────────────────
def reseller_of(user):
    """The reseller of the person who is logged in on this server (through his reseller login), or None."""
    from .models import ResellerLogin

    email = str(getattr(user, "email", "") or "").strip()
    x = ResellerLogin.objects.filter(email__iexact=email, active=True, reseller__active=True).select_related("reseller").first() if email else None
    return x.reseller if x else None


def may_use(user):
    """A superadmin (or superadmin+), or a reseller who is logged in on this server."""
    return bool(getattr(user, "is_authenticated", False) and (getattr(user, "is_staff", False) or reseller_of(user)))


def may_choose_reseller(user):
    return bool(getattr(user, "is_superadmin_plus", False))


def _rate(v):
    """An hourly rate as text with two decimals, or "" when there is none."""
    return f"{float(v):.2f}" if v not in (None, "") else ""


def tile(r):
    """A reseller as a tile in the step Reseller: name, logo, place and website."""
    from . import resellers

    return {"id": r.pk, "name": r.name, "logo": resellers.logo_url(r.logo), "city": (r.address or {}).get("city", ""), "website": r.website, "hourly_rate": _rate(r.hourly_rate)}


def fixed_reseller(user):
    """The reseller of an order of someone who may not choose: his own, else the standard reseller."""
    from . import resellers

    return reseller_of(user) or resellers.default_reseller()


# ── codes ───────────────────────────────────────────────────────────────────
def norm_code(v):
    d = re.sub(r"\D", "", str(v or ""))
    return f"{d[:3]}-{d[3:]}" if len(d) == 6 else ""


def norm_licence(v):
    s = re.sub(r"[^A-Z0-9]", "", str(v or "").upper())
    return "-".join(s[i:i + 4] for i in range(0, 16, 4)) if len(s) == 16 else ""


def _new_code():
    for _ in range(50):
        c = f"{secrets.randbelow(1000):03d}-{secrets.randbelow(1000):03d}"
        if c != "000-000" and not InstallOrder.objects.filter(code=c).exists():
            return c
    raise CreatorError("Er kon geen vrije installatiecode worden gemaakt. Probeer het opnieuw.")


def _new_licence():
    for _ in range(50):
        n = "-".join("".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(4))
        if not InstallOrder.objects.filter(licence=n).exists():
            return n
    raise CreatorError("Er kon geen licentiesleutel worden gemaakt. Probeer het opnieuw.")


# ── the choices ─────────────────────────────────────────────────────────────
def design_dir():
    """The design proposals that were uploaded (private: not under media, only given out through the API)."""
    from django.conf import settings

    d = Path(getattr(settings, "SITE_DIR", settings.BASE_DIR)) / "private" / "creator_designs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _design_path(fid):
    if not re.fullmatch(r"[0-9a-f]{24}", str(fid or "")):
        return None
    return next((f for f in design_dir().glob(f"{fid}.*") if f.suffix.lower() in DESIGN_EXT), None)


def design_upload(upload, user):
    """Keep a design proposal (picture or PDF) of an order that is being made. -> {id, name, size, type}. Raises CreatorError."""
    name = Path(str(getattr(upload, "name", "") or "file")).name[:120]
    ext = Path(name).suffix.lower()
    if ext not in DESIGN_EXT:
        raise CreatorError("Kies een afbeelding (jpg, png, webp, gif) of een PDF.")
    if getattr(upload, "size", 0) > DESIGN_MAX:
        raise CreatorError("Het bestand is te groot (maximaal 20 MB).")
    fid = secrets.token_hex(12)
    with open(design_dir() / f"{fid}{ext}", "wb") as out:
        for chunk in upload.chunks():
            out.write(chunk)
    cache.set(f"creator-design:{fid}", user.pk, 60 * 60 * 24 * 7)  # who uploaded it (may see it before the order is made)
    thumb = ext == ".pdf" and _pdf_thumb(design_dir() / f"{fid}{ext}", fid)
    return {"id": fid, "name": name, "size": upload.size, "type": DESIGN_EXT[ext], "thumb": bool(thumb or ext != ".pdf")}


def _thumb_path(fid):
    d = design_dir() / "thumbs"
    d.mkdir(exist_ok=True)
    return d / f"{fid}.jpg"


def _pdf_thumb(src, fid):
    """The first page of a PDF as a small jpeg (with pdftoppm, when the server has it), for the tile of the file. -> the path or None."""
    import shutil
    import subprocess

    exe = shutil.which("pdftoppm")
    if not exe:
        return None
    out = _thumb_path(fid)
    try:
        subprocess.run([exe, "-jpeg", "-r", "60", "-f", "1", "-l", "1", "-singlefile", str(src), str(out.with_suffix(""))], check=True, timeout=60, capture_output=True)
    except Exception:  # noqa: BLE001 - no picture: the tile shows "PDF"
        return None
    return out if out.exists() else None


def design_thumb(fid, user):
    """(path, content type) of the small picture of a design file: the first page of a PDF, or the picture itself; else None."""
    found = design_file(fid, user)
    if not found:
        return None
    path, ctype, _name = found
    if ctype.startswith("image/"):
        return path, ctype
    thumb = _thumb_path(fid)
    if not thumb.exists() and not _pdf_thumb(path, fid):
        return None
    return thumb, "image/jpeg"


def design_file(fid, user):
    """(path, content type, name) of a design proposal, for whoever uploaded it or may see an order that has it; else None."""
    path = _design_path(fid)
    if not path:
        return None
    mine = cache.get(f"creator-design:{fid}") == user.pk
    has = lambda o: any(x.get("id") == fid for x in ((o.data or {}).get("design") or {}).get("files") or [])  # noqa: E731
    order = next((o for o in orders_for(user) if has(o)), None) if may_use(user) else None
    if not order:
        from django.db.models import Q

        order = next((o for o in InstallOrder.objects.filter(Q(person=user) | Q(entity__users=user)).distinct() if has(o)), None)
    if not (mine or order):
        return None
    name = next((x.get("name") for x in (((order.data or {}).get("design") or {}).get("files") or []) if x.get("id") == fid), None) if order else None
    return path, DESIGN_EXT[path.suffix.lower()], name or path.name


# ── files with the messages of an order (pictures, videos, PDFs), per stage; private, only through the API ──
MSG_EXT = {**DESIGN_EXT, ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".m4v": "video/mp4"}
MSG_MAX = 100 * 1024 * 1024  # bytes per file (a video)
MSG_FILES = 10  # files per message


def msg_dir():
    from django.conf import settings

    d = Path(getattr(settings, "SITE_DIR", settings.BASE_DIR)) / "private" / "creator_messages"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _msg_path(order, fid):
    if not re.fullmatch(r"[0-9a-f]{24}", str(fid or "")):
        return None
    return next((f for f in msg_dir().glob(f"{order.pk}-{fid}.*") if f.suffix.lower() in MSG_EXT), None)


def message_upload(order, upload):
    """A picture, video or PDF for a message of this order. -> {id, name, size, type, thumb}. Raises CreatorError."""
    name = Path(str(getattr(upload, "name", "") or "file")).name[:120]
    ext = Path(name).suffix.lower()
    if ext not in MSG_EXT:
        raise CreatorError("Kies een afbeelding (jpg, png, webp, gif), een video (mp4, mov, webm) of een PDF.")
    if getattr(upload, "size", 0) > MSG_MAX:
        raise CreatorError("Het bestand is te groot (maximaal 100 MB).")
    fid = secrets.token_hex(12)
    path = msg_dir() / f"{order.pk}-{fid}{ext}"
    with open(path, "wb") as out:
        for chunk in upload.chunks():
            out.write(chunk)
    thumb = ext == ".pdf" and _pdf_thumb(path, fid)
    return {"id": fid, "name": name, "size": upload.size, "type": MSG_EXT[ext], "thumb": bool(thumb) if ext == ".pdf" else MSG_EXT[ext].startswith("image/")}


def _msg_files(order, raw):
    """The files sent with a message: only files that were uploaded for this order."""
    out = []
    for x in (raw or [])[:MSG_FILES]:
        fid = str((x or {}).get("id") or "") if isinstance(x, dict) else ""
        path = _msg_path(order, fid)
        if path:
            out.append({"id": fid, "name": str(x.get("name") or path.name)[:120], "size": path.stat().st_size, "type": MSG_EXT[path.suffix.lower()], "thumb": bool(x.get("thumb"))})
    return out


def latest_design_file(order):
    """The newest picture or PDF in the messages of the order ({id, name, type}), when it is not the design picture yet; else None. Asked at every finished stage."""
    d = order.data or {}
    used = ((d.get("design") or {}).get("from")) or ""
    for u in reversed(d.get("updates") or []):
        for f in reversed(u.get("files") or []):
            if str(f.get("type") or "").startswith("image/") or f.get("type") == "application/pdf":
                return None if f.get("id") == used else {"id": f.get("id"), "name": f.get("name"), "type": f.get("type")}
    return None


def _set_design(order, path, name, source):
    """Make this file (a picture or a PDF) the design picture of the order. The design files it had stay kept (design.history) and go when the order is removed."""
    import shutil

    ext = path.suffix.lower()
    fid = secrets.token_hex(12)
    shutil.copyfile(path, design_dir() / f"{fid}{ext}")
    if ext == ".pdf":
        _pdf_thumb(design_dir() / f"{fid}{ext}", fid)
    d = dict(order.data or {})
    des = dict(d.get("design") or {"mode": "later"})
    des["history"] = [*(des.get("history") or []), *(des.get("files") or [])][-20:]
    des["files"] = [{"id": fid, "name": str(name)[:120], "size": path.stat().st_size, "type": DESIGN_EXT[ext]}]
    des["from"] = source
    d["design"] = des
    order.data = d
    order.save(update_fields=["data"])
    return order


def design_from_message(order, fid=""):
    """The design picture becomes the newest picture or PDF of the messages (or this file of the messages)."""
    f = {"id": fid} if fid else latest_design_file(order)
    path = _msg_path(order, (f or {}).get("id"))
    if not path or path.suffix.lower() not in DESIGN_EXT:
        raise CreatorError("Er is geen afbeelding of PDF in de berichten om als design te gebruiken.")
    name = next((x.get("name") for u in (order.data or {}).get("updates") or [] for x in u.get("files") or [] if x.get("id") == f["id"]), None) or path.name
    return _set_design(order, path, name, f["id"])


def design_screenshot(order):
    """A picture of the homepage of the live website becomes the design picture (when the project is finished). Raises CreatorError."""
    import tempfile

    from . import siteshots

    url = str((order.data or {}).get("frontend_url") or "").strip()
    if not url:
        raise CreatorError("Deze order heeft geen adres van de website.")
    try:
        jpg = siteshots.capture(url)
    except siteshots.ShotError as e:
        raise CreatorError(f"Geen schermafbeelding: {e}")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "homepage.jpg"
        path.write_bytes(jpg)
        host = re.sub(r"^https?://", "", url).strip("/").split("/")[0]
        return _set_design(order, path, f"homepage-{host}.jpg", "screenshot")


def message_file(order, fid, thumb=False):
    """(path, content type, name) of a file of a message of this order (thumb: the small picture of a PDF, or the picture itself); else None."""
    path = _msg_path(order, fid)
    if not path:
        return None
    ctype = MSG_EXT[path.suffix.lower()]
    name = next((f.get("name") for u in (order.data or {}).get("updates") or [] for f in u.get("files") or [] if f.get("id") == fid), None) or path.name
    if thumb and ctype == "application/pdf":
        t = _thumb_path(fid)
        if not t.exists() and not _pdf_thumb(path, fid):
            return None
        return t, "image/jpeg", name
    return path, ctype, name


def order_for_talk(pk, user):
    """The order and whether the user is on the team side (its reseller or the superadmin), for the messages; (None, False) for a stranger."""
    if may_use(user):
        o = next((x for x in orders_for(user) if x.pk == pk), None)
        if o:
            return o, True
    o = InstallOrder.objects.filter(pk=pk).exclude(status="cancelled").first()
    if o and customer_of(o, user):
        return o, False
    return None, False


DESIGN_SITES = 5  # websites the customer likes (custom made)
SITE_RE = re.compile(r"^(https?://)?([a-z0-9-]+\.)+[a-z]{2,}(:\d+)?(/\S*)?$", re.I)


def _design_files(d):
    files = []
    for x in (d.get("files") or [])[:DESIGN_FILES]:
        fid = str((x or {}).get("id") or "") if isinstance(x, dict) else ""
        path = _design_path(fid)
        if path:
            files.append({"id": fid, "name": str(x.get("name") or path.name)[:120], "size": path.stat().st_size, "type": DESIGN_EXT[path.suffix.lower()]})
    return files


def _design_sites(d, errors):
    sites = []
    for u in d.get("sites") or []:
        u = str(u or "").strip()[:300]
        if not u:
            continue
        if not SITE_RE.match(u):
            errors["design"] = "Een website is niet geldig. Gebruik bijvoorbeeld www.voorbeeld.nl."
            continue
        u = u if u.lower().startswith(("http://", "https://")) else f"https://{u}"
        if u not in sites:
            sites.append(u)
    if len(sites) > DESIGN_SITES:
        errors["design"] = "Geef maximaal 5 websites op."
    return sites[:DESIGN_SITES]


def _clean_design(raw, errors):
    from . import templatepacks

    d = raw.get("design") if isinstance(raw.get("design"), dict) else {}
    mode = str(d.get("mode") or "later")
    if mode not in DESIGN_MODES:
        mode = "later"
    out = {"mode": mode}
    if mode == "custom":
        try:
            hours = round(float(str(d.get("hours") or "0").replace(",", ".")), 1)
        except ValueError:
            hours = 0
        if not 0 < hours <= 1000:
            errors["design"] = "Geef het aantal uren voor het ontwerp op maat."
        out["hours"] = hours
        rate = str(d.get("rate") if d.get("rate") is not None else "").strip().replace("€", "").replace(" ", "").replace(",", ".")
        try:
            rate = round(float(rate), 2) if rate else None
        except ValueError:
            rate = -1
        if rate is not None and not 0 <= rate <= 10000:
            errors["design"] = "Geef een geldig uurtarief (in euro, ex btw)."
        out["rate"] = rate if rate is not None and rate >= 0 else None
        out["sites"] = _design_sites(d, errors)
        out["files"] = _design_files(d)
    elif mode == "template":
        key = str(d.get("template") or "")
        t = templatepacks.all_templates().get(key) if key else None
        if not t:
            errors["design"] = "Kies een template."
        out.update({"template": key, "template_name": t[1]["name"] if t else ""})
    elif mode == "proposal":
        out["files"] = _design_files(d)
        if not out["files"]:
            errors["design"] = "Voeg een afbeelding of PDF van het voorstel toe."
    out["text"] = str(d.get("text") or "").strip()[:1000]
    return out


def design_label(design, t=None):
    """The design choice in words; t = the texts of the PDF in its language (default Dutch)."""
    t = t or {"d_custom": "Op maat gemaakt, {0} uur", "d_template": "Template: {0}", "d_proposal": "Voorstel design ({0} bestanden)", "d_later": "Nog geen keuze (later)"}
    d = design or {}
    m = d.get("mode") or "later"
    if m == "custom":
        hours = float(d.get("hours") or 0)
        text = t["d_custom"].format(f"{hours:g}")
        if d.get("rate") not in (None, ""):
            rate = float(d["rate"])
            text += t.get("d_rate", " x € {0} = € {1} (ex btw)").format(f"{rate:.2f}".replace(".", ","), f"{hours * rate:.2f}".replace(".", ","))
        return text
    if m == "template":
        return t["d_template"].format(d.get("template_name") or d.get("template") or "")
    if m == "proposal":
        return t["d_proposal"].format(len(d.get("files") or []))
    return t["d_later"]


def options(user):
    """What the creator offers: the standard installations, the hosting, the periods, the resellers (only for a superadmin+) and the reseller that is fixed for the others."""
    from . import license_price, presets, resellers

    out = {"presets": [{"key": p["key"], "name": p["name"], "desc": p.get("desc", ""), "icon": p.get("icon", "")} for p in presets.PRESETS],
           "hosting": [{"key": o["key"], "label": o["label"], "desc": o.get("desc", ""), "price": o.get("price")} for o in license_price.hosting_options()],
           "periods": [1, 3, 12], "may_choose_reseller": may_choose_reseller(user), "days_valid": DAYS_VALID, "templates": _template_tiles(), "design_max_files": DESIGN_FILES, "design_max_sites": DESIGN_SITES}
    if may_choose_reseller(user):
        dflt = resellers.default_reseller()
        out["resellers"] = [tile(r) for r in Reseller.objects.filter(active=True).order_by("name")]
        out["reseller_default"] = dflt.pk if dflt else None
    else:  # a reseller (or someone else who may not choose): only his own reseller, the server ignores any other choice
        r = fixed_reseller(user)
        out["reseller"] = tile(r) if r else None
    return out


def _template_tiles():
    from . import templatepacks

    try:
        return [{"key": t["key"], "name": t["name"], "description": t["description"], "previews": t["previews"]} for t in templatepacks.listing()]
    except Exception:  # noqa: BLE001 - no template library: no templates to choose
        return []


def clean(raw, user):
    """The order as it is filled in -> (data, reseller, errors)."""
    from . import license_price, presets, system

    raw = raw if isinstance(raw, dict) else {}
    base, errors = system.clean({k: raw.get(k) for k in FIELDS if k in raw})
    data = {k: base.get(k, "") for k in FIELDS}
    for k in REQUIRED:
        if not str(data.get(k) or "").strip():
            errors[k] = "Dit veld is verplicht."
    for k in EXTRA:
        data[k] = re.sub(r"\s+", " ", str(raw.get(k) or "")).strip()[:40]
    data["customer_type"] = "private" if str(raw.get("customer_type") or "") == "private" else "company"
    if data["customer_type"] == "private":  # a private person: no company data
        data.update({"company_name": "", "kvk": "", "vat_id": ""})
        errors.pop("company_name", None)
    data["make_account"] = raw.get("make_account") not in (False, "false", "0", "no", 0)  # make the customer a user with a login (and his company); off: nothing is made
    preset = str(raw.get("preset") or "")
    if preset not in presets.BY_KEY:
        errors["preset"] = "Kies een standaard installatie."
    hosting = str(raw.get("hosting") or "")
    if hosting not in {o["key"] for o in license_price.hosting_options()}:
        errors["hosting"] = "Kies een hosting uit de lijst."
    try:
        months = int(raw.get("renew_months") or 12)
    except (TypeError, ValueError):
        months = 0
    if months not in (1, 3, 12):
        errors["renew_months"] = "Kies per maand, per kwartaal of per jaar."
    until = str(raw.get("license_until") or "")
    try:
        u = date.fromisoformat(until) if until else date.today() + timedelta(days=365)
        if u <= date.today():
            errors["license_until"] = "Kies een einddatum in de toekomst."
        until = u.isoformat()
    except ValueError:
        errors["license_until"] = "Geef een geldige datum."
    data.update({"preset": preset, "hosting": hosting, "renew_months": months, "license_until": until, "note": str(raw.get("note") or "").strip()[:500], "design": _clean_design(raw, errors)})
    reseller = None
    if may_choose_reseller(user):
        rid = raw.get("reseller_id")
        if rid not in (None, ""):
            reseller = Reseller.objects.filter(pk=rid, active=True).first()
            if not reseller:
                errors["reseller_id"] = "Kies een reseller uit de lijst."
        else:
            reseller = fixed_reseller(user)
    else:
        reseller = fixed_reseller(user)  # (what the browser sends is ignored)
    return data, reseller, errors


# ── making the order ────────────────────────────────────────────────────────
def _host(url):
    return re.sub(r"^https?://", "", str(url or ""), flags=re.I).split("/")[0].lower()


def _www(host):
    return host[4:] if host.startswith("www.") else host


def find_site(url):
    """The easy2edit website (Site manager) at this address, or None. www. and http(s) do not matter."""
    h = _www(_host(url))
    if not h or "." not in h:
        return None
    for s in EasySite.objects.exclude(status="disconnected").only("pk", "url", "api_url", "status"):
        if h in (_www(_host(s.url)), _www(_host(s.api_url))):
            return EasySite.objects.get(pk=s.pk)
    return None


def lookup(url):
    """Is there already an easy2edit at this address? Then its data, asked through its API (Info), for the steps of the creator:
    -> {found, site: {name, url, build, status}, fill: {preset, hosting, renew_months, license_until, site_name, company_name, kvk, vat_id, contact_email, phone}, warning}."""
    from . import license_price, presets, remote_info, sitemanager, system

    site = find_site(url)
    if not site:
        return {"found": False}
    out = {"found": True, "site": {"name": site.name, "url": site.url, "build": site.build, "status": site.status, "install_name": site.install_name}, "fill": {}, "warning": ""}
    info = {}
    try:
        own = _www(_host(system.get()["frontend_url"])) == _www(_host(site.url)) or site.instance_id == sitemanager.instance_id()
        info = remote_info.info() if own else sitemanager.call_site(site, "info", {"part": "info"})
    except sitemanager.RemoteError as e:
        out["warning"] = str(getattr(e, "message", "") or e)[:300]
    except Exception:  # noqa: BLE001 - the data of the Site manager are used then
        out["warning"] = "De website gaf geen antwoord via zijn API."
    ch = info.get("choices") or {}
    fill = {}
    preset = ch.get("preset") or ""
    if preset not in presets.BY_KEY:  # (an older website: its installation by name)
        name = str((info.get("installation") or {}).get("name") or site.install_name or "").strip().lower()
        preset = next((p["key"] for p in presets.PRESETS if name in (p["key"].lower(), p["name"].lower())), "")
    if preset:
        fill["preset"] = preset
    hosts = {o["key"] for o in license_price.hosting_options()}
    if ch.get("hosting") in hosts:
        fill["hosting"] = ch["hosting"]
    months = ch.get("renew_months") or (site.billing or {}).get("renew_months")
    if months in (1, 3, 12):
        fill["renew_months"] = months
    until = ch.get("valid_until") or (info.get("license") or {}).get("valid_until") or site.license_until or ""
    if re.match(r"^\d{4}-\d{2}-\d{2}", str(until)):
        fill["license_until"] = str(until)[:10]
    for k, v in ((info.get("site") or {}).items()):
        if k in ("site_name", "company_name", "kvk", "vat_id", "contact_email", "phone") and str(v or "").strip():
            fill[k] = str(v).strip()[:200]
    if "site_name" not in fill and site.name:
        fill["site_name"] = site.name
    out["fill"] = fill
    return out


def _customer(d):
    """The company on this server: the one with the same KVK number or name, completed where it is empty; else a new one."""
    e = (Entity.objects.filter(is_own=False, registration_no=d["kvk"]).first() if d["kvk"] else None) or Entity.objects.filter(is_own=False, name__iexact=d["company_name"]).first()
    vals = {"name": d["company_name"][:120], "email": d["contact_email"][:160], "phone": (d.get("phone") or d.get("mobile") or "")[:40], "website": d["frontend_url"][:200],
            "street": d["street"][:120], "house_number": d["house_number"][:20], "postal_code": d["postal_code"][:20], "city": d["city"][:80], "country": d["country"][:80],
            "registration_no": d["kvk"][:40], "vat_no": d["vat_id"][:40]}
    if e is None:
        e = Entity.objects.create(kind="bedrijf", **vals)
    else:
        for k, v in vals.items():
            if v and not getattr(e, k):
                setattr(e, k, v)
        e.save()
    host = _host(d["frontend_url"])
    if host and host not in (e.domains or []):
        e.domains = [*(e.domains or []), host]
        e.save(update_fields=["domains"])
    return e


def _account(d, public=False):
    """The company (only for a company) and the user of the customer, when an account is wanted. -> (entity or None, person or None).
    public (the order form on the website, filled in by a visitor): a company that already exists is never linked (a visitor must not become a user
    of a company by typing its name or KVK number); then the quote has no company and the reseller links it."""
    if not d.get("make_account", True):
        return None, None
    company = d.get("customer_type") != "private" and d.get("company_name")
    if public and company and ((d["kvk"] and Entity.objects.filter(is_own=False, registration_no=d["kvk"]).exists()) or Entity.objects.filter(is_own=False, name__iexact=d["company_name"]).exists()):
        return None, _person(d, None)
    entity = _customer(d) if company else None
    return entity, _person(d, entity)


def _person(d, entity):
    """The contact person as a user on this server (found by e-mail; a new one has no password yet: he sets it with 'forgot password')."""
    from django.contrib.auth import get_user_model

    User = get_user_model()
    email = d["contact_email"].lower()
    u = User.objects.filter(email__iexact=email).first()
    if u is None:
        base = re.sub(r"[^a-z0-9._-]", "", email.split("@")[0]) or "klant"
        name, n = base[:140], 1
        while User.objects.filter(username=name).exists():
            n += 1
            name = f"{base[:130]}{n}"
        u = User(username=name, email=email, first_name=d["contact_first_name"][:150], last_name=d["contact_last_name"][:150], mobile=(d.get("mobile") or "")[:20], phone=(d.get("phone") or "")[:20])
        u.set_unusable_password()
        u.save()
    if entity is not None:
        entity.users.add(u)
    return u


def create(raw, user, public=False):
    """Make the order (with the customer, the person and the reseller). -> the order. Raises CreatorError with .errors.
    kind "quote": an offerte, without a code and a key; the customer changes it or approves it on his dashboard (accept)."""
    data, reseller, errors = clean(raw, user)
    quote = str((raw or {}).get("kind") or "") == "quote"
    rate = (data.get("design") or {}).get("rate") if not errors else None
    if reseller and rate is not None and (data.get("design") or {}).get("mode") == "custom":  # remembered per reseller: filled in next time
        reseller.hourly_rate = rate
        reseller.save(update_fields=["hourly_rate"])
    if errors:
        e = CreatorError(" ".join(dict.fromkeys(errors.values())))
        e.errors = errors
        raise e
    with transaction.atomic():
        entity, person = _account(data, public)
        if quote:
            return InstallOrder.objects.create(code=None, licence=None, status="quote", data={**data, "stage": "offerte", "updates": []},
                                               reseller=reseller, entity=entity, person=person, created_by=user, expires_at=None)
        res = take_reserved(user)
        order = InstallOrder.objects.create(code=res["code"] if res else _new_code(), licence=res["licence"] if res else _new_licence(), data={**data, "stage": "besteld", "updates": []},
                                            reseller=reseller, entity=entity, person=person, created_by=user, expires_at=timezone.now() + timedelta(days=DAYS_VALID))
    return order


# ── a quote (offerte): the customer changes it or approves it ───────────────
def customer_of(order, user):
    """True when the user is the customer of this order (the contact person or a user of the company)."""
    return bool(user and user.is_authenticated and (order.person_id == user.pk or (order.entity_id and order.entity.users.filter(pk=user.pk).exists())))


def has_quote(user):
    """True when the user is the customer of an open quote (he may then upload design files for it)."""
    from django.db.models import Q

    return bool(user and user.is_authenticated and InstallOrder.objects.filter(Q(person=user) | Q(entity__users=user), status="quote").exists())


def quote_for(pk, user):
    """The quote with this id, for its customer or for whoever manages it in the creator; else None."""
    o = InstallOrder.objects.select_related("reseller", "entity").filter(pk=pk, status="quote").first()
    if not o:
        return None
    if customer_of(o, user) or (may_use(user) and any(x.pk == o.pk for x in orders_for(user))):
        return o
    return None


def quote_options(order, user=None):
    """What the wizard of the customer needs: the choices (no reseller to choose: the quote keeps its reseller) and the data of the quote."""
    from . import license_price, presets

    return {"presets": [{"key": p["key"], "name": p["name"], "desc": p.get("desc", ""), "icon": p.get("icon", "")} for p in presets.PRESETS],
            "hosting": [{"key": o["key"], "label": o["label"], "desc": o.get("desc", ""), "price": o.get("price")} for o in license_price.hosting_options()],
            "periods": [1, 3, 12], "may_choose_reseller": False, "staff": bool(user and may_use(user)), "reseller": tile(order.reseller) if order.reseller else None, "days_valid": DAYS_VALID,
            "templates": _template_tiles(), "design_max_files": DESIGN_FILES, "design_max_sites": DESIGN_SITES, "orders": [],
            "quote": {**brief(order), "data": {k: v for k, v in (order.data or {}).items() if k not in ("updates", "stage")}}}


def update_quote(order, raw, user):
    """The customer (or the creator) changes the quote. The reseller stays; the note of the creator stays. Raises CreatorError with .errors."""
    if order.status != "quote":
        raise CreatorError("Deze offerte is al akkoord gegeven.")
    data, _reseller, errors = clean(raw, user)
    if errors:
        e = CreatorError(" ".join(dict.fromkeys(errors.values())))
        e.errors = errors
        raise e
    old = order.data or {}
    order.data = {**data, "note": old.get("note", "") if not may_use(user) else data.get("note", ""), "stage": old.get("stage", "offerte"), "updates": old.get("updates") or []}
    fields = ["data"]
    if order.person_id is None and order.data.get("make_account"):  # the account is wanted now: make the user (and the company)
        order.entity, order.person = _account(order.data)
        fields += ["entity", "person"]
    order.save(update_fields=fields)
    return order


def accept(order, user):
    """The customer approves the quote: it becomes an open order with an installation code and a licence key (mailed to the customer)."""
    if order.status != "quote":
        raise CreatorError("Deze offerte is al akkoord gegeven.")
    order.code, order.licence, order.status = _new_code(), _new_licence(), "open"
    order.expires_at = timezone.now() + timedelta(days=DAYS_VALID)
    d = dict(order.data or {})
    by = (f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or getattr(user, "username", "")) if user else ""
    d["updates"] = [*(d.get("updates") or []), {"at": timezone.now().isoformat(timespec="minutes"), "by": by[:80], "stage": "besteld", "text": "De offerte is akkoord gegeven.", "id": secrets.token_hex(6), "from": "team" if user and may_use(user) else "customer"}][-100:]
    d["stage"] = "besteld"
    d["accepted_at"] = timezone.now().isoformat(timespec="minutes")
    order.data = d
    order.save(update_fields=["code", "licence", "status", "expires_at", "data"])
    return order


LABELS = {"customer_type": "Soort klant", "site_name": "Naam van de website", "company_name": "Bedrijfsnaam", "frontend_url": "Adres van de website", "kvk": "KVK-nummer", "vat_id": "Btw-nummer",
          "street": "Straat", "house_number": "Huisnummer", "postal_code": "Postcode", "city": "Plaats", "country": "Land", "contact_first_name": "Voornaam", "contact_last_name": "Achternaam",
          "contact_email": "E-mail", "mobile": "Mobiel", "phone": "Telefoon", "preset": "Standaard installatie", "hosting": "Hosting", "renew_months": "Betalen per (maanden)", "license_until": "Licentie geldig tot"}


def changes(old, new):
    """What the customer changed in his quote: [(label, before, after)]."""
    out = [(lbl, str(old.get(k) or "-"), str(new.get(k) or "-")) for k, lbl in LABELS.items() if str(old.get(k) or "") != str(new.get(k) or "")]
    a, b = design_label(old.get("design")), design_label(new.get("design"))
    if a != b or (old.get("design") or {}).get("text", "") != (new.get("design") or {}).get("text", "") or (old.get("design") or {}).get("sites") != (new.get("design") or {}).get("sites"):
        out.append(("Design", a or "-", b or "-"))
    return out


def reseller_address(order):
    """Where a message for the reseller of this order goes: its sales contact, else its general address, else who made the order."""
    from .resellers import first_of, people_of

    r = order.reseller
    if r:
        m = str(first_of(people_of(r.contacts), "sales").get("email") or "").strip() or (r.email or "").strip()
        if "@" in m:
            return m
    m = getattr(order.created_by, "email", "") or ""
    return m if "@" in m else ""


def mail_reseller(order, old=None, accepted=False):
    """Tell the reseller that the customer changed his quote (what changed) or approved it. -> the address, or "" (nothing to tell / nobody to tell)."""
    from apps.communication import sending

    from . import system

    to = reseller_address(order)
    d = order.data or {}
    diff = changes(old or {}, d) if old is not None else []
    if not to or (not accepted and not diff):
        return ""
    site = site_url()
    who = f"{d.get('contact_first_name', '')} {d.get('contact_last_name', '')}".strip() or d.get("contact_email", "")
    what = f"{d.get('site_name') or ''}" + (f" ({d.get('company_name')})" if d.get("company_name") else "")
    body = (f"{who} heeft " + ("de offerte akkoord gegeven" if accepted else "de offerte aangepast") + f" voor de easy2edit-website {what}.\n\n"
            + ("Gewijzigd:\n" + "".join(f"- {l}: {a} → {b}\n" for l, a, b in diff) + "\n" if diff else "")
            + (f"De order heeft nu installatiecode {order.code}; de klant heeft de code en de licentiesleutel per e-mail gekregen.\n" if accepted and order.code else "")
            + (f"\nBekijk de offerte op {site}/dashboard/superadmin/creator.\n" if site else ""))
    subject = ("Offerte akkoord: " if accepted else "Offerte aangepast door de klant: ") + (d.get("site_name") or "")
    sending.send_email(to, subject[:150], body, force_real=True)
    return to


def login_text(order, site, to=""):
    """How the customer logs in: a new account gets a link to choose a password (and is logged in), an account with a password logs in as usual."""
    from apps.accounts import activation

    u = order.person
    if u is None:  # no account was made for the customer: the reseller helps him
        return "Vragen of wijzigingen? Neem contact op met je reseller.\n"
    url = activation.link(u, site) if u and (not to or to.lower() == (u.email or "").lower()) else ""  # the link only goes to his own address
    if url:
        return f"Er is een account voor je gemaakt met dit e-mailadres. Kies je wachtwoord en log meteen in via deze link (30 dagen geldig):\n{url}\n"
    return f"Ga naar je dashboard: {site}/dashboard/ (log in met dit e-mailadres). Wachtwoord kwijt? Kies dan 'Wachtwoord vergeten'.\n"


def send_login(order):
    """The creator mails the customer his login again (a link to choose a password while he has none). No account yet: it is made first (and the company, for a company). -> the address."""
    if order.person_id is None:
        d = {**(order.data or {}), "make_account": True}
        order.entity, order.person = _account(d)
        order.data = d
        order.save(update_fields=["data", "entity", "person"])
    to = mail_account(order)
    if not to:
        raise CreatorError("De login kon niet worden gemaild: er is geen geldig e-mailadres of geen adres van de website ingesteld.")
    return to


def mail_account(order):
    """Only the login (when the order or quote itself was not mailed): the customer gets his account and follows or changes his order."""
    from apps.communication import sending

    from . import system

    d = order.data or {}
    to = str(d.get("contact_email") or (order.person.email if order.person else "") or "").strip()
    site = site_url()
    if "@" not in to or not site:
        return ""
    what = "offerte" if order.status == "quote" else "order"
    body = (f"Beste {d.get('contact_first_name') or ''},\n\n"
            f"Er staat een {what} klaar voor je nieuwe easy2edit-website {d.get('site_name') or ''}. "
            + ("Op je dashboard bekijk je de offerte, pas je hem aan of geef je akkoord.\n\n" if what == "offerte" else "Op je dashboard volg je de status van je order en de implementatie.\n\n")
            + login_text(order, site, to))
    sending.send_email(to, "Je account voor easy2edit", body, force_real=True)
    return to


def mail_quote(order, to=None):
    """Tell the customer that a quote is ready: he looks at it, changes it or approves it on his dashboard."""
    from apps.communication import sending

    from . import system

    to = str(to or (order.data or {}).get("contact_email") or "").strip()
    if "@" not in to:
        raise CreatorError("Geef een geldig e-mailadres.")
    d = order.data or {}
    site = site_url()
    body = (f"Beste {d.get('contact_first_name') or ''},\n\n"
            f"Er staat een offerte klaar voor je nieuwe easy2edit-website {d.get('site_name') or ''}.\n\n"
            + (f"{'Je kunt de offerte op je dashboard bekijken, aanpassen of akkoord geven.' if order.person_id else 'Je kunt de offerte laten aanpassen of akkoord geven via je reseller.'} Na je akkoord krijg je de installatiecode en de licentiesleutel.\n\n{login_text(order, site, to)}" if site else
               "Log in op je dashboard om de offerte te bekijken, aan te passen of akkoord te geven.\n")
            + "\nHoe werkt het:\n" + "".join(f"- {x}\n" for x in how_lines(d, names_for(d, order.reseller))))
    sending.send_email(to, "Je offerte voor easy2edit", body, force_real=True)
    order.mailed_to = to[:160]
    order.save(update_fields=["mailed_to"])
    return to


# ── the code and key shown in the overview before the order is made ─────────
def _reserve_key(user):
    return f"creator:reserve:{user.pk}"


def reserve(user):
    """The installation code and licence key the next order of this person gets (shown in the overview and in the PDF before the order is made). Kept 2 hours."""
    r = cache.get(_reserve_key(user))
    if not r or InstallOrder.objects.filter(code=r["code"]).exists() or InstallOrder.objects.filter(licence=r["licence"]).exists():
        r = {"code": _new_code(), "licence": _new_licence()}
    cache.set(_reserve_key(user), r, 7200)
    return {**r, "expires_at": (timezone.now() + timedelta(days=DAYS_VALID)).date().isoformat()}


def take_reserved(user):
    r = cache.get(_reserve_key(user))
    cache.delete(_reserve_key(user))
    if r and not InstallOrder.objects.filter(code=r["code"]).exists() and not InstallOrder.objects.filter(licence=r["licence"]).exists():
        return r
    return None


# ── the implementation: stage and status updates ───────────────────────────
STAGES = (("offerte", "Offerte"), ("besteld", "Besteld"), ("in_behandeling", "In behandeling"), ("installatie", "Installatie"), ("inrichting", "Inrichting"), ("opgeleverd", "Opgeleverd"))
STAGE_KEYS = [k for k, _ in STAGES]


# The standard tasks of every stage, as blocks in the order view: the team ticks them off; "question" is a ready message to ask the customer.
STAGE_TASKS = {
    "besteld": [
        {"key": "gegevens", "label": "Gegevens gecontroleerd", "question": "Kloppen je gegevens nog? Laat het weten als er iets moet worden aangepast."},
        {"key": "account", "label": "Account van de klant", "question": "Heb je je inloggegevens ontvangen en kun je inloggen op je dashboard?"},
        {"key": "domein", "label": "Domeinnaam", "question": "Wie beheert je domeinnaam? Dan laten we het adres naar de server van je website wijzen."},
    ],
    "in_behandeling": [
        {"key": "design", "label": "Design", "question": "Het design staat klaar. Wil je het bekijken en laten weten of het akkoord is?"},
        {"key": "content", "label": "Teksten en beelden", "question": "Wil je de teksten, je logo en de foto's voor de website aanleveren?"},
        {"key": "huisstijl", "label": "Huisstijl", "question": "Heb je een huisstijl (kleuren, lettertype) die we moeten gebruiken?"},
    ],
    "installatie": [
        {"key": "dns", "label": "Adres wijst naar de server", "question": "Je adres wijst nog niet naar de server. Kun je dit laten aanpassen, of geef je ons toegang?", "hidden": True},  # hidden: the customer sees it only when the team asks him
        {"key": "ssl", "label": "SSL-certificaat", "question": "Het SSL-certificaat staat klaar. Opent je website met https:// en het slotje?", "hidden": True},
        {"key": "installatie", "label": "Installatie uitgevoerd", "question": ""},
    ],
    "inrichting": [
        {"key": "paginas", "label": "Pagina's gevuld", "question": ""},
        {"key": "mail", "label": "E-mail en formulieren", "question": "Op welk e-mailadres wil je de berichten van het contactformulier ontvangen?"},
        {"key": "controle", "label": "Controle door de klant", "question": "De website is ingericht. Wil je alles nalopen en laten weten wat er nog anders moet?"},
    ],
    "opgeleverd": [
        {"key": "uitleg", "label": "Uitleg gegeven", "question": "Wil je een korte uitleg over het beheren van je website? Laat weten welk moment je uitkomt."},
        {"key": "akkoord", "label": "Akkoord op de oplevering", "question": "Is de website naar wens? Dan ronden we de oplevering af."},
        {"key": "factuur", "label": "Factuur verstuurd", "question": "", "action": "invoice"},  # ticking it off sends the invoice to the customer
    ],
}


def _task(stage, key):
    t = next((t for t in STAGE_TASKS.get(stage, []) if t["key"] == key), None)
    if not t:
        raise CreatorError("Deze taak bestaat niet.")
    return t


def _keys(d, name, stage, key, on):
    m = {k: list(v) for k, v in (d.get(name) or {}).items()}
    m[stage] = [x for x in m.get(stage, []) if x != key] + ([key] if on else [])
    d[name] = m


def set_task(order, stage, key, done=None, ask=None):
    """The team ticks a standard task of a stage off (or on again), and/or says that the customer fills it in (ask): he then sees the question and answers it."""
    _task(stage, key)
    d = dict(order.data or {})
    if done is not None:
        _keys(d, "tasks", stage, key, bool(done))
    if ask is not None:
        _keys(d, "task_ask", stage, key, bool(ask))
    order.data = d
    order.save(update_fields=["data"])
    return order


def answer_task(order, user, stage, key, text=""):
    """The customer approves a task that the team asked him to (remarks go in the chat): the task is done, the approval is kept with it
    and it is a message to the reseller (mailed)."""
    t = _task(stage, key)
    if not released(order, stage):
        raise CreatorError("Deze fase is nog niet vrijgegeven.")
    if key not in ((order.data or {}).get("task_ask") or {}).get(stage, []):
        raise CreatorError("Deze taak is nog niet vrijgegeven.")
    customer_message(order, user, f"{t['label']}: akkoord", topic=stage)
    order.refresh_from_db()
    d = dict(order.data or {})
    ans = {k: dict(v) for k, v in (d.get("task_answers") or {}).items()}
    ans.setdefault(stage, {})[key] = {"ok": True, "at": timezone.now().isoformat(timespec="minutes")}
    d["task_answers"] = ans
    _keys(d, "tasks", stage, key, True)
    order.data = d
    order.save(update_fields=["data"])
    return order


def released(order, stage):
    """The customer can only work in a stage that the team has reached (released): the current one and the ones before it."""
    return stage in STAGE_KEYS and STAGE_KEYS.index(stage) <= STAGE_KEYS.index(stage_of(order))


def invoice_sent(order):
    return "factuur" in (((order.data or {}).get("tasks") or {}).get("opgeleverd") or [])


def send_invoice(order, user, files, text="", mode="upload", own=False):
    """The invoice of the order (creator_invoice.py): mode easy2edit (easy2edit invoices the customer), upload (the team sends its own invoice, a PDF) or later (the reseller invoices later
    himself). own (with upload): the invoice goes out from the reseller's own administration, nothing is uploaded. The first two are a message in the stage Opgeleverd, mailed; all three tick the task off. When easy2edit does not invoice, the reseller gets a commission note."""
    from . import creator_invoice

    mode = mode if mode in creator_invoice.MODES else "upload"
    note = None
    own = bool(own) and mode == "upload"
    if mode == "upload" and not own and not _msg_files(order, files):
        raise CreatorError("Voeg de factuur toe (een PDF).")
    if mode == "easy2edit":
        inv = creator_invoice.customer_invoice(order)
        total = f"{creator_invoice.invoicing_total(inv):.2f}".replace(".", ",")
        msg = (str(text or "").strip() or "Hierbij de factuur van je nieuwe easy2edit-website.") + f"\n\nFactuur {inv.number}: € {total} (incl. btw). Je vindt hem onder Facturen: {site_url()}/dashboard/invoices"
        add_update(order, user, "", msg, notify=True, topic="opgeleverd")
    else:
        if own:
            who = order.reseller.name if order.reseller else "je reseller"
            add_update(order, user, "", f"De factuur van je nieuwe easy2edit-website krijg je van {who}, vanuit de eigen administratie.", topic="opgeleverd")
        elif mode == "upload":
            add_update(order, user, "", str(text or "").strip() or "Hierbij de factuur van je nieuwe easy2edit-website.", notify=True, files=files, topic="opgeleverd")
        note = creator_invoice.commission_note(order)
    order.refresh_from_db()
    d = dict(order.data or {})
    d["invoice"] = {"mode": mode, "at": timezone.now().isoformat(timespec="minutes"), **({"own": True} if own else {}), **({"number": inv.number} if mode == "easy2edit" else {}), **({"commission": note.number} if note else {})}
    order.data = d
    order.save(update_fields=["data"])
    return set_task(order, "opgeleverd", "factuur", done=True)  # (later too: the invoice is in the hands of the reseller, so the project can be finished)


def complete(order, user):
    """The project is finished (after the stage Opgeleverd): it goes to the list of finished orders; the customer gets a message (and an e-mail)."""
    if stage_of(order) != "opgeleverd":
        raise CreatorError("Zet de order eerst in de fase Opgeleverd.")
    if (order.data or {}).get("completed_at"):
        raise CreatorError("Dit project is al afgerond.")
    add_update(order, user, "", "Het project is afgerond. Bedankt voor de samenwerking!", topic="opgeleverd")
    order.refresh_from_db()
    try:
        mail_update(order, order.data["updates"][-1]["id"])  # the customer hears it too; a failing e-mail does not stop the finishing
    except Exception:  # noqa: BLE001
        pass
    order.refresh_from_db()
    d = dict(order.data or {})
    d["completed_at"] = timezone.now().isoformat(timespec="minutes")
    order.data = d
    order.save(update_fields=["data"])
    return order  # (the screen then asks for a picture of the live website: action design, how=screenshot)


def stage_of(o):
    st = (o.data or {}).get("stage")
    if st in STAGE_KEYS:
        return st
    return "installatie" if o.status == "used" else "besteld"


def add_update(order, user, stage="", text="", notify=False, files=None, topic="", finished=False):
    """A status update of the implementation (seen by the customer): a new stage and/or a message, with pictures, videos or PDFs.
    topic: the stage the message is about (the tab it is written in); a new stage moves the order. notify: also by e-mail to the contact person."""
    stage = stage if stage in STAGE_KEYS else stage_of(order)
    text = re.sub(r"[ \t]+", " ", str(text or "")).strip()[:2000]
    files = _msg_files(order, files)
    if stage == stage_of(order) and not text and not files:
        raise CreatorError("Kies een nieuwe fase of schrijf een bericht.")
    d = dict(order.data or {})
    by = (f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or getattr(user, "username", "")) if user else ""
    moved = stage != stage_of(order)
    about = stage if moved or topic not in STAGE_KEYS else topic
    u = {"id": secrets.token_hex(6), "at": timezone.now().isoformat(timespec="minutes"), "by": by[:80], "stage": about, "text": text, "from": "team", "files": files, **({"moved": True} if moved else {}), **({"finished": stage_of(order)} if finished and moved else {})}
    d["updates"] = [*(d.get("updates") or []), u][-200:]
    d["stage"] = stage
    order.data = d
    order.save(update_fields=["data"])
    if notify:
        mail_update(order, u["id"])
    return order


def mail_update(order, uid):
    """Mail one update (a message of the team, with the names of its files) to the customer. -> the address. Raises CreatorError."""
    from apps.communication import sending

    d = order.data or {}
    ups = d.get("updates") or []
    idx = int(uid[1:]) if re.fullmatch(r"i\d+", str(uid or "")) else None  # an older update without its own id: its place in the list
    u = next((x for n, x in enumerate(ups) if x.get("id") == uid or (idx == n and not x.get("id"))), None)
    if not u:
        raise CreatorError("Deze update bestaat niet (meer).")
    to = str(d.get("contact_email") or "")
    if "@" not in to:
        raise CreatorError("Deze order heeft geen geldig e-mailadres.")
    name = dict(STAGES).get(u.get("stage"), u.get("stage") or "")
    site = site_url()
    files = u.get("files") or []
    body = (f"Beste {d.get('contact_first_name') or ''},\n\nEr is nieuws over je easy2edit-website {d.get('site_name') or ''}.\n\nFase: {name}\n" + (f"\n{u.get('text')}\n" if u.get("text") else "")
            + (("\nBijlagen (bekijk ze op je dashboard):\n" + "".join(f"- {f.get('name')}\n" for f in files)) if files else "")
            + (f"\nBekijk alles en reageer op je dashboard: {site}/dashboard/ (tegel 'Mijn easy2edit-order').\n" if site else "\nJe kunt de status altijd volgen op je dashboard (tegel 'Mijn easy2edit-order').\n"))
    sending.send_email(to, f"Status van je easy2edit-website: {name}", body, force_real=True, reply_to=reseller_address(order) or None)
    d = dict(d)
    d["updates"] = [{**x, "mailed": timezone.now().isoformat(timespec="minutes")} if x is u else x for x in ups]
    order.data = d
    order.save(update_fields=["data"])
    return to


def customer_message(order, user, text, files=None, topic=""):
    """The customer writes to his reseller (on his dashboard), about a stage (topic), with pictures, videos or PDFs: kept with the updates and mailed to the reseller."""
    text = re.sub(r"[ \t]+", " ", str(text or "")).strip()[:2000]
    files = _msg_files(order, files)
    if not text and not files:
        raise CreatorError("Schrijf een bericht.")
    d = dict(order.data or {})
    by = (f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip() or getattr(user, "email", "")) if user else ""
    about = topic if topic in STAGE_KEYS and released(order, topic) else stage_of(order)  # never in a stage that is not released yet
    d["updates"] = [*(d.get("updates") or []), {"id": secrets.token_hex(6), "at": timezone.now().isoformat(timespec="minutes"), "by": by[:80], "stage": about, "text": text, "from": "customer", "files": files}][-200:]
    order.data = d
    order.save(update_fields=["data"])
    to = reseller_address(order)
    if to:
        from apps.communication import sending

        site = site_url()
        body = (f"{by} stuurt een bericht over de easy2edit-website {d.get('site_name') or ''}" + (f" ({d.get('company_name')})" if d.get("company_name") else "") + f":\n\n{text}\n"
                + ("".join(f"- bijlage: {f['name']}\n" for f in files))
                + (f"\nAntwoorden of de status bijwerken: {site}/dashboard/superadmin/creator (de order openen).\n" if site else ""))
        try:
            sending.send_email(to, f"Bericht van de klant: {d.get('site_name') or ''}"[:150], body, force_real=True, reply_to=d.get("contact_email") or None)
        except Exception:  # noqa: BLE001 - the message is kept; only the e-mail failed
            pass
    return order


def labels_for(order):
    """The names of the standard installation and of the hosting of the order, to show them (the keys are for the program)."""
    from . import license_price, presets

    d = order.data or {}
    host = next((o["label"] for o in license_price.hosting_options() if o["key"] == d.get("hosting")), d.get("hosting") or "")
    return {"preset_label": (presets.BY_KEY.get(d.get("preset")) or {}).get("name") or d.get("preset") or "", "hosting_label": host}


def detail(order, lang="nl"):
    """One order as its customer sees it (the same view), for the reseller or the superadmin who opens it."""
    from . import creator_invoice

    try:
        money = creator_invoice.public(creator_invoice.plan(order))  # for the team: what easy2edit would invoice, and the commission note of the reseller
    except Exception:  # noqa: BLE001 - the prices can not be worked out: the dialog shows no amounts
        money = None
    return {**brief(order), **labels_for(order), "how": how_lines(order.data or {}, names_for(order.data or {}, order.reseller), lang if lang in HOW else "en"), "invoice_plan": money}


# ── open orders: new code and key, remove ───────────────────────────────────
def renew(order):
    """A new installation code and licence key (the old ones stop working) and a new period of validity."""
    if order.status == "used":
        raise CreatorError("Deze order is al gebruikt: de code kan niet meer worden vernieuwd.")
    if order.status == "quote":
        raise CreatorError("Dit is een offerte: die krijgt pas een code als hij akkoord is gegeven.")
    order.code, order.licence, order.status = _new_code(), _new_licence(), "open"
    order.expires_at = timezone.now() + timedelta(days=DAYS_VALID)
    order.save(update_fields=["code", "licence", "status", "expires_at"])
    return order


def remove(order, people=False):
    """Remove the order and everything that hangs on it: the design proposals and the files of the messages (with their small pictures), and the invoices made for
    the order (the invoice to the customer, the commission note of the reseller) that are not paid; a paid invoice is kept (the books must keep it) and loses only
    its link. people=True: also the contact person (user) and the company, when nothing else uses them; else the contact person is set to inactive, so he can no
    longer log in. -> {removed, person, entity, files, invoices, invoices_kept}: what happened."""
    from .models import Invoice

    person, entity = order.person, order.entity
    out = {"removed": True, "person": "", "entity": "", "files": 0, "invoices": 0, "invoices_kept": 0}
    des = (order.data or {}).get("design") or {}
    for x in [*(des.get("files") or []), *(des.get("history") or [])]:  # the design proposals go with it (also the earlier design pictures)
        path = _design_path(x.get("id"))
        if path:
            path.unlink(missing_ok=True)
            out["files"] += 1
        if re.fullmatch(r"[0-9a-f]{24}", str(x.get("id") or "")):
            _thumb_path(x["id"]).unlink(missing_ok=True)
            cache.delete(f"creator-design:{x['id']}")
    for f in msg_dir().glob(f"{order.pk}-*"):  # the files of the messages too
        _thumb_path(f.stem.split("-", 1)[-1]).unlink(missing_ok=True)
        f.unlink(missing_ok=True)
        out["files"] += 1
    with transaction.atomic():
        invoices = Invoice.objects.filter(lines__ref__startswith=f"order-{order.pk}-").distinct()
        out["invoices_kept"] = invoices.filter(status="paid").count()
        out["invoices"] = invoices.exclude(status="paid").count()
        Invoice.objects.filter(pk__in=list(invoices.exclude(status="paid").values_list("pk", flat=True))).delete()  # (the lines go with them)
        order.delete()
        if person:
            busy = person.is_staff or getattr(person, "is_superadmin_plus", False) or InstallOrder.objects.filter(person=person).exists()
            if people and not busy:
                person.delete()
                out["person"] = "deleted"
            elif not busy:
                person.is_active = False
                person.save(update_fields=["is_active"])
                out["person"] = "inactive"
            else:
                out["person"] = "kept"
        if entity:
            busy = entity.is_own or InstallOrder.objects.filter(entity=entity).exists() or entity.users.filter(is_active=True).exists()
            if people and not busy:
                entity.delete()
                out["entity"] = "deleted"
            else:
                out["entity"] = "kept"
    return out


def names_for(data, reseller=None):
    """The readable names of the choices of an order (for the PDF)."""
    from . import license_price, presets

    p = presets.BY_KEY.get(str(data.get("preset") or "")) or {}
    h = next((o for o in license_price.hosting_options() if o["key"] == data.get("hosting")), None)
    contact = " · ".join(x for x in ((reseller.email or "").strip(), (reseller.phone or "").strip()) if x) if reseller else ""
    return {"preset": p.get("name", ""), "hosting": h["label"] if h else "", "reseller": reseller.name if reseller else "", "reseller_contact": contact, "status_site": status_site()}


def status_site():
    """The address of this easy2edit server (where the customer follows his order), e.g. easy2edit.com."""
    from . import system

    return re.sub(r"^https?://", "", system.origin(system.get().get("frontend_url") or "").rstrip("/")) or "easy2edit.com"


# How it works (the PDF, the e-mails and the page of the customer): when the website can be installed.
HOW = {
    "nl": {"how_title": "Hoe werkt het", "live": "De website kan pas worden geïnstalleerd als het adres {0} live staat: de domeinnaam moet naar de server van de website wijzen.",
           "custom": "Je hebt een design op maat aangevraagd. De installatie kan pas als dit design klaar is.",
           "status": "Wil je weten hoe ver het is? Bekijk de status op {0} (log in en kies 'Mijn easy2edit-order') of vraag het je reseller{1}."},
    "en": {"how_title": "How it works", "live": "The website can only be installed once the address {0} is live: the domain name must point to the server of the website.",
           "custom": "You asked for a custom-made design. The installation can only be done once this design is finished.",
           "status": "Want to know how far it is? Check the status on {0} (log in and choose 'My easy2edit order') or ask your reseller{1}."},
}


def how_lines(data, names, lang="nl"):
    """The lines of "How it works" for this order: the address must be live; a custom-made design must be finished; where to follow the status."""
    h = HOW.get(lang) or HOW["en"]
    url = str(data.get("frontend_url") or "").strip() or "-"
    out = [h["live"].format(url)]
    if ((data.get("design") or {}).get("mode")) == "custom":
        out.append(h["custom"])
    res = (names or {}).get("reseller") or ""
    contact = (names or {}).get("reseller_contact") or ""
    who = f" ({res}{', ' + contact if contact else ''})" if res else ""
    out.append(h["status"].format((names or {}).get("status_site") or "easy2edit.com", who))
    return out


def pdf(order, lang="nl"):
    from . import creator_pdf

    return creator_pdf.build(order.data or {}, order.code, order.licence, order.expires_at.date().isoformat() if order.expires_at else "", lang, names_for(order.data or {}, order.reseller))


# ── the customer himself ────────────────────────────────────────────────────
def mine(user, lang="nl"):
    """The orders of the person who is logged in (as contact person or as a user of the company): status and updates, for his dashboard."""
    from django.db.models import Q

    qs = InstallOrder.objects.select_related("site", "reseller").filter(Q(person=user) | Q(entity__users=user)).exclude(status="cancelled").distinct().order_by("-created_at")[:20]
    out = []
    for o in qs:
        b = {**brief(o), **labels_for(o)}
        out.append({"how": how_lines(o.data or {}, names_for(o.data or {}, o.reseller), lang if lang in HOW else "en"), "on_dashboard": user.pk not in ((o.data or {}).get("off_dashboard") or []), **{k: b[k] for k in ("id", "kind", "design", "code", "licence", "status", "site_name", "company_name", "frontend_url", "preset", "hosting", "preset_label", "hosting_label", "contact", "contact_email", "tasks", "task_ask", "task_answers", "stage_tasks", "completed_at", "invoice_sent", "renew_months", "license_until", "site", "created_at", "expires_at", "used_at", "stage", "updates", "stages", "reseller")}})
    return out


def pdf_name(code, data=None):
    """The file name of the order PDF: easy2edit-order-<company>-<website address>-<code>.pdf (the parts that are known), safe for every system."""
    import re as _re

    d = data or {}
    slug = lambda v, n: _re.sub(r"[^A-Za-z0-9.]+", "-", str(v or "")).strip("-.")[:n]  # noqa: E731
    host = _re.sub(r"^[a-z]+://", "", str(d.get("frontend_url") or "").strip().lower()).split("/")[0]
    host = host[4:] if host.startswith("www.") else host
    parts = [p for p in (slug(d.get("company_name"), 40), slug(host, 60), slug(code, 20)) if p]
    return "easy2edit-order-" + "-".join(parts) + ".pdf" if parts else "easy2edit-order.pdf"


def brief(o):
    d = o.data or {}
    state = "expired" if o.status == "open" and o.expires_at and o.expires_at < timezone.now() else o.status
    return {"id": o.pk, "code": o.code or "", "licence": o.licence or "", "kind": "quote" if o.status == "quote" else "order", "status": state, "site_name": d.get("site_name", ""), "company_name": d.get("company_name", ""), "frontend_url": d.get("frontend_url", ""),
            "contact": f'{d.get("contact_first_name", "")} {d.get("contact_last_name", "")}'.strip(), "contact_email": d.get("contact_email", ""), "preset": d.get("preset", ""), "hosting": d.get("hosting", ""),
            "renew_months": d.get("renew_months"), "license_until": d.get("license_until", ""), "reseller": o.reseller.name if o.reseller else "", "entity_id": o.entity_id, "person_id": o.person_id,
            "site": {"id": o.site.pk, "name": o.site.name, "url": o.site.url} if o.site else None, "created_at": o.created_at.isoformat(timespec="minutes"),
            "expires_at": o.expires_at.date().isoformat() if o.expires_at else "", "used_at": o.used_at.isoformat(timespec="minutes") if o.used_at else "", "mailed_to": o.mailed_to,
            "stage": stage_of(o), "updates": list(reversed([{**u, "id": u.get("id") or f"i{n}", "from": u.get("from") or ("customer" if u.get("text") == "De offerte is akkoord gegeven." else "team")} for n, u in enumerate(d.get("updates") or [])])), "stages": [{"key": k, "label": v} for k, v in STAGES if k != "offerte" or o.status == "quote" or d.get("accepted_at")], "note": d.get("note", ""), "design": d.get("design") or {"mode": "later"}, "tasks": d.get("tasks") or {}, "task_ask": d.get("task_ask") or {}, "task_answers": d.get("task_answers") or {}, "stage_tasks": STAGE_TASKS, "completed_at": d.get("completed_at", ""), "invoice_sent": invoice_sent(o), "invoice": d.get("invoice") or {}, "team": team_of(o), "design_latest": latest_design_file(o)}


def orders_for(user):
    qs = InstallOrder.objects.select_related("reseller", "site", "created_by").all()
    if not getattr(user, "is_superadmin_plus", False):  # a reseller sees only the projects of his own reseller; a superadmin those of his reseller (else the standard one) and his own
        own = reseller_of(user)
        if own:
            qs = qs.filter(reseller=own)
        else:
            r = fixed_reseller(user)
            qs = qs.filter(reseller=r) | qs.filter(created_by=user) if r else qs.filter(created_by=user)
    return list(qs.order_by("-created_at")[:200])


def set_dashboard(order, user, show):
    """The customer removes the tile of his order from his dashboard (or puts it back); the order stays under Mijn bestellingen."""
    d = dict(order.data or {})
    off = [x for x in (d.get("off_dashboard") or []) if x != user.pk]
    d["off_dashboard"] = off if show else [*off, user.pk]
    order.data = d
    order.save(update_fields=["data"])
    return order


def my_implementations(user):
    """The implementations (creator orders) of this person, as rows of Mijn bestellingen. Only on a main site (the easy2edit server)."""
    from . import sitemanager

    if not sitemanager.server_enabled() or not getattr(user, "is_authenticated", False):
        return []
    out = []
    for o in mine(user):
        st = {x["key"]: x["label"] for x in o.get("stages") or []}
        label = "Offerte" if o["kind"] == "quote" else "Project afgerond" if o.get("completed_at") else st.get(o.get("stage"), o.get("stage") or "")
        out.append({"number": o.get("site_name") or o.get("frontend_url") or f"#{o['id']}", "kind": "implementation", "status": "quote" if o["kind"] == "quote" else "done" if o.get("completed_at") else (o.get("stage") or ""), "status_label": label,
                    "created_at": o.get("created_at"), "total": None, "currency": "EUR", "go": "/dashboard/mijn-order", "on_dashboard": o.get("on_dashboard", True), "id": o["id"]})
    return out


def team_people(user, order=None):
    """Who can be linked to a project (the team that works on it): the active logins of the reseller (of this order, or the resellers this person sees) and, for a
    superadmin, the staff of this server. -> [{email, name, reseller}] (the e-mail address is the key)."""
    from django.contrib.auth import get_user_model

    from .models import ResellerLogin

    plus = getattr(user, "is_superadmin_plus", False)
    qs = ResellerLogin.objects.filter(active=True, reseller__active=True).select_related("reseller")
    if order is not None:
        qs = qs.filter(reseller=order.reseller) if order.reseller_id else qs.none()
    elif not plus:
        r = fixed_reseller(user)
        qs = qs.filter(reseller=r) if r else qs.none()
    out = {x.email.lower(): {"email": x.email.lower(), "name": x.name or x.email, "reseller": x.reseller.name} for x in qs}
    if plus:  # the staff of easy2edit: only a superadmin+ links them (a reseller sees only his own people)
        for u in get_user_model().objects.filter(is_active=True, is_staff=True).exclude(email=""):
            out.setdefault(u.email.lower(), {"email": u.email.lower(), "name": (u.get_full_name() or u.email), "reseller": ""})
    me = str(getattr(user, "email", "") or "").lower()
    if me and me not in out and may_use(user):
        out[me] = {"email": me, "name": (user.get_full_name() or me), "reseller": ""}
    return sorted(out.values(), key=lambda x: x["name"].lower())


def team_of(o):
    """The people linked to the project (e-mail addresses); by default who made it."""
    d = o.data or {}
    if "team" in d:
        return list(d.get("team") or [])
    m = str(getattr(o.created_by, "email", "") or "").lower()
    return [m] if m else []


def set_team(order, user, emails):
    """Link these people to the project: only people of the team of the order (its reseller, the staff) count."""
    ok = {x["email"] for x in team_people(user, order)}
    want = []
    for e in emails if isinstance(emails, list) else []:
        e = str(e or "").strip().lower()
        if e in ok and e not in want:
            want.append(e)
    d = dict(order.data or {})
    d["team"] = want[:50]
    order.data = d
    order.save(update_fields=["data"])
    return order


def work_for(user):
    """The orders and quotes that the team still works on (not delivered, not cancelled): a short line per order for the dashboard. -> a list (newest message first)."""
    out = []
    for o in orders_for(user):
        st = stage_of(o)
        done, paid = bool((o.data or {}).get("completed_at")), invoice_sent(o)
        if o.status == "cancelled" or (done and paid):  # finished and invoiced: no work left
            continue
        ups = (o.data or {}).get("updates") or []
        last = ups[-1] if ups else {}
        out.append({"id": o.pk, "kind": "quote" if o.status == "quote" else "order", "site_name": (o.data or {}).get("site_name", ""), "frontend_url": (o.data or {}).get("frontend_url", ""),
                    "stage": st, "stage_label": dict(STAGES).get(st, st), "stage_n": STAGE_KEYS.index(st) + 1, "stages": len(STAGE_KEYS),
                    "last_at": last.get("at") or o.created_at.isoformat(timespec="minutes"), "waiting": last.get("from") == "customer", "to_finish": st == "opgeleverd" and not done, "invoice_open": st == "opgeleverd" and not paid, "completed": done})
    return sorted(out, key=lambda x: x["last_at"], reverse=True)


def mail(order, to=None):
    """Send the licence key and the installation code to the customer (the code in the 000-000 box of the e-mail layout)."""
    from apps.communication import sending

    to = str(to or (order.data or {}).get("contact_email") or "").strip()
    if "@" not in to:
        raise CreatorError("Geef een geldig e-mailadres.")
    d = order.data or {}
    from . import system

    site = site_url()
    body = (f"Beste {d.get('contact_first_name') or ''},\n\n"
            f"Je nieuwe easy2edit-website {d.get('site_name') or ''} staat klaar om te installeren.\n\n"
            f"Licentiesleutel: {order.licence}\n\n"
            f"Vul bij de eerste stap van de installatie de licentiesleutel en deze installatiecode in:\n\n{order.code}\n\n"
            f"Daarna staan je gegevens, de installatie en de hosting al klaar en hoef je niet te betalen. De code is geldig tot {order.expires_at.date().strftime('%d-%m-%Y') if order.expires_at else ''}.\n"
            + ((f"\nDe status van je order en de implementatie volg je op je dashboard (tegel 'Mijn easy2edit-order').\n\n" if order.person_id else "\n") + login_text(order, site, to) if site else "")
            + "\nHoe werkt het:\n" + "".join(f"- {x}\n" for x in how_lines(d, names_for(d, order.reseller))))
    sending.send_email(to, "Je installatiecode voor easy2edit", body, code=order.code, force_real=True)
    order.mailed_to = to[:160]
    order.save(update_fields=["mailed_to"])
    return to


# ── the new installation uses the code ──────────────────────────────────────
def redeem(licence, code, site_key="", ip=""):
    """The new installation fills in the licence key and the code. -> what it needs to fill in its onboarding. Raises CreatorError (.status: 404, 410, 409, 429).
    The website (when it is known here by its key) is approved and linked to the reseller; the order is then used. The same website may ask again (a second try)."""
    from . import sitemanager

    k = f"creator:redeem:{ip or '-'}"
    n = (cache.get(k) or 0) + 1
    cache.set(k, n, 3600)
    if n > 20:
        raise _err("Te veel pogingen. Probeer het over een uur opnieuw.", 429)
    lic, c = norm_licence(licence), norm_code(code)
    o = InstallOrder.objects.select_related("reseller").filter(code=c).first() if c and lic else None
    if not o or not hmac.compare_digest(o.licence, lic):
        raise _err("De licentiesleutel of de installatiecode klopt niet.", 404)
    if o.status == "cancelled":
        raise _err("Deze installatiecode is ingetrokken.", 410)
    site = sitemanager.site_for_key(site_key) if site_key else None
    if o.status == "used" and not (site and o.site_id == site.pk):
        raise _err("Deze installatiecode is al gebruikt.", 409)
    if o.status == "open" and o.expires_at and o.expires_at < timezone.now():
        raise _err("Deze installatiecode is verlopen. Vraag een nieuwe aan.", 410)
    with transaction.atomic():
        if site:
            d = o.data or {}
            site.reseller = o.reseller or site.reseller
            if site.status == "pending":
                site.status = "active"  # the order is the approval
            if not site.name_locked and d.get("site_name"):
                site.name = d["site_name"][:150]
            site.save()
            o.site = site
        if o.status == "open":
            o.status, o.used_at = "used", timezone.now()
        o.save()
    r = o.reseller
    from . import resellers

    rb = resellers.brief(r, full=False) if r else None
    return {"licence": o.licence, "code": o.code, "data": o.data or {}, "linked": bool(site),
            "reseller": {"name": r.name, "email": str(((rb or {}).get("sales") or {}).get("email") or r.email or ""), "url": r.website} if r else None}


def _err(msg, status):
    e = CreatorError(msg)
    e.status = status
    return e
