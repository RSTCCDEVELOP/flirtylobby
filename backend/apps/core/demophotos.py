# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The demo data of a design (the wizard of "Alles aanmaken"): which standard installation fits the design, what its demo data makes, and the pictures of the demo data (the drawn example
pictures of the media, the articles of the shop and the demo users) replaced by free photos of the web (Pexels or Unsplash, the free sources of the creator; each needs its key in Admin -> API keys).

  overview(job)                -> {installation, suggested, installations, parts, kinds, source}
  replace(job, kind, user)     -> {kind, done, left, errors}   one batch per call (the screen asks again until `left` is 0), so a long run never hangs one request

A picture that was replaced keeps its place: the row of the media library gets the new file (the articles, views and banners that use it follow), the drawn file is removed. The pictures are free to use
(the licence of Pexels and Unsplash); the source and the title are kept in the tags of the picture."""
import io
import logging
import re
from datetime import date
from itertools import cycle

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils.text import get_valid_filename

logger = logging.getLogger(__name__)

KINDS = {  # kind -> (label, what it replaces)
    "products": ("Artikelen (webshop)", "De getekende productplaatjes van de demo-artikelen."),
    "media": ("Mediabibliotheek en banners", "De getekende voorbeeldplaatjes en banners van de demo-gegevens."),
    "users": ("Gebruikers", "De getekende profielfoto's van de demo-gebruikers."),
}
SOURCES = {"products": ("shop-demo",), "media": ("media-demo",)}  # the `source` of the media items that each kind replaces
BATCH = 10  # pictures per call
PORTRAITS = ["portrait woman smiling", "portrait man smiling", "portrait young woman", "portrait older man", "portrait woman professional", "portrait man casual"]
THEME_WORD = {"webshop": "product photography", "bedrijfswebsite": "business team office", "standaard-website": "modern workspace", "zakelijk-netwerk": "business meeting",
              "intranet": "colleagues office", "datingplatform": "couple portrait"}  # a fallback search word when the name of a picture finds nothing


def _free_source(job):
    from . import sitecreator

    src = sitecreator.photo_source(job)
    return src if src in sitecreator.FREE_SOURCES else ""


def suggest_installation(brief):
    """(key, why): the standard installation that fits the design best: the choice of the customer, else what the kind of website says, else what the chosen functions say."""
    from . import sitecreator

    b = brief or {}
    key = sitecreator.install_key(b.get("installation"))
    if key:
        return key, "gekozen in de vragen"
    key = sitecreator.install_key(sitecreator.KIND_INSTALL.get(str(b.get("kind") or ""), ""))
    if key:
        return key, "past bij het soort website"
    extras = " ".join(str(x) for x in (b.get("extras") or [])).lower()
    for rx, k in ((r"shop|winkel", "webshop"), (r"communit|gemeenschap", "zakelijk-netwerk")):
        if re.search(rx, extras) and sitecreator.install_key(k):
            return k, "past bij de gekozen functies"
    return sitecreator.install_key("bedrijfswebsite") or sitecreator.install_key("standaard-website") or "", "een gewone website zonder extra's"


def overview(job):
    """What the wizard shows: the installation (chosen or suggested), its demo data and the pictures that can be replaced."""
    from . import demo, presets, sitecreator

    b = job.brief or {}
    chosen = sitecreator.install_key(b.get("installation"))
    sugg_key, why = suggest_installation(b)
    key = chosen or sugg_key
    parts = []
    for part in demo.parts_for(key) if key else []:
        parts.append({"part": part, "exists": bool(demo.present(part))})
    if key:  # the plugins of the installation that are not installed yet are part of it too (they are installed when it is carried out)
        have = {x["part"] for x in parts}
        parts += [{"part": f"plugin:{n}", "exists": False} for n in presets.plugins_for(presets.get(key)) if f"plugin:{n}" not in have]
    names = {c["key"]: c["name"] for c in sitecreator.install_choices()}
    will = {"products": "plugin:webshop" in [p["part"] for p in parts], "media": "media" in [p["part"] for p in parts], "users": "users" in [p["part"] for p in parts]}
    kinds = []
    for k, (label, what) in KINDS.items():
        now = _count(k)
        kinds.append({"kind": k, "label": label, "what": what, "count": now, "will_exist": will[k] or now > 0, "left": _left(k)})
    src = _free_source(job)
    return {"installation": {"key": chosen, "name": names.get(chosen, ""), "chosen": bool(chosen)},
            "suggested": {"key": sugg_key, "name": names.get(sugg_key, ""), "why": why},
            "installations": sitecreator.install_choices(), "active": presets.active() or "", "parts": parts, "kinds": kinds,
            "source": src, "source_name": sitecreator.FREE_SOURCES.get(src, ""), "ready": bool(src),
            "hint": "" if src else "Koppel Pexels of Unsplash bij Admin → API keys (een gratis sleutel) om vrije foto's te kunnen zoeken."}


def _items(kind):
    from apps.medialib.models import MediaItem

    return MediaItem.objects.filter(source__in=SOURCES[kind], kind="image").order_by("id")


def _free_name(name):
    return str(name or "").rsplit("/", 1)[-1].lower().startswith(("pexels-", "unsplash-"))


def _users():
    from . import demo

    return demo._users_qs().order_by("id")


def _count(kind):
    return _users().count() if kind == "users" else _items(kind).count()


def _left(kind):
    """How many pictures of this kind are still the drawn ones."""
    if kind == "users":
        return sum(1 for u in _users() if not _free_name(getattr(u.image, "name", "")))
    return sum(1 for i in _items(kind) if not _free_name(i.name) and "free-none" not in (i.tags or []))


def _query(name, installation=""):
    """A search from the name of a picture ("Linnen overhemd 2.png" -> "linnen overhemd")."""
    s = re.sub(r"\.(png|jpe?g|webp)$", "", str(name or ""), flags=re.I)
    s = re.sub(r"\b(demo|detail|sfeer|groep)\b|\d+", " ", s, flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]+", " ", s)).strip()


def _download(url, src):
    """(bytes, extension) of a free photo; only the picture servers of Pexels and Unsplash, at most 15 MB, and it must be a real picture."""
    import urllib.request

    if not re.match({"pexels": r"https://images\.pexels\.com/", "unsplash": r"https://images\.unsplash\.com/"}.get(src, r"^$"), url or ""):
        raise ValueError("Geen vrije foto.")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36", "Referer": "https://www.pexels.com/" if src == "pexels" else "https://unsplash.com/"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(15_000_001)
    if len(data) > 15_000_000:
        raise ValueError("De foto is te groot.")
    from PIL import Image

    im = Image.open(io.BytesIO(data))
    im.verify()
    ext = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}.get(im.format)
    if not ext:
        raise ValueError("Geen geldige afbeelding.")
    return data, ext


def _find(src, queries, used):
    """The first free photo (not used yet in this run) for one of the searches: {id, full, title} or None."""
    from . import sitecreator

    search = sitecreator.search_pexels if src == "pexels" else sitecreator.search_unsplash
    for q in queries:
        if not q:
            continue
        for hit in search(q) or []:
            if hit.get("full") and str(hit.get("id")) not in used:
                return hit
    return None


def replace(job, kind, user=None, batch=BATCH):
    """Replace one batch of the drawn pictures of `kind` ("products", "media", "users") by free photos. Returns {kind, done, left, errors}; ask again until left is 0 (or nothing more could be found)."""
    from apps.medialib import areas
    from apps.medialib.models import MediaItem

    if kind not in KINDS:
        raise ValueError("Onbekend soort.")
    src = _free_source(job)
    if not src:
        raise ValueError("Koppel Pexels of Unsplash bij Admin → API keys om vrije foto's te zoeken.")
    from . import presets

    theme = THEME_WORD.get(presets.active() or "", "")
    used = {m.group(1) for n in MediaItem.objects.filter(name__istartswith=f"{src}-").values_list("name", flat=True) for m in [re.match(rf"{src}-(\w+)", n.lower())] if m}  # photos that the library has already: not used twice
    portraits = cycle(PORTRAITS)
    done, errors = 0, []
    todo = [u for u in _users() if not _free_name(getattr(u.image, "name", ""))] if kind == "users" else [i for i in _items(kind) if not _free_name(i.name) and "free-none" not in (i.tags or [])]
    for obj in todo[: max(1, int(batch))]:
        name = getattr(obj, "name", "") if kind != "users" else ""
        try:
            hit = _find(src, [next(portraits)] if kind == "users" else [_query(name), theme], used)
            if not hit:
                errors.append(f"{name or getattr(obj, 'email', '?')}: geen foto gevonden")
                if kind != "users":
                    obj.tags = sorted({*(obj.tags or []), "free-none"})  # not asked again
                    obj.save(update_fields=["tags"])
                continue
            data, ext = _download(hit["full"], src)
            fname = f"{src}-{hit['id']}.{ext}"
            used.add(str(hit["id"]))
            if kind == "users":
                obj.image.save(fname, ContentFile(data), save=True)
            else:
                old = obj.key
                new = default_storage.save(areas.site_path("library", f"{date.today():%Y/%m}/{get_valid_filename(fname)}"), ContentFile(data))
                fresh = MediaItem.objects.get(key=new)  # the row that the storage made for the new file is merged into the demo row (which the articles and views use)
                obj.key, obj.size, obj.mime = new, fresh.size, fresh.mime
                obj.tags = sorted({*[t for t in (obj.tags or []) if not str(t).startswith(("id:", "pexels", "unsplash"))], src, f"id:{hit['id']}", "demo"})
                obj.name = (fname if not _query(name) else f"{src}-{hit['id']}-{get_valid_filename(_query(name))[:40]}.{ext}")[:255]
                fresh.delete()
                obj.save(update_fields=["key", "size", "mime", "tags", "name"])
                try:
                    default_storage.delete(old)
                except Exception:  # noqa: BLE001 - the old drawn file stays behind: harmless
                    logger.warning("demophotos: old file not removed: %s", old)
            done += 1
        except Exception as e:  # noqa: BLE001 - one picture that fails does not stop the others
            errors.append(f"{name or getattr(obj, 'email', '?')}: {str(e)[:120]}")
    left = _left(kind)
    if done == 0:
        left = 0  # nothing more could be done for these: do not ask again
    return {"kind": kind, "done": done, "left": left, "errors": errors[:8]}
