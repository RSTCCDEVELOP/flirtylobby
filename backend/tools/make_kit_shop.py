# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the shop-front components to the standard component set: a hero slider (2 to 12 slides with their own photo, text and buttons, a counter "01 / 03", dots and
automatic play) and a USP bar (a narrow strip with 3 to 5 short promises, each with a single-colour icon). Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_shop.py     (from backend/; the order is: make_kit_extra.py, make_kit_heroes.py, make_kit_shop.py, make_kit_variants.py)

A picture is a role="img" element (a picture place: the slot of the page format). Only the tokens of the kit (--e2e-*) are used and the icons use currentColor."""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
CSS_MARK = "/* ===== SHOP: HERO SLIDER EN USP-BALK */"
JS_MARK = "/* ===== SHOP: script */"

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
HEART = SVG.format('<path d="M12 20s-7-4.4-9-9a4.6 4.6 0 018-3.4A4.6 4.6 0 0121 11c-2 4.6-9 9-9 9z"/>')
ICONS = {
    "truck": SVG.format('<path d="M3 6h11v10H3zM14 9h4l3 3v4h-7z"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>'),
    "refresh": SVG.format('<path d="M20 11a8 8 0 00-14-4L4 9M4 4v5h5M4 13a8 8 0 0014 4l2-2M20 20v-5h-5"/>'),
    "leaf": SVG.format('<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15M5 19l8-8"/>'),
    "heart": SVG.format('<path d="M12 20s-7-4.4-9-9a4.6 4.6 0 018-3.4A4.6 4.6 0 0121 11c-2 4.6-9 9-9 9z"/>'),
}


def C(tag, name, desc, body, category=None):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": category or ("Hero" if "hero" in tag else "Strook"), "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


def slide(n, on, eyebrow, title, lead):
    return f"""    <div class="e2e-heroslide e2e-hero e2e-hero--image{' is-on' if on else ''}">
      <div class="e2e-herobg" role="img" aria-label="Achtergrondfoto {n}"></div>
      <div class="e2e-hero__shade"></div>
      <div class="e2e-container e2e-hero__body">
        <span class="e2e-eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p class="e2e-lead">{lead}</p>
        <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg">Primaire actie</a><a href="#" class="e2e-btn e2e-btn--light e2e-btn--lg">Meer weten</a></div>
      </div>
    </div>"""


def usp(icon, text):
    return f'<div class="e2e-usp__item">{ICONS[icon]}<span>{text}</span></div>'


COMPONENTS = [
    C("ui-hero-slider", "Hero met slider", "Een grote foto met tekst en knoppen die wisselt tussen 2 tot 12 slides, met een teller (01 / 03), puntjes en automatisch doorlopen. Elke slide heeft een eigen foto, kop, tekst en knoppen.", f"""
<section class="e2e-heroslider" data-e2e-heroslider data-interval="6000">
{slide(1, True, "Nieuwe collectie", "Een krachtige kop met <span>accent</span>", "Een korte, heldere zin over de eerste slide.")}
{slide(2, False, "Uitgelicht", "De tweede slide vertelt iets anders", "Een korte zin die bij de tweede foto past.")}
{slide(3, False, "Aanbieding", "Een derde slide voor een actie", "Een korte zin over de actie of aanbieding.")}
  <div class="e2e-heroslider__nav">
    <span class="e2e-heroslider__count">01 / 03</span>
    <div class="e2e-heroslider__dots"><button type="button" class="on" aria-label="Slide 1"></button><button type="button" aria-label="Slide 2"></button><button type="button" aria-label="Slide 3"></button></div>
  </div>
</section>"""),
    C("ui-usp-bar", "USP-balk", "Een smalle strook met 3 tot 5 korte beloftes met een icoon (gratis verzending, bedenktijd, duurzaam, met zorg gekozen), met een lijntje tussen de items.", f"""
<section class="e2e-usp">
  <div class="e2e-container e2e-usp__row">
    {usp("truck", "Gratis verzending vanaf € 75")}
    {usp("refresh", "14 dagen bedenktijd")}
    {usp("leaf", "Duurzame en verantwoorde keuzes")}
    {usp("heart", "Met zorg geselecteerd")}
  </div>
</section>"""),
]

def showcase_card(name, price, tilt):
    return f'''    <article class="e2e-showcase__card" style="--tilt:{tilt}deg"><div class="e2e-showcase__img" role="img" aria-label="Productfoto {name}"></div><button type="button" class="e2e-heart" aria-label="Bewaar in verlanglijst">{HEART}</button><strong>{name}</strong><span>{price}</span></article>'''


def tile(n, label, pct):
    return f'''  <figure class="e2e-tile"><div class="e2e-tile__media" role="img" aria-label="Foto of video {n}"></div><span class="e2e-tile__play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 6.5v11l9-5.5z"/></svg></span><figcaption><span class="e2e-tile__label">{label}</span><i class="e2e-tile__bar"><b style="width:{pct}%"></b></i></figcaption></figure>'''


COMPONENTS += [
    C("ui-hero-showcase", "Hero met zwevende productkaarten", "Een foto met links een tekstvlak met een schuine rand (eyebrow, kop, tekst, twee knoppen), een handgeschreven tekst schuin over de foto en drie schuin staande productkaarten met een hartje die onderaan over de foto vallen.", f"""
