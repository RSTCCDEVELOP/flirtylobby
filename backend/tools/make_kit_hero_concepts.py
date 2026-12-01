# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the hero concepts of the master prompt that the set did not have: a bento grid (H03), an asymmetrical offset split (H02), an organic composition with masked pictures (H07), a magazine opening (H10), a vertical
composition (H11), a layered immersive hero (H14) and a graphic hero without a photograph (H15). Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_hero_concepts.py     (from backend/; run it after make_kit_fashion.py and before make_kit_variants.py)

A picture place is a role="img" element (the slot of the page format). Only the tokens of the kit (--e2e-*) are used."""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
MARK = "/* ===== HERO-CONCEPTEN */"


def ph(label):
    return f'<div class="e2e-hcph" role="img" aria-label="{label}"></div>'


def C(tag, name, desc, body):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": "Hero", "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


BTNS = '<div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg">Primaire actie</a><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--lg">Meer weten</a></div>'

COMPONENTS = [
    C("ui-hero-bento", "Hero als bento-raster", "Een raster van losse vlakken: een groot tekstvlak, twee foto's en een cijfer- of belofte-vlak. Elk vlak is los te bewerken; geen gewone banner.", f"""
<section class="e2e-bento">
  <div class="e2e-bento__main"><span class="e2e-eyebrow">Welkom</span><h1>Alles wat je nodig hebt, in één oogopslag</h1><p class="e2e-lead">Een korte zin die zegt wat je doet en voor wie.</p>{BTNS}</div>
  <div class="e2e-bento__a">{ph("Foto 1")}</div>
  <div class="e2e-bento__b"><strong>24/7</strong><span>Altijd bereikbaar</span></div>
  <div class="e2e-bento__c">{ph("Foto 2")}</div>
</section>"""),
    C("ui-hero-offset", "Hero asymmetrisch met overlappende kaart", "Een brede foto die van de rand loopt en een tekstkaart die er ongelijk overheen schuift. Ongelijke kolommen en een verspringende uitlijning.", f"""
<section class="e2e-offset">
  <div class="e2e-offset__photo">{ph("Foto")}</div>
  <div class="e2e-offset__card"><span class="e2e-eyebrow">Uitgelicht</span><h1>Een kop die tegen de rand aan staat</h1><p class="e2e-lead">Ongelijke kolommen geven rust en spanning tegelijk.</p>{BTNS}</div>
</section>"""),
    C("ui-hero-organic", "Hero met organische vormen", "Foto's in zachte, organische vormen met een stromende achtergrondvorm. Voor een warme, natuurlijke of persoonlijke uitstraling.", f"""
<section class="e2e-organic">
  <div class="e2e-organic__text"><span class="e2e-eyebrow">Natuurlijk</span><h1>Rustig, zacht en met aandacht</h1><p class="e2e-lead">Een korte, warme zin over wie je bent en wat je doet.</p>{BTNS}</div>
  <div class="e2e-organic__shapes"><div class="e2e-organic__a">{ph("Foto 1")}</div><div class="e2e-organic__b">{ph("Foto 2")}</div></div>
</section>"""),
    C("ui-hero-magazine", "Hero als tijdschriftopening", "Een hoofdverhaal met een grote foto en kop, twee zijverhalen en een strook met koppen eronder, zoals de voorpagina van een tijdschrift.", f"""
<section class="e2e-mag">
  <article class="e2e-mag__lead">{ph("Hoofdfoto")}<div class="e2e-mag__cap"><span class="e2e-eyebrow">Hoofdverhaal</span><h1>De kop van het hoofdverhaal</h1></div></article>
  <article class="e2e-mag__s">{ph("Foto 2")}<h3>Een tweede verhaal</h3></article>
  <article class="e2e-mag__s">{ph("Foto 3")}<h3>Een derde verhaal</h3></article>
  <nav class="e2e-mag__strip" aria-label="Meer"><a href="#">Nieuws</a><a href="#">Verhalen</a><a href="#">Agenda</a><a href="#">Over ons</a></nav>
