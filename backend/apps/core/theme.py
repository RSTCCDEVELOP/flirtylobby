# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""
Single source of truth for the configurable design ("Vormgeving").

SCHEMA drives: validation, defaults, the generated CSS and the admin form.
To make something configurable: add a field here and use its CSS variable in the frontend.
"""
import re

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

_SYSTEM = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'


_W = "400;500;600;700;800"  # the weights that are loaded from Google Fonts; a font that does not have all of them lists its own


def _font(name, google=True, serif=False, w=_W, mono=False):
    fallback = "ui-monospace, monospace" if mono else "Georgia, serif" if serif else "system-ui, sans-serif"
    return {"value": name, "label": name, "css": f'"{name}", {fallback}', "google": name if google else None, "wght": w}


FONTS = [
    {"value": "System", "label": "Systeemlettertype", "css": _SYSTEM, "google": None},
    {"value": "San Francisco", "label": "San Francisco (Apple)", "google": None,
     "css": '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", system-ui, sans-serif'},
    {"value": "Segoe UI", "label": "Segoe UI (Windows)", "google": None,
     "css": '"Segoe UI Variable", "Segoe UI", system-ui, Roboto, sans-serif'},
    {"value": "Arial", "label": "Arial", "google": None, "css": 'Arial, "Helvetica Neue", Helvetica, sans-serif'},
    {"value": "Verdana", "label": "Verdana", "google": None, "css": 'Verdana, Geneva, Tahoma, sans-serif'},
    {"value": "Sans-serif", "label": "Sans-serif (standaard)", "google": None, "css": "sans-serif"},
    {"value": "Helvetica", "label": "Helvetica", "google": None, "css": '"Helvetica Neue", Helvetica, Arial, sans-serif'},
    {"value": "Tahoma", "label": "Tahoma", "google": None, "css": 'Tahoma, Verdana, Geneva, sans-serif'},
    {"value": "Trebuchet MS", "label": "Trebuchet MS", "google": None, "css": '"Trebuchet MS", Tahoma, sans-serif'},
    {"value": "Times New Roman", "label": "Times New Roman", "google": None, "css": '"Times New Roman", Times, serif'},
    {"value": "Georgia", "label": "Georgia", "google": None, "css": 'Georgia, "Times New Roman", serif'},
    {"value": "Courier New", "label": "Courier New", "google": None, "css": '"Courier New", Courier, monospace'},
        _font("Inter"), _font("Poppins"), _font("Roboto"), _font("Open Sans"), _font("Montserrat"),
    _font("Lato", w="400;700"), _font("Nunito"), _font("Playfair Display", serif=True), _font("Merriweather", serif=True),
    # more fonts: sans serif
    _font("Raleway"), _font("Work Sans"), _font("DM Sans"), _font("Manrope"), _font("Outfit"), _font("Plus Jakarta Sans"), _font("Space Grotesk", w="400;500;600;700"),
    _font("Rubik"), _font("Karla"), _font("Mulish"), _font("Source Sans 3"), _font("Noto Sans"), _font("Fira Sans"), _font("Josefin Sans", w="400;500;600;700"),
    _font("Quicksand", w="400;500;600;700"), _font("Barlow"), _font("Barlow Condensed", w="400;500;600;700"), _font("Archivo"), _font("Libre Franklin"), _font("Oswald", w="400;500;600;700"), _font("Montserrat Alternates"),
    # serif
    _font("Lora", serif=True, w="400;500;600;700"), _font("Crimson Pro", serif=True), _font("Source Serif 4", serif=True), _font("Noto Serif", serif=True), _font("Bitter", serif=True),
    _font("Roboto Slab", serif=True), _font("Spectral", serif=True), _font("Fraunces", serif=True), _font("Cormorant Garamond", serif=True, w="400;500;600;700"),
    _font("Libre Baskerville", serif=True, w="400;700"), _font("PT Serif", serif=True, w="400;700"), _font("DM Serif Display", serif=True, w="400"), _font("Abril Fatface", serif=True, w="400"),
    # display, handwriting and monospace
    _font("Bebas Neue", w="400"), _font("Pacifico", w="400"), _font("Dancing Script", w="400;500;600;700"), _font("Lobster", w="400"),
    _font("JetBrains Mono", mono=True, w="400;500;600;700;800"), _font("IBM Plex Mono", mono=True, w="400;500;600;700"),
]

SHADOWS = [
    {"value": "none", "label": "Geen", "css": "none"},
    {"value": "soft", "label": "Zacht",
     "css": "0 1px 2px rgba(16,24,40,.05), 0 4px 16px rgba(16,24,40,.05)",
     "dark": "0 1px 2px rgba(0,0,0,.4), 0 4px 16px rgba(0,0,0,.3)"},
    {"value": "strong", "label": "Sterk",
     "css": "0 2px 4px rgba(16,24,40,.08), 0 12px 32px rgba(16,24,40,.14)",
     "dark": "0 2px 4px rgba(0,0,0,.5), 0 12px 32px rgba(0,0,0,.5)"},
]

MODES = [
    {"value": "system", "label": "Volgt het apparaat van de bezoeker", "css": ""},
    {"value": "light", "label": "Licht", "css": ""},
    {"value": "dark", "label": "Donker", "css": ""},
]

POSITIONS = [
    {"value": "center", "label": "Midden", "css": "center"},
    {"value": "right", "label": "Zijpaneel rechts", "css": "stretch end"},
    {"value": "left", "label": "Zijpaneel links", "css": "stretch start"},
    {"value": "bottom", "label": "Onderaan", "css": "end center"},
    {"value": "top", "label": "Bovenaan", "css": "start center"},
]

ANIMS = [
    {"value": "none", "label": "Geen", "css": "none"},
    {"value": "fade", "label": "Infaden", "css": "popFade"},
    {"value": "scale", "label": "Inzoomen", "css": "popScale"},
    {"value": "up", "label": "Omhoog schuiven", "css": "popUp"},
    {"value": "right", "label": "Van rechts schuiven", "css": "popRight"},
    {"value": "left", "label": "Van links schuiven", "css": "popLeft"},
]

LOGOS = [
    {"value": "custom", "label": "Eigen logo (Logo's & beeld)", "css": ""},
    {"value": "easy2edit", "label": "easy2edit-logo", "css": ""},
    {"value": "rstcc", "label": "RSTCC-logo", "css": ""},
    {"value": "studio2", "label": "Studio2-logo", "css": ""},
]

LOADER_STYLES = [{"value": v, "label": l, "css": ""} for v, l in (
    ("tree", "Groene boom (standaard)"), ("ring", "Ring"), ("dots", "Stippen"), ("bar", "Voortgangsbalk"), ("pulse", "Pulserende bol"), ("orbit", "Baantjes"), ("squares", "Blokjes"),
    ("wave", "Golf"), ("skeleton", "Pagina-schets"), ("logo", "Logo"), ("image", "Eigen afbeelding"))]
LOADER_ANIM = [{"value": v, "label": l, "css": ""} for v, l in (("pulse", "Pulseren"), ("spin", "Draaien"), ("bounce", "Springen"), ("none", "Stilstaand"))]
LOADER_WHEN = [{"value": "first", "label": "Alleen bij het eerste laden van de site", "css": ""}, {"value": "always", "label": "Ook tussen pagina's", "css": ""}]
LOADER_BACKDROP = [{"value": "page", "label": "Achtergrond van de pagina", "css": ""}, {"value": "glass", "label": "Glas (vervaagd)", "css": ""}, {"value": "dim", "label": "Donker gedimd", "css": ""}]
def _opts(*pairs):
    return [{"value": v, "label": l, "css": ""} for v, l in pairs]


TRANSITIONS = _opts(("none", "Geen"), ("fade", "Vervagen"), ("slide", "Schuiven"), ("zoom", "Inzoomen"), ("blur", "Scherp worden"))
REVEALS = _opts(("none", "Geen"), ("fade", "Vervagen"), ("up", "Omhoog schuiven"), ("zoom", "Inzoomen"), ("left", "Van links"))
YESNO = [{"value": "yes", "label": "Ja", "css": ""}, {"value": "no", "label": "Nee", "css": ""}]
HEADER_STICKY = [{"value": "yes", "label": "Altijd bovenaan (blijft staan)", "css": ""}, {"value": "no", "label": "Nooit (scrolt weg)", "css": ""},
                 {"value": "after", "label": "Blijft staan na een stuk scrollen", "css": ""},
                 {"value": "start", "label": "Verschijnt na een stuk scrollen (eerst verborgen)", "css": ""}]  # "after": scrolls with the page, then stays; "start": hidden at first, appears after the amount is scrolled; only one of the two is active  # "after": the header sticks after header_sticky_pct percent of the screen height or header_sticky_px pixels is scrolled (header_sticky_unit says which; components/StickyHeader.js)
HEADER_SIDE = [{"value": "off", "label": "Uit", "css": ""}, {"value": "left", "label": "Zijmenu links", "css": ""}, {"value": "right", "label": "Zijmenu rechts", "css": ""}]  # after the amount is scrolled the header goes and a menu at the side takes its place (components/SideMenu.js)
HEADER_SIDE_V = [{"value": "top", "label": "Boven", "css": ""}, {"value": "middle", "label": "Midden", "css": ""}, {"value": "bottom", "label": "Onder", "css": ""}]  # where the side menu stands along the edge when it is lower than the screen
HEADER_SIDE_AT = [{"value": "browser", "label": "Rand van de browser", "css": ""}, {"value": "content", "label": "Start van de inhoud (maximale breedte)", "css": ""}]  # where the side menu stands: against the edge of the browser, or against the start of the content (the maximum width of the pages)
HEADER_STICKY_UNITS = [{"value": "pct", "label": "Procent van het scherm", "css": ""}, {"value": "px", "label": "Pixels", "css": ""}]
FX_COLOR = _opts(("primary", "Primaire kleur"), ("secondary", "Secundaire kleur"), ("text", "Tekstkleur"), ("white", "Wit"))
FX_CURSOR = _opts(("off", "Uit"), ("ring", "Ring die de muis volgt"), ("dot", "Punt met ring"), ("blob", "Zachte vlek die de muis volgt"))  # the mouse effects of the website (components/MouseEffects.js)
HEADER_WIDTHS = [{"value": "content", "label": "Maximale breedte van de inhoud (standaard)", "css": ""}, {"value": "full", "label": "Hele breedte van het scherm (100%)", "css": ""}]  # (also for the footer: footer_width)

NAV_DEFAULT = [
    {"value": "tiles", "label": "Tegels: per menugroep een pagina met tegels", "css": ""},
    {"value": "menu", "label": "Menu: de pagina's staan in het menu links", "css": ""},
]
SIDEBAR_AUTO = [
    {"value": "never", "label": "Nooit: alleen zelf in- en uitklappen", "css": ""},
    {"value": "after_click", "label": "Na het kiezen van een pagina", "css": ""},
    {"value": "on_leave", "label": "Zodra de muis het menu verlaat", "css": ""},
]

TAB_STYLES = [
    {"value": "pills", "label": "Knoppen (afgeronde knoppen)", "css": ""},
    {"value": "underline", "label": "Onderstreept (lijn onder het actieve tabblad)", "css": ""},
    {"value": "segmented", "label": "Segmenten (aaneengesloten balk)", "css": ""},
    {"value": "folder", "label": "Mappen (tabbladen boven het blok)", "css": ""},
]

SYSTEM_POPUPS = [
    {"value": "clean", "label": "Strak (standaard)", "css": ""},
    {"value": "header", "label": "Kopbalk in de huisstijlkleur", "css": ""},
    {"value": "glass", "label": "Glas (doorzichtig, afgerond)", "css": ""},
    {"value": "minimal", "label": "Minimaal", "css": ""},
    {"value": "bold", "label": "Gedurfd (dikke rand en schaduw)", "css": ""},
]

# ── Page layout templates: the most common variants of header, menu, footer and blocks (read by the frontend as data attributes) ──
HEADER_LAYOUTS = [
    {"value": "classic", "label": "Klassiek: logo links, menu en knoppen rechts", "css": ""},
    {"value": "centered", "label": "Gecentreerd: logo in het midden, menu eronder", "css": ""},
    {"value": "split", "label": "Verdeeld: menu links, logo midden, knoppen rechts", "css": ""},
    {"value": "minimal", "label": "Minimaal: logo en een menuknop", "css": ""},
    {"value": "editorial", "label": "Editorial: menuknop links (zijmenu), logo midden, knoppen rechts", "css": ""},
    {"value": "shop", "label": "Winkel: logo links, menu in het midden, knoppen rechts", "css": ""},
]
TOPBAR_ICONS = [{"value": k, "label": l, "css": ""} for k, l in [("truck", "Bezorgwagen"), ("calendar", "Kalender"), ("leaf", "Blad"), ("heart", "Hart"), ("star", "Ster"), ("shield", "Schild"), ("gift", "Cadeau"), ("check", "Vinkje"), ("pin", "Locatie"), ("tools", "Gereedschap"), ("return", "Retour"), ("none", "Geen icoon")]]
TOPBAR_POS = [{"value": "top", "label": "Tegen de bovenkant geplakt (standaard)", "css": ""}, {"value": "header", "label": "Mee met de header", "css": ""}]
TOPBAR_ALIGNS = [{"value": "between", "label": "Verdeeld over de breedte", "css": ""}, {"value": "center", "label": "Gecentreerd", "css": ""}]
HEADER_STYLES = [
    {"value": "solid", "label": "Vlak met lijn eronder", "css": ""},
    {"value": "shadow", "label": "Met schaduw", "css": ""},
    {"value": "glass", "label": "Glas (doorzichtig)", "css": ""},
    {"value": "plain", "label": "Zonder achtergrond", "css": ""},
    {"value": "floating", "label": "Zwevend (afgerond, los van de rand)", "css": ""},
]
MENU_STYLES = [
    {"value": "text", "label": "Tekst", "css": ""},
    {"value": "underline", "label": "Onderstreept", "css": ""},
    {"value": "pills", "label": "Knoppen (afgerond)", "css": ""},
    {"value": "boxed", "label": "Omkaderd", "css": ""},
]
MENU_CASES = [
    {"value": "normal", "label": "Normaal", "css": ""},
    {"value": "lower", "label": "kleine letters", "css": ""},
    {"value": "upper", "label": "HOOFDLETTERS", "css": ""},
]
FOOTER_LAYOUTS = [
    {"value": "simple", "label": "Eenvoudig: alles gecentreerd onder elkaar", "css": ""},
    {"value": "columns", "label": "Kolommen: links, sociaal en gegevens", "css": ""},
    {"value": "split", "label": "Verdeeld: gegevens links, links rechts", "css": ""},
    {"value": "minimal", "label": "Minimaal: één regel", "css": ""},
    {"value": "brand", "label": "Merk links: logo en tekst, de rest in kolommen", "css": ""},
    {"value": "stack", "label": "Gecentreerd met merk bovenaan", "css": ""},
    {"value": "bar", "label": "Twee lagen: kolommen en een balk onderaan", "css": ""},
    {"value": "mega", "label": "Groot: merk en tekst breed, daaronder drie kolommen", "css": ""},
]
FOOTER_BRANDS = [
    {"value": "none", "label": "Geen (alleen waar de indeling het vraagt)", "css": ""},
    {"value": "name", "label": "Naam van de website", "css": ""},
    {"value": "logo", "label": "Logo", "css": ""},
    {"value": "both", "label": "Logo en naam", "css": ""},
]
FOOTER_SIZES = [
    {"value": "compact", "label": "Compact", "css": ""},
    {"value": "normal", "label": "Normaal", "css": ""},
    {"value": "roomy", "label": "Ruim", "css": ""},
]
SHOWHIDE = [{"value": "show", "label": "Tonen", "css": ""}, {"value": "hide", "label": "Verbergen", "css": ""}]
FOOTER_TONES = [
    {"value": "page", "label": "Zelfde als de pagina", "css": ""},
    {"value": "card", "label": "Vlak met lijn erboven", "css": ""},
    {"value": "dark", "label": "Donker", "css": ""},
    {"value": "brand", "label": "In de huisstijlkleur", "css": ""},
]
BLOCK_STYLES = [
    {"value": "card", "label": "Kaart (rand en schaduw)", "css": ""},
    {"value": "flat", "label": "Vlak (zonder rand)", "css": ""},
    {"value": "outline", "label": "Alleen rand", "css": ""},
    {"value": "elevated", "label": "Verhoogd (sterke schaduw)", "css": ""},
]

CHAT_SIDES = [{"value": "right", "label": "Rechtsonder", "css": "flex-end"}, {"value": "left", "label": "Linksonder", "css": "flex-start"}]
CHAT_LABELS = [{"value": "icon", "label": "Alleen een icoon 💬", "css": ""}, {"value": "text", "label": "Icoon met tekst 'Chat'", "css": ""}]

WEIGHTS = [{"value": str(w), "label": str(w), "css": str(w)} for w in (500, 600, 700, 800)]


TEXT_WEIGHTS = [{"value": str(w), "label": str(w), "css": str(w)} for w in (400, 500, 600, 700, 800)]
TEXT_COLORS = [{"value": v, "label": l, "css": c} for v, l, c in (("text", "Tekstkleur", "var(--text)"), ("primary", "Primaire kleur", "var(--blue)"), ("secondary", "Secundaire kleur", "var(--orange)"), ("muted", "Gedempt", "var(--muted)"))]
TEXT_FONTS = [{"value": "body", "label": "Lettertype van de tekst", "css": "var(--font-body)"}, {"value": "heading", "label": "Lettertype van de koppen", "css": "var(--font-heading)"}]
TRACKING = [{"value": v, "label": l, "css": c} for v, l, c in (("tight", "Smal", "-.02em"), ("normal", "Normaal", "0"), ("wide", "Ruim", ".04em"), ("wider", "Extra ruim", ".1em"))]
# text styles used in blocks and pages (the editor offers them: Kop 1, Kop 2, Kop 3, Alinea): size, weight, colour, font, line height and letter spacing, per theme
TEXT_STYLES = [("k1", "Kop 1", 1.9, "700", "heading", 1.2), ("k2", "Kop 2", 1.4, "700", "heading", 1.25), ("k3", "Kop 3", 1.15, "600", "heading", 1.3), ("k4", "Kop 4", 1.0, "600", "heading", 1.35), ("p", "Alinea", 1.0, "400", "body", 1.65)]


def _text_style_fields():
    out = []
    for k, label, size, weight, font, lh in TEXT_STYLES:
        out += [
            number(f"ts_{k}_size", f"{label}: grootte", size, f"--ts-{k}-size", "rem", 0.75, 4, 0.05),
            choice(f"ts_{k}_weight", f"{label}: dikte", weight, f"--ts-{k}-weight", TEXT_WEIGHTS),
            choice(f"ts_{k}_color", f"{label}: kleur", "text", f"--ts-{k}-color", TEXT_COLORS),
            choice(f"ts_{k}_font", f"{label}: lettertype", font, f"--ts-{k}-font", TEXT_FONTS),
            number(f"ts_{k}_lh", f"{label}: regelafstand", lh, f"--ts-{k}-lh", "", 1, 2.2, 0.05),
            choice(f"ts_{k}_track", f"{label}: letterafstand", "normal", f"--ts-{k}-track", TRACKING),
        ]
    return out


def color(key, label, default, css, mode="both"):
    return {"key": key, "label": label, "type": "color", "default": default, "css": css, "mode": mode}


def number(key, label, default, css, unit, lo, hi, step=1):
    return {"key": key, "label": label, "type": "number", "default": default, "css": css, "unit": unit,
            "min": lo, "max": hi, "step": step, "mode": "both"}


COLOR_TOKENS = {"primary": "var(--blue)", "secondary": "var(--orange)", "card": "var(--card)", "page": "var(--page, var(--bg))", "text": "var(--text)", "muted": "var(--muted)", "ok": "var(--ok)", "danger": "var(--danger)", "white": "#ffffff", "black": "#000000"}


def colorref(key, label, css, mode="both"):
    """A colour of the theme by its name (primary, secondary, card ...), an own colour (#rrggbb) or empty = like the theme (nothing is set)."""
    return {"key": key, "label": label, "type": "colorref", "default": "", "css": css, "mode": mode}  # mode "dark": only in the dark mode of the website (it overrides the colour of the light mode there)


def choice(key, label, default, css, choices):
    return {"key": key, "label": label, "type": "choice", "default": default, "css": css,
            "choices": choices, "mode": "both"}


def _mode_colors(prefix, mode, d):
    return [
        color(f"{prefix}_page", "Pagina-achtergrond (website)", d[0], "--page", mode),
        color(f"{prefix}_bg", "Achtergrond beheer", d[1], "--bg", mode),
        color(f"{prefix}_card", "Kaarten, menu's en header", d[2], "--card", mode),
        color(f"{prefix}_hover", "Hover-achtergrond", d[3], "--hover", mode),
        color(f"{prefix}_line", "Lijnen en randen", d[4], "--line", mode),
        color(f"{prefix}_text", "Tekstkleur", d[5], "--text", mode),
        color(f"{prefix}_muted", "Gedempte tekst", d[6], "--muted", mode),
    ]


def media(key, label):
    """A picture of the media library (the id of the item; 0 = none). The page and the container background use it (see build())."""
    return {"key": key, "label": label, "type": "media", "default": 0, "css": None, "mode": "both"}


BOX_LAYOUTS = [{"value": "full", "label": "Volledige breedte (100%)", "css": ""}, {"value": "boxed", "label": "Boxed: een kolom met eigen achtergrond eromheen", "css": ""}]
BG_SIZES = [{"value": "cover", "label": "Vullen (cover)", "css": ""}, {"value": "contain", "label": "Passend (contain)", "css": ""}, {"value": "auto", "label": "Origineel", "css": ""}, {"value": "custom", "label": "Eigen formaat", "css": ""}]
BG_POS = [{"value": v, "label": l, "css": ""} for v, l in (("center", "Midden"), ("top", "Boven"), ("bottom", "Onder"), ("left", "Links"), ("right", "Rechts"))]
BG_REPEAT = [{"value": v, "label": l, "css": ""} for v, l in (("no-repeat", "Niet herhalen"), ("repeat", "Herhalen"), ("repeat-x", "Horizontaal herhalen"), ("repeat-y", "Verticaal herhalen"))]
BG_ATTACH = [{"value": "scroll", "label": "Scrolt mee", "css": ""}, {"value": "fixed", "label": "Blijft staan", "css": ""}]
BOX_SHADOWS = [{"value": "none", "label": "Geen", "css": ""}, {"value": "soft", "label": "Zacht", "css": ""}, {"value": "strong", "label": "Sterk", "css": ""}]

SCHEMA = [
    {"key": "devices", "label": "Weergave per apparaat", "fields": [
        choice("device_mobile", "Mobiel (telefoon in de browser)", "yes", None, YESNO),
        choice("device_tablet", "iPad / tablet", "yes", None, YESNO),
        choice("device_desktop", "Website (computer)", "yes", None, YESNO),
        choice("device_app", "App op mobiel (installeerbaar, zonder browserbalk)", "no", None, YESNO),
    ]},
    {"key": "defaults", "label": "Standaardinstellingen", "fields": [
        choice("remember_collapse", "Onthouden of blokken in- of uitgeklapt zijn (alle pagina's)", "yes", None, YESNO),
        choice("nav_default", "Hoe werkt het linker menu (standaard; iedereen kan zelf wisselen)", "tiles", None, NAV_DEFAULT),
        choice("sidebar_auto", "Linker menu automatisch inklappen", "never", None, SIDEBAR_AUTO),
        choice("version_notice", "Popup tonen aan gebruikers en bezoekers als er een nieuwe versie van de website online staat", "yes", None, YESNO),
    ]},
    {"key": "interface_look", "label": "Tabbladen en vensters", "fields": [  # part of a theme: edited in Thema -> Layout
        choice("system_popup", "Uiterlijk van systeem-popups, vensters en bijbehorende tabbladen", "clean", None, SYSTEM_POPUPS),
        choice("tab_style", "Uiterlijk van tabbladen (standaard voor de hele website)", "pills", None, TAB_STYLES),
    ]},
    {"key": "mouse_fx", "label": "Muiseffecten", "fields": [  # the effects with the mouse on the website (not on a phone or tablet, and not for people who asked for less movement)
        choice("fx_cursor", "Aangepaste muisaanwijzer (volgt de muis en groeit boven links en knoppen)", "off", None, FX_CURSOR),
        choice("fx_magnetic", "Magnetische knoppen (de knop trekt een stukje naar de muis)", "no", None, YESNO),
        choice("fx_tilt", "Kaarten kantelen in 3D onder de muis", "no", None, YESNO),
        choice("fx_glow", "Lichtvlek die de muis volgt op kaarten", "no", None, YESNO),
        choice("fx_ripple", "Golfje bij een klik op een knop", "no", None, YESNO),
        choice("fx_parallax", "Grote afbeeldingen bewegen mee met de muis", "no", None, YESNO),
        number("fx_cursor_size", "Muisaanwijzer: grootte", 34, None, "px", 20, 80, 2),
        number("fx_cursor_speed", "Muisaanwijzer: hoe vlot hij de muis volgt (1 = zacht en traag, 10 = direct)", 5, None, "", 1, 10, 1),
        number("fx_cursor_grow", "Muisaanwijzer: hoeveel hij groeit boven links en knoppen", 1.9, None, "x", 1, 3, 0.1),
        choice("fx_cursor_color", "Muisaanwijzer: kleur", "primary", None, FX_COLOR),
        choice("fx_cursor_native", "Muisaanwijzer: de gewone aanwijzer verbergen", "no", None, YESNO),
        number("fx_magnetic_strength", "Magnetische knoppen: kracht", 25, None, "%", 5, 60, 5),
        number("fx_tilt_amount", "Kaarten kantelen: hoek", 7, None, "°", 2, 16, 1),
        number("fx_glow_size", "Lichtvlek: grootte", 260, None, "px", 120, 500, 20),
        number("fx_glow_strength", "Lichtvlek: sterkte", 22, None, "%", 5, 50, 1),
        number("fx_parallax_amount", "Meebewegende afbeeldingen: afstand", 8, None, "px", 2, 24, 1),
    ]},
    {"key": "page_box", "label": "Pagina en container", "fields": [  # the page background (around the site) and the container (the column of a boxed website): each with its own colour, gradient and picture
        choice("layout_box", "Indeling van de website", "full", None, BOX_LAYOUTS),
        colorref("page_bg_to", "Pagina-achtergrond: tweede kleur (verloop)", None),
        number("page_bg_angle", "Pagina-achtergrond: hoek van het verloop", 180, None, "°", 0, 360, 15),
        media("page_bg_image", "Pagina-achtergrond: afbeelding"),
        choice("page_bg_size", "Pagina-achtergrond: formaat", "cover", None, BG_SIZES),
        number("page_bg_size_pct", "Pagina-achtergrond: eigen formaat (breedte)", 60, None, "%", 5, 200, 5),
        choice("page_bg_pos", "Pagina-achtergrond: plek", "center", None, BG_POS),
        choice("page_bg_repeat", "Pagina-achtergrond: herhalen", "no-repeat", None, BG_REPEAT),
        choice("page_bg_attach", "Pagina-achtergrond: scrollen", "fixed", None, BG_ATTACH),
        colorref("page_bg_overlay", "Pagina-achtergrond: laag eroverheen", None),
        number("page_bg_overlay_op", "Pagina-achtergrond: doorzichtigheid van de laag", 30, None, "%", 0, 90, 5),
        colorref("box_bg", "Container: achtergrondkleur", None),
        colorref("box_bg_to", "Container: tweede kleur (verloop)", None),
        number("box_bg_angle", "Container: hoek van het verloop", 180, None, "°", 0, 360, 15),
        number("box_op", "Container: dekking van de achtergrond", 100, None, "%", 0, 100, 5),
        media("box_bg_image", "Container: achtergrondafbeelding"),
        choice("box_bg_size", "Container: formaat van de afbeelding", "cover", None, BG_SIZES),
        number("box_bg_size_pct", "Container: eigen formaat (breedte)", 60, None, "%", 5, 200, 5),
        choice("box_bg_pos", "Container: plek van de afbeelding", "center", None, BG_POS),
        choice("box_bg_repeat", "Container: herhalen", "no-repeat", None, BG_REPEAT),
        number("box_radius", "Container: ronde hoeken", 0, None, "px", 0, 60, 2),
        choice("box_shadow", "Container: schaduw", "none", None, BOX_SHADOWS),
        number("box_border_w", "Container: randdikte", 0, None, "px", 0, 12, 1),
        colorref("box_border_c", "Container: randkleur", None),
        number("box_pad", "Container: ruimte binnenin", 0, None, "px", 0, 120, 4),
        number("box_margin", "Container: ruimte buitenom (boven en onder)", 0, None, "px", 0, 120, 4),
    ]},
    {"key": "page_layout", "label": "Pagina-indeling", "fields": [  # part of a theme: edited in Thema -> Layout
        choice("header_layout", "Header: indeling", "classic", None, HEADER_LAYOUTS),
        choice("header_style", "Header: uiterlijk", "solid", None, HEADER_STYLES),
        choice("header_sticky", "Header blijft bovenaan staan bij scrollen", "yes", None, HEADER_STICKY),
        choice("header_sticky_unit", "Header: blijft staan na (eenheid)", "pct", None, HEADER_STICKY_UNITS),
        number("header_sticky_pct", "Header: blijft staan na (procent van het scherm)", 25, None, "%", 0, 200, 5),
        number("header_sticky_px", "Header: blijft staan na (pixels)", 200, None, "px", 0, 1500, 10),
        choice("header_side", "Header wordt zijmenu bij scrollen", "off", None, HEADER_SIDE),
        choice("header_side_unit", "Zijmenu: vanaf (eenheid)", "pct", None, HEADER_STICKY_UNITS),
        number("header_side_pct", "Zijmenu: vanaf (procent van het scherm)", 15, None, "%", 0, 200, 5),
        number("header_side_px", "Zijmenu: vanaf (pixels)", 300, None, "px", 0, 1500, 10),
        number("side_button_y", "Zijmenu: positie van de knop (% van de schermhoogte)", 6, "--side-btn-y", "", 0, 100, 1),
        number("side_menu_y", "Zijmenu: positie van het menu (% van de schermhoogte)", 0, "--side-menu-y", "", 0, 60, 1),
        number("side_menu_h", "Zijmenu: hoogte van het menu (% van de schermhoogte, nooit kleiner dan het menu zelf)", 100, "--side-menu-h", "", 20, 100, 5),
        choice("header_side_anchor", "Zijmenu: tegen de rand van de browser of tegen de start van de inhoud", "browser", None, HEADER_SIDE_AT),
        choice("header_side_v", "Zijmenu: waar staat het menu (boven, midden, onder)", "top", None, HEADER_SIDE_V),
        number("side_menu_radius", "Zijmenu: ronde hoeken van de buitenkant (px)", 0, "--side-menu-r", "", 0, 40, 2),
        number("side_menu_float", "Zijmenu: zwevend, afstand tot de rand van het scherm (px)", 0, "--side-menu-float", "", 0, 40, 2),
        number("side_menu_line", "Zijmenu: dikte van de lijnen (px)", 1, "--side-menu-line", "", 0, 4, 1),
        choice("header_side_div", "Zijmenu: lijnen tussen de menu-items", "no", None, YESNO),
        choice("menu_numbers", "Zijmenu: genummerde menu-items (01, 02 ...)", "no", None, YESNO),
        number("side_menu_shadow", "Zijmenu: schaduw (%)", 40, "--side-menu-shadow", "", 0, 100, 5),
        number("side_menu_igap", "Zijmenu: ruimte tussen de menu-items (px)", 2, "--side-menu-igap", "", 0, 16, 1),
        colorref("side_menu_bg", "Zijmenu: achtergrondkleur (leeg = zoals het thema)", "--side-menu-bg"),
        colorref("side_menu_fg", "Zijmenu: tekstkleur (leeg = zoals het thema)", "--side-menu-fg"),
        colorref("side_menu_accent", "Zijmenu: accentkleur bij aanwijzen en het huidige item (leeg = zoals het thema)", "--side-menu-accent"),
        colorref("side_menu_linec", "Zijmenu: kleur van de lijnen (leeg = zoals het thema)", "--side-menu-linec"),
        colorref("side_button_bg", "Zijmenu: kleur van de knop (pijl) (leeg = zoals het thema)", "--side-btn-bg"),
        colorref("side_button_fg", "Zijmenu: kleur van het pijltje (leeg = zoals het thema)", "--side-btn-fg"),
        colorref("side_menu_bg_dark", "Zijmenu: achtergrondkleur in de donkere modus (leeg = zoals licht)", "--side-menu-bg", "dark"),
        colorref("side_menu_fg_dark", "Zijmenu: tekstkleur in de donkere modus (leeg = zoals licht)", "--side-menu-fg", "dark"),
        colorref("side_menu_accent_dark", "Zijmenu: accentkleur in de donkere modus (leeg = zoals licht)", "--side-menu-accent", "dark"),
        colorref("side_menu_linec_dark", "Zijmenu: kleur van de lijnen in de donkere modus (leeg = zoals licht)", "--side-menu-linec", "dark"),
        colorref("side_button_bg_dark", "Zijmenu: kleur van de knop in de donkere modus (leeg = zoals licht)", "--side-btn-bg", "dark"),
        colorref("side_button_fg_dark", "Zijmenu: kleur van het pijltje in de donkere modus (leeg = zoals licht)", "--side-btn-fg", "dark"),
        number("side_menu_w", "Zijmenu: breedte van het menu", 300, "--side-menu-w", "px", 120, 480, 10),
        number("side_menu_size", "Zijmenu: tekstgrootte van het menu (%)", 100, "--side-menu-size", "", 80, 140, 5),
        number("side_menu_opacity", "Zijmenu: dekking van het menu (% , lager = transparanter)", 100, "--side-menu-op", "", 20, 100, 5),
        number("page_start", "Pagina begint onder het menu (fijn afstellen)", 0, "--page-start", "px", -200, 400, 4),
        number("hero_start", "Hero begint onder het menu (fijn afstellen)", 0, "--hero-start", "px", -200, 400, 4),
        choice("header_width", "Header: breedte", "content", None, HEADER_WIDTHS),
        choice("topbar", "Topbalk boven de header", "hide", None, SHOWHIDE),
        choice("topbar_align", "Topbalk: uitlijning", "between", None, TOPBAR_ALIGNS),
        choice("topbar_pos", "Topbalk: positie", "top", None, TOPBAR_POS),
        choice("topbar_width", "Topbalk: breedte", "content", None, HEADER_WIDTHS),
        number("topbar_h", "Topbalk: hoogte", 36, "--topbar-h", "px", 24, 80, 2),
        choice("topbar_icon_1", "Topbalk: icoon van tekst 1", "truck", None, TOPBAR_ICONS),
        choice("topbar_icon_2", "Topbalk: icoon van tekst 2", "calendar", None, TOPBAR_ICONS),
        choice("topbar_icon_3", "Topbalk: icoon van tekst 3", "leaf", None, TOPBAR_ICONS),
        choice("topbar_icon_4", "Topbalk: icoon van tekst 4", "return", None, TOPBAR_ICONS),
        choice("topbar_icon_5", "Topbalk: icoon van tekst 5", "star", None, TOPBAR_ICONS),
        choice("topbar_tools", "Topbalk: taal- en valutakiezer rechts", "no", None, YESNO),
        choice("topbar_items", "Topbalk: aantal teksten", "3", None, [{"value": "3", "label": "3 teksten", "css": ""}, {"value": "5", "label": "5 teksten", "css": ""}]),
        colorref("topbar_bg", "Topbalk: achtergrondkleur (leeg = primaire kleur)", "--topbar-bg"),
        colorref("topbar_fg", "Topbalk: tekstkleur (leeg = wit)", "--topbar-fg"),
        number("topbar_line_top", "Topbalk: lijn boven (dikte)", 0, "--topbar-lt", "px", 0, 8, 1),
        number("topbar_line_bottom", "Topbalk: lijn onder (dikte)", 0, "--topbar-lb", "px", 0, 8, 1),
        colorref("topbar_line_c", "Topbalk: kleur van de lijnen (leeg = tekstkleur, doorzichtig)", "--topbar-line"),
        number("header_r_tl", "Header: afronding links boven", 0, "--hdr-r-tl", "px", 0, 60, 2),
        number("header_r_tr", "Header: afronding rechts boven", 0, "--hdr-r-tr", "px", 0, 60, 2),
        number("header_r_br", "Header: afronding rechts onder", 0, "--hdr-r-br", "px", 0, 60, 2),
        number("header_r_bl", "Header: afronding links onder", 0, "--hdr-r-bl", "px", 0, 60, 2),
        choice("menu_style", "Menu: uiterlijk van de links", "text", None, MENU_STYLES),
        choice("menu_case", "Menu: letters", "normal", None, MENU_CASES),
        choice("footer_layout", "Footer: indeling", "brand", None, FOOTER_LAYOUTS),
        choice("footer_tone", "Footer: kleur", "card", None, FOOTER_TONES),
        choice("footer_brand", "Footer: logo en naam", "logo", None, FOOTER_BRANDS),
        choice("footer_social", "Footer: sociale media", "show", None, SHOWHIDE),
        choice("footer_meta", "Footer: bedrijfsgegevens", "show", None, SHOWHIDE),
        choice("footer_size", "Footer: ruimte", "normal", None, FOOTER_SIZES),
        choice("footer_width", "Footer: breedte", "content", None, HEADER_WIDTHS),
        choice("page_header", "Header op pagina's (standaard)", "show", None, SHOWHIDE),
        choice("page_footer", "Footer op pagina's (standaard)", "show", None, SHOWHIDE),
        choice("mode_switch", "Schakelaar licht/donker op de website", "show", None, SHOWHIDE),
        choice("block_style", "Blokken en kaarten op de website", "card", None, BLOCK_STYLES),
        number("block_gap", "Ruimte tussen blokken", 1.25, "--block-gap", "rem", 0.5, 3, 0.25),
        number("content_w", "Breedte van de inhoud van pagina's", 1100, "--content-w", "px", 720, 1600, 20),
    ]},
    {"key": "brand", "label": "Merkkleuren", "fields": [
        color("primary", "Primaire kleur (knoppen, links, actief menu)", "#f2823f", "--blue"),
        color("secondary", "Secundaire kleur (avatar, accenten)", "#939497", "--orange"),
        color("gender_m", "Kleur voor mannen", "#3b82f6", "--g-m"),
        color("gender_f", "Kleur voor vrouwen", "#ec4899", "--g-f"),
        color("gender_x", "Kleur voor overig", "#eab308", "--g-x"),
        color("danger", "Gevaar (verwijderen, fouten)", "#dc2626", "--danger"),
        color("ok", "Succes", "#16a34a", "--ok"),
    ]},
    {"key": "loader", "label": "Paginaloader", "fields": [
        choice("loader_on", "Paginaloader tonen", "no", None, YESNO),
        choice("loader_style", "Soort loader", "tree", None, LOADER_STYLES),
        choice("loader_when", "Wanneer", "first", None, LOADER_WHEN),
        choice("loader_backdrop", "Achtergrond", "page", None, LOADER_BACKDROP),
        number("loader_size", "Grootte", 56, None, "px", 24, 400),
        number("loader_min", "Minimaal zichtbaar", 400, None, "ms", 0, 3000, 50),
        choice("loader_percent", "Percentage tonen onder de loader", "no", None, YESNO),
        number("loader_image_id", "Eigen afbeelding voor de loader (nummer uit de media)", 0, None, "", 0, 100000000),
        number("loader_image_size", "Grootte van de eigen afbeelding", 80, None, "px", 24, 500),
        number("loader_image_opacity", "Doorzichtigheid van de eigen afbeelding", 100, None, "%", 5, 100, 5),
        number("loader_image_bg_opacity", "Doorzichtigheid van de achtergrondkleur", 100, None, "%", 0, 100, 5),
        number("loader_image_radius", "Ronde hoeken van de eigen afbeelding", 0, None, "px", 0, 250),
        number("loader_image_border", "Rand om de eigen afbeelding (dikte)", 0, None, "px", 0, 24),
        color("loader_image_border_color", "Kleur van de rand", "#f2823f", None),
        choice("loader_image_bg_on", "Achtergrondkleur achter de eigen afbeelding", "no", None, YESNO),
        color("loader_image_bg", "Achtergrondkleur", "#ffffff", None),
        number("loader_image_pad", "Ruimte tussen rand en afbeelding", 0, None, "px", 0, 60),
        choice("loader_image_anim", "Beweging van de eigen afbeelding", "pulse", None, LOADER_ANIM),
        number("loader_opacity", "Doorzichtigheid van de laag achter de loader", 100, None, "%", 10, 100, 5),
        choice("loader_lazy", "Lazy load: afbeeldingen laden pas als je ze nodig hebt", "yes", None, YESNO),
        choice("page_transition", "Pagina-overgang", "none", None, TRANSITIONS),
        number("page_transition_ms", "Duur van de overgang", 350, None, "ms", 100, 1000, 50),
        choice("scroll_reveal", "Scrolleffect: onderdelen verschijnen in beeld", "none", None, REVEALS),
        number("scroll_reveal_ms", "Duur van het scrolleffect", 600, None, "ms", 200, 1500, 50),
        choice("scroll_parallax", "Parallax: achtergronden bewegen trager mee", "no", None, YESNO),
        choice("scroll_progress", "Voortgangsbalk bovenaan bij scrollen", "no", None, YESNO),
        choice("scroll_top", "Knop om terug naar boven te gaan", "no", None, YESNO),
    ]},
    {"key": "popups", "label": "Popups (leeftijd, gokken, cookies)", "fields": [
        number("popup_overlay", "Donkerte van de achtergrond", 0.72, "--popup-overlay", "", 0, 0.95, 0.01),
        number("popup_blur", "Vervaging van de achtergrond", 6, "--popup-blur", "px", 0, 24),
        number("popup_radius", "Afronding", 14, "--popup-radius", "px", 0, 40),
        number("popup_width", "Breedte", 480, "--popup-width", "px", 320, 900, 10),
        number("popup_pad", "Binnenruimte", 2, "--popup-pad", "rem", 0.75, 3.5, 0.25),
        number("popup_bg_opacity", "Doorzichtigheid van het venster", 1, "--popup-bg-opacity", "", 0.4, 1, 0.01),
        number("popup_border_width", "Kader: dikte", 0, "--popup-border-width", "px", 0, 8),
        color("popup_border_color", "Kader: kleur", "#e5e8ef", "--popup-border-color"),
        choice("popup_shadow", "Schaduw", "soft", "--popup-shadow", SHADOWS),
        number("popup_btn_radius", "Afronding van knoppen in popups", 10, "--popup-btn-radius", "px", 0, 30),
        number("popup_image_radius", "Afronding van afbeeldingen in popups", 8, "--popup-image-radius", "px", 0, 40),
        choice("popup_position", "Positie", "center", "--popup-pos", POSITIONS),
        choice("popup_anim", "Animatie", "scale", "--popup-anim", ANIMS),
    ]},
    {"key": "chat_look", "label": "Chat-weergave", "fields": [
        color("chat_color", "Chatkleur (knop en eigen berichten)", "#1b97d3", "--chat-color"),
        choice("chat_position", "Positie van de zwevende knop en popup", "right", "--chat-justify", CHAT_SIDES),
        choice("chat_label", "Knop toont", "icon", None, CHAT_LABELS),
        number("chat_size", "Grootte van de knop", 56, "--chat-size", "px", 40, 96),
        number("chat_radius", "Afronding van de knop", 50, "--chat-radius", "%", 0, 50),
        number("chat_panel_w", "Breedte van de chatpopup", 380, "--chat-panel-w", "px", 300, 560),
        number("chat_panel_h", "Hoogte van de chatpopup", 540, "--chat-panel-h", "px", 360, 800),
        number("chat_bubble_radius", "Afronding van berichten", 14, "--chat-bubble-radius", "px", 0, 28),
    ]},
    {"key": "mode", "label": "Startweergave", "fields": [
        choice("default_mode", "Start in (voor bezoekers die zelf nog niets gekozen hebben)", "system", None, MODES),
    ]},
    {"key": "logo", "label": "Logo bij dit thema", "fields": [
        choice("brand_logo", "Logo (header, login, homepage, favicon)", "easy2edit", None, LOGOS),
    ]},
    {"key": "light", "label": "Kleuren: lichte modus", "fields": _mode_colors(
        "light", "light", ["#ffffff", "#f4f6fa", "#ffffff", "#f9fafc", "#e5e8ef", "#1f2937", "#6b7280"])},
    {"key": "dark", "label": "Kleuren: donkere modus", "fields": _mode_colors(
        "dark", "dark", ["#0f1420", "#0b0f19", "#151b2b", "#1c2438", "#263049", "#e5e9f2", "#94a0b8"])},
    {"key": "typography", "label": "Lettertypen en groottes", "fields": [
        choice("font_body", "Lettertype (tekst)", "System", "--font-body", FONTS),
        choice("font_heading", "Lettertype (koppen)", "System", "--font-heading", FONTS),
        number("font_size_base", "Basis lettergrootte (schaalt alles)", 13, "--fs-base", "px", 12, 22),
        {**choice("font_tool", "Lettergrootte-knop (Aa)", "yes", None, YESNO), "switch": True,
         "hint": "Toont de knop Aa naast het potlood, voor iedereen: op de website, de admin en het dashboard, ook zonder login. Een bezoeker kiest zijn eigen grootte en die wordt in zijn browser onthouden. Wie het thema mag wijzigen kan de grootte ook voor de hele website instellen. In het dashboard blijft de knop voor beheerders altijd staan."},
        number("font_size_h1", "Grootte kop 1", 1.6, "--fs-h1", "rem", 1.2, 3.5, 0.05),
        number("font_size_h2", "Grootte kop 2", 1.05, "--fs-h2", "rem", 0.9, 2.2, 0.05),
        number("line_height", "Regelafstand", 1.5, "--lh", "", 1.2, 2, 0.05),
        choice("heading_weight", "Dikte koppen", "700", "--fw-heading", WEIGHTS),
    ]},
    {"key": "textstyles", "label": "Tekststijlen (koppen en alinea's)", "fields": _text_style_fields()},
    {"key": "layout", "label": "Vorm en ruimte", "fields": [
        number("radius", "Afronding kaarten", 14, "--radius", "px", 0, 28),
        number("btn_radius", "Afronding knoppen en velden", 10, "--btn-radius", "px", 0, 30),
        choice("shadow", "Schaduw", "soft", "--shadow", SHADOWS),
        number("header_h", "Hoogte beheer-header", 64, "--header-h", "px", 48, 96),
        number("sidebar_w", "Breedte zijmenu", 240, "--sidebar-w", "px", 180, 320),
        number("content_pad", "Ruimte rond inhoud (beheer)", 2, "--pad", "rem", 0.75, 3.5, 0.25),
        number("site_header_h", "Hoogte website-header", 72, "--site-header-h", "px", 56, 110),
        number("logo_h", "Logohoogte beheer-header", 46, "--logo-h", "px", 24, 80),
        number("site_logo_h", "Logohoogte website-header", 52, "--site-logo-h", "px", 24, 90),
        number("site_header_h", "Hoogte van de website-header", 72, "--site-header-h", "px", 48, 160, 2),
    ]},
]

FIELDS = {f["key"]: f for g in SCHEMA for f in g["fields"]}
DEFAULTS = {k: f["default"] for k, f in FIELDS.items()}


def merged(stored):
    return {**DEFAULTS, **{k: v for k, v in (stored or {}).items() if k in FIELDS}}


def validate(values):
    """Return (clean_dict, errors). Only known keys with safe values survive (the CSS is injected into pages)."""
    clean, errors = {}, {}
    for key, value in (values or {}).items():
        f = FIELDS.get(key)
        if not f:
            errors[key] = "Onbekend veld."
        elif f["type"] == "color":
            if isinstance(value, str) and COLOR_RE.match(value):
                clean[key] = value.lower()
            else:
                errors[key] = "Ongeldige kleur (gebruik #rrggbb)."
        elif f["type"] == "colorref":
            if value == "" or (isinstance(value, str) and (value in COLOR_TOKENS or COLOR_RE.match(value))):
                clean[key] = value.lower() if value and value not in COLOR_TOKENS else value
            else:
                errors[key] = "Kies een kleur van het thema of een eigen kleur (#rrggbb)."
        elif f["type"] == "media":
            from apps.medialib.models import MediaItem

            if value in (0, "", None) or (isinstance(value, int) and not isinstance(value, bool) and MediaItem.objects.filter(pk=value, kind="image").exists()):
                clean[key] = value or 0
            else:
                errors[key] = "Kies een afbeelding uit de mediabibliotheek."
        elif f["type"] == "number":
            if isinstance(value, (int, float)) and not isinstance(value, bool) and f["min"] <= value <= f["max"]:
                clean[key] = value
            else:
                errors[key] = f"Waarde moet tussen {f['min']} en {f['max']} liggen."
        else:
            if value in [c["value"] for c in f["choices"]]:
                clean[key] = value
            else:
                errors[key] = "Ongeldige keuze."
    return clean, errors


def build(values):
    """Return (css, fonts_url) for the given (merged) values."""
    root, light, dark = [], [], []
    families = {}  # Google font -> the weights that are loaded
    for key, f in FIELDS.items():
        v = values[key]
        if not f["css"]:
            continue  # setting without a CSS variable (read by the frontend)
        if f["type"] == "choice":
            c = next(c for c in f["choices"] if c["value"] == v)
            css_val, dark_val = c["css"], c.get("dark")
            if c.get("google"):
                families[c["google"]] = c.get("wght", _W)
        elif f["type"] == "number":
            css_val, dark_val = f"{v}{f['unit']}", None
        elif f["type"] == "colorref":
            if not v:
                continue  # like the theme: no value, the style sheet falls back on the colours of the theme
            css_val, dark_val = COLOR_TOKENS.get(v, v), None
        else:
            css_val, dark_val = v, None
        if f["css"] == "--line":  # lines and borders are mixed a little towards the text colour, in every theme, light and dark: fields and cards stay clearly visible
            css_val = f"color-mix(in srgb, {css_val} 66%, var(--text))"
        decl = f"{f['css']}:{css_val};"
        {"light": light, "dark": dark}.get(f["mode"], root).append(decl)
        if dark_val:
            dark.append(f"{f['css']}:{dark_val};")
    root += _box_vars(values)
    css = (
        f"html:root{{{''.join(root)}}}"
        f'html:root,html:root[data-theme="light"]{{{"".join(light)}}}'
        f'html:root[data-theme="dark"]{{{"".join(dark)}}}'
    )
    fonts_url = None
    if families:
        fam = "&".join(f"family={n.replace(' ', '+')}:wght@{families[n]}" for n in sorted(families))
        fonts_url = f"https://fonts.googleapis.com/css2?{fam}&display=swap"
    return css, fonts_url


def _media_url(pk):
    try:
        from django.core.files.storage import default_storage

        from apps.medialib.models import MediaItem

        it = MediaItem.objects.filter(pk=pk, kind="image").first()
        return default_storage.url(it.key) if it else ""
    except Exception:  # noqa: BLE001 - no picture: no layer
        return ""


def _box_vars(v):
    """The page background and the container as css variables: the layers of colour, gradient, picture and a coloured layer over it (--page-layers / --box-layers), and the container look (radius, shadow, border, padding, margin).
    Only what is set is written, so a theme without these settings looks as it always did."""
    def ref(x):
        return COLOR_TOKENS.get(x, x)

    def layers(prefix, base):
        out = []
        if prefix == "page" and v.get("page_bg_overlay") and v.get("page_bg_overlay_op"):
            c = f"color-mix(in srgb, {ref(v['page_bg_overlay'])} {v['page_bg_overlay_op']}%, transparent)"
            out.append(f"linear-gradient({c},{c})")
        url = _media_url(v.get(f"{prefix}_bg_image") or 0)
        if url:
            out.append(f'url("{url}")')
        to = v.get(f"{prefix}_bg_to")
        if to:
            out.append(f"linear-gradient({v.get(f'{prefix}_bg_angle', 180)}deg,{base},{ref(to)})")
        return out

    decl = []
    page = layers("page", "var(--page)")
    if page:
        size = v.get("page_bg_size")
        decl += [f"--page-layers:{','.join(page)};", f"--page-size:{(str(v.get('page_bg_size_pct', 60)) + '%') if size == 'custom' else size};", f"--page-pos:{v.get('page_bg_pos', 'center')};",
                 f"--page-repeat:{v.get('page_bg_repeat', 'no-repeat')};", f"--page-attach:{v.get('page_bg_attach', 'fixed')};"]
    box_base = ref(v["box_bg"]) if v.get("box_bg") else "var(--bg)"
    box = layers("box", box_base)
    if v.get("box_bg"):
        decl.append(f"--box-bg:{ref(v['box_bg'])};")
    if box:
        size = v.get("box_bg_size")
        decl += [f"--box-layers:{','.join(box)};", f"--box-size:{(str(v.get('box_bg_size_pct', 60)) + '%') if size == 'custom' else size};", f"--box-pos:{v.get('box_bg_pos', 'center')};", f"--box-repeat:{v.get('box_bg_repeat', 'no-repeat')};"]
    if v.get("layout_box") == "boxed":
        shadow = {"soft": "0 8px 30px rgba(0,0,0,.12)", "strong": "0 18px 60px rgba(0,0,0,.28)"}.get(v.get("box_shadow"), "none")
        decl += [f"--box-op:{v.get('box_op', 100)}%;", f"--box-radius:{v.get('box_radius', 0)}px;", f"--box-shadow:{shadow};", f"--box-pad:{v.get('box_pad', 0)}px;", f"--box-margin:{v.get('box_margin', 0)}px;"]
        if v.get("box_border_w"):
            decl.append(f"--box-border:{v['box_border_w']}px solid {ref(v['box_border_c']) if v.get('box_border_c') else 'var(--line)'};")
    return decl


# ── Helpers for making themes (also used by Site importeren and the theme import) ──
import colorsys  # noqa: E402


def _hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360, l, s)
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def _neutrals(hue, tint):
    """Light + dark neutral colors tinted with `hue`; `tint` (0-1) is how colorful the greys are."""
    c = lambda mode, name, s, l: (f"{mode}_{name}", _hex(hue, s, l))  # noqa: E731
    return dict([
        ("light_page", _hex(hue, tint * 0.8, 0.995 - tint * 0.04)),
        c("light", "bg", tint, 0.965), c("light", "card", tint * 0.3, 1.0), c("light", "hover", tint, 0.985),
        c("light", "line", tint * 0.8, 0.91), c("light", "text", tint * 0.9, 0.15), c("light", "muted", tint * 0.3, 0.42),
        c("dark", "page", tint, 0.09), c("dark", "bg", tint, 0.06), c("dark", "card", tint, 0.13),
        c("dark", "hover", tint, 0.17), c("dark", "line", tint, 0.23), c("dark", "text", tint * 0.5, 0.93),
        c("dark", "muted", tint * 0.5, 0.66),
    ])