<section class="e2e-showcase">
  <div class="e2e-showcase__photo" role="img" aria-label="Achtergrondfoto"></div>
  <div class="e2e-showcase__panel">
    <span class="e2e-eyebrow">Nieuwe collectie</span>
    <h1>Een krachtige kop met <span>accent</span></h1>
    <p class="e2e-lead">Een korte, heldere zin over de collectie of het aanbod.</p>
    <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg">Ontdek de collectie</a><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--lg">Bekijk lookbook</a></div>
  </div>
  <p class="e2e-showcase__script">Nieuwe stijlen<br>Nu online</p>
  <div class="e2e-showcase__cards">
{showcase_card("Relaxed Top", "€ 49,95", -6)}
{showcase_card("Co-ord Set", "€ 89,95", 0)}
{showcase_card("Gestreepte Top", "€ 59,95", 5)}
  </div>
</section>"""),
    C("ui-hero-arch", "Hero met foto in een boog", "Een lichte kaart met links de tekst (eyebrow tussen twee lijnen, kop, tekst, twee knoppen) en rechts een foto in de vorm van een boog, voor een rustige, premium opening.", """
<section class="e2e-arch">
  <div class="e2e-arch__text">
    <span class="e2e-eyebrow e2e-arch__eyebrow">Nieuwe collectie</span>
    <h1>Een elegante kop in <span>twee regels</span></h1>
    <p class="e2e-lead">Een korte, heldere zin over de collectie of het aanbod.</p>
    <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg">Shop de collectie</a><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--lg">Bekijk lookbook</a></div>
  </div>
  <div class="e2e-arch__photo" role="img" aria-label="Foto in een boog"></div>
</section>"""),
    C("ui-split-diagonal", "Tekst en foto met schuine rand", "Een brede foto links met een schuine rand naar het tekstvlak rechts (eyebrow, kop, tekst, knop) op een zachte kleur met een grote lijntekening van een hart.", f"""
<section class="e2e-diag">
  <div class="e2e-diag__photo" role="img" aria-label="Foto"></div>
  <div class="e2e-diag__text">
    <span class="e2e-eyebrow">Het verhaal</span>
    <h2>Een kop die het verhaal vertelt</h2>
    <p class="e2e-lead">Twee of drie zinnen over wie je bent en waar je voor staat.</p>
    <a href="#" class="e2e-btn">Ontdek ons verhaal</a>
  </div>
  <div class="e2e-diag__heart" aria-hidden="true">{HEART}</div>
</section>""", "Hero"),
    C("ui-media-tiles", "Foto- en videotegels", "Hoge tegels onder elkaar of naast elkaar met een foto of video, een play-knop, een label met nummer (01 / Collectie) en een dun voortgangslijntje. Voor de zijkanten van een premium opening of een lookbook.", f"""
