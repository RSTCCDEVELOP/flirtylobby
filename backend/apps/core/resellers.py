# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Resellers: one or more resellers of easy2edit, kept on the easy2edit server (Super admin+ -> Licence -> Resellers).
A reseller is complete: company, three contact persons (sales, financial, support), websites, more information and the share of RST for the use of easy2edit.
Logins: accounts that are passed on through the API to the websites of the reseller's customers, so the reseller can log in there. The public list (searchable) is read through the API
(on a website that is not the server it is asked from the easy2edit server)."""

import json
import re
import secrets
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

from django.contrib.auth.hashers import make_password

from . import richtext
from .models import EasySite, Reseller, ResellerLogin

ROLES = ("sales", "financial", "support", "other")  # the kinds of contact persons; there can be more than one person of each kind
ADDRESS = ("street", "house_number", "postal_code", "city", "country")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
URL_RE = re.compile(r"^https?://[^\s]{3,290}$")
ACCESS = ("user", "admin", "superadmin", "superplus")  # the rights of a login in the website of the customer (superplus = superadmin+)
MARKER = "Reseller"  # the function of a user that was made from a reseller login


class ResellerError(ValueError):
    def __init__(self, errors):
        super().__init__(" ".join(errors.values()) if isinstance(errors, dict) else str(errors))
        self.errors = errors if isinstance(errors, dict) else {}


def _url(v):
    v = str(v or "").strip()
    if v and not re.match(r"^https?://", v):
        v = "https://" + v
    return v[:300]


def default_share():
    from . import pricing

    return Decimal(str(pricing.load().get("rst_share", 0)))


def share_of(r):
    return Decimal(str(r.rst_share)) if r.rst_share is not None else default_share()


def clean(d):
    """-> (values, errors) of a reseller from a form."""
    out, err = {}, {}
    if "name" in d:
        out["name"] = str(d["name"] or "").strip()[:150]
        if not out["name"]:
            err["name"] = "Vul de naam van de reseller in."
    if "active" in d:
        out["active"] = bool(d["active"])
    if "website" in d:
        out["website"] = _url(d["website"])
        if out["website"] and not URL_RE.match(out["website"]):
            err["website"] = "Gebruik een adres als https://www.voorbeeld.nl."
    if "email" in d:
        out["email"] = str(d["email"] or "").strip()[:254]
        if out["email"] and not EMAIL_RE.match(out["email"]):
            err["email"] = "Dit e-mailadres is ongeldig."
    if "phone" in d:
        out["phone"], bad = _phone(d["phone"])
        if bad:
            err["phone"] = bad
    if "websites" in d:
        rows = []
        for w in (d["websites"] if isinstance(d["websites"], list) else [])[:20]:
            u = _url((w or {}).get("url"))
            if u and URL_RE.match(u):
                rows.append({"label": str((w or {}).get("label") or "").strip()[:80], "url": u})
        out["websites"] = rows
    if "info" in d:
        out["info"] = richtext.clean_small(d["info"], 4000)
    if "address" in d and isinstance(d["address"], dict):
        out["address"] = {k: str(d["address"].get(k) or "").strip()[:100] for k in ADDRESS}
    for k in ("kvk", "vat_id"):
        if k in d:
            out[k] = str(d[k] or "").strip()[:40]
    if "notes" in d:
        out["notes"] = str(d["notes"] or "").strip()[:2000]
    if "logo" in d:
        out["logo"] = str(d["logo"] or "").strip()[:500]
        if out["logo"] and not re.match(r"^(/media/|https?://)\S+$", out["logo"]):
            err["logo"] = "Kies een afbeelding uit de mediabibliotheek."
    if "contacts" in d and isinstance(d["contacts"], (list, dict)):
        people, bad = clean_people(d["contacts"])
        out["contacts"] = people
        err.update(bad)
    if "rst_share" in d:
        raw = str(d["rst_share"] if d["rst_share"] is not None else "").strip().replace(",", ".")
        if raw == "":
            out["rst_share"] = None
        else:
            try:
                v = Decimal(raw)
                if not (0 <= v <= 100):
                    raise InvalidOperation
                out["rst_share"] = v.quantize(Decimal("0.01"))
            except InvalidOperation:
                err["rst_share"] = "Vul een percentage tussen 0 en 100 in."
    return out, err


def people_of(raw):
    """The contact persons as a list (an older reseller has {sales|financial|support: {...}}: that becomes a list of three persons)."""
    if isinstance(raw, dict):
        raw = [{**(v or {}), "role": k} for k, v in raw.items() if any(str((v or {}).get(f) or "").strip() for f in ("name", "email", "phone"))]
    return raw if isinstance(raw, list) else []


def split_name(full):
    """"Jan van Dijk" -> ("Jan", "van Dijk"): the first word is the first name (for persons that were saved with one name field)."""
    parts = str(full or "").strip().split(None, 1)
    return (parts[0], parts[1]) if len(parts) == 2 else (parts[0] if parts else "", "")


def phone_ok(v):
    """A phone number as the phone field makes it ("+31 612345678"): always with a country code (see phone.py)."""
    from . import phone

    return phone.valid(v) and 6 <= len(re.sub(r"\D", "", str(v or ""))) <= 15


def _phone(v, n=30):
    """-> (the number or "", an error text or ""). Only a country code (no number) counts as empty."""
    from . import phone

    return phone.check(v, n)


def clean_people(raw):
    """-> (the list of persons, errors). A person: role, first_name, last_name (both always needed; name is the two together), function, email, phone, mobile, same_address (default: the main address of the reseller) and an own address."""
    out, err = [], {}
    for n, row in enumerate(people_of(raw)[:25]):
        row = row if isinstance(row, dict) else {}
        first, last = str(row.get("first_name") or "").strip()[:60], str(row.get("last_name") or "").strip()[:60]
        if not first and not last and row.get("name"):  # a person from before: one name field
            first, last = (x[:60] for x in split_name(row.get("name")))
        email = str(row.get("email") or "").strip()[:254]
        if email and not EMAIL_RE.match(email):
            err[f"contact_{n}"] = "Dit e-mailadres is ongeldig."
        phone, e1 = _phone(row.get("phone"))
        mobile, e2 = _phone(row.get("mobile"))
        if e1 or e2:
            err[f"contact_phone_{n}"] = e1 or e2
        function = str(row.get("function") or "").strip()[:100]
        if (email or phone or mobile or function or first or last) and not (first and last):
            err[f"contact_name_{n}"] = "Vul de voornaam en de achternaam in."
        make_login = row.get("make_login") is True  # the switch "also make a login": the login is made when the reseller is saved (then the switch goes off)
        if make_login and not email:
            err[f"contact_{n}"] = "Een login heeft een e-mailadres nodig."
        addr = row.get("address") if isinstance(row.get("address"), dict) else {}
        out.append({"id": re.sub(r"[^a-zA-Z0-9-]", "", str(row.get("id") or ""))[:40] or secrets.token_hex(6), "role": row.get("role") if row.get("role") in ROLES else "other", "make_login": make_login,
                    "first_name": first, "last_name": last, "name": f"{first} {last}".strip(), "function": function, "email": email, "phone": phone, "mobile": mobile,
                    "same_address": row.get("same_address") is not False, "address": {k: str(addr.get(k) or "").strip()[:100] for k in ADDRESS},
                    "photo": str(row.get("photo") or "").strip()[:500] if re.match(r"^(/media/|https?://)\S+$", str(row.get("photo") or "").strip()) else ""})
    return out, err


def first_of(people, role):
    return next((p for p in people if p.get("role") == role), None) or {}


def logo_url(v):
    """The logo as a full address (the public page of other websites shows it from this server)."""
    from . import system

    v = str(v or "")
    if v.startswith("/"):
        base = system.origin(system.get().get("backend_url") or "")
        return f"{base}{v}" if base else v
    return v


# ── the logo, found on the website of the reseller ─────────────────────────
def find_logos(url):
    """Pictures on a website that are probably its logo, best first: [url]. Only public addresses (see webfind)."""
    import html as _html

    from apps.integrations import webfind

    url = str(url or "").strip()
    if url and not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    page = webfind.fetch(url) if url else None
    if not page:
        return []
    found = []

    def add(src):
        src = _html.unescape(str(src or "")).strip()
        if not src or src.startswith("data:"):
            return
        full = urllib.parse.urljoin(url, src)
        if full.startswith(("http://", "https://")) and full not in found:
            found.append(full)
    for m in re.finditer(r'"logo"\s*:\s*(?:\{[^}]*?"url"\s*:\s*)?"([^"]+)"', page):  # schema.org Organization.logo
        add(m.group(1).replace("\\/", "/"))
    for m in re.finditer(r"(?is)<img\b[^>]*>", page):  # <img> with "logo" in its class, id, alt or file name
        tag = m.group(0)
        if re.search(r"logo", tag, re.I):
            src = re.search(r'(?i)\s(?:data-src|src)=["\']([^"\']+)["\']', tag)
            if src:
                add(src.group(1))
    for m in re.finditer(r"(?is)<link\b[^>]*rel=[\"'][^\"']*(?:apple-touch-icon|icon)[^\"']*[\"'][^>]*>", page):  # the icons of the website
        href = re.search(r'(?i)href=["\']([^"\']+)["\']', m.group(0))
        if href:
            add(href.group(1))
    for name in ("og:image", "twitter:image"):
        m = re.search(r'(?is)<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=["\']([^"\']+)' % re.escape(name), page)
        if m:
            add(m.group(1))
    return found[:8]


TEAM_WORDS = ("team", "over-ons", "over", "about", "contact", "medewerkers", "wie-zijn-wij", "mensen", "people", "organisatie")


def find_person_photos(url, first, last):
    """Photos of a contact person on the website of the reseller (home page and its team, about and contact pages): pictures whose alt text, title,
    file name or caption has his name. Only when it fits the name (the first and last name, or the last name with the first letter). -> [url], best first."""
    import html as _html

    from apps.integrations import webfind

    first, last = str(first or "").strip().lower(), str(last or "").strip().lower()
    if not last:
        return []
    url = str(url or "").strip()
    if url and not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    home = webfind.fetch(url) if url else None
    if not home:
        return []
    host = urllib.parse.urlparse(url).hostname
    pages = [(url, home)]
    for m in re.finditer(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\']', home):
        full = urllib.parse.urljoin(url, m.group(1).strip())
        p = urllib.parse.urlparse(full)
        if p.hostname == host and any(w in p.path.lower() for w in TEAM_WORDS) and full not in [x[0] for x in pages] and len(pages) < 6:
            page = webfind.fetch(full)
            if page:
                pages.append((full, page))
    last_slug = re.sub(r"[^a-z0-9]", "", last.split()[-1])
    first_slug = re.sub(r"[^a-z0-9]", "", first)

    def score(text):
        t = re.sub(r"[^a-z0-9 ]", " ", _html.unescape(text).lower())
        flat = t.replace(" ", "")
        if first_slug and first_slug in flat and last_slug in flat:
            return 2
        if last_slug and last_slug in flat and (not first_slug or re.search(rf"\b{first_slug[0]}\b", t)):
            return 1
        return 0
    found = []
    for base, page in pages:
        for m in re.finditer(r"(?is)<img\b[^>]*>", page):
            tag = m.group(0)
            src = re.search(r'(?i)\s(?:data-src|src)=["\']([^"\']+)["\']', tag)
            if not src or src.group(1).startswith("data:"):
                continue
            near = re.split(r"(?i)<img\b", page[m.end():m.end() + 300])[0]  # the caption next to the picture (a name under a team photo), up to the next picture
            sc = max(score(tag), score(re.sub(r"<[^>]+>", " ", near)) and 1)
            if sc:
                full = urllib.parse.urljoin(base, _html.unescape(src.group(1)))
                if full.startswith(("http://", "https://")) and full not in [f for _, f in found]:
                    found.append((sc, full))
    found.sort(key=lambda x: -x[0])
    return [f for _, f in found][:6]


def describe(url, name="", lang="nl"):
    """A public description of the reseller written by AI from what its own website says (title, description, about page, the text of the home page).
    -> "html:<p>…</p>" for the small editor. Raises ResellerError (no website, website not readable, AI not linked)."""
    import html as _html

    from apps.integrations import ai, webfind

    url = str(url or "").strip()
    if not url:
        raise ResellerError({"info": "Vul bij Bedrijf eerst de website in."})
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    try:
        found = webfind.scan(url)
    except ValueError as e:
        raise ResellerError({"info": str(e)})
    home = webfind.fetch(url) or ""
    text = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|header)\b.*?</\1>", " ", home)
    text = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()[:6000]
    c = found.get("content") or {}
    source = "\n".join(x for x in [f"Titel: {c.get('title', '')}", f"Omschrijving: {c.get('description', '')}", f"Over ons: {c.get('about', '')}", f"Tekst van de homepage: {text}"] if x.split(": ", 1)[1].strip())
    if len(source) < 80:
        raise ResellerError({"info": "Op deze website staat te weinig tekst om een beschrijving van te maken."})
    language = {"nl": "Dutch", "en": "English", "de": "German", "fr": "French", "es": "Spanish"}.get(str(lang or "nl")[:2], "Dutch")
    system = ("You write a short public description of a company that resells the website system easy2edit, for the page where visitors choose a reseller. "
              f"Write in {language}. Use only facts from the website text you get; never invent services, numbers, prices, awards or customers. "
              "Write 2 or 3 short paragraphs (together at most 120 words): who they are, what they do, for whom, where they are. Friendly and factual, no superlatives. "
              "Reply with ONLY the HTML: <p> paragraphs, optionally <strong>; nothing else.")
    try:
        out = ai.claude(system, f"Bedrijf: {name}\nWebsite: {url}\n\n{source}", max_tokens=700, timeout=60)
    except ValueError as e:
        raise ResellerError({"info": str(e)})
    body = re.sub(r"(?s)^```(?:html)?|```$", "", out.strip()).strip()
    if "<p" not in body:
        body = "".join(f"<p>{_html.escape(x.strip())}</p>" for x in body.split("\n\n") if x.strip())
    value = richtext.clean_small("html:" + body, 4000)
    if not value:
        raise ResellerError({"info": "De AI gaf geen bruikbare beschrijving. Probeer het opnieuw."})
    return value


def take_logo(src, user=None):
    """Download a picture from the internet into the media library of this server. -> its address (/media/...). Raises ResellerError."""
    import io
    import uuid
    from datetime import date

    from django.core.files.base import ContentFile
    from django.core.files.storage import default_storage

    from apps.integrations import webfind
    from apps.medialib import areas
    from apps.medialib.models import MediaItem

    u = urllib.parse.urlparse(str(src or ""))
    if u.scheme not in ("http", "https") or not u.hostname or not webfind._public(u.hostname):
        raise ResellerError({"logo": "Dit adres kan niet worden opgehaald."})
    try:
        op = urllib.request.build_opener(webfind._Guard)
        with op.open(urllib.request.Request(src, headers={"User-Agent": webfind.UA, "Accept": "image/*"}), timeout=10) as res:
            data = res.read(5 * 2**20 + 1)
            ctype = str(res.headers.get("Content-Type") or "").lower()
    except Exception:  # noqa: BLE001
        raise ResellerError({"logo": "De afbeelding kon niet worden opgehaald."})
    if len(data) > 5 * 2**20:
        raise ResellerError({"logo": "De afbeelding is te groot (max 5 MB)."})
    ext = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp", "image/x-icon": "ico", "image/vnd.microsoft.icon": "ico", "image/avif": "avif"}.get(ctype.split(";")[0].strip())
    if not ext:
        m = re.search(r"\.(png|jpe?g|gif|webp|ico|avif)$", u.path, re.I)
        ext = m.group(1).lower().replace("jpeg", "jpg") if m else ""
    if not ext:
        raise ResellerError({"logo": "Dit is geen afbeelding die kan worden gebruikt (png, jpg, gif, webp of ico)."})
    if ext != "ico":
        try:
            from PIL import Image

            Image.open(io.BytesIO(data)).verify()
        except Exception:  # noqa: BLE001
            raise ResellerError({"logo": "Dit is geen geldige afbeelding."})
    base = re.sub(r"[^a-zA-Z0-9._-]", "", (u.path.rsplit("/", 1)[-1] or "logo").rsplit(".", 1)[0])[:40] or "logo"
    name = default_storage.save(areas.site_path("library", f"{date.today():%Y/%m}/{uuid.uuid4().hex[:8]}-{base}.{ext}"), ContentFile(data))
    item = MediaItem.objects.filter(key=name).first()
    if item:
        item.name = f"{base}.{ext}"[:255]
        if user is not None and getattr(user, "pk", None):
            item.uploaded_by = user
        item.save(update_fields=["name", "uploaded_by"])
    return default_storage.url(name)


def brief(r, full=True):
    """A reseller for the admin screen (full) or the public page (only what may be public)."""
    c = people_of(r.contacts)
    if not full:
        return {"id": r.pk, "name": r.name, "logo": logo_url(r.logo), "website": r.website, "email": r.email, "phone": r.phone, "websites": r.websites or [], "info": r.info, "city": (r.address or {}).get("city", ""), "country": (r.address or {}).get("country", ""),
                "sales": {"name": first_of(c, "sales").get("name", ""), "email": first_of(c, "sales").get("email", ""), "phone": first_of(c, "sales").get("phone", ""), "photo": logo_url(first_of(c, "sales").get("photo", ""))}, "support_email": first_of(c, "support").get("email", "")}
    return {"id": r.pk, "name": r.name, "logo": r.logo, "active": r.active, "is_default": r.is_default, "website": r.website, "email": r.email, "phone": r.phone, "websites": r.websites or [], "info": r.info, "address": {k: (r.address or {}).get(k, "") for k in ADDRESS}, "kvk": r.kvk, "vat_id": r.vat_id,
            "contacts": [{**p, "has_login": bool(p.get("email")) and any(l.email.lower() == str(p["email"]).lower() for l in r.logins.all()), "full_address": ({k: (r.address or {}).get(k, "") for k in ADDRESS} if p.get("same_address", True) else p.get("address", {}))} for p in c],
            "rst_share": None if r.rst_share is None else str(r.rst_share), "share": str(share_of(r)), "default_share": str(default_share()), "notes": r.notes,
            "entity_id": getattr(entity_of(r), "pk", None), "sites": [{"id": s.pk, "name": s.name, "url": s.url} for s in r.sites.all()], "logins": [login_brief(x) for x in r.logins.all()], "created_at": r.created_at, **({"new_logins": r.new_logins} if getattr(r, "new_logins", None) else {})}


def login_brief(x):
    return {"id": x.pk, "email": x.email, "name": x.name, "function": x.function, "phone": x.phone, "mobile": x.mobile, "access": x.access, "otp": x.otp, "all_sites": x.all_sites, "site_ids": x.site_ids or [], "host": x.host, "active": x.active, "created_at": x.created_at}


def save(r, d, site_url=""):
    """Make or change a reseller. -> the reseller; r.new_logins = the logins that were made for persons with the switch "also make a login" [{email, password, sent}]. Raises ResellerError."""
    vals, err = clean(d)
    if r is None and not vals.get("name"):
        err.setdefault("name", "Vul de naam van de reseller in.")
    if err:
        raise ResellerError(err)
    if r is None:
        r = Reseller()
    for k, v in vals.items():
        setattr(r, k, v)
    if not r.active:
        r.is_default = False  # an inactive reseller is not the standard any more (the standard from the global settings is taken)
    r.save()
    r.new_logins = []
    people = people_of(r.contacts)
    for p in people:
        if not p.get("make_login"):
            continue
        email = str(p.get("email") or "").lower()
        if email and not ResellerLogin.objects.filter(reseller=r, email__iexact=email).exists():
            x, password = add_login(r, email, {"name": p.get("name"), "function": p.get("function"), "phone": p.get("phone"), "mobile": p.get("mobile"), "access": "admin", "otp": "email", "all_sites": True, "host": True}, send=False)
            try:
                mail_password(x, password, site_url)
                sent = True
            except Exception:  # noqa: BLE001 - the login exists; the password is shown on the screen then
                sent = False
            r.new_logins.append({"email": x.email, "password": password, "sent": sent})
        p["make_login"] = False  # (done, or it exists already)
    if any("make_login" in p for p in people):
        r.contacts = people
        r.save(update_fields=["contacts"])
    try:
        sync_entity(r)  # every reseller is also a company (module Bedrijven)
    except Exception:  # noqa: BLE001 - the reseller is saved; the check button makes the company later
        pass
    return r


# ── every reseller is also a company (module Bedrijven / Entiteit) ──────────
def entity_of(r):
    """The company (Entity) of this reseller: by its KVK number, else by its name. None when it does not exist."""
    from .models import Entity

    qs = Entity.objects.filter(is_own=False)
    kvk = re.sub(r"\s", "", r.kvk or "")
    if kvk:
        e = qs.filter(registration_no=kvk).first()
        if e:
            return e
    name = (r.name or "").strip()
    return (qs.filter(name__iexact=name).first() or qs.filter(legal_name__iexact=name).first()) if name else None


def sync_entity(r):
    """Make the company of this reseller when it does not exist, or bring it up to date with the reseller (what the reseller has filled in).
    The persons with a reseller login who are a user here become users of the company. -> (entity, "created" | "updated" | "same")."""
    from django.contrib.auth import get_user_model

    from .models import Entity

    e = entity_of(r)
    created = e is None
    if created:
        e = Entity(kind="bedrijf")
    a = r.address or {}
    vals = {"name": r.name, "email": r.email, "phone": r.phone, "website": r.website, "registration_no": re.sub(r"\s", "", r.kvk or ""), "vat_no": r.vat_id,
            **{k: a.get(k, "") for k in ADDRESS}}
    changed = []
    for k, v in vals.items():
        v = str(v or "").strip()[: Entity._meta.get_field(k).max_length]
        if v and getattr(e, k) != v:
            setattr(e, k, v)
            changed.append(k)
    host = urllib.parse.urlparse(r.website if "//" in (r.website or "") else f"https://{r.website}").hostname if r.website else ""
    host = (host or "").removeprefix("www.")
    if host and host not in (e.domains or []):
        e.domains = [*(e.domains or []), host]
        changed.append("domains")
    if created or changed:
        e.save()
    emails = [x.email.lower() for x in r.logins.all()] + [str(p.get("email") or "").lower() for p in people_of(r.contacts)]
    users = get_user_model().objects.filter(email__in=[m for m in emails if m])
    have = set(e.users.values_list("pk", flat=True))
    new = [u for u in users if u.pk not in have]
    if new:
        e.users.add(*new)
    return e, "created" if created else ("updated" if changed or new else "same")


def sync_entities():
    """The check button: every reseller gets its company (made when missing, brought up to date when it exists). -> {created, updated, same, items}."""
    out = {"created": 0, "updated": 0, "same": 0, "items": []}
    for r in Reseller.objects.prefetch_related("logins"):
        e, how = sync_entity(r)
        out[how] += 1
        out["items"].append({"reseller": r.pk, "name": r.name, "entity": e.pk, "result": how})
    return out


def new_password():
    from apps.accounts import passgen

    return passgen.generate()


OTP = ("", "email", "sms")  # the code check at login: none, by e-mail, by SMS (to the mobile number)


def login_fields(d):
    """-> (values, errors) of a login from a form (everything but the e-mail address and the password)."""
    out, err = {}, {}
    for k, n in (("name", 120), ("function", 100)):
        if k in d:
            out[k] = str(d[k] or "").strip()[:n]
    if "name" in d and len(out["name"].split()) < 2:
        err["name"] = "Vul de voornaam en de achternaam in."
    for k in ("phone", "mobile"):
        if k in d:
            out[k], bad = _phone(d[k])
            if bad:
                err[k] = bad
    if "access" in d:
        if d["access"] not in ACCESS:
            err["access"] = "Kies user, admin, superadmin of superadmin+."
        out["access"] = d["access"]
    if "otp" in d:
        if d["otp"] not in OTP:
            err["otp"] = "Kies de codecontrole: e-mail, sms of geen."
        out["otp"] = d["otp"]
    if "all_sites" in d:
        out["all_sites"] = bool(d["all_sites"])
    if "site_ids" in d:
        out["site_ids"] = [int(x) for x in (d["site_ids"] if isinstance(d["site_ids"], list) else []) if str(x).isdigit()][:500]
    if "host" in d:
        out["host"] = bool(d["host"])
    if out.get("otp") == "sms" and not (out.get("mobile") or d.get("mobile")):
        err["mobile"] = "Een code per sms heeft een mobiel nummer nodig."
    return out, err


def add_login(r, email, d=None, password="", send=False, site_url=""):
    """A login for the reseller: an e-mail address and a password (made when empty) plus the fields of login_fields. send: the person gets an e-mail with the password. -> (login, the password)."""
    email = str(email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ResellerError({"email": "Dit e-mailadres is ongeldig."})
    if ResellerLogin.objects.filter(reseller=r, email__iexact=email).exists():
        raise ResellerError({"email": "Dit e-mailadres heeft al een login."})
    vals, err = login_fields({"name": "", **(d or {})})  # a login always has a first name and a last name
    if err:
        raise ResellerError(err)
    password = str(password or "").strip() or new_password()
    if len(password) < 8:
        raise ResellerError({"password": "Een wachtwoord heeft minstens 8 tekens."})
    x = ResellerLogin.objects.create(reseller=r, email=email, password_hash=make_password(password), **vals)
    x.mail_sent = False
    if send:
        try:
            mail_password(x, password, site_url)
            x.mail_sent = True
        except Exception:  # noqa: BLE001 - the login exists; the password is shown on the screen then
            pass
    sync_host()
    return x, password


def change_login(x, d):
    """Change the fields of a login (not the e-mail address and the password)."""
    vals, err = login_fields({**d, **({"mobile": x.mobile} if "mobile" not in d else {})})
    if err:
        raise ResellerError(err)
    for k, v in vals.items():
        setattr(x, k, v)
    if "active" in d:
        x.active = bool(d["active"])
    x.save()
    sync_host()
    return x


def set_password(x, password="", send=False, site_url=""):
    password = str(password or "").strip() or new_password()
    if len(password) < 8:
        raise ResellerError({"password": "Een wachtwoord heeft minstens 8 tekens."})
    x.password_hash = make_password(password)
    x.save(update_fields=["password_hash"])
    sync_host()
    if send:
        mail_password(x, password, site_url)
    return password


def mail_password(x, password, site_url="", force=False):
    """The e-mail with the login and the password (the reseller should change the password after the first login)."""
    from apps.communication import sending

    where = f"\n\nInloggen: {site_url}" if site_url else ""
    body = (f"Hallo {x.name or x.email},\n\nVoor {x.reseller.name} is een login gemaakt voor easy2edit.\n\nGebruikersnaam: {x.email}\nWachtwoord: {password}{where}\n\n"
            "Wijzig je wachtwoord na de eerste keer inloggen.")
    sending.send_email(x.email, "Je easy2edit login als reseller", body, force_real=force)


def public_list(q=""):
    """Active resellers for the public page, searchable (name, city, country, information). On a website that is not the easy2edit server they come from the easy2edit server."""
    from . import global_settings, sitemanager

    q = str(q or "").strip().lower()[:80]
    if sitemanager.server_enabled():
        out = []
        for r in Reseller.objects.filter(active=True):
            b = brief(r, full=False)
            if q and q not in " ".join([r.name, b["city"], b["country"], richtext.plain(r.info), r.website]).lower():
                continue
            out.append(b)
        return out
    api = (global_settings.get().get("api_url") or "").rstrip("/")
    if not api:
        return []
    try:
        req = urllib.request.Request(f"{api}/api/easy2edit/resellers/?q={urllib.parse.quote(q)}", headers={"User-Agent": "easy2edit-site"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read(500_000).decode("utf-8", "ignore") or "{}")
        return data.get("resellers", []) if isinstance(data, dict) else []
    except Exception:  # noqa: BLE001 - the page then shows an empty list
        return []


def account_of(x, access=None):
    return {"email": x.email, "name": x.name, "function": x.function, "phone": x.phone, "mobile": x.mobile, "password_hash": x.password_hash, "access": access or x.access, "otp": x.otp}


def accounts_for(site):
    """For the website (with its key): who sells it and the logins that must exist in it. {reseller: {...}|None, accounts: [{email, name, password_hash}]}"""
    r = site.reseller
    if not r or not r.active:
        return {"reseller": None, "accounts": []}
    return {"reseller": brief(r, full=False) | {"contacts": brief(r)["contacts"]}, "accounts": [account_of(x) for x in r.logins.filter(active=True) if x.all_sites or site.pk in (x.site_ids or [])]}


def apply_accounts(data):
    """This website: make, update and remove the users of the reseller's logins (as the easy2edit server says), and note the reseller in the licence. -> (made, removed)."""
    from django.contrib.auth import get_user_model

    from apps.accounts.models import Role

    from .models import License

    User = get_user_model()
    accounts = [a for a in (data.get("accounts") or []) if EMAIL_RE.match(str(a.get("email") or ""))]
    role = Role.objects.filter(slug="admin").first()
    made = 0
    keep = set()
    for a in accounts:
        email = a["email"].lower()
        keep.add(email)
        u = User.objects.filter(username__iexact=email).first() or User.objects.filter(email__iexact=email, function=MARKER).first()
        if u and u.function != MARKER:
            continue  # a real user with this address exists: not touched
        if not u:
            u = User(username=email, email=email, function=MARKER, is_active=True, email_verified=True)
            made += 1
        u.first_name = str(a.get("name") or "")[:150]
        u.role = str(a.get("function") or "")[:255]
        phone = re.sub(r"[^\d+]", "", str(a.get("mobile") or a.get("phone") or ""))[:20]
        if phone.startswith("+"):
            u.mobile = phone
        otp = a.get("otp") if a.get("otp") in ("email", "sms") and (a.get("otp") == "email" or u.mobile) else ""
        u.otp_active, u.twofa_method = bool(otp), otp  # the code check at every login (needs the two-step verification of the website to be on)
        access = a.get("access") if a.get("access") in ACCESS else "admin"
        u.is_staff = access in ("superadmin", "superplus")  # superadmin(+): the rights of a superadmin AND the Admin role; admin: the Admin role; user: a normal user without extra rights
        if hasattr(u, "is_superadmin_plus"):
            u.is_superadmin_plus = access == "superplus"  # superadmin+: also the easy2edit modules ("Alleen superadmin+")
        if str(a.get("password_hash") or "").startswith(("pbkdf2_", "argon2", "bcrypt", "scrypt")):
            u.password = a["password_hash"]
        u.save()
        if role:
            if access in ("admin", "superadmin", "superplus"):  # a superadmin is an admin too
                u.roles.add(role)
            else:
                u.roles.remove(role)
    removed = 0
    for u in User.objects.filter(function=MARKER):
        if (u.email or "").lower() not in keep:
            u.delete()
            removed += 1
    rs = data.get("reseller")
    lic = License.objects.filter(pk=1).first()
    if rs and lic:
        lic.reseller_name, lic.reseller_email, lic.reseller_url = str(rs.get("name") or "")[:120], str((rs.get("sales") or {}).get("email") or "")[:254], str(rs.get("website") or "")[:300]
        lic.save(update_fields=["reseller_name", "reseller_email", "reseller_url"])
    return made, removed


