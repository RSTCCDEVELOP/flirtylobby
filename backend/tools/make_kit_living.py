# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the components for a shop with several showrooms (furniture, interior, retail chains) to the standard component set: category tiles, category panels, a feature bar with two lines per item,
location cards, an inspiration band and a featured products band. Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_living.py     (from backend/; the order is: make_kit_extra.py, make_kit_heroes.py, make_kit_shop.py, make_kit_pro.py, make_kit_living.py, make_kit_variants.py)"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
CSS_MARK = "/* ===== LIVING: WINKEL MET VESTIGINGEN */"

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
ARROW = SVG.format('<path d="M5 12h14M13 6l6 6-6 6"/>')
PIN = SVG.format('<path d="M12 21s-6-5.6-6-11a6 6 0 0112 0c0 5.4-6 11-6 11z"/><circle cx="12" cy="10" r="2.2"/>')
CART = SVG.format('<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 016 0v2"/>')
HEART = SVG.format('<path d="M12 20s-7-4.4-9-9a4.6 4.6 0 018-3.4A4.6 4.6 0 0121 11c-2 4.6-9 9-9 9z"/>')
TRUCK = SVG.format('<path d="M3 6h11v10H3zM14 9h4l3 3v4h-7z"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>')
TOOLS = SVG.format('<path d="M4 20l8-8M14 4l6 6M15 9l-6 6"/><path d="M18 3l3 3-3 3M3 6l3-3 3 3"/>')
CLOCK = SVG.format('<path d="M20 11a8 8 0 10-2.3 6M20 4v6h-6"/><path d="M12 8v4l2.5 1.5"/>')
LEAF = SVG.format('<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15M5 19l8-8"/>')


def C(tag, name, desc, body, category):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": category, "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


def ph(label, extra=""):
    return f'<div class="e2e-lph" role="img" aria-label="{label}"{extra}></div>'


CATS = ["Banken", "Eettafels", "Stoelen", "Kasten", "Lampen"]
CITIES = [("Amsterdam", "Woonmall Amsterdam"), ("Utrecht", "Woonboulevard Utrecht"), ("Eindhoven", "Woonplein Eindhoven"), ("Rotterdam", "Woonmall Rotterdam"), ("Zwolle", "Woonboulevard Zwolle")]
PANELS = [("Woonkamer", "Moderne banken, fauteuils en salontafels."), ("Eethoek", "Eettafels, stoelen en stijlvolle combinaties.")]

