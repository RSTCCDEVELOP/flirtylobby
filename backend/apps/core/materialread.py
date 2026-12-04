# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Read the material of the customer (a PDF, pictures): the colours are MEASURED in the pictures and the facts in the text (hex colours, fonts, words like a vertical menu) are found, so the creator fills
in the colours and the choices of the questionnaire from the material and not from an assumption.

  palette(images)        -> {"primary", "secondary", "bg", "card", "text", "accents": [...], "mode": "light|dark"} or {} (the colours that the pictures show, as #rrggbb)
  text_facts(text)       -> {"hex": [...], "fonts": [...], "nav": "vertical|horizontal|", "mood": [...]}
  facts_block(facts)     -> the lines for the prompt that tell the designer what was read, or ''

Pure functions: nothing is stored here (the caller keeps the result in the brief)."""
import colorsys
import io
import re

FONT_WORDS = ("Playfair Display", "Fraunces", "Cormorant Garamond", "DM Serif Display", "Lora", "Merriweather", "Libre Baskerville", "Inter", "Poppins", "Montserrat", "Raleway", "DM Sans", "Manrope", "Outfit",
              "Work Sans", "Nunito", "Roboto", "Open Sans", "Lato", "Georgia", "Times New Roman", "Arial", "Helvetica", "Dancing Script", "Pacifico", "Bebas Neue", "Oswald", "Space Grotesk")
MOODS = {"editorial": r"editorial", "premium": r"premium|luxe|luxury|exclusive", "minimal": r"minimal|minimalist", "classic": r"classic|klassiek|elegant", "playful": r"playful|speels|fun", "bold": r"\bbold\b|krachtig|stoer",
         "warm": r"\bwarm\b|artisanal|ambachtelijk", "modern": r"modern"}


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(v)))) for v in rgb)


def _hls(rgb):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
    return h * 360, l, s


def _near(a, b, d=38):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 < d


def _flat_pixels(im):
    """The pixels of flat areas (backgrounds, buttons, panels, headings): the pixels of photos, skin, hair and wood texture are left out, so the brand colours of a design show and not the colours of its photos."""
    from PIL import ImageFilter

    edges = im.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v < 6 else 0)
    flat = [p for p, m in zip(im.getdata(), edges.getdata()) if m]
    return flat if len(flat) > 0.05 * im.size[0] * im.size[1] else list(im.getdata())


def palette(images):
    """The colours that a set of pictures (bytes of jpeg/png) shows in their FLAT areas: [primary, secondary, bg, card, text, accents, mode] as #rrggbb, or {} when nothing can be read."""
    try:
        from PIL import Image
    except Exception:  # noqa: BLE001
        return {}
    bins, modes = {}, []
    for raw in list(images or [])[:6]:
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.thumbnail((360, 360))
            px = _flat_pixels(im)
            if not px:
                continue
            modes.append(sum(0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px) / len(px) / 255)
            for r, g, b in px:
                k = (r // 14 * 14 + 7, g // 14 * 14 + 7, b // 14 * 14 + 7)
                bins[k] = bins.get(k, 0) + 1
        except Exception:  # noqa: BLE001 - one picture that can not be read is skipped
            continue
    if not bins:
        return {}
    total = sum(bins.values())
    info = [(rgb, n / total, *_hls(rgb)) for rgb, n in bins.items()]  # (rgb, share, hue, lightness, saturation)
    light_pages = sum(1 for m in modes if m >= 0.5)
    mode = "light" if light_pages >= len(modes) / 2 else "dark"  # what most of the designs show (the title of a design says nothing)
    brand = [i for i in info if i[4] > 0.33 and 0.14 < i[3] < 0.66]
    clusters = {}
    for i in brand:  # the brand colours by hue (a colour with its tints and shades)
        key = round(i[2] / 24) % 15
        clusters.setdefault(key, []).append(i)
    ranked = sorted(clusters.values(), key=lambda c: -sum(x[1] for x in c))
    pick = lambda c: max((x for x in c if x[3] >= 0.2), key=lambda x: x[1], default=max(c, key=lambda x: x[1]))[0]  # noqa: E731 - the most used one, not the deepest shadow
    primary = pick(ranked[0]) if ranked else max(info, key=lambda i: i[1] * (0.3 + i[4]))[0]
    second = None
    for c in ranked[1:]:  # a second brand colour that really shows (the gold of a logo, a green); the browns of wood, leather and skin are not a brand colour
        cand = _hls(pick(c))
        if sum(x[1] for x in c) >= 0.04 and not (10 <= cand[0] <= 50 and cand[1] < 0.5) and min(abs(cand[0] - _hls(primary)[0]), 360 - abs(cand[0] - _hls(primary)[0])) > 28:
            second = pick(c)
            break
    if second is None:  # else the soft tint of the brand colour that the design uses (the pink next to a burgundy)
        ph = _hls(primary)[0]
        tints = [i for i in info if i[4] > 0.3 and 0.6 < i[3] < 0.9 and min(abs(i[2] - ph), 360 - abs(i[2] - ph)) < 25]
        if tints:
            second = max(tints, key=lambda i: i[1])[0]
    if mode == "light":
        lights = sorted([i for i in info if i[3] > 0.88], key=lambda i: -i[1])
        bg = lights[0][0] if lights else (255, 255, 255)
        card = (255, 255, 255)
        darks = sorted([i for i in info if i[3] < 0.32], key=lambda i: -i[1])
        text = darks[0][0] if darks else (31, 41, 51)
    else:
        darks = sorted([i for i in info if i[3] < 0.22], key=lambda i: -i[1])
        bg = darks[0][0] if darks else (17, 20, 27)
        card = tuple(min(255, v + 14) for v in bg)
        lights = sorted([i for i in info if i[3] > 0.85], key=lambda i: -i[1])
        text = lights[0][0] if lights else (240, 240, 240)
    accents = [_hex(c[0]) for c in sorted(brand, key=lambda i: -i[1])[:6]]
    return {"primary": _hex(primary), "secondary": _hex(second) if second else _hex(tuple(min(255, v + 45) for v in primary)), "bg": _hex(bg), "card": _hex(card), "text": _hex(text), "accents": accents, "mode": mode}


def text_facts(text):
    """What the words of a document tell: hex colours, font names, a vertical or horizontal menu, the mood words."""
    t = str(text or "")
    hexes = list(dict.fromkeys(h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", t)))[:10]
    fonts = [f for f in FONT_WORDS if re.search(re.escape(f), t, re.I)][:4]
    low = t.lower()
    nav = "vertical" if re.search(r"vertical\w* nav|verticale navigatie|side ?menu|sidebar|zijmenu", low) else ("horizontal" if re.search(r"horizontal\w* nav|horizontale navigatie", low) else "")
    mood = [k for k, rx in MOODS.items() if re.search(rx, low)]
    return {"hex": hexes, "fonts": fonts, "nav": nav, "mood": mood}


def facts_block(pal, facts, name=""):
    """The lines for the designer: what was MEASURED and what was FOUND in the material, with the rule to use it."""
    lines = []
    if pal:
        lines.append(f"COLOURS MEASURED in the pictures of {name or 'the material'}: primary {pal['primary']}, secondary {pal['secondary']}, background {pal['bg']}, card {pal['card']}, text {pal['text']}, light/dark: {pal['mode']}; other colours seen: {', '.join(pal.get('accents') or [])}.")
    f = facts or {}
    if f.get("hex"):
        lines.append("HEX COLOURS written in the text: " + ", ".join(f["hex"]) + " (these win over the measured ones).")
    if f.get("fonts"):
        lines.append("FONTS named in the text: " + ", ".join(f["fonts"]) + ".")
    if f.get("nav"):
        lines.append(f"The material shows a {f['nav']} navigation (menu).")
    if f.get("mood"):
        lines.append("Mood words in the text: " + ", ".join(f["mood"]) + ".")
    return "\n".join(lines)


MATERIAL_RULE = """READ THE MATERIAL (the customer sent files or pictures): everything that the files show or say is DECIDED, so use it and do not fall back on a standard.
- Colours: the MEASURED colours come from the flat areas of the pictures (buttons, backgrounds, panels), not from the photos: use them as "colors" of the brief (primary, secondary, bg, card, text) and "color_mode" light or dark as measured (a design title such as "Premium Editorial" or the dark frame of one design does NOT make the whole website dark: follow what most of the designs show). Look at the pictures yourself too: when a measured colour is clearly not the brand colour that you see on the buttons, headings and logo, correct it. Never give a standard palette, never colours of the photos (skin, hair, wood) and never a dark theme with gold unless the designs really show that.
- Fill the "default" of EVERY question from the material: the feeling of the style (choose the option that matches the mood of the pictures and the words), the maximum width, the page layout, the pages and the extra functions you SEE (a shop with products = a webshop; a menu with a login = accounts), the language of the texts, the name and the contact details.
- Two backgrounds: the PAGE background (the colour around the content, often a dark or tinted brand colour) and the CONTENT background (the colour of the sections and cards): give BOTH in "colors" ("page" and "bg") and make sure they differ clearly; when the pictures show a light content on a dark or tinted frame, that frame is "page". Pictures that stand left and right of the content are part of the PAGE background, not of the content.
- Width: look at how wide the design is in the pictures. Bands, heroes and pictures that run from the left edge to the right edge of the PAGE (the browser, not of a centred column with a page background around it) = page-wide: set "max_width" 0 (the whole screen) and "header_wide" and "footer_wide" true; only a design with a clear centred column gets 960, 1100, 1280 or 1440. Never leave 1100 as an assumption when the pictures show a page-wide design.
- Layout type: say which of three the design is: FULL (100% of the browser: edge-to-edge header, bands, pictures and footer), BOXED (a centred column of 1100 px with a visible page background on both sides and its own container with radius, shadow, padding) or CUSTOM (another structure: a side menu, split screen, asymmetric or bento grid, floating or overlapping blocks, a dashboard; give its width 960, 1280 or 1440). Four background levels stay separate: the PAGE, the CONTENT container, a SECTION and a component (card): give each its own colour. Report what you see that easy2edit cannot do instead of inventing it.
- Frame: when the WHOLE website (header, sections and footer) stands as ONE centred column on a page background of its own (a dark or coloured area around it, often with photos or videos at the left and right, the column with round corners and a shadow), give "frame" in the brief: {"width": the column width in px at a screen of 1440 (600-1800), "page_bg": the hex colour AROUND the column, "photos": "sides" (pictures left and right) | "photo" (one photo behind the page) | "none", "radius": round corners of the column in px, "shadow": "none" | "soft" | "strong", "margin": the SPACE in px between the top of the browser and the top of the column (look: does the page background show ABOVE the header? then the column starts lower, often 12-32 px)}, with "header_wide" and "footer_wide" false. Such a design is never page-wide.
- Fonts: when a serif, an italic or a script is clearly used, say it in "font" ("serif" or "sans" or "round") and in "style"; a vertical menu means the side menu (say so in "style").
- Give the "brief" with colors, font, radius, color_mode, style, max_width, layouts, header_wide and footer_wide in EVERY answer, also when you still ask questions ("ready" false): the customer sees the colours at once and only corrects what is wrong.
- Several alternative designs in one file (for example "01 Classic Shop", "02 Modern Sidebar", "03 Premium Editorial"): ask ONE question "Which design should I follow?" with the names of the designs as the options and the first one as default, and write the chosen name at the start of "style" ("Follows design 02 Modern Sidebar: ..."). Describe what you SEE (the menu, the opening, the sections) and never invent another look.
- Never write that you "pre-filled sensible defaults" unless every default really comes from the material: say which things you read from the files."""