def sync_host():
    """The easy2edit site itself (this installation, when it is the server): the logins that may log in here are made as users with the rights of the login (user, admin, superadmin, superadmin+), with the code check. Never raises."""
    from . import sitemanager

    try:
        if not sitemanager.server_enabled():
            return
        accounts = [account_of(x) for x in ResellerLogin.objects.filter(active=True, host=True, reseller__active=True)]
        apply_accounts({"accounts": accounts, "reseller": None})
    except Exception:  # noqa: BLE001
        pass


def sync():
    """This website asks the easy2edit server for its reseller and logins (only when linked to a server). Never raises. -> {ok, made, removed}."""
    from . import global_settings, sitemanager

    try:
        if sitemanager.server_enabled():
            return {"ok": True, "made": 0, "removed": 0}
        key = sitemanager._state().get("token") or ""
        api = (global_settings.get().get("api_url") or "").rstrip("/")
        if not key or not api:
            return {"ok": False, "made": 0, "removed": 0}
        req = urllib.request.Request(f"{api}/api/easy2edit/reseller/accounts/", headers={"User-Agent": "easy2edit-site", "X-Easy2edit-Key": key})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read(500_000).decode("utf-8", "ignore") or "{}")
        made, removed = apply_accounts(data)
        return {"ok": True, "made": made, "removed": removed}
    except Exception:  # noqa: BLE001
        return {"ok": False, "made": 0, "removed": 0}