COMPONENTS = [
    C("ui-category-tiles", "Categorietegels", "Een rij van 4 tot 6 foto's met een label en een pijltje onderin op een donker verloop; elke tegel is een link naar een categorie.", "<section class=\"e2e-ctiles\">\n" + "\n".join(f'  <a href="#" class="e2e-ctile">{ph(c)}<span>{c}{ARROW}</span></a>' for c in CATS) + "\n</section>", "Diensten"),
    C("ui-category-panels", "Categoriepanelen", "Hoge foto's met een kop, een korte tekst en een knop met rand onderin. Bedoeld voor de zijkanten van een opening of een rij categorieën.", "<div class=\"e2e-cpanels\">\n" + "\n".join(f'  <article class="e2e-cpanel">{ph(t)}<div><h3>{t}</h3><p>{x}</p><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--sm">Bekijk collectie {ARROW}</a></div></article>' for t, x in PANELS) + "\n</div>", "Beeld"),
    C("ui-feature-bar", "Voordelenbalk met twee regels", "Een afgeronde strook op een zachte kleur met 3 tot 4 voordelen, elk met een icoon, een titel en een regel eronder (Gratis bezorging, vanaf € 499).", f"""
<section class="e2e-fbar">
  <div>{TRUCK}<span><b>Gratis bezorging</b><small>vanaf € 499,-</small></span></div>
  <div>{TOOLS}<span><b>Montageservice</b><small>vakkundig &amp; zorgeloos</small></span></div>
  <div>{CLOCK}<span><b>30 dagen bedenktijd</b><small>op je bestelling</small></span></div>
  <div>{LEAF}<span><b>Duurzame keuzes</b><small>verantwoorde materialen</small></span></div>
</section>""", "Strook"),
    C("ui-location-cards", "Vestigingen", "Links een kop met tekst en een knop (Vind een vestiging) en rechts een rij van 4 tot 5 kaarten met een foto, een plaatsnaam met speldje en het adres of de naam van de vestiging.", "<section class=\"e2e-locs\">\n  <div class=\"e2e-locs__head\"><span class=\"e2e-eyebrow\">Onze vestigingen</span><h2>Kom langs in één van onze winkels.</h2><p>Bezoek één van onze vestigingen en laat je adviseren door onze specialisten.</p><a href=\"#\" class=\"e2e-btn\">Bekijk alle vestigingen " + ARROW + "</a></div>\n  <div class=\"e2e-locs__row\">\n" + "\n".join(f'    <a href="#" class="e2e-loc">{ph(c)}<b>{PIN}{c}</b><small>{a}</small></a>' for c, a in CITIES) + "\n  </div>\n</section>", "Diensten"),
    C("ui-inspiration-band", "Inspiratieband", "Een brede band met links een grote foto, in het midden een eyebrow, een kop, een korte tekst en een knop met rand en rechts 3 kleine foto's met een label (Modern naturel, Warm minimal).", "<section class=\"e2e-insp\">\n  " + ph("Sfeerfoto", "") + "\n  <div class=\"e2e-insp__text\"><span class=\"e2e-eyebrow\">Interieur inspiratie</span><h2>Laat je inspireren door onze lookbook.</h2><p>Ontdek complete woonstijlen, slimme combinaties en de laatste interieurtrends.</p><a href=\"#\" class=\"e2e-btn e2e-btn--outline e2e-btn--sm\">Bekijk de lookbook " + ARROW + "</a></div>\n  <div class=\"e2e-insp__thumbs\">\n" + "\n".join(f'    <a href="#" class="e2e-insp__t">{ph(t)}<span>{t}{ARROW}</span></a>' for t in ("Modern naturel", "Warm minimal", "Hotel chic")) + "\n  </div>\n</section>", "Strook"),
    C("ui-featured-products", "Uitgelichte producten met tekst", "Een band met een zachte, vaag gemaakte foto als achtergrond: drie productkaarten met een label, een hartje, een ronde winkelwagenknop (de middelste groter en iets hoger) en rechts een tekstblok.", "<section class=\"e2e-fprod\">\n  <div class=\"e2e-fprod__cards\">\n" + "\n".join(f'    <article class="e2e-fcard{" e2e-fcard--big" if i == 1 else ""}"><span class="e2e-badge e2e-badge--solid">{lb}</span><button type="button" class="e2e-heart" aria-label="Bewaar">{HEART}</button>{ph(n)}<strong>{n}</strong><small>{t}</small><b>{p}</b><button type="button" class="e2e-fcard__cart" aria-label="In winkelwagen">{CART}</button></article>' for i, (lb, n, t, p) in enumerate([("Nieuw", "Luna hoekbank", "Modulair, comfortabel en stijlvol", "€ 1.699,-"), ("Bestseller", "Novi eettafel", "Massief eiken, natuurlijke uitstraling", "€ 999,-"), ("Populair", "Vale fauteuil", "Elegant en comfortabel", "€ 449,-")])) + "\n  </div>\n  <div class=\"e2e-fprod__text\"><span class=\"e2e-eyebrow\">Over ons</span><h2>Een Nederlands design woonmerk met karakter.</h2><p>Wij geloven in een warm, modern en duurzaam thuis. Tijdloos design met natuurlijke materialen.</p><a href=\"#\" class=\"e2e-btn e2e-btn--outline e2e-btn--sm\">Ontdek ons verhaal " + ARROW + "</a></div>\n</section>", "Diensten"),
]

