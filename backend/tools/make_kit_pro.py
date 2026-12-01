# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the components for a professional services website (law, advice, care, consultancy) to the standard component set: a dark split hero, a centred card hero, a check bar, practice cards
(a row of icon cards with a link, also tinted and as a list), a process strip, a photo band and photo tiles with a label. Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_pro.py     (from backend/; the order is: make_kit_extra.py, make_kit_heroes.py, make_kit_shop.py, make_kit_pro.py, make_kit_variants.py)"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
CSS_MARK = "/* ===== PRO: DIENSTVERLENING */"

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
ARROW = SVG.format('<path d="M5 12h14M13 6l6 6-6 6"/>')
CHECK = SVG.format('<path d="M5 12.5l4.5 4.5L19 7.5"/>')
IC = {
    "case": SVG.format('<rect x="3" y="7" width="18" height="12" rx="2"/><path d="M9 7V5h6v2M3 12h18"/>'),
    "people": SVG.format('<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.4"/><path d="M3 19a6 6 0 0112 0M15 14.5a5 5 0 016 4.5"/>'),
    "home": SVG.format('<path d="M4 11l8-7 8 7v9H4z"/><path d="M10 20v-6h4v6"/>'),
    "scale": SVG.format('<path d="M12 4v16M7 20h10M5 8h14"/><path d="M5 8l-2.5 6a3 3 0 005 0zM19 8l-2.5 6a3 3 0 005 0z"/>'),
}


def C(tag, name, desc, body, category="Content-blokken"):
    return {"easy2edit_tag": tag, "name": name, "description": desc, "group": "Content-blokken", "category": category, "html": f'<div data-easy2edit-tag="{tag}">\n{body.strip()}\n</div>'}


AREAS = [("case", "Ondernemingsrecht", "Van contracten tot geschillen. Juridische steun voor uw bedrijf."), ("people", "Arbeidsrecht", "Heldere oplossingen voor werkgevers en werknemers."),
         ("home", "Vastgoed & huurrecht", "Zekerheid bij vastgoed, huur en eigendom."), ("scale", "Geschillen & mediation", "Doelgericht naar een oplossing, in overleg of bij de rechter.")]


def cards(cls):
    return "\n".join(f'    <a href="#" class="e2e-pcard"><span class="e2e-pcard__ico">{IC[i]}</span><strong>{t}</strong><span class="e2e-pcard__txt">{x}</span><span class="e2e-pcard__go">{ARROW}</span></a>' for i, t, x in AREAS)


def head(eyebrow, title):
    return f'''  <div class="e2e-phead"><div><span class="e2e-eyebrow">{eyebrow}</span><h2>{title}</h2></div><a href="#" class="e2e-plink">Bekijk alle expertise {ARROW}</a></div>'''


def tile(n, label):
    return f'  <figure class="e2e-ptile"><div class="e2e-ptile__media" role="img" aria-label="Foto {n}"></div><figcaption>{label}</figcaption></figure>'


