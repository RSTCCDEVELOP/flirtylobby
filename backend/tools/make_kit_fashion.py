# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the components for a fashion or lifestyle shop to the standard component set: category pills, a hero with tilted photo cards and a round badge, a promo card, video tiles with a player, numbered photo
cards, a hero with three promo cards, a cinematic video hero, a bold typographic hero and a chapter hero. Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_fashion.py     (from backend/; the order is: extra, heroes, shop, pro, living, dating, fashion, variants)"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
CSS_MARK = "/* ===== FASHION */"
JS_MARK = "/* ===== FASHION: script */"
S = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
ARROW = S.format('<path d="M5 12h14M13 6l6 6-6 6"/>')
PLAY = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M9 6.5v11l9-5.5z"/></svg>'
PAUSE = S.format('<path d="M9 6v12M15 6v12"/>')
MUTE = S.format('<path d="M4 9v6h4l5 4V5L8 9zM17 9l4 6M21 9l-4 6"/>')
ICO = {"top": S.format('<path d="M8 4l-5 4 3 3 2-1v10h8V10l2 1 3-3-5-4a4 4 0 01-8 0z"/>'), "pants": S.format('<path d="M7 3h10l1 18h-4l-2-10-2 10H6z"/>'), "dress": S.format('<path d="M9 3l3 3 3-3 1 6-2 3 3 9H7l3-9-2-3z"/>'),
       "jacket": S.format('<path d="M9 3l-5 4v14h6V9l2 2 2-2v12h6V7l-5-4-3 3z"/>'), "heart": S.format('<path d="M12 20s-7-4.4-9-9a4.6 4.6 0 018-3.4A4.6 4.6 0 0121 11c-2 4.6-9 9-9 9z"/>')}


def ph(label):
    return f'<div class="e2e-fph" role="img" aria-label="{label}"></div>'


def btns(a="Shop de collectie", b="Bekijk lookbook", light=False):
    cls = "e2e-btn--light" if light else "e2e-btn--outline"
    return f'<div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--lg">{a} {ARROW}</a><a href="#" class="e2e-btn {cls} e2e-btn--lg">{b}</a></div>'


def C(tag, name, desc, body, cat="Hero"):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": cat, "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


def vtile(n, label, t):
    return f'  <figure class="e2e-vt" data-e2e-vtile>{ph("Foto of video " + str(n))}<figcaption><span>{label}</span><i class="e2e-vt__time">{t}</i><span class="e2e-vt__ctl"><button type="button" data-vt="pause" aria-label="Pauze">{PAUSE}</button><button type="button" data-vt="mute" aria-label="Geluid uit">{MUTE}</button></span></figcaption></figure>'