CSS = CSS_MARK + r"""
.e2e-lph{position:absolute;inset:0;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}
.e2e-lph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-ctiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(9.5rem,1fr));gap:.7rem}
.e2e-ctile{position:relative;display:block;aspect-ratio:16/10;overflow:hidden;border-radius:calc(var(--e2e-radius-lg) - 4px);color:#fff;text-decoration:none}
.e2e-ctile::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 45%,rgba(0,0,0,.6))}
.e2e-ctile span{position:absolute;z-index:2;left:1rem;right:1rem;bottom:.8rem;display:flex;align-items:center;gap:.6rem;font-size:1.05rem}.e2e-ctile svg{width:1.1rem;height:1.1rem}
.e2e-cpanels{display:grid;gap:1rem}
.e2e-cpanel{position:relative;aspect-ratio:3/4;overflow:hidden;border-radius:var(--e2e-radius-lg);color:#fff;display:flex;align-items:flex-end;margin:0}
.e2e-cpanel::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 35%,rgba(0,0,0,.7))}
.e2e-cpanel>div{position:relative;z-index:2;padding:1rem;display:flex;flex-direction:column;gap:.5rem;align-items:flex-start}
.e2e-cpanel h3{margin:0;font-size:1.7rem;font-weight:400;color:#fff}.e2e-cpanel p{margin:0;font-size:.9rem;color:rgba(255,255,255,.9)}
.e2e-cpanel .e2e-btn--outline{color:#fff;border-color:#fff}.e2e-cpanel svg{width:1rem;height:1rem;margin-left:.3rem}
.e2e-fbar{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));background:color-mix(in srgb,var(--e2e-primary) 9%,var(--e2e-bg));color:var(--e2e-text);border-radius:var(--e2e-radius-lg);padding:.9rem 0}
.e2e-fbar>div{display:flex;align-items:center;gap:.9rem;padding:.3rem 1.3rem}.e2e-fbar>div+div{border-left:1px solid color-mix(in srgb,var(--e2e-text) 16%,transparent)}
.e2e-fbar svg{flex:none;width:2rem;height:2rem;color:var(--e2e-text)}.e2e-fbar span{display:flex;flex-direction:column;line-height:1.25}.e2e-fbar small{color:var(--e2e-muted)}
@media (max-width:760px){.e2e-fbar>div+div{border-left:0}}
.e2e-locs{display:grid;grid-template-columns:minmax(14rem,.8fr) minmax(0,3fr);gap:1.5rem 2rem;align-items:center;padding:1.2rem;background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));border-radius:var(--e2e-radius-lg)}
.e2e-locs__head{display:flex;flex-direction:column;align-items:flex-start;gap:.7rem}.e2e-locs__head h2{margin:0;font-size:clamp(1.5rem,2.6vw,2.1rem);font-weight:400}.e2e-locs__head p{margin:0;font-size:.9rem;color:var(--e2e-muted)}
.e2e-locs__row{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.8rem}
.e2e-loc{display:flex;flex-direction:column;background:var(--e2e-bg);border-radius:calc(var(--e2e-radius-lg) - 4px);overflow:hidden;color:var(--e2e-text);text-decoration:none;position:relative;padding-top:0}
.e2e-loc .e2e-lph{position:relative;inset:auto;display:block;aspect-ratio:4/3}
.e2e-loc b{display:flex;align-items:center;gap:.35rem;padding:.55rem .7rem 0;font-size:1rem}.e2e-loc b svg{width:1rem;height:1rem;color:var(--e2e-primary)}.e2e-loc small{padding:0 .7rem .7rem 1.95rem;color:var(--e2e-muted);font-size:.78rem}
@media (max-width:900px){.e2e-locs{grid-template-columns:1fr}}
.e2e-insp{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr) minmax(0,1.5fr);gap:1.4rem;align-items:center;background:color-mix(in srgb,var(--e2e-primary) 6%,var(--e2e-bg));color:var(--e2e-text);overflow:hidden;position:relative}
.e2e-insp>.e2e-lph{position:relative;inset:auto;align-self:stretch;min-height:13rem}
.e2e-insp__text{display:flex;flex-direction:column;align-items:flex-start;gap:.6rem;padding-block:1.2rem}.e2e-insp__text h2{margin:0;font-size:clamp(1.4rem,2.4vw,2rem);font-weight:400}.e2e-insp__text p{margin:0;font-size:.9rem;color:var(--e2e-muted)}
.e2e-insp__thumbs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.6rem;padding:1rem 1rem 1rem 0}
.e2e-insp__t{position:relative;display:block;aspect-ratio:3/4;overflow:hidden;border-radius:calc(var(--e2e-radius-lg) - 4px);color:#fff;text-decoration:none}
.e2e-insp__t::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 50%,rgba(0,0,0,.6))}
.e2e-insp__t span{position:absolute;z-index:2;left:.6rem;right:.6rem;bottom:.6rem;font-size:.9rem;display:flex;align-items:center;gap:.4rem}.e2e-insp__t svg{width:.9rem;height:.9rem}
@media (max-width:900px){.e2e-insp{grid-template-columns:1fr}.e2e-insp__thumbs{padding:0 1rem 1rem}}
.e2e-fprod{display:grid;grid-template-columns:minmax(0,2.4fr) minmax(12rem,1fr);gap:1.5rem;align-items:center;padding:clamp(1rem,3vw,2rem);background:linear-gradient(120deg,color-mix(in srgb,var(--e2e-primary) 14%,var(--e2e-bg)),color-mix(in srgb,var(--e2e-secondary) 18%,var(--e2e-bg)));color:var(--e2e-text);border-radius:var(--e2e-radius-lg)}
.e2e-fprod__cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem;align-items:center}
.e2e-fcard{position:relative;display:flex;flex-direction:column;gap:.15rem;padding:.8rem;background:var(--e2e-bg);border-radius:calc(var(--e2e-radius-lg) - 2px);box-shadow:var(--e2e-shadow)}
.e2e-fcard .e2e-lph{position:relative;inset:auto;display:block;aspect-ratio:4/3;border-radius:calc(var(--e2e-radius-lg) - 6px);margin-bottom:.4rem}
.e2e-fcard .e2e-badge{position:absolute;top:.6rem;left:.6rem;z-index:2}.e2e-fcard .e2e-heart{z-index:2}
.e2e-fcard strong{font-size:1rem}.e2e-fcard small{color:var(--e2e-muted);font-size:.8rem}.e2e-fcard b{font-size:1.05rem;margin-top:.2rem}
.e2e-fcard__cart{position:absolute;right:.7rem;bottom:.7rem;width:2.4rem;height:2.4rem;padding:0;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;border:0;background:var(--e2e-primary);color:#fff;cursor:pointer}.e2e-fcard__cart svg{width:1.1rem;height:1.1rem}
.e2e-fcard--big{transform:translateY(-.6rem) scale(1.06);z-index:2}
.e2e-fprod__text{display:flex;flex-direction:column;align-items:flex-start;gap:.6rem}.e2e-fprod__text h2{margin:0;font-size:clamp(1.4rem,2.4vw,2rem);font-weight:400}.e2e-fprod__text p{margin:0;font-size:.9rem}
@media (max-width:900px){.e2e-fprod{grid-template-columns:1fr}.e2e-fprod__cards{grid-template-columns:1fr}.e2e-fcard--big{transform:none}}
"""