COMPONENTS = [
    C("ui-hero-split-dark", "Hero gesplitst, donker vlak", "Een donker tekstvlak links (eyebrow in goud, grote kop, tekst, een gouden en een tekstknop) en rechts een foto die tegen de rand valt. Voor een klassieke, betrouwbare opening.", """
<section class="e2e-sdark">
  <div class="e2e-sdark__text">
    <span class="e2e-eyebrow">Helder advies. Sterke verdediging.</span>
    <h1>Uw belangen.<br>Onze toewijding.</h1>
    <p class="e2e-lead">Praktisch advies, persoonlijke aandacht en een heldere aanpak. Samen vinden we de weg vooruit.</p>
    <div class="e2e-row"><a href="#" class="e2e-btn e2e-btn--gold e2e-btn--lg">Maak een afspraak</a><a href="#" class="e2e-plink e2e-plink--light">Onze expertise """ + ARROW + """</a></div>
  </div>
  <div class="e2e-sdark__photo" role="img" aria-label="Foto"></div>
</section>""", "Hero"),
    C("ui-hero-card-center", "Hero met gecentreerde kaart", "Een lichte, gecentreerde kaart met eyebrow, een kop met een cursief accent en een gouden streepje, tekst en twee knoppen. Bedoeld voor in het midden van fototegels.", """
<section class="e2e-ccard">
  <span class="e2e-eyebrow">Een heldere blik op complexe zaken</span>
  <h1>Recht door zee.<br><em>Met oog voor u.</em></h1>
  <i class="e2e-ccard__rule" aria-hidden="true"></i>
  <p class="e2e-lead">Juridische expertise. Strategisch inzicht. De persoonlijke benadering die het verschil maakt.</p>
  <div class="e2e-row e2e-row--center"><a href="#" class="e2e-btn e2e-btn--lg">Plan een kennismaking</a><a href="#" class="e2e-btn e2e-btn--outline e2e-btn--lg">Onze expertise</a></div>
</section>""", "Hero"),
    C("ui-check-bar", "Vinkjesbalk", "Een smalle strook op een zachte kleur met 3 tot 5 korte kernwaarden, elk met een vinkje en een lijntje ertussen.", f"""
<section class="e2e-cbar"><div class="e2e-container e2e-cbar__row">
  <span>{CHECK}Persoonlijke aandacht</span><span>{CHECK}Heldere communicatie</span><span>{CHECK}Oplossingsgericht</span><span>{CHECK}Onafhankelijk advies</span>
</div></section>""", "Strook"),
    C("ui-practice-cards", "Vakgebieden als kaarten", "Een kopregel met een link en daaronder 3 tot 4 witte kaarten met een lijn-icoon, titel, korte tekst en een pijltje. Voor rechtsgebieden, behandelingen of diensten.", f"""
<section class="e2e-practice">
{head("Waar wij u bij helpen", "Onze rechtsgebieden")}
  <div class="e2e-pgrid">
{cards("")}
  </div>
</section>""", "Diensten"),
    C("ui-practice-tint", "Vakgebieden, getint", "Dezelfde vakgebieden als kaarten in twee kolommen op een zachte kleur, zonder rand, voor een rustiger en luxer beeld.", f"""
<section class="e2e-practice e2e-practice--tint">
{head("Onze specialismen", "Kennis die verder helpt.")}
  <div class="e2e-pgrid e2e-pgrid--2">
{cards("")}
  </div>
</section>""", "Diensten"),
    C("ui-practice-list", "Vakgebieden als lijst", "Vakgebieden in twee kolommen als regels met een icoon, titel, korte tekst en een pijltje, gescheiden door dunne lijnen. Voor een open, moderne uitstraling.", f"""
<section class="e2e-practice e2e-practice--list">
  <div class="e2e-phead"><div><span class="e2e-eyebrow">Rechtsgebieden</span><h2>Waar kunnen we u mee helpen?</h2></div></div>
  <div class="e2e-pgrid e2e-pgrid--2">
{cards("")}
  </div>
</section>""", "Diensten"),
    C("ui-process-strip", "Stappenstrook", "Een smalle strook met 4 stappen naast elkaar, elk met een kop in een lettertype met schreef en een klein nummer (Luisteren 01, Analyseren 02 ...).", """
<section class="e2e-pstrip"><div class="e2e-pstrip__row">
  <div><span>Luisteren</span><small>01</small></div><div><span>Analyseren</span><small>02</small></div><div><span>Handelen</span><small>03</small></div><div><span>Samen verder</span><small>04</small></div>
</div></section>""", "Strook"),
    C("ui-photo-band", "Fotoband met tekst", "Een brede band met links een foto, in het midden een kop met een korte tekst en rechts een knop, op een donkere kleur. Voor een uitnodiging om het team te ontmoeten.", """
<section class="e2e-pband">
  <div class="e2e-pband__photo" role="img" aria-label="Foto"></div>
  <div class="e2e-pband__text"><span class="e2e-eyebrow">De mens achter het recht</span><h2>Een advocaat die naast u staat.</h2><p>Maak kennis met de mensen achter ons kantoor.</p></div>
  <a href="#" class="e2e-btn e2e-btn--gold">Ontmoet ons team</a>
</section>""", "Strook"),
    C("ui-photo-tiles", "Fototegels met label", "Hoge foto's onder elkaar met een label met nummer (01 / Ons kantoor) in een donker vlakje linksonder. Voor de zijkanten van een premium opening.", f"""
<div class="e2e-ptiles">
{tile(1, "01 / Ons kantoor")}
{tile(2, "03 / Onze mensen")}
</div>""", "Beeld"),
]