COMPONENTS = [
    C("ui-category-pills", "Categorie-pillen", "Een rij afgeronde pillen met een lijn-icoon en een naam (Tops, Broeken, Jurken, Jassen, Sets, Favorieten), met links een label 'Shop per categorie' en een pijl. Voor onder een hero.",
      '<nav class="e2e-cpills" aria-label="Categorieën"><span class="e2e-cpills__lbl">Shop per categorie ' + ARROW + '</span>' + "".join(f'<a href="#" class="e2e-cpill">{ICO[i]}{n}</a>' for i, n in (("top", "Tops"), ("pants", "Broeken"), ("dress", "Jurken"), ("jacket", "Jassen"), ("pants", "Sets"), ("heart", "Favorieten"))) + "</nav>", "Strook"),
    C("ui-hero-looks", "Hero met fotocollage en badge", "Tekst links met een eyebrow, een grote kop met een streepje, tekst en twee knoppen; rechts een collage van scheve foto's met een witte rand, een handgeschreven tekst op een lint en een ronde badge (Nieuwe looks, Nu online).",
      f'''<section class="e2e-looks"><div class="e2e-looks__text"><span class="e2e-eyebrow">Nieuwe collectie</span><h1>Traditie,<br><em>modern</em><br>gedragen.</h1><i class="e2e-looks__rule" aria-hidden="true"></i><p class="e2e-lead">Eigentijdse fashion met een tijdloos karakter, ontworpen voor elke dag.</p>{btns("Shop de nieuwe collectie", "Bekijk de lookbook")}</div>
<div class="e2e-looks__photos"><div class="e2e-lk e2e-lk--a">{ph("Foto 1")}</div><div class="e2e-lk e2e-lk--b">{ph("Foto 2")}</div><div class="e2e-lk e2e-lk--c">{ph("Foto 3")}</div><span class="e2e-looks__script">Nieuwe collectie</span><span class="e2e-looks__badge">Nieuwe looks<br><small>Nu online</small></span></div></section>'''),
    C("ui-promo-card", "Promokaart", "Een schuin gekleurd vlak met een kop met een streepje, een korte tekst en een ronde pijlknop, met een foto die erachter schuift. Voor 'Maak je look compleet' of een actie naast producten.",
      f'<aside class="e2e-promo"><div class="e2e-promo__text"><h3>Maak je look compleet</h3><i class="e2e-looks__rule" aria-hidden="true"></i><p>Tijdloze items die moeiteloos te combineren zijn.</p><a href="#" class="e2e-promo__go" aria-label="Bekijk">{ARROW}</a></div><div class="e2e-promo__img">{ph("Foto")}</div></aside>', "Strook"),
    C("ui-video-tiles", "Videotegels met speler", "Hoge tegels met een foto of video, een label, de duur en een pauze- en geluidsknop. De knoppen werken als er een video in staat. Voor de zijkanten van een opening.",
      '<div class="e2e-vts">\n' + vtile(1, "01 / Collectie", "0:28") + "\n" + vtile(2, "02 / Lookbook", "0:24") + "\n</div>", "Beeld"),
    C("ui-numbered-cards", "Genummerde fotokaarten", "Drie kaarten naast elkaar: links een foto, rechts een gekleurd vlak met een groot nummer in een cursief lettertype (01, 02, 03), een kop, een zin en een link 'Bekijk looks'.",
      '<div class="e2e-ncards">' + "".join(f'<article class="e2e-ncard e2e-ncard--{k}">{ph("Foto " + n)}<div><span class="e2e-ncard__n">{n}</span><h3>{t}</h3><p>{x}</p><a href="#" class="e2e-ncard__go">Bekijk looks {ARROW}</a></div></article>' for k, n, t, x in (("a", "01", "Natuurlijke tinten", "Tijdloos, stijlvol en altijd in balans."), ("b", "02", "Rijke kleuren", "Vrouwelijk, krachtig en veelzijdig."), ("c", "03", "Moderne basics", "Eenvoudige styles met een verfijnde uitstraling."))) + "</div>", "Diensten"),
    C("ui-hero-promos", "Hero met drie promokaarten", "Links een grote foto met tekst en twee knoppen, rechts drie gestapelde kaarten met een foto, een label, een korte kop en een pijlknop. Voor een winkel met meerdere acties.",
      f'''<section class="e2e-hpro"><div class="e2e-hpro__main">{ph("Hoofdfoto")}<div class="e2e-hpro__body"><span class="e2e-eyebrow">Nieuwe collectie</span><h1>Traditie met een moderne twist.</h1><p class="e2e-lead">Tijdloze fashion, eigentijds ontworpen voor elke dag.</p>{btns("Shop de collectie", "Bekijk lookbook", True)}</div></div>
<div class="e2e-hpro__side">''' + "".join(f'<a href="#" class="e2e-hp">{ph("Foto " + str(i))}<span><small>{l}</small><b>{t}</b></span><i class="e2e-hp__go">{ARROW}</i></a>' for i, (l, t) in enumerate((("Burgundy", "Rijke tinten, moderne stijl."), ("Taupe", "Ontspannen elegantie."), ("Ivory", "Tijdloos en veelzijdig."))))
      + "</div></section>"),
    C("ui-hero-video", "Hero met video", "Een schermvullende foto of video met een grote play-knop, een eyebrow, een kop in cursief, een zin, twee knoppen en een pijl naar beneden. Voor een filmische opening.",
      f'''<section class="e2e-hvid">{ph("Achtergrond (video of foto)")}<div class="e2e-hvid__shade"></div><button type="button" class="e2e-hvid__play" aria-label="Afspelen">{PLAY}</button><div class="e2e-hvid__body"><span class="e2e-eyebrow">Nieuwe collectie</span><h1><em>Traditie met een moderne twist.</em></h1><p class="e2e-lead">Tijdloze stijlen, ontworpen voor vrouwen van nu.</p>{btns("Shop de collectie", "Bekijk video", True)}</div></section>'''),
    C("ui-hero-bold", "Hero met grote typografie", "Een foto over de volle breedte met een enorme kop in hoofdletters links, een kolom met korte woorden (Traditie, Comfort, Stijl, Voor nu) en een knop rechts. Voor een stoere, moderne opening.",
      f'''<section class="e2e-hbold">{ph("Achtergrond")}<div class="e2e-hbold__shade"></div><h1>Dress<br>your way.</h1><div class="e2e-hbold__side"><ul><li>Traditie</li><li>Comfort</li><li>Stijl</li><li>Voor nu</li></ul><a href="#" class="e2e-btn e2e-btn--light">Shop de drop {ARROW}</a></div></section>'''),
    C("ui-hero-chapter", "Hero met hoofdstukken", "Een foto met links een kop met een hoofdstuk-label (Hoofdstuk 01 / 04), tekst en een knop, en rechts een kolom met nummers en puntjes (01 tot 04) om door het verhaal te lopen.",
      f'''<section class="e2e-hchap">{ph("Achtergrond")}<div class="e2e-hchap__shade"></div><div class="e2e-hchap__body"><span class="e2e-eyebrow">Hoofdstuk 01 / 04</span><h1><em>Onze wereld</em></h1><p class="e2e-lead">Traditie, vriendschap en mode komen samen.</p><a href="#" class="e2e-btn e2e-btn--lg">Start het verhaal {ARROW}</a></div><ol class="e2e-hchap__nav" aria-label="Hoofdstukken"><li class="on"><i></i>01</li><li><i></i>02</li><li><i></i>03</li><li><i></i>04</li></ol></section>'''),
]

