# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The shop front that a fashion design asks for and the set could not make:
- ui-hero-slider-split: a slider whose slides have the text on a soft tinted panel at the left and the photo at the right (blended into the panel), with arrows, a counter (01 / 03) and dots under the buttons;
- ui-story-card: the story of the brand as ONE contained card with rounded corners: a photo at the left, eyebrow, heading, text and a button at the right, a large outline heart as decoration;
- contrast: the accent word of a heading on a photo is white with a coloured underline (a tint of a dark primary colour was hard to read), the brand and the links of a dark footer use a light tint,
  the counter and the dots of the photo slider stand on a dark pill, the legal links of the footer stand in a row.
Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip; run make_kit_variants.py after it (the other four sets follow the standard set).

  venv/bin/python tools/make_kit_shopfront.py     (from backend/)

A picture place is a role="img" element (the slot of the page format). Only the tokens of the kit (--e2e-*) are used. The tool can be run again: it replaces its own part."""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
MARK = "/* ===== WINKELFRONT */"
JS_MARK = "/* ===== WINKELFRONT: script */"

ARROW_L = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>'
ARROW_R = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'
GO = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
HEART = '<svg class="e2e-story__mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width=".5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.3-9.6C1.5 7.4 3.8 4 7.3 4c2 0 3.6 1.1 4.7 2.8C13.1 5.1 14.7 4 16.7 4c3.5 0 5.8 3.4 4.6 6.9-1.8 5-9.3 9.6-9.3 9.6z"/></svg>'


def C(tag, name, desc, category, body):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": category, "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


def slide(n, on, eyebrow, head, accent, lead):
    return f"""
    <div class="e2e-heroslide e2e-splitslide{' is-on' if on else ''}">
      <div class="e2e-splitslide__text">
        <span class="e2e-eyebrow">{eyebrow}</span>
        <h1>{head} <span>{accent}</span></h1>
        <p class="e2e-lead">{lead}</p>
        <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg e2e-btn--pill">Shop de collectie {GO}</a><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--lg e2e-btn--pill">Bekijk lookbook</a></div>
      </div>
      <div class="e2e-splitslide__media"><div class="e2e-hcph" role="img" aria-label="Foto {n}"></div></div>
    </div>"""


COMPONENTS = [
    C("ui-hero-slider-split", "Hero-slider met tekstvlak en foto", "Een slider waarvan elke slide de tekst op een zacht gekleurd vlak links heeft en een foto rechts die erin overloopt, met pijlen, een teller (01 / 03) en bolletjes onder de knoppen.", "Hero", f"""
<section class="e2e-heroslider e2e-heroslider--split" data-e2e-heroslider data-interval="7000">
{slide(1, True, "Nieuwe collectie", "Een kop van twee regels,", "met een accent.", "Een korte zin over de collectie, voor elke dag.")}
{slide(2, False, "Lookbook", "Laat je inspireren", "door nieuwe looks.", "Combineer de stukken tot een outfit die bij jou past.")}
{slide(3, False, "Duurzaam", "Met zorg gekozen,", "lang gedragen.", "Mooie materialen en eerlijke productie.")}
  <div class="e2e-heroslider__nav"><span class="e2e-heroslider__count">01 / 03</span><div class="e2e-heroslider__dots"><button type="button" class="on" aria-label="Slide 1"></button><button type="button" aria-label="Slide 2"></button><button type="button" aria-label="Slide 3"></button></div></div>
  <div class="e2e-heroslider__arrows"><button type="button" data-e2e-prev aria-label="Vorige slide">{ARROW_L}</button><button type="button" data-e2e-next aria-label="Volgende slide">{ARROW_R}</button></div>
</section>"""),
    C("ui-story-card", "Verhaal als kaart met foto", "Het verhaal van het merk als één kaart met ronde hoeken: een foto links, een eyebrow, kop, tekst en een knop rechts, met een groot lijnhart als versiering.", "Tekst + beeld", f"""
<section class="e2e-story">
  <div class="e2e-story__media"><div class="e2e-hcph" role="img" aria-label="Foto van het team of de groep"></div></div>
  <div class="e2e-story__text">
    <span class="e2e-eyebrow">Het verhaal van ons merk</span>
    <h2>Mode met een <span>verhaal.</span></h2>
    <p>Twee of drie zinnen over waar het merk vandaan komt, waar het voor staat en voor wie het is.</p>
    <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--pill">Ontdek ons verhaal {GO}</a></div>
  </div>
  {HEART}