CSS = CSS_MARK + r"""
.e2e-btn--gold{background:var(--e2e-secondary);border-color:var(--e2e-secondary);color:var(--e2e-primary)}
.e2e-btn--gold:hover{filter:brightness(1.06)}
.e2e-plink{display:inline-flex;align-items:center;gap:.45rem;color:var(--e2e-primary);font-weight:600;text-decoration:none}
.e2e-plink svg{width:1.1rem;height:1.1rem}.e2e-plink--light{color:#fff}
.e2e-sdark{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);min-height:clamp(24rem,60vh,34rem);background:var(--e2e-primary);color:#fff}
.e2e-sdark__text{display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:1rem;padding:clamp(1.5rem,5vw,4rem)}
.e2e-sdark h1{font-size:clamp(2.4rem,5.5vw,4.4rem);line-height:1.05;margin:0;color:#fff;font-weight:400}
.e2e-sdark .e2e-eyebrow{color:var(--e2e-secondary)}.e2e-sdark .e2e-lead{color:rgba(255,255,255,.86);max-width:30rem}
.e2e-sdark .e2e-row{align-items:center;gap:1.4rem}
.e2e-sdark__photo{position:relative;min-height:16rem;background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}
.e2e-sdark__photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
@media (max-width:760px){.e2e-sdark{grid-template-columns:1fr}.e2e-sdark__photo{order:-1}}
.e2e-ccard{max-width:46rem;margin-inline:auto;padding:clamp(1.5rem,4vw,3rem);text-align:center;background:var(--e2e-bg);color:var(--e2e-text);border-radius:var(--e2e-radius-lg);display:flex;flex-direction:column;align-items:center;gap:.9rem}
.e2e-ccard h1{font-size:clamp(2.2rem,5vw,3.8rem);line-height:1.08;margin:0;font-weight:400}.e2e-ccard h1 em{font-style:italic}
.e2e-ccard__rule{display:block;width:4.5rem;height:2px;background:var(--e2e-secondary)}
.e2e-row--center{justify-content:center}
.e2e-cbar{background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg));color:var(--e2e-text)}
.e2e-cbar__row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.6rem 0;padding-block:1rem}
.e2e-cbar__row>span{flex:1 1 12rem;display:flex;align-items:center;justify-content:center;gap:.6rem;padding-inline:1rem;font-weight:600;font-size:.92rem}
.e2e-cbar__row>span+span{border-left:1px solid color-mix(in srgb,var(--e2e-text) 18%,transparent)}
.e2e-cbar svg{width:1.1rem;height:1.1rem;color:var(--e2e-primary)}
@media (max-width:760px){.e2e-cbar__row>span{flex-basis:46%;justify-content:flex-start}.e2e-cbar__row>span+span{border-left:0}}
.e2e-practice{padding-block:clamp(1.5rem,4vw,3rem)}
.e2e-phead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:.8rem 2rem;margin-bottom:1.4rem}
.e2e-phead h2{margin:.2rem 0 0;font-size:clamp(1.8rem,3.6vw,2.8rem);font-weight:400}
.e2e-pgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:1rem}
.e2e-pgrid--2{grid-template-columns:repeat(2,minmax(0,1fr))}
.e2e-pcard{position:relative;display:flex;flex-direction:column;gap:.4rem;padding:1.3rem 1.3rem 1rem;background:#fff;color:var(--e2e-text);border:1px solid var(--e2e-border,rgba(0,0,0,.12));border-radius:calc(var(--e2e-radius-lg) - 4px);text-decoration:none}
.e2e-pcard__ico svg{width:1.8rem;height:1.8rem;color:var(--e2e-primary)}.e2e-pcard strong{font-size:1.1rem}.e2e-pcard__txt{color:var(--e2e-muted);font-size:.92rem}
.e2e-pcard__go{align-self:flex-end;margin-top:auto;color:var(--e2e-primary)}.e2e-pcard__go svg{width:1.1rem;height:1.1rem}
.e2e-practice--tint .e2e-pcard{background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg));border-color:transparent}
.e2e-practice--list .e2e-pgrid{gap:0 3rem}
.e2e-practice--list .e2e-pcard{display:grid;grid-template-columns:auto 1fr auto;grid-template-areas:"i t g" "i x g";column-gap:1rem;align-items:center;background:transparent;border:0;border-top:1px solid var(--e2e-border,rgba(0,0,0,.14));border-radius:0;padding:1rem 0}
.e2e-practice--list .e2e-pcard__ico{grid-area:i}.e2e-practice--list .e2e-pcard strong{grid-area:t}.e2e-practice--list .e2e-pcard__txt{grid-area:x}.e2e-practice--list .e2e-pcard__go{grid-area:g;margin:0}
@media (max-width:760px){.e2e-pgrid--2{grid-template-columns:1fr}}
.e2e-pstrip{background:color-mix(in srgb,var(--e2e-primary) 10%,var(--e2e-bg));color:var(--e2e-text)}
.e2e-pstrip__row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
.e2e-pstrip__row>div{display:flex;justify-content:space-between;align-items:baseline;gap:.6rem;padding:1.3rem 1.4rem}
.e2e-pstrip__row>div+div{border-left:1px solid color-mix(in srgb,var(--e2e-text) 18%,transparent)}
.e2e-pstrip span{font-family:var(--font-heading,inherit);font-size:clamp(1.1rem,2vw,1.5rem)}.e2e-pstrip small{font-size:.72rem;color:var(--e2e-primary);font-weight:700}
@media (max-width:760px){.e2e-pstrip__row{grid-template-columns:repeat(2,1fr)}}
.e2e-pband{display:grid;grid-template-columns:minmax(7rem,.5fr) minmax(0,2fr) auto;align-items:center;gap:1.5rem;background:var(--e2e-primary);color:#fff;padding-right:clamp(1rem,3vw,2rem)}
.e2e-pband__photo{position:relative;align-self:stretch;min-height:8rem;background:linear-gradient(145deg,var(--e2e-accent),var(--e2e-primary))}
.e2e-pband__photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-pband__text{padding-block:1.4rem}.e2e-pband h2{margin:.2rem 0;color:#fff;font-weight:400;font-size:clamp(1.4rem,3vw,2.2rem)}.e2e-pband p{margin:0;color:rgba(255,255,255,.85)}.e2e-pband .e2e-eyebrow{color:var(--e2e-secondary)}
@media (max-width:760px){.e2e-pband{grid-template-columns:1fr;padding:0 1rem 1.2rem}.e2e-pband__photo{min-height:11rem;margin-inline:-1rem}}
.e2e-ptiles{display:grid;gap:.8rem}
.e2e-ptile{position:relative;margin:0;aspect-ratio:4/5;overflow:hidden;border-radius:var(--e2e-radius-lg);background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}
.e2e-ptile__media{position:absolute;inset:0}.e2e-ptile__media img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-ptile figcaption{position:absolute;left:0;bottom:.9rem;padding:.4rem .9rem;background:var(--e2e-primary);color:#fff;font-size:.9rem;font-weight:600;border-radius:0 6px 6px 0}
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