<div class="e2e-tiles">
{tile(1, "01 / Collectie", 35)}
{tile(2, "02 / Lookbook", 20)}
</div>""", "Beeld"),
]


CSS = CSS_MARK + r"""
.e2e-heroslider{position:relative;display:grid;overflow:hidden;background:var(--e2e-accent)}
.e2e-heroslider>.e2e-heroslide{grid-area:1/1;opacity:0;visibility:hidden;transition:opacity .7s ease,visibility .7s}
.e2e-heroslider>.e2e-heroslide.is-on{opacity:1;visibility:visible;z-index:1}
.e2e-heroslider__nav{position:absolute;right:clamp(1rem,4vw,3rem);bottom:1.2rem;z-index:5;display:flex;flex-direction:column;align-items:flex-end;gap:.55rem;color:#fff}
.e2e-heroslider__count{font-size:.9rem;font-variant-numeric:tabular-nums;letter-spacing:.04em}
.e2e-heroslider__dots{display:flex;gap:.45rem}
.e2e-heroslider__dots button{width:.65rem;height:.65rem;padding:0;border-radius:50%;border:1px solid #fff;background:transparent;cursor:pointer;opacity:.7}
.e2e-heroslider__dots button.on{background:#fff;opacity:1}
.e2e-usp{background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));color:var(--e2e-text)}
.e2e-usp__row{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.6rem 0;padding-block:.9rem}
.e2e-usp__item{flex:1 1 14rem;display:flex;align-items:center;justify-content:center;gap:.6rem;padding-inline:1rem;font-size:.92rem;text-align:left}
.e2e-usp__item+.e2e-usp__item{border-left:1px solid color-mix(in srgb,var(--e2e-text) 18%,transparent)}
.e2e-usp__item svg{flex:none;width:1.6rem;height:1.6rem;color:var(--e2e-primary)}
@media (max-width:760px){.e2e-usp__item{flex-basis:46%;justify-content:flex-start}.e2e-usp__item+.e2e-usp__item{border-left:0}}
@media (prefers-reduced-motion:reduce){.e2e-heroslider>.e2e-heroslide{transition:none}}
.e2e-heart{position:absolute;top:.5rem;right:.5rem;width:1.9rem;height:1.9rem;padding:0;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:var(--e2e-text);cursor:pointer}
.e2e-heart svg{width:1.05rem;height:1.05rem}
.e2e-showcase{position:relative;display:grid;min-height:clamp(30rem,82vh,46rem);overflow:hidden;background:var(--e2e-accent)}
.e2e-showcase__photo{position:absolute;inset:0;z-index:0;background:linear-gradient(145deg,var(--e2e-primary),color-mix(in srgb,var(--e2e-primary) 40%,var(--e2e-accent)) 60%,var(--e2e-accent))}
.e2e-showcase__photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-showcase__panel{position:relative;z-index:2;width:min(52%,38rem);padding:clamp(2rem,5vw,4rem) clamp(5rem,12vw,9rem) clamp(2rem,5vw,4rem) clamp(1.5rem,5vw,4rem);background:color-mix(in srgb,var(--e2e-primary) 12%,var(--e2e-bg));color:var(--e2e-text);clip-path:polygon(0 0,100% 0,78% 100%,0 100%);display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:.9rem}
.e2e-showcase__panel h1{font-size:clamp(2.2rem,5vw,3.8rem);line-height:1.05;margin:0}
.e2e-showcase__panel h1 span{color:var(--e2e-primary);font-style:italic}
.e2e-showcase__script{position:absolute;z-index:3;top:12%;right:6%;margin:0;color:#fff;font-family:var(--font-script,"Dancing Script","Brush Script MT",cursive);font-size:clamp(1.4rem,3vw,2.4rem);line-height:1.15;text-align:center;transform:rotate(-8deg);text-shadow:0 1px 8px rgba(0,0,0,.35)}
.e2e-showcase__cards{position:absolute;z-index:3;right:clamp(1rem,4vw,3rem);bottom:-1.2rem;display:flex;gap:clamp(.6rem,1.5vw,1.2rem);align-items:flex-end}
.e2e-showcase__card{position:relative;width:clamp(8rem,13vw,11rem);padding:.4rem .4rem .7rem;background:var(--e2e-bg);color:var(--e2e-text);border-radius:var(--e2e-radius-lg);box-shadow:var(--e2e-shadow);transform:rotate(var(--tilt,0deg));display:flex;flex-direction:column;gap:.15rem;font-size:.85rem}
.e2e-showcase__card .e2e-showcase__img{position:relative;aspect-ratio:3/4;border-radius:calc(var(--e2e-radius-lg) - 2px);overflow:hidden;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent));margin-bottom:.35rem}
.e2e-showcase__img img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-showcase__card strong{padding-inline:.3rem}.e2e-showcase__card span{padding-inline:.3rem;color:var(--e2e-muted)}
@media (max-width:760px){.e2e-showcase{min-height:0;grid-template-rows:auto auto}.e2e-showcase__photo{position:relative;min-height:16rem;grid-row:1}.e2e-showcase__panel{grid-row:2;width:100%;clip-path:none;padding:1.5rem}.e2e-showcase__script{top:1rem;right:1rem}.e2e-showcase__cards{position:relative;grid-row:3;right:auto;bottom:auto;padding:1rem;overflow-x:auto}}
.e2e-arch{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:clamp(1rem,3vw,2.5rem);align-items:end;padding:clamp(1.5rem,4vw,3rem) clamp(1.5rem,4vw,3rem) 0;background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));color:var(--e2e-text);border-radius:var(--e2e-radius-lg);overflow:hidden}
.e2e-arch__text{align-self:center;padding-bottom:clamp(1.5rem,4vw,3rem);display:flex;flex-direction:column;align-items:flex-start;gap:.9rem}
.e2e-arch__text h1{font-size:clamp(2.2rem,5vw,4rem);line-height:1.05;margin:0}.e2e-arch__text h1 span{color:var(--e2e-primary);font-style:italic}
.e2e-arch__eyebrow{display:flex;align-items:center;gap:.8rem;width:100%}
.e2e-arch__eyebrow::before,.e2e-arch__eyebrow::after{content:"";flex:0 1 3rem;height:1px;background:currentColor;opacity:.5}
.e2e-arch__photo{position:relative;aspect-ratio:3/4;border-radius:999px 999px 0 0;overflow:hidden;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}
.e2e-arch__photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
@media (max-width:760px){.e2e-arch{grid-template-columns:1fr}.e2e-arch__photo{max-width:18rem;justify-self:center}}
.e2e-diag{position:relative;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);min-height:clamp(22rem,58vh,34rem);overflow:hidden;background:color-mix(in srgb,var(--e2e-primary) 12%,var(--e2e-bg));color:var(--e2e-text)}
.e2e-diag__photo{position:relative;clip-path:polygon(0 0,100% 0,86% 100%,0 100%);background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent));min-height:16rem}
.e2e-diag__photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-diag__text{position:relative;z-index:1;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:.9rem;padding:clamp(1.5rem,4vw,3.5rem)}
.e2e-diag__heart{position:absolute;right:-2rem;bottom:-2rem;width:clamp(10rem,22vw,18rem);color:var(--e2e-primary);opacity:.18;pointer-events:none}.e2e-diag__heart svg{width:100%;height:100%;stroke-width:1}
@media (max-width:760px){.e2e-diag{grid-template-columns:1fr}.e2e-diag__photo{clip-path:none}}
.e2e-tiles{display:grid;gap:1rem}
.e2e-tile{position:relative;margin:0;aspect-ratio:4/5;border-radius:var(--e2e-radius-lg);overflow:hidden;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent));color:#fff}
.e2e-tile__media{position:absolute;inset:0}.e2e-tile__media img,.e2e-tile__media video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-tile::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 55%,rgba(0,0,0,.55))}
.e2e-tile__play{position:absolute;z-index:2;top:50%;left:50%;transform:translate(-50%,-50%);width:3rem;height:3rem;display:inline-flex;align-items:center;justify-content:center;border-radius:50%;border:1.5px solid #fff;background:rgba(255,255,255,.18);backdrop-filter:blur(4px)}
.e2e-tile__play svg{width:1.2rem;height:1.2rem;margin-left:.12rem}
.e2e-tile figcaption{position:absolute;z-index:2;left:1rem;right:1rem;bottom:.9rem;display:flex;flex-direction:column;gap:.45rem}
.e2e-tile__label{font-size:.95rem}.e2e-tile__bar{display:block;height:2px;background:rgba(255,255,255,.35);border-radius:2px}.e2e-tile__bar b{display:block;height:100%;background:#fff;border-radius:2px}
"""

JS = JS_MARK + r"""
(function(){
  document.querySelectorAll('[data-e2e-heroslider]').forEach(function(s){
    if(s.__e2eHs)return;s.__e2eHs=1;
    var sl=[].slice.call(s.querySelectorAll('.e2e-heroslide')),dots=[].slice.call(s.querySelectorAll('.e2e-heroslider__dots button')),cnt=s.querySelector('.e2e-heroslider__count'),i=0,t=null;
    function p2(n){return n<10?'0'+n:''+n;}
    function go(n){i=(n+sl.length)%sl.length;sl.forEach(function(x,k){x.classList.toggle('is-on',k===i);});dots.forEach(function(d,k){d.classList.toggle('on',k===i);d.setAttribute('aria-current',k===i?'true':'false');});if(cnt)cnt.textContent=p2(i+1)+' / '+p2(sl.length);}
    function stop(){if(t){clearInterval(t);t=null;}}
    function play(){stop();var ms=Number(s.getAttribute('data-interval'))||0;if(ms>0&&sl.length>1&&!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches))t=setInterval(function(){go(i+1);},ms);}
    dots.forEach(function(d,k){d.addEventListener('click',function(){go(k);play();});});
    s.addEventListener('mouseenter',stop);s.addEventListener('mouseleave',play);
    go(0);play();
  });
})();
"""


def main():
    zips = sorted(LIB.glob(f"{KEY}-*.zip"))
    if not zips:
        sys.exit("Geen easy2edit-ui-kit zip in resource/components.")
    z = zipfile.ZipFile(zips[-1])
    man = json.loads(z.read("components.json"))
    css, js = z.read("components.css").decode(), z.read("components.js").decode()
    css = css.split(CSS_MARK)[0].rstrip() + "\n" + CSS
    js = js.split(JS_MARK)[0].rstrip() + "\n" + JS
    tags = {c["easy2edit_tag"] for c in COMPONENTS}
    keep = [c for c in man["components"] if c["easy2edit_tag"] not in tags]
    last = max((i for i, c in enumerate(keep) if c.get("category") == "Hero"), default=len(keep) - 1)  # the slider stands with the other heroes, the bar right after them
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
