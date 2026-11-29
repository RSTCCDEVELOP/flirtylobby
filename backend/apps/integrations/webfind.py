# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Find the data of a company from what is typed in the search field of the entity screen, without a key:
  - an e-mail address (name@company.nl)  -> the website of that domain is read
  - a website (company.nl, https://...)  -> the website is read
  - a phone number                        -> nobody gives a free lookup on a phone number (the KVK has none either); `classify` says "phone" and the screen tells that
The website is read like a person would: the home page and a few pages like contact, about and the terms, where the name, e-mail, phone, VAT number and the KVK number usually are
(structured data of the page first, then the texts). Only public web addresses are fetched (never the own network), at most 5 pages of 1.5 MB, 8 seconds each.
`scan(url)` -> {"fields": {company_name, legal_name, phone, email, website, vat_no, registration_no, street, house_number, postal_code, city, country}, "pages": n}. Raises ValueError (readable)."""
import html as _html
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 8
MAX_BYTES = 1_500_000
MAX_PAGES = 5
UA = "Mozilla/5.0 (compatible; easy2edit-companyfinder/1.0)"
FREE_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "hotmail.nl", "live.nl", "live.com", "yahoo.com", "yahoo.nl", "icloud.com", "me.com", "msn.com", "ziggo.nl", "kpnmail.nl", "planet.nl", "xs4all.nl", "proton.me", "protonmail.com", "gmx.com"}
EMAIL_RE = re.compile(r"^[^@\s]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)$")
SITE_RE = re.compile(r"^(?:https?://)?((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})(?::\d+)?(?:/\S*)?$")
KVK_RE = re.compile(r"(?i)(?:kvk|k\.v\.k\.|kamer van koophandel|chamber of commerce|handelsregister)[^0-9]{0,40}(\d{8})(?!\d)")
VAT_RE = re.compile(r"\bNL\s?(\d{9})\s?B\s?(\d{2})\b", re.I)
PHONE_RE = re.compile(r"(?<![\d])(?:\+31|0031|\(?0\)?)[\s\-.]?\(?\d{1,3}\)?(?:[\s\-.]?\d){6,8}(?!\d)")
MAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
POSTCODE_RE = re.compile(r"^\s*(\d{4})\s*([A-Za-z]{2})\s*$")
LINK_WORDS = ("contact", "over-ons", "over", "about", "impressum", "colofon", "algemene-voorwaarden", "voorwaarden", "privacy", "disclaimer", "bedrijf")


def classify(q):
    """What kind of text is this: ("email", domain) | ("site", host) | ("phone", digits) | ("name", text)."""
    q = str(q or "").strip()
    m = EMAIL_RE.match(q)
    if m:
        return "email", m.group(1).lower()
    if " " not in q and not POSTCODE_RE.match(q) and "." in q:
        m = SITE_RE.match(q)
        if m:
            return "site", m.group(1).lower()
    digits = re.sub(r"\D", "", q)
    if re.fullmatch(r"[+()\d\s\-./]{9,22}", q) and 9 <= len(digits) <= 14 and not re.fullmatch(r"\d{8}", digits):
        return "phone", digits
    return "name", q


def _public(host):
    """True when every address of this host is a public one (no own network, no localhost)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    return bool(infos) and all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


class _Guard(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlparse(newurl)
        if u.scheme not in ("http", "https") or not u.hostname or not _public(u.hostname):
            raise urllib.error.URLError("redirect to a address that is not allowed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    """One page as text (None when it fails or is not a web page). Only public addresses."""
    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname or not _public(u.hostname):
        return None
    try:
        op = urllib.request.build_opener(_Guard)
        with op.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "nl,en;q=0.8"}), timeout=TIMEOUT) as res:
            if "html" not in str(res.headers.get("Content-Type") or "text/html").lower():
                return None
            raw = res.read(MAX_BYTES)
            charset = res.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, "ignore")
    except Exception:  # noqa: BLE001
        return None


def _links(page, base):
    out = []
    for m in re.finditer(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\']', page):
        h = m.group(1).strip()
        full = urllib.parse.urljoin(base, h)
        p = urllib.parse.urlparse(full)
        if p.hostname == urllib.parse.urlparse(base).hostname and any(w in p.path.lower() for w in LINK_WORDS) and full not in out:
            out.append(full)
    return out


def norm_phone(raw):
    """A Dutch number in the form of the entity: +31 6 12345678 (mobile) or +31 30 1234567; a foreign number keeps its + and digits. "" when it is no phone number."""
    raw = str(raw or "").strip()
    d = re.sub(r"\D", "", raw)
    if raw.startswith("+") and not d.startswith("31"):
        return ("+" + d) if 8 <= len(d) <= 15 else ""
    if d.startswith("0031"):
        d = d[4:]
    elif d.startswith("31") and raw.startswith("+"):
        d = d[2:]
    elif d.startswith("0"):
        d = d[1:]
    else:
        return ""
    d = d[1:] if d.startswith("0") else d  # (+31 (0)6 ...)
    if len(d) != 9:
        return ""
    return f"+31 {d[0]} {d[1:]}" if d[0] == "6" else f"+31 {d[:2]} {d[2:]}"


def _json_ld(page):
    found = []
    for m in re.finditer(r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', page):
        try:
            data = json.loads(_html.unescape(m.group(1)).strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                if "@graph" in x:
                    stack.extend(x["@graph"] if isinstance(x["@graph"], list) else [x["@graph"]])
                t = x.get("@type")
                t = " ".join(t) if isinstance(t, list) else str(t or "")
                if re.search(r"Organization|LocalBusiness|Corporation|Store|Service|Company", t):
                    found.append(x)
    return found


def extract(pages, base_url):
    """The company data out of the texts of some pages of one website (see the module text)."""
    f = {}
    host = (urllib.parse.urlparse(base_url).hostname or "").removeprefix("www.")
    for pg in pages:
        for o in _json_ld(pg):
            addr = o.get("address") if isinstance(o.get("address"), dict) else {}
            street = str(addr.get("streetAddress") or "").strip()
            mm = re.match(r"^(.*?)[\s,]+(\d+\s?[A-Za-z]?(?:[-/ ]\d+)?)$", street)
            for k, v in {"company_name": o.get("name"), "legal_name": o.get("legalName"), "phone": o.get("telephone"), "email": o.get("email"), "vat_no": o.get("vatID"),
                         "registration_no": re.sub(r"\D", "", str(o.get("taxID") or o.get("iso6523Code") or ""))[-8:] if re.search(r"\d{8}", str(o.get("taxID") or "")) else "",
                         "street": mm.group(1) if mm else street, "house_number": mm.group(2) if mm else "", "postal_code": addr.get("postalCode"), "city": addr.get("addressLocality"),
                         "country": addr.get("addressCountry") if isinstance(addr.get("addressCountry"), str) else ""}.items():
                v = str(v or "").strip()
                if v and k not in f:
                    f[k] = v
    text = "\n".join(re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", p) for p in pages)
    plain = _html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))
    if "registration_no" not in f:
        m = KVK_RE.search(plain)
        if m:
            f["registration_no"] = m.group(1)
    if "vat_no" not in f:
        m = VAT_RE.search(plain)
        if m:
            f["vat_no"] = f"NL{m.group(1)}B{m.group(2)}"
    if "phone" not in f:
        tel = re.search(r'(?i)href=["\']tel:([^"\']+)', text)
        m = tel.group(1) if tel else (PHONE_RE.search(plain).group(0) if PHONE_RE.search(plain) else "")
        if m:
            f["phone"] = urllib.parse.unquote(m).strip()
    if "phone" in f:
        f["phone"] = norm_phone(f["phone"])
    if "email" not in f:
        mails = [x.group(0) for x in MAIL_RE.finditer(_html.unescape(text)) if not re.search(r"\.(png|jpe?g|gif|svg|webp)$", x.group(0), re.I)]
        mails.sort(key=lambda a: (not a.lower().endswith("@" + host), len(a)))
        if mails:
            f["email"] = mails[0]
    if "company_name" not in f:
        m = re.search(r'(?is)<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']+)', text) or re.search(r"(?is)<title[^>]*>(.*?)</title>", text)
        if m:
            f["company_name"] = re.split(r"\s[|–—-]\s", _html.unescape(m.group(1)).strip())[0].strip()[:120]
    f["website"] = f"{urllib.parse.urlparse(base_url).scheme}://{urllib.parse.urlparse(base_url).hostname}"
    return {k: v[:200] for k, v in f.items() if v}


SOCIAL = {"linkedin": r"linkedin\.com/(?:company|in|school)/", "facebook": r"facebook\.com/(?!sharer|share|tr\?|plugins)", "instagram": r"instagram\.com/(?!p/)", "x": r"(?:twitter|x)\.com/(?!share|intent)",
          "youtube": r"youtube\.com/(?:@|c/|channel/|user/)", "tiktok": r"tiktok\.com/@"}


def _meta(page, *names):
    for n in names:
        m = (re.search(r'(?is)<meta[^>]+(?:name|property)=["\']%s["\'][^>]+content=["\']([^"\']*)' % re.escape(n), page)
             or re.search(r'(?is)<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:name|property)=["\']%s["\']' % re.escape(n), page))
        if m and m.group(1).strip():
            return _html.unescape(m.group(1)).strip()
    return ""


def content(pages, base_url):
    """What a visitor sees of the company on its website: title, description, picture, links to social media and the first paragraphs of the about page."""
    home = pages[0] if pages else ""
    out = {"url": base_url, "title": "", "description": "", "image": "", "social": {}, "about": ""}
    t = _meta(home, "og:title") or (re.search(r"(?is)<title[^>]*>(.*?)</title>", home) or [None, ""])[1]
    out["title"] = re.sub(r"\s+", " ", _html.unescape(t)).strip()[:160]
    out["description"] = _meta(home, "description", "og:description")[:500]
    img = _meta(home, "og:image", "twitter:image")
    if img:
        out["image"] = urllib.parse.urljoin(base_url, img)[:300]
    for pg in pages:
        for h in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\']+)', pg):
            for k, rx in SOCIAL.items():
                if k not in out["social"] and re.search(rx, h, re.I) and h.startswith("http"):
                    out["social"][k] = h.split("?")[0][:200]
    best = ""
    for pg in pages:
        paras = [re.sub(r"\s+", " ", _html.unescape(re.sub(r"(?s)<[^>]+>", " ", x))).strip() for x in re.findall(r"(?is)<p[^>]*>(.*?)</p>", re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", pg))]
        paras = [x for x in paras if len(x) >= 60]
        if paras:
            best = " ".join(paras[:3])
            break
    out["about"] = best[:1500]
    return {k: v for k, v in out.items() if v}


def scan(url):
    """Read a website and give back the company data in it. Raises ValueError when the address cannot be read."""
    if not re.match(r"^https?://", url):
        url = "https://" + url
    first = fetch(url) or (fetch(url.replace("https://", "http://", 1)) if url.startswith("https://") else None)
    if first is None:
        raise ValueError("Deze website kan niet worden gelezen (niet bereikbaar, of geen openbaar adres).")
    pages, seen = [first], {url}
    for link in _links(first, url):
        if len(pages) >= MAX_PAGES:
            break
        if link in seen:
            continue
        seen.add(link)
        pg = fetch(link)
        if pg:
            pages.append(pg)
    return {"fields": extract(pages, url), "content": content(pages, url), "pages": len(pages)}


# ── find the website of a company that only has KVK data ──
LEGAL_WORDS = re.compile(r"\b(b\.?\s?v\.?|n\.?\s?v\.?|v\.?o\.?f\.?|c\.?v\.?|holding|beheer|stichting|vereniging|cooperatie|coöperatie|maatschap|eenmanszaak|international|group)\b", re.I)
NOMINATIM = "https://nominatim.openstreetmap.org/search"


def _slug(name):
    n = LEGAL_WORDS.sub(" ", str(name or "").lower().replace("&", " en "))
    n = re.sub(r"[^a-z0-9 ]+", "", __import__("unicodedata").normalize("NFKD", n).encode("ascii", "ignore").decode())
    return n.split()


def candidates(names):
    """Web addresses that a company is likely to have, from its names: rst coaching -> rstcoaching.nl, rst-coaching.nl, rstcoaching.com ..."""
    out = []
    for nm in names[:4]:
        w = _slug(nm)
        if not w:
            continue
        for base in ("".join(w), "-".join(w)) if len(w) > 1 else ("".join(w),):
            if 3 <= len(base) <= 40:
                for tld in (".nl", ".com", ".net", ".eu", ".org"):
                    if base + tld not in out:
                        out.append(base + tld)
    return out[:14]


def osm_site(name, city):
    """The website, phone and e-mail that OpenStreetMap has for a business (when it is on the map): (website, {phone, email})."""
    q = " ".join(x for x in (name, city) if x)
    try:
        req = urllib.request.Request(NOMINATIM + "?" + urllib.parse.urlencode({"q": q, "format": "jsonv2", "extratags": 1, "limit": 3, "countrycodes": "nl", "accept-language": "nl"}),
                                     headers={"User-Agent": "easy2edit/1.0 (company finder)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:  # noqa: S310
            rows = json.loads(res.read(500_000).decode("utf-8", "ignore") or "[]")
    except Exception:  # noqa: BLE001
        return "", {}
    for r in rows:
        t = r.get("extratags") or {}
        site = t.get("website") or t.get("contact:website") or t.get("url") or ""
        if site:
            return site, {"phone": norm_phone(t.get("phone") or t.get("contact:phone") or ""), "email": t.get("email") or t.get("contact:email") or ""}
    return "", {}


def verify(page, kvk="", names=(), postal="", city=""):
    """Does this page belong to this company? -> the reasons that say so ([] = it does not): the KVK number is on it, the postcode is on it together with the name, or the name is in the title and the city is on it."""
    plain = re.sub(r"\s+", " ", _html.unescape(re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", page))).lower()
    title = ((re.search(r"(?is)<title[^>]*>(.*?)</title>", page) or [None, ""])[1] or "").lower()
    why = []
    if kvk and re.search(r"(?<!\d)" + re.escape(kvk) + r"(?!\d)", plain):
        why.append("kvk")
    words = {w for nm in names for w in _slug(nm) if len(w) >= 3}
    name_ok = bool(words) and any(all(w in (title + " " + plain[:3000]) for w in _slug(nm)) for nm in names if _slug(nm))
    if postal and postal.replace(" ", "").lower() in plain.replace(" ", ""):
        why.append("postcode")
        if name_ok:
            why.append("naam")
    elif name_ok and city and city.lower() in plain and any(w in title for w in words):
        why.append("naam")
        why.append("plaats")
    return why if ("kvk" in why or ("postcode" in why and "naam" in why) or ("naam" in why and "plaats" in why)) else []


def discover(kvk="", names=(), postal="", city="", website=""):
    """The website of a company and what it says: first the address that is given, then the one OpenStreetMap has, then likely addresses from the names. A page counts only when it
    names this company (see `verify`). -> {"found": bool, "source", "website", "why", "fields", "content", "tried"}."""
    from concurrent.futures import ThreadPoolExecutor

    names = [n for n in names if n]
    tried, osm = [], {}
    cands = []
    if website:
        cands.append(("opgegeven", website if re.match(r"^https?://", website) else "https://" + website))
    else:
        site, osm = osm_site(names[0] if names else "", city)
        if site:
            cands.append(("OpenStreetMap", site if re.match(r"^https?://", site) else "https://" + site))
        cands += [("geraden", "https://" + c) for c in candidates(names)]

    def home(c):
        return c, fetch(c[1])

    with ThreadPoolExecutor(max_workers=8) as ex:
        pages = list(ex.map(home, cands))
    for (source, url), pg in pages:
        tried.append(url)
        if not pg:
            continue
        why = ["opgegeven"] if source == "opgegeven" else verify(pg, kvk, names, postal, city)
        if why:
            r = scan(url)
            f = r["fields"]
            for k in ("phone", "email"):
                if osm.get(k) and k not in f:
                    f[k] = osm[k]
            return {"found": True, "source": source, "website": f.get("website") or url, "why": why, "fields": f, "content": r["content"], "tried": tried}
    return {"found": False, "source": "", "website": "", "why": [], "fields": {}, "content": {}, "tried": tried}