</section>"""),
    C("ui-hero-vertical", "Hero met verticale compositie", "Een hoge foto, een verticale tekstlabel en een gestapelde tekstkolom. Voor een elegante, smalle en hoge opening.", f"""
<section class="e2e-vert">
  <div class="e2e-vert__photo">{ph("Hoge foto")}</div>
  <span class="e2e-vert__label" aria-hidden="true">Collectie 2026</span>
  <div class="e2e-vert__text"><span class="e2e-eyebrow">Nieuw</span><h1>Een hoge, stille opening</h1><p class="e2e-lead">Weinig woorden, veel ruimte.</p>{BTNS}</div>
</section>"""),
    C("ui-hero-layered", "Hero met gelaagde foto's", "Meerdere lagen: een achtergrondfoto, een voorgrondfoto die eroverheen valt en een kleine tweede foto, met de tekst erboven. Geeft diepte.", f"""
<section class="e2e-layered">
  <div class="e2e-layered__bg">{ph("Achtergrondfoto")}</div>
  <div class="e2e-layered__fg">{ph("Voorgrondfoto")}</div>
  <div class="e2e-layered__sm">{ph("Kleine foto")}</div>
  <div class="e2e-layered__text"><span class="e2e-eyebrow">Ontdek</span><h1>Lagen die diepte geven</h1><p class="e2e-lead">Overlappende beelden en een rustige tekst.</p>{BTNS}</div>
</section>"""),
    C("ui-hero-graphic", "Hero met grafische vormen", "Een hero zonder foto: grote vormen, strepen en kleur als beeld, met een zeer grote kop. Voor een gedurfde, grafische stijl.", f"""
<section class="e2e-graphic">
  <i class="e2e-graphic__s1" aria-hidden="true"></i><i class="e2e-graphic__s2" aria-hidden="true"></i><i class="e2e-graphic__s3" aria-hidden="true"></i>
  <div class="e2e-graphic__text"><span class="e2e-badge">Nieuw</span><h1>Een gedurfde kop die alles zegt</h1><p class="e2e-lead">Kleur, vorm en tekst in plaats van een foto.</p>{BTNS}</div>