# ── Built-in themes ─────────────────────────────────────────────────────────
# Only the two house styles live in the system. All other themes are theme packages (<root>/themes/<key>/theme.json)
# that are switched on or off in Admin -> Themapakketten (see themepacks.py).
PRESET_DEFS = [
    {"key": "easy2edit", "name": "easy2edit", "description": "Het standaardthema van easy2edit: oranje en grijs, met het easy2edit-logo.", "overrides": {"brand_logo": "easy2edit", "primary": "#f2823f", "secondary": "#939497"}, "builtin": True},
    {"key": "standaard", "name": "RSTCC", "description": "De oorspronkelijke stijl met het RSTCC-logo.", "overrides": {"brand_logo": "rstcc", "primary": "#1b97d3", "secondary": "#f08a35"}, "builtin": True},
]


def _explicit(name, desc, mode, primary, secondary, light, dark, danger, ok, **layout):
    """Theme with hand-picked palettes. light/dark = (page, bg, card, hover, line, text, muted)."""
    names = ["page", "bg", "card", "hover", "line", "text", "muted"]
    overrides = {"primary": primary, "secondary": secondary, "danger": danger, "ok": ok, "default_mode": mode, **layout}
    overrides.update({f"light_{n}": v for n, v in zip(names, light)})
    overrides.update({f"dark_{n}": v for n, v in zip(names, dark)})
    return {"key": name.lower().replace(" ", "-"), "name": name, "description": desc, "overrides": overrides, "mode": mode, "builtin": True}