CSS = CSS_MARK + r"""
.e2e-fph{position:absolute;inset:0;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}.e2e-fph img,.e2e-fph video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-cpills{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;padding:.7rem 1rem;background:color-mix(in srgb,var(--e2e-primary) 8%,var(--e2e-bg));border-radius:999px 0 0 999px;color:var(--e2e-text)}
.e2e-cpills__lbl{display:inline-flex;align-items:center;gap:.5rem;font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:var(--e2e-primary);margin-right:.6rem}.e2e-cpills__lbl svg{width:1rem;height:1rem}
.e2e-cpill{display:inline-flex;align-items:center;justify-content:center;gap:.6rem;flex:1 1 7rem;padding:.55rem 1rem;border-radius:999px;background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg));color:inherit;text-decoration:none;font-size:.92rem}.e2e-cpill svg{width:1.4rem;height:1.4rem;color:var(--e2e-primary)}.e2e-cpill:hover{background:color-mix(in srgb,var(--e2e-primary) 18%,var(--e2e-bg))}
.e2e-looks{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:1.5rem;align-items:center;padding:clamp(1rem,3vw,2rem);background:linear-gradient(105deg,color-mix(in srgb,var(--e2e-primary) 12%,var(--e2e-bg)),var(--e2e-bg));color:var(--e2e-text);overflow:hidden}
.e2e-looks__text{display:flex;flex-direction:column;align-items:flex-start;gap:.8rem}.e2e-looks h1{margin:0;font-size:clamp(2.4rem,5.5vw,4.4rem);line-height:1.02}.e2e-looks h1 em{color:var(--e2e-primary)}
.e2e-looks__rule{display:block;width:5rem;height:3px;border-radius:3px;background:var(--e2e-primary);opacity:.6}
.e2e-looks__photos{position:relative;min-height:clamp(18rem,36vw,28rem)}
.e2e-lk{position:absolute;padding:.4rem;background:#fff;box-shadow:var(--e2e-shadow);overflow:hidden}.e2e-lk .e2e-fph{position:relative;inset:auto;display:block;width:100%;height:100%}
.e2e-lk--a{left:0;top:6%;width:44%;height:70%;transform:rotate(-4deg)}.e2e-lk--b{left:34%;top:0;width:40%;height:62%;transform:rotate(3deg)}.e2e-lk--c{right:2%;top:12%;width:34%;height:80%;transform:rotate(2deg)}
.e2e-looks__script{position:absolute;left:18%;bottom:4%;padding:.4rem 1rem;background:#fff;color:var(--e2e-primary);font-family:var(--font-script,"Dancing Script",cursive);font-size:1.3rem;transform:rotate(-6deg);box-shadow:var(--e2e-shadow)}
.e2e-looks__badge{position:absolute;right:0;top:20%;width:7.5rem;height:7.5rem;border-radius:50%;background:var(--e2e-primary);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;font-family:var(--font-heading,inherit);font-style:italic;font-size:1.15rem;line-height:1.1;box-shadow:var(--e2e-shadow)}.e2e-looks__badge small{font-family:var(--font-body,inherit);font-style:normal;font-size:.72rem;margin-top:.3rem}
@media (max-width:860px){.e2e-looks{grid-template-columns:1fr}}
.e2e-promo{position:relative;display:grid;grid-template-columns:1fr 1fr;min-height:13rem;background:color-mix(in srgb,var(--e2e-primary) 22%,var(--e2e-bg));color:var(--e2e-text);overflow:hidden;clip-path:polygon(0 4%,100% 0,100% 100%,0 96%)}
.e2e-promo__text{position:relative;z-index:2;display:flex;flex-direction:column;align-items:flex-start;gap:.5rem;padding:1.6rem}.e2e-promo h3{margin:0;font-size:1.7rem;font-style:italic;font-weight:400}.e2e-promo p{margin:0;font-size:.9rem}
.e2e-promo__go{margin-top:auto;width:2.6rem;height:2.6rem;border-radius:50%;background:var(--e2e-primary);color:#fff;display:inline-flex;align-items:center;justify-content:center}.e2e-promo__go svg{width:1.1rem;height:1.1rem}
.e2e-promo__img{position:relative;transform:skewX(-6deg) scale(1.1);overflow:hidden}
.e2e-vts{display:grid;gap:.8rem}.e2e-vt{position:relative;margin:0;aspect-ratio:3/4;overflow:hidden;border-radius:var(--e2e-radius-lg);color:#fff}.e2e-vt::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 60%,rgba(0,0,0,.6))}
.e2e-vt figcaption{position:absolute;z-index:2;left:.9rem;right:.9rem;bottom:.7rem;display:flex;align-items:center;gap:.6rem;font-size:.9rem}.e2e-vt figcaption>span:first-child{flex:1}.e2e-vt__time{font-style:normal;opacity:.85;font-variant-numeric:tabular-nums}
.e2e-vt__ctl{display:inline-flex;gap:.4rem}.e2e-vt__ctl button{width:2rem;height:2rem;padding:0;border-radius:50%;border:0;background:rgba(255,255,255,.22);color:#fff;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;backdrop-filter:blur(4px)}.e2e-vt__ctl svg{width:1rem;height:1rem}
.e2e-ncards{display:grid;grid-template-columns:repeat(auto-fit,minmax(18rem,1fr));gap:.8rem}.e2e-ncard{position:relative;display:grid;grid-template-columns:1fr 1fr;min-height:15rem;overflow:hidden;border-radius:calc(var(--e2e-radius-lg) - 4px);color:#fff;margin:0}.e2e-ncard .e2e-fph{position:relative;inset:auto;display:block}
.e2e-ncard>div{display:flex;flex-direction:column;gap:.4rem;padding:1.2rem;background:var(--e2e-primary)}.e2e-ncard--a>div{background:color-mix(in srgb,var(--e2e-text) 45%,var(--e2e-bg))}.e2e-ncard--c>div{background:color-mix(in srgb,var(--e2e-primary) 12%,var(--e2e-bg));color:var(--e2e-text)}
.e2e-ncard__n{font-size:2.4rem;font-style:italic;opacity:.8;line-height:1}.e2e-ncard h3{margin:0;font-size:1.3rem;font-style:italic;font-weight:400;color:inherit}.e2e-ncard p{margin:0;font-size:.85rem}.e2e-ncard__go{margin-top:auto;font-size:.72rem;letter-spacing:.1em;text-transform:uppercase;color:inherit;text-decoration:underline;display:inline-flex;gap:.4rem;align-items:center}.e2e-ncard__go svg{width:.9rem;height:.9rem}
.e2e-hpro{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:.4rem}.e2e-hpro__main{position:relative;min-height:clamp(26rem,52vw,38rem);color:#fff;display:flex;align-items:flex-end}.e2e-hpro__main::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.55),transparent 70%)}
.e2e-hpro__body{position:relative;z-index:2;display:flex;flex-direction:column;align-items:flex-start;gap:.8rem;padding:clamp(1.2rem,3vw,2.5rem);max-width:30rem}.e2e-hpro h1{margin:0;font-size:clamp(2.2rem,4.6vw,4rem);line-height:1.04;font-style:italic;color:#fff}.e2e-hpro .e2e-lead,.e2e-hpro .e2e-eyebrow{color:#fff}
.e2e-hpro__side{display:grid;grid-template-rows:repeat(3,1fr);gap:.4rem}.e2e-hp{position:relative;display:flex;align-items:center;justify-content:flex-end;gap:1rem;padding:1rem 1.2rem;min-height:9rem;overflow:hidden;background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg));color:var(--e2e-text);text-decoration:none}.e2e-hp .e2e-fph{right:auto;width:45%}.e2e-hp span{position:relative;z-index:1;display:flex;flex-direction:column;max-width:48%}.e2e-hp small{color:var(--e2e-primary);letter-spacing:.14em;text-transform:uppercase;font-size:.7rem;font-weight:700}.e2e-hp b{font-weight:400;font-size:1.15rem;line-height:1.2}
.e2e-hp__go{position:relative;z-index:1;width:2.4rem;height:2.4rem;border-radius:50%;background:#fff;color:#111;display:inline-flex;align-items:center;justify-content:center}.e2e-hp__go svg{width:1rem;height:1rem}
@media (max-width:860px){.e2e-hpro{grid-template-columns:1fr}}
.e2e-hvid,.e2e-hbold,.e2e-hchap{position:relative;display:flex;align-items:flex-end;min-height:clamp(28rem,70vh,44rem);overflow:hidden;color:#fff}
.e2e-hvid__shade,.e2e-hbold__shade,.e2e-hchap__shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.1) 30%,rgba(0,0,0,.6))}
.e2e-hvid__play{position:absolute;z-index:3;top:42%;left:50%;transform:translate(-50%,-50%);width:5rem;height:5rem;border-radius:50%;border:2px solid #fff;background:rgba(255,255,255,.14);color:#fff;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;backdrop-filter:blur(4px)}.e2e-hvid__play svg{width:1.8rem;height:1.8rem;margin-left:.2rem}
.e2e-hvid__body,.e2e-hchap__body{position:relative;z-index:2;display:flex;flex-direction:column;align-items:flex-start;gap:.8rem;padding:clamp(1.5rem,4vw,3rem);max-width:40rem}.e2e-hvid h1,.e2e-hchap h1{margin:0;font-size:clamp(2.4rem,5.4vw,4.4rem);line-height:1.05;color:#fff;font-weight:400}.e2e-hvid .e2e-lead,.e2e-hchap .e2e-lead,.e2e-hvid .e2e-eyebrow,.e2e-hchap .e2e-eyebrow{color:#fff}
.e2e-hbold{align-items:center;justify-content:space-between;padding:clamp(1.5rem,4vw,3rem)}.e2e-hbold h1{position:relative;z-index:2;margin:0;font-size:clamp(3.4rem,11vw,9rem);line-height:.88;text-transform:uppercase;font-weight:900;color:#fff;letter-spacing:-.02em}
.e2e-hbold__side{position:relative;z-index:2;display:flex;flex-direction:column;gap:1.2rem;align-items:flex-start}.e2e-hbold__side ul{list-style:none;margin:0;padding:0;text-transform:uppercase;letter-spacing:.12em;line-height:1.7;font-size:.95rem}.e2e-hbold__side svg{width:1rem;height:1rem;margin-left:.4rem}
.e2e-hchap__nav{position:absolute;z-index:3;right:1.5rem;top:50%;transform:translateY(-50%);list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:1.1rem;font-size:.8rem}.e2e-hchap__nav li{display:flex;align-items:center;gap:.6rem;opacity:.7}.e2e-hchap__nav li.on{opacity:1}.e2e-hchap__nav i{width:.6rem;height:.6rem;border-radius:50%;border:1px solid #fff}.e2e-hchap__nav li.on i{background:#fff}
@media (max-width:760px){.e2e-hbold{flex-direction:column;align-items:flex-start;justify-content:center;gap:1.5rem}.e2e-hchap__nav{flex-direction:row;top:auto;bottom:1rem;right:1rem;transform:none}}
"""

JS = JS_MARK + r"""
(function(){
  document.querySelectorAll('[data-e2e-vtile]').forEach(function(t){
    if(t.__vt)return;t.__vt=1;
    var v=t.querySelector('video');
    t.querySelectorAll('[data-vt]').forEach(function(b){b.addEventListener('click',function(){
      if(!v)return;
      if(b.getAttribute('data-vt')==='pause'){if(v.paused)v.play();else v.pause();}
      else{v.muted=!v.muted;b.setAttribute('aria-pressed',v.muted?'false':'true');}
    });});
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