def default_id():
    """The id of the standard reseller, without making one: the marked one, else the one named in the global settings. None when there is none."""
    from . import global_settings

    marked = Reseller.objects.filter(is_default=True, active=True).first()
    if marked:
        return marked.pk
    try:
        d = global_settings.reseller()
        name = (d["company"] or d["contact"]).strip()
    except Exception:  # noqa: BLE001
        return None
    r = Reseller.objects.filter(name__iexact=name, active=True).first() if name else None
    return r.pk if r else None


def make_default(r):
    """Mark this reseller as the standard reseller (the only one): it is taken whenever no reseller is chosen."""
    if not r.active:
        raise ResellerError({"active": "Een reseller die niet actief is kan niet de standaard zijn."})
    Reseller.objects.exclude(pk=r.pk).filter(is_default=True).update(is_default=False)
    if not r.is_default:
        r.is_default = True
        r.save(update_fields=["is_default"])
    return r


def default_reseller():
    """The standard reseller (Standaard en globale instellingen -> Standaard reseller) as a record on this easy2edit server: found by its company name, made from the settings when it is not there yet.
    A new website on the server gets it as its reseller. None when no company is filled in. Never raises."""
    from . import global_settings

    try:
        marked = Reseller.objects.filter(is_default=True, active=True).first()  # the reseller marked as the standard in Reseller management
        if marked:
            return marked
        d = global_settings.reseller()
        name = (d["company"] or d["contact"]).strip()
        if not name:
            return None
        r = Reseller.objects.filter(name__iexact=name).first()
        if r:
            return r if r.active else None
        first, last = split_name(d["contact"])
        person = {"id": secrets.token_hex(4), "role": "sales", "first_name": first, "last_name": last, "function": "", "email": d["email"], "phone": d["phone"], "mobile": d["mobile"]}
        vals, err = clean({"name": name, "website": d["website"], "email": d["email"], "phone": d["phone"],
                           "address": {"street": d["street"], "house_number": d["house_number"], "postal_code": d["postal_code"], "city": d["city"], "country": d["country"]},
                           "contacts": [person] if first and last else []})
        vals = {k: v for k, v in vals.items() if k not in err}  # (a detail that does not pass the check is left out: the reseller is still made)
        vals["name"] = name[:150]
        return Reseller.objects.create(**vals)
    except Exception:  # noqa: BLE001
        return None