</section>"""),
]

CSS = MARK + r"""
.e2e-hcph{position:absolute;inset:0;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}.e2e-hcph img,.e2e-hcph video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-bento{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-template-rows:repeat(2,minmax(11rem,1fr));gap:1rem;padding-block:clamp(1rem,3vw,2rem)}
.e2e-bento>*{position:relative;overflow:hidden;border-radius:var(--e2e-radius-lg)}
.e2e-bento__main{grid-area:1/1/3/3;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:.8rem;padding:clamp(1.2rem,3vw,2.4rem);background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg))}
.e2e-bento__main h1{margin:0;font-size:clamp(1.9rem,4vw,3.2rem);line-height:1.05}.e2e-bento__a{grid-area:1/3/2/5}.e2e-bento__c{grid-area:2/4/3/5}
.e2e-bento__b{grid-area:2/3/3/4;display:flex;flex-direction:column;justify-content:center;gap:.3rem;padding:1.2rem;background:var(--e2e-primary);color:var(--e2e-on-primary,#fff)}.e2e-bento__b strong{font-size:clamp(2rem,4vw,3rem);line-height:1}
.e2e-offset{position:relative;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));align-items:center;padding-block:clamp(1rem,3vw,2.5rem)}
.e2e-offset__photo{position:relative;grid-column:4/13;grid-row:1;min-height:clamp(18rem,52vw,32rem);overflow:hidden;border-radius:var(--e2e-radius-lg) 0 0 var(--e2e-radius-lg)}
.e2e-offset__card{position:relative;z-index:1;grid-column:1/7;grid-row:1;margin-top:clamp(2rem,8vw,6rem);display:flex;flex-direction:column;align-items:flex-start;gap:.8rem;padding:clamp(1.2rem,3vw,2.4rem);background:var(--e2e-bg);border-radius:var(--e2e-radius-lg);box-shadow:0 18px 50px color-mix(in srgb,var(--e2e-text) 16%,transparent)}
.e2e-offset__card h1{margin:0;font-size:clamp(1.8rem,3.6vw,2.8rem);line-height:1.08}
.e2e-organic{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:clamp(1rem,3vw,3rem);align-items:center;padding:clamp(1.5rem,4vw,3rem);background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));border-radius:var(--e2e-radius-lg)}
.e2e-organic__text{display:flex;flex-direction:column;align-items:flex-start;gap:.8rem}.e2e-organic__text h1{margin:0;font-size:clamp(2rem,4.4vw,3.4rem);line-height:1.06}
.e2e-organic__shapes{position:relative;min-height:clamp(18rem,40vw,28rem)}.e2e-organic__shapes>div{position:absolute;overflow:hidden}
.e2e-organic__a{inset:0 18% 14% 0;border-radius:58% 42% 55% 45%/48% 56% 44% 52%}.e2e-organic__b{inset:46% 0 0 46%;border-radius:45% 55% 42% 58%/55% 45% 55% 45%;box-shadow:0 0 0 .5rem var(--e2e-bg)}
.e2e-mag{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);grid-template-rows:minmax(12rem,1fr) minmax(12rem,1fr) auto;gap:.8rem;padding-block:clamp(1rem,3vw,2rem)}
.e2e-mag>article{position:relative;overflow:hidden;border-radius:var(--e2e-radius)}.e2e-mag__lead{grid-row:1/3;min-height:26rem}
.e2e-mag__cap{position:absolute;inset:auto 0 0 0;display:flex;flex-direction:column;gap:.4rem;padding:1.4rem;background:linear-gradient(0deg,rgba(0,0,0,.7),transparent);color:#fff}.e2e-mag__cap h1{margin:0;font-size:clamp(1.6rem,3.4vw,2.6rem);line-height:1.08;color:#fff}
.e2e-mag__s h3{position:absolute;inset:auto 0 0 0;margin:0;padding:1rem;color:#fff;background:linear-gradient(0deg,rgba(0,0,0,.65),transparent);font-size:1.15rem}
.e2e-mag__strip{grid-column:1/3;display:flex;flex-wrap:wrap;gap:.4rem 1.6rem;padding:.8rem 1rem;border-block:2px solid var(--e2e-text);font-weight:700;text-transform:uppercase;letter-spacing:.08em;font-size:.82rem}.e2e-mag__strip a{color:inherit;text-decoration:none}
.e2e-vert{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1.1fr);gap:clamp(1rem,3vw,2.5rem);align-items:stretch;padding-block:clamp(1rem,3vw,2rem)}
.e2e-vert__photo{position:relative;min-height:clamp(24rem,60vw,40rem);overflow:hidden;border-radius:var(--e2e-radius-lg);aspect-ratio:3/5}
.e2e-vert__label{writing-mode:vertical-rl;transform:rotate(180deg);align-self:center;font-size:.85rem;letter-spacing:.3em;text-transform:uppercase;color:var(--e2e-muted)}
.e2e-vert__text{display:flex;flex-direction:column;justify-content:flex-end;align-items:flex-start;gap:.8rem;padding-bottom:clamp(1rem,4vw,3rem)}.e2e-vert__text h1{margin:0;font-size:clamp(2rem,4vw,3.2rem);line-height:1.05}
.e2e-layered{position:relative;min-height:clamp(26rem,60vw,38rem);display:flex;align-items:center;overflow:hidden;border-radius:var(--e2e-radius-lg);padding:clamp(1.5rem,4vw,3rem)}
.e2e-layered__bg{position:absolute;inset:0}.e2e-layered__bg::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.65),rgba(0,0,0,.15))}
.e2e-layered__fg{position:absolute;right:6%;bottom:-8%;width:min(38%,22rem);aspect-ratio:3/4;overflow:hidden;border-radius:var(--e2e-radius-lg);box-shadow:0 24px 60px rgba(0,0,0,.4);transform:rotate(3deg)}
.e2e-layered__sm{position:absolute;right:32%;top:8%;width:min(16%,9rem);aspect-ratio:1;overflow:hidden;border-radius:50%;box-shadow:0 0 0 .4rem rgba(255,255,255,.85)}
.e2e-layered__text{position:relative;z-index:2;display:flex;flex-direction:column;align-items:flex-start;gap:.8rem;max-width:34rem;color:#fff}.e2e-layered__text h1{margin:0;color:#fff;font-size:clamp(2rem,4.6vw,3.6rem);line-height:1.04}.e2e-layered__text .e2e-lead{color:rgba(255,255,255,.9)}
.e2e-graphic{position:relative;overflow:hidden;display:flex;align-items:center;min-height:clamp(22rem,50vw,32rem);padding:clamp(1.5rem,5vw,4rem);border-radius:var(--e2e-radius-lg);background:var(--e2e-primary);color:var(--e2e-on-primary,#fff)}
.e2e-graphic i{position:absolute;display:block}.e2e-graphic__s1{width:clamp(14rem,34vw,26rem);aspect-ratio:1;border-radius:50%;right:-6%;top:-18%;background:var(--e2e-accent)}
.e2e-graphic__s2{width:clamp(8rem,18vw,14rem);aspect-ratio:1;right:16%;bottom:-8%;background:color-mix(in srgb,var(--e2e-bg) 90%,transparent);transform:rotate(18deg);border-radius:.6rem}
.e2e-graphic__s3{inset:auto auto 12% 0;width:40%;height:.9rem;background:var(--e2e-accent);opacity:.8}
.e2e-graphic__text{position:relative;z-index:1;display:flex;flex-direction:column;align-items:flex-start;gap:1rem;max-width:40rem}.e2e-graphic__text h1{margin:0;font-size:clamp(2.6rem,7vw,5.4rem);line-height:.98;letter-spacing:-.02em;color:inherit}.e2e-graphic__text .e2e-lead{color:inherit;opacity:.92}
@media (max-width:860px){.e2e-bento{grid-template-columns:1fr 1fr;grid-template-rows:auto}.e2e-bento__main{grid-area:auto/1/auto/3}.e2e-bento__a,.e2e-bento__b,.e2e-bento__c{grid-area:auto;min-height:11rem}
.e2e-offset{display:flex;flex-direction:column}.e2e-offset__photo{border-radius:var(--e2e-radius-lg);min-height:16rem}.e2e-offset__card{margin-top:-3rem;margin-inline:1rem}
.e2e-organic{grid-template-columns:1fr}.e2e-mag{grid-template-columns:1fr;grid-template-rows:auto}.e2e-mag__lead{grid-row:auto;min-height:18rem}.e2e-mag__s{min-height:12rem}.e2e-mag__strip{grid-column:auto}
.e2e-vert{grid-template-columns:1fr}.e2e-vert__label{display:none}.e2e-vert__photo{aspect-ratio:4/5;min-height:0}.e2e-layered__fg,.e2e-layered__sm{display:none}}
"""


def main():
    zips = sorted(LIB.glob(f"{KEY}-*.zip"))
    if not zips:
        sys.exit("Geen easy2edit-ui-kit zip in resource/components.")
    z = zipfile.ZipFile(zips[-1])
    man = json.loads(z.read("components.json"))
    css, js = z.read("components.css").decode(), z.read("components.js").decode()
    css = css.split(MARK)[0].rstrip() + "\n" + CSS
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