def main():
    zips = sorted(LIB.glob(f"{KEY}-*.zip"))
    if not zips:
        sys.exit("Geen easy2edit-ui-kit zip in resource/components.")
    z = zipfile.ZipFile(zips[-1])
    man = json.loads(z.read("components.json"))
    css, js = z.read("components.css").decode(), z.read("components.js").decode()
    css = css.split(CSS_MARK)[0].rstrip() + "\n" + CSS
    tags = {c["easy2edit_tag"] for c in COMPONENTS}
    keep = [c for c in man["components"] if c["easy2edit_tag"] not in tags]
    last = max((i for i, c in enumerate(keep) if c.get("category") == "Hero"), default=len(keep) - 1)
    man["components"] = keep[:last + 1] + COMPONENTS + keep[last + 1:]
    major, minor, patch = (int(x) for x in str(man["version"]).split("."))
    man["version"] = f"{major}.{minor}.{patch + 1}"
    out = LIB / f"{KEY}-{man['version']}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as w:
        w.writestr("components.json", json.dumps(man, indent=2, ensure_ascii=False))
        w.writestr("components.css", css)
        w.writestr("components.js", js)
    for old in LIB.glob(f"{KEY}-*.zip"):
        if old != out:
            old.unlink()
    print(out, len(man["components"]), "components")


if __name__ == "__main__":
    main()