PRESET_DEFS.append(_explicit(
    "Studio2", "Oranje en grijs, passend bij het Studio2-logo", "light", "#f18745", "#939497",
    ("#ffffff", "#f6f6f6", "#ffffff", "#fafafa", "#e6e6e6", "#373736", "#7c7d80"),
    ("#1c1c1d", "#141414", "#242425", "#2d2d2e", "#3a3a3b", "#f1f1f1", "#a0a1a4"),
    "#dc2626", "#16a34a", font_body="Montserrat", font_heading="Montserrat", radius=6, btn_radius=6,
    shadow="soft", heading_weight="600", brand_logo="studio2", header_layout="classic", header_style="solid", menu_style="underline", footer_layout="brand", footer_tone="card", footer_brand="logo", block_style="card"))


def presets():
    """The built-in themes plus the theme packages that are switched on."""
    from . import themepacks

    out = []
    builtin = [{"key": m["key"], "name": m["name"], "description": m["description"], "mode": m.get("mode"), "overrides": m["values"], "assets": len(m.get("assets", {})) + len(m.get("home", []))} for m in themepacks.builtin_manifests()]
    for p in [*builtin, *themepacks.enabled_defs()]:
        values = merged(p["overrides"])
        _, errors = validate(values)
        if errors:
            continue
        out.append({"key": p["key"], "name": p["name"], "description": p["description"], "mode": p.get("mode"), "assets": p.get("assets", 0), "values": values})
    return out