# ── deleting a reseller ─────────────────────────────────────────────────────
def links(r):
    """What hangs on this reseller (asked before it is deleted): orders of the easy2edit creator, websites, invoices, logins; and the resellers its data can move to."""
    from .models import Invoice

    orders = list(r.install_orders.all())
    return {"orders": len(orders), "orders_open": sum(1 for o in orders if o.status == "open"), "sites": r.sites.count(), "invoices": Invoice.objects.filter(reseller=r).count(),
            "logins": r.logins.count(), "people": sum(1 for o in orders if o.person_id), "targets": [{"id": x.pk, "name": x.name} for x in Reseller.objects.exclude(pk=r.pk).filter(active=True).order_by("name")]}


def delete(r, move_to=None, people=False):
    """Delete a reseller. move_to (a reseller): its orders, websites and invoices go to that one. Without move_to the orders are removed
    (people=True: also the company and the contact person of each order, when nothing else uses them; else the person is made inactive) and the websites have no reseller.
    Its logins always go. -> {moved: {orders, sites, invoices}, removed_orders, persons: {deleted, inactive, kept}, entities: {deleted, kept}}."""
    from django.db import transaction

    from . import creator
    from .models import Invoice

    out = {"moved": {"orders": 0, "sites": 0, "invoices": 0}, "removed_orders": 0, "persons": {"deleted": 0, "inactive": 0, "kept": 0}, "entities": {"deleted": 0, "kept": 0}}
    if move_to is not None and move_to.pk == r.pk:
        raise ResellerError({"move_to": "Kies een andere reseller."})
    with transaction.atomic():
        if move_to is not None:
            if r.is_default and move_to.active:  # the standard reseller goes: the one that takes over its work becomes the standard
                make_default(move_to)
            out["moved"] = {"orders": r.install_orders.update(reseller=move_to), "sites": r.sites.update(reseller=move_to), "invoices": Invoice.objects.filter(reseller=r).update(reseller=move_to)}
        else:
            for o in list(r.install_orders.all()):
                res = creator.remove(o, people=people)
                out["removed_orders"] += 1
                if res["person"]:
                    out["persons"][res["person"]] += 1
                if res["entity"]:
                    out["entities"][res["entity"]] += 1
        r.delete()
    return out
