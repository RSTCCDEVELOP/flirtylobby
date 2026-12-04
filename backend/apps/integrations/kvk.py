# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""KVK (Dutch Chamber of Commerce) Handelsregister: find a Dutch company by name, KVK number or postcode and take over its data.
The link is made in Admin -> API keys (provider "kvk": key + environment). Search (Zoeken) costs nothing per request; the basic profile (Basisprofiel) costs a few cents per request,
so a profile is only fetched when somebody has chosen a company. The key never leaves this server.
`search(q)` -> [{kvk, naam, straat, postcode, plaats, type}], `profile(kvk)` -> {fields: licence/entity field names}. Both raise ValueError with a readable message."""
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 10
BASES = {"production": "https://api.kvk.nl/api", "test": "https://api.kvk.nl/test/api"}
logger = logging.getLogger(__name__)
TEST_KEY = "l7xx1f2691f2520d487b902f4e0b57a0b197"  # the public key of the KVK test environment (made-up companies); see developers.kvk.nl
POSTCODE_RE = re.compile(r"^\s*(\d{4})\s*([A-Za-z]{2})\s*$")


def settings():
    """{api_key, omgeving} of the link that is switched on, or None."""
    from .models import Integration

    obj = Integration.objects.filter(provider="kvk", enabled=True).order_by("id").first()
    if not obj:
        return None
    c = obj.config or {}
    key = (c.get("api_key") or "").strip()
    env = "test" if (c.get("omgeving") or "production") == "test" else "production"
    if env == "test" and not key:
        key = TEST_KEY
    return {"api_key": key, "omgeving": env} if key else None


def ready():
    """settings(), and when the key is still missing: ask the easy2edit server for it first (at most once a minute). The KVK link goes with every installation (it is made at the
    start, before anybody logs in), but its key only comes once the website is approved; this way the lookup in the wizard works at once, not only after the next start."""
    cfg = settings()
    if cfg:
        return cfg
    from django.core.cache import cache

    if cache.add("kvk:fetch-key", 1, 60):
        try:
            from . import default_links

            default_links.apply()
        except Exception:  # noqa: BLE001 - the lookup then simply says that the link is not set
            logger.warning("KVK: the key could not be fetched from the easy2edit server", exc_info=True)
        cfg = settings()
    return cfg


def state():
    """Why the lookup works or not, for the message on the screen: "ok", "off" (no KVK link switched on) or "nokey" (the link is on, but it has no key yet: on a new installation
    the key comes from the easy2edit server once the website is approved and that server has the key)."""
    from .models import Integration

    if ready():
        return "ok"
    return "nokey" if Integration.objects.filter(provider="kvk", enabled=True).exists() else "off"


def _get(path, params, cfg=None):
    """One call to the KVK API -> parsed JSON. Raises ValueError (Dutch message)."""
    cfg = cfg or settings()
    if not cfg:
        raise ValueError("De koppeling met de KVK is niet ingesteld (Admin → API keys).")
    url = f"{BASES[cfg['omgeving']]}{path}" + ("?" + urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "", [])}, doseq=True) if params else "")
    req = urllib.request.Request(url, headers={"apikey": cfg["api_key"], "Accept": "application/json", "User-Agent": "easy2edit"})
    try:
        from . import apicost

        if "/basisprofielen" in path:  # (searching is free, the basic profile costs a few cents: only that is counted)
            apicost.track("kvk", "GET")
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            return json.loads(res.read(2_000_000).decode("utf-8", "ignore") or "{}")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise ValueError("De KVK weigert de sleutel: controleer de API-sleutel en de omgeving.") from e
        if e.code == 404:
            raise LookupError("Niet gevonden bij de KVK.") from e
        if e.code == 429:
            raise ValueError("De KVK krijgt te veel aanvragen. Probeer het zo opnieuw.") from e
        raise ValueError(f"De KVK geeft een foutmelding (HTTP {e.code}).") from e
    except Exception as e:  # noqa: BLE001
        raise ValueError("De KVK is niet bereikbaar.") from e


def _addr(a):
    """The street, number, postcode and city out of the address block of the KVK (domestic address, or foreign)."""
    a = a or {}
    b = a.get("binnenlandsAdres") or a.get("buitenlandsAdres") or a
    street = str(b.get("straatnaam") or b.get("straatHuisnummer") or "").strip()
    nr = (str(b.get("huisnummer") or "") + str(b.get("huisletter") or "")).strip()
    toev = str(b.get("huisnummerToevoeging") or "").strip()
    return {"street": street, "house_number": (nr + (" " + toev if toev else "")).strip(), "postal_code": str(b.get("postcode") or "").strip(), "city": str(b.get("plaats") or "").strip(),
            "country": str(b.get("land") or "").strip()}


def search(q, limit=10, cfg=None, plaats=""):
    """Companies that match a name, a KVK number (8 digits) or a postcode (1234AB). Only the main establishments, one line per company."""
    q = re.sub(r"\s+", " ", str(q or "")).strip()[:80]
    if "," in q:  # one search field: "RST, Maarssen" = the name RST in the place Maarssen
        q, _, rest = q.partition(",")
        plaats = plaats or rest
        q = q.strip()
    if len(re.sub(r"\s", "", q)) < 3:
        return []
    types = ["hoofdvestiging", "rechtspersoon"]  # one line per company: the main establishment, or the legal person when there is no establishment
    m = re.match(r"^(\d{4})\s*([A-Za-z]{2})(?:\s+(\d{1,5})\s*([A-Za-z]?))?$", q)
    if re.fullmatch(r"\d{8}", q):
        params = {"kvkNummer": q}
    elif m:
        if not m.group(3):
            raise ValueError("Geef bij een postcode ook het huisnummer (bijvoorbeeld 1234AB 12), zo vraagt de KVK het.")
        params = {"postcode": m.group(1) + m.group(2).upper(), "huisnummer": m.group(3), "huisletter": (m.group(4) or "").upper(), "type": types}
    else:
        params = {"naam": q, "type": types}
    plaats = re.sub(r"\s+", " ", str(plaats or "")).strip()[:60]
    if plaats and "naam" in params:
        params["plaats"] = plaats  # a name in a place (the KVK only takes a place together with a name)
    params["resultatenPerPagina"] = str(max(1, min(int(limit) * 2, 20)))  # (a company can come twice: as establishment and as legal person)
    cfg = cfg or settings()
    try:
        d = _get("/v2/zoeken", params, cfg)
    except LookupError:
        d = {}
    results = d.get("resultaten") or []
    words = [w for w in re.split(r"\s+", params.get("naam", "")) if w]
    if not results and len(words) > 1:  # the KVK matches whole words: "RST Coach" finds nothing. Ask with the first word and keep the names that contain every typed part
        try:
            d2 = _get("/v2/zoeken", {**params, "naam": words[0], "resultatenPerPagina": "20"}, cfg)
        except LookupError:
            d2 = {}
        low = [w.lower() for w in words]
        results = [r for r in d2.get("resultaten") or [] if all(w in str(r.get("naam") or "").lower() for w in low)]
    out, seen = [], set()
    for r in results:
        kvk = str(r.get("kvkNummer") or "").strip()
        if not kvk or kvk in seen:
            continue
        seen.add(kvk)
        a = _addr(r.get("adres"))
        out.append({"kvk": kvk, "naam": str(r.get("naam") or "")[:160], "straat": a["street"], "postcode": a["postal_code"], "plaats": a["city"], "type": str(r.get("type") or "")})
    return out[:limit]


def profile(kvk, cfg=None):
    """The data of one company (Basisprofiel) in the field names of the licence form / entity. Costs a few cents: only for a chosen company."""
    kvk = re.sub(r"\D", "", str(kvk or ""))
    if len(kvk) != 8:
        raise ValueError("Een KVK-nummer heeft 8 cijfers.")
    try:
        d = _get(f"/v1/basisprofielen/{kvk}", {"geoData": "False"}, cfg)
    except LookupError as e:
        raise ValueError("Dit KVK-nummer is niet gevonden.") from e
    emb = d.get("_embedded") or d.get("embedded") or {}
    main = emb.get("hoofdvestiging") or {}
    owner = emb.get("eigenaar") or {}
    adres = None
    for block in (main, owner):  # the visiting address of the main establishment; a foundation without establishment has it at the owner
        for kind in ("bezoekadres", None):
            for x in block.get("adressen") or []:
                if (kind is None and x.get("postbusnummer") is None) or x.get("type") == kind:
                    adres = x
                    break
            if adres:
                break
        if adres:
            break
    adres = adres or {}
    a = _addr(adres)
    names = [str(h.get("naam") or "").strip() for h in (d.get("handelsnamen") or main.get("handelsnamen") or []) if h.get("naam")]
    fields = {"company_name": str(d.get("naam") or (names[0] if names else "")).strip(), "legal_name": str(d.get("naam") or "").strip(), "registration_no": kvk,
              "street": a["street"], "house_number": a["house_number"], "postal_code": a["postal_code"], "city": a["city"], "country": a["country"] or "Nederland",
              "website": str(((main.get("websites") or owner.get("websites") or [""])[0]) or "").strip(), "legal_form": str(owner.get("rechtsvorm") or owner.get("uitgebreideRechtsvorm") or "").strip(), "trade_names": names[:10],
              "rsin": str(owner.get("rsin") or "").strip(), "establishment_no": str(main.get("vestigingsnummer") or "").strip(), "registered_on": _date(d.get("formeleRegistratiedatum") or main.get("formeleRegistratiedatum")),
              "employees": d.get("totaalWerkzamePersonen") if d.get("totaalWerkzamePersonen") is not None else main.get("totaalWerkzamePersonen"),
              "activities": [{"code": str(x.get("sbiCode") or "")[:10], "description": str(x.get("sbiOmschrijving") or "")[:200], "main": str(x.get("indHoofdactiviteit") or "").lower() == "ja"}
                             for x in (d.get("sbiActiviteiten") or main.get("sbiActiviteiten") or []) if x.get("sbiCode") or x.get("sbiOmschrijving")][:10]}
    out = {"fields": {k: v for k, v in fields.items() if v not in ("", None, [])}, "persons": persons(d, main, owner)}
    kind = kind_of(fields["legal_form"])
    if kind:
        out["kind"] = kind
    return out


def _date(v):
    """20180702 -> 2018-07-02 (the KVK writes dates as yyyymmdd); "" when it is not a date."""
    v = str(v or "").strip()
    return f"{v[:4]}-{v[4:6]}-{v[6:8]}" if re.fullmatch(r"\d{8}", v) else ""


def kind_of(legal_form):
    """The kind of entity that fits a legal form of the KVK (association, other organisations, companies); "" when unknown."""
    f = str(legal_form or "").lower()
    if not f:
        return ""
    if "vereniging" in f:
        return "vereniging"
    if any(w in f for w in ("stichting", "kerk", "kerspel", "genootschap", "overheid", "publiekrechtelijk")):
        return "organisatie"
    return "bedrijf"


def persons(*blocks):
    """The people that the KVK names in the profile (owner or officers), when it does: [{first_name, last_name, role}]. The open Basisprofiel normally has none (privacy); this stays empty then."""
    out, seen = [], set()

    def add(x, role=""):
        if not isinstance(x, dict):
            return
        last = str(x.get("geslachtsnaam") or "").strip()
        first = str(x.get("voornamen") or x.get("voornaam") or "").strip().split(" ")[0] if (x.get("voornamen") or x.get("voornaam")) else ""
        full = str(x.get("volledigeNaam") or "").strip()
        if not (last or full):
            return
        if not last and full:
            parts = full.split(" ")
            first, last = parts[0], " ".join(parts[1:]) or parts[0]
        key = (first.lower(), last.lower())
        if key in seen:
            return
        seen.add(key)
        out.append({"first_name": first[:60], "last_name": last[:60], "role": str(role or x.get("functie") or x.get("rol") or "")[:80]})

    for b in blocks:
        if not isinstance(b, dict):
            continue
        for k in ("functionarissen", "bestuurders", "contactpersonen"):
            for x in b.get(k) or []:
                add(x)
        if b.get("geslachtsnaam") or b.get("volledigeNaam"):
            add(b, "Eigenaar")
    return out[:10]