</section>"""),
]

CSS = MARK + r"""
.e2e-hcph{position:absolute;inset:0;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}.e2e-hcph img,.e2e-hcph video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-btn--pill{border-radius:999px;display:inline-flex;align-items:center;gap:.5rem}
/* the split slider: text on a soft panel at the left, the photo at the right, blended into the panel */
.e2e-heroslider--split{--_panel:color-mix(in srgb,var(--e2e-primary) 9%,var(--e2e-bg));background:var(--_panel);color:var(--e2e-text)}
.e2e-splitslide{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.05fr);min-height:clamp(24rem,46vw,34rem)}
.e2e-splitslide__text{position:relative;z-index:2;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:1rem;padding:clamp(2rem,5vw,4.5rem) clamp(1.5rem,5vw,4.5rem) clamp(4.5rem,7vw,5.5rem);background:linear-gradient(100deg,var(--_panel) 55%,color-mix(in srgb,var(--e2e-primary) 16%,var(--e2e-bg)))}
.e2e-splitslide__text .e2e-eyebrow{display:inline-flex;align-items:center;gap:.8rem;color:var(--e2e-primary);letter-spacing:.22em}
.e2e-splitslide__text .e2e-eyebrow::after{content:"";width:3rem;height:1px;background:currentColor}
.e2e-splitslide__text h1{margin:0;font-size:clamp(2.3rem,5vw,4.2rem);line-height:1.04;max-width:14ch;color:var(--e2e-text)}
.e2e-splitslide__text h1 span{display:block;font-style:italic;color:var(--e2e-primary)}
.e2e-splitslide__text .e2e-lead{margin:0;max-width:34rem;color:color-mix(in srgb,var(--e2e-text) 85%,var(--e2e-bg))}
.e2e-splitslide__media{position:relative;overflow:hidden;min-height:18rem}
.e2e-splitslide__media::before{content:"";position:absolute;inset:0 auto 0 0;width:28%;z-index:1;background:linear-gradient(90deg,color-mix(in srgb,var(--e2e-primary) 16%,var(--e2e-bg)),transparent);pointer-events:none}
.e2e-heroslider--split .e2e-heroslider__nav{left:clamp(1.5rem,5vw,4.5rem);right:auto;bottom:clamp(1.2rem,2.5vw,1.8rem);flex-direction:row;align-items:center;gap:1.2rem;color:var(--e2e-text);background:none;padding:0}
.e2e-heroslider--split .e2e-heroslider__dots button{border-color:color-mix(in srgb,var(--e2e-primary) 55%,var(--e2e-bg));background:color-mix(in srgb,var(--e2e-primary) 25%,var(--e2e-bg));opacity:1}
.e2e-heroslider--split .e2e-heroslider__dots button.on{background:var(--e2e-primary);border-color:var(--e2e-primary)}
.e2e-heroslider__arrows{position:absolute;z-index:5;right:clamp(1rem,3vw,2.5rem);top:50%;transform:translateY(-50%);display:flex;gap:.6rem}
.e2e-heroslider__arrows button{width:2.9rem;height:2.9rem;display:grid;place-items:center;padding:0;border:0;border-radius:50%;cursor:pointer;background:color-mix(in srgb,var(--e2e-bg) 55%,transparent);color:var(--e2e-text);box-shadow:0 6px 18px rgba(0,0,0,.18);transition:background .15s}
.e2e-heroslider__arrows button:last-child,.e2e-heroslider__arrows button:hover{background:var(--e2e-bg)}
.e2e-heroslider__arrows button:focus-visible{outline:2px solid var(--e2e-primary);outline-offset:2px}
/* the story as a contained card */
.e2e-story{position:relative;overflow:hidden;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);border-radius:var(--e2e-radius-lg);background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));border:1px solid color-mix(in srgb,var(--e2e-primary) 14%,var(--e2e-bg))}
.e2e-story__media{position:relative;min-height:clamp(16rem,30vw,22rem)}
.e2e-story__text{position:relative;z-index:1;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:.8rem;padding:clamp(1.5rem,4vw,3rem)}
.e2e-story__text .e2e-eyebrow{color:var(--e2e-primary);letter-spacing:.2em}
.e2e-story__text h2{margin:0;font-size:clamp(1.7rem,3.4vw,2.6rem);line-height:1.1}.e2e-story__text h2 span{font-style:italic;color:var(--e2e-primary)}
.e2e-story__text p{margin:0;max-width:36rem;color:color-mix(in srgb,var(--e2e-text) 85%,var(--e2e-bg))}
.e2e-story__mark{position:absolute;right:clamp(.5rem,3vw,2.5rem);top:50%;transform:translateY(-50%);width:clamp(8rem,18vw,13rem);height:auto;color:color-mix(in srgb,var(--e2e-primary) 35%,var(--e2e-bg));pointer-events:none}
/* contrast: an accent on a photo, a dark footer, the counter of the photo slider */
.e2e-hero--image h1 span,.e2e-hero--card h1 span{color:#fff;font-style:italic;text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--e2e-primary) 70%,#fff);text-decoration-thickness:.08em;text-underline-offset:.14em}
.e2e-footer .e2e-nav__brand,.e2e-footer .e2e-nav__brand b{color:var(--e2e-on-accent)}
.e2e-footer .e2e-nav__brand b{opacity:.85}
.e2e-footer a:hover{color:color-mix(in srgb,var(--e2e-primary) 40%,var(--e2e-on-accent))}
.e2e-footer .e2e-footer__bottom ul{flex-direction:row}
.e2e-heroslider:not(.e2e-heroslider--split) .e2e-heroslider__nav{padding:.45rem .75rem;border-radius:999px;background:rgba(0,0,0,.38);backdrop-filter:blur(6px)}
.e2e-heroslider:not(.e2e-heroslider--split) .e2e-heroslider__count{font-size:1rem;font-weight:600}
@media (max-width:860px){.e2e-splitslide{grid-template-columns:1fr}.e2e-splitslide__media{order:-1;min-height:16rem}.e2e-splitslide__media::before{display:none}
.e2e-heroslider__arrows{top:8rem}.e2e-story{grid-template-columns:1fr}.e2e-story__mark{opacity:.5;width:7rem;top:auto;bottom:1rem;transform:none}}
"""

JS = JS_MARK + r"""
(function(){
  document.querySelectorAll('[data-e2e-heroslider]').forEach(function(s){
    if(s.__e2eArr)return;s.__e2eArr=1;
    var pv=s.querySelector('[data-e2e-prev]'),nx=s.querySelector('[data-e2e-next]'),dots=[].slice.call(s.querySelectorAll('.e2e-heroslider__dots button'));
    if(!pv&&!nx||!dots.length)return;
    function cur(){for(var k=0;k<dots.length;k++){if(dots[k].classList.contains('on'))return k;}return 0;}
    if(pv)pv.addEventListener('click',function(){dots[(cur()-1+dots.length)%dots.length].click();});
    if(nx)nx.addEventListener('click',function(){dots[(cur()+1)%dots.length].click();});
  });
})();
"""


def main():
    zips = sorted(LIB.glob(f"{KEY}-*.zip"), key=lambda p: [int(x) for x in p.stem.rsplit("-", 1)[1].split(".")])
    if not zips:
        sys.exit("Geen easy2edit-ui-kit zip in resource/components.")
    z = zipfile.ZipFile(zips[-1])
    man = json.loads(z.read("components.json"))
    css, js = z.read("components.css").decode(), z.read("components.js").decode()
    css = css.split(MARK)[0].rstrip() + "\n" + CSS
    js = js.split(JS_MARK)[0].rstrip() + "\n" + JS
    tags = {c["easy2edit_tag"] for c in COMPONENTS}
    keep = [c for c in man["components"] if c["easy2edit_tag"] not in tags]
    hero = next(c for c in COMPONENTS if c["category"] == "Hero")
    at = next((i for i, c in enumerate(keep) if c["easy2edit_tag"] == "ui-hero-slider"), len(keep) - 1)
    keep = keep[:at + 1] + [hero] + keep[at + 1:]
    at2 = max((i for i, c in enumerate(keep) if c.get("category") == "Tekst + beeld"), default=len(keep) - 1)
    man["components"] = keep[:at2 + 1] + [c for c in COMPONENTS if c is not hero] + keep[at2 + 1:]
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
