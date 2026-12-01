# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Adds the component for a dating or community opening to the standard component set: a hero in a rounded soft panel with the text on the left and two tall portrait cards with a name label on the right.
Writes the next version of resource/components/easy2edit-ui-kit-<version>.zip.

  venv/bin/python tools/make_kit_dating.py     (from backend/; the order is: extra, heroes, shop, pro, living, dating, variants)"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "resource" / "components"
KEY = "easy2edit-ui-kit"
CSS_MARK = "/* ===== DATING: HERO MET PROFIELKAARTEN */"
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def card(n, label):
    return f'    <figure class="e2e-pcrd"><div class="e2e-pcrd__media" role="img" aria-label="Portret {n}"></div><figcaption>{label}</figcaption></figure>'


COMPONENTS = [{"easy2edit_tag": "ui-hero-profiles", "name": "Hero met profielkaarten", "description": "Een hero in een afgerond zacht vlak: links een eyebrow, een grote kop, tekst en een knop; rechts twee hoge portretkaarten met een wit naamlabel onderin (naam en beroep). Voor dating, community of een ledenwebsite.",
               "group": "Content-blokken", "category": "Hero", "html": f'''<div data-easy2edit-tag="ui-hero-profiles">
<section class="e2e-hprof">
  <div class="e2e-hprof__text">
    <span class="e2e-eyebrow">Een match die bij je leven past</span>
    <h1>Grootse plannen.<br>Echte connecties.</h1>
    <p class="e2e-lead">Een korte, heldere zin over wie je helpt en waarom.</p>
    <a href="#" class="e2e-btn e2e-btn--lg">Ontdek jouw match {ARROW}</a>
  </div>
  <div class="e2e-hprof__cards">
{card(1, "Sophie · Ondernemer")}
{card(2, "Mark · Ondernemer")}
  </div>
</section>
</div>'''}]

CSS = CSS_MARK + r"""
.e2e-hprof{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:clamp(1rem,3vw,2.5rem);align-items:center;padding:clamp(1.2rem,3vw,2.2rem);background:color-mix(in srgb,var(--e2e-primary) 14%,var(--e2e-bg));color:var(--e2e-text);border-radius:calc(var(--e2e-radius-lg) + 6px)}
.e2e-hprof__text{display:flex;flex-direction:column;align-items:flex-start;gap:.9rem}
.e2e-hprof h1{margin:0;font-size:clamp(2.2rem,5vw,3.8rem);line-height:1.05}
.e2e-hprof .e2e-btn svg{width:1.1rem;height:1.1rem;margin-left:.4rem;vertical-align:-3px}
.e2e-hprof__cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}
.e2e-pcrd{position:relative;margin:0;aspect-ratio:3/4;overflow:hidden;border-radius:var(--e2e-radius-lg);background:linear-gradient(145deg,var(--e2e-primary),var(--e2e-accent))}
.e2e-pcrd__media{position:absolute;inset:0}.e2e-pcrd__media img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.e2e-pcrd figcaption{position:absolute;left:.7rem;right:.7rem;bottom:.7rem;padding:.55rem .9rem;background:var(--e2e-bg);color:var(--e2e-text);border-radius:999px;font-size:.88rem;font-weight:600}
@media (max-width:760px){.e2e-hprof{grid-template-columns:1fr}}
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
