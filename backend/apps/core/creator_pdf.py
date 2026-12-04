# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The order of the easy2edit creator as a PDF to print: the licence key and the installation code in large type, how to install, and the data of the website.
Same house style as the licence overview (setup_pdf)."""
import io
from datetime import date, datetime

from . import system
from .pricing_pdf import DARK, GREY, LIGHT, ORANGE
from .creator import HOW, design_label, how_lines
from .setup_pdf import _logo

T = {
    "nl": {"q_title": "Offerte", "q_sub": "Een voorstel voor je nieuwe easy2edit-website. Geef akkoord op je dashboard; daarna krijg je de installatiecode en de licentiesleutel.",
           "q_keep": "Bekijk, wijzig of accepteer deze offerte op je dashboard bij 'Mijn easy2edit-order'.", "title": "Installatie-order", "sub": "Je nieuwe easy2edit-website staat klaar om te installeren", "date": "Datum", "licence": "Licentiesleutel", "code": "Installatiecode", "valid": "Geldig tot",
           "how": "Zo installeer je de website", "s1": "Open de installatie van je nieuwe easy2edit-website.", "s2": "Kies bij de eerste stap 'Ik heb een installatiecode'.",
           "s3": "Vul de licentiesleutel en de installatiecode hierboven in en kies Gebruiken.", "s4": "Je gegevens, de standaard installatie en de hosting staan dan klaar. Je hoeft niet te betalen.",
           "data": "Gegevens", "site": "Website", "url": "Adres", "company": "Bedrijf", "kvk": "KVK-nummer", "address": "Adres bedrijf", "contact": "Contactpersoon", "email": "E-mail", "mobile": "Mobiel",
           "preset": "Standaard installatie", "hosting": "Hosting", "term": "Betalen", "until": "Licentie geldig tot", "reseller": "Reseller", "design": "Design", "d_custom": "Op maat gemaakt, {0} uur", "d_rate": " x € {0} = € {1} (ex btw)", "d_template": "Template: {0}", "d_proposal": "Voorstel design ({0} bestanden)", "d_later": "Nog geen keuze (later)", "month": "Per maand", "quarter": "Per kwartaal", "year": "Per jaar",
           "keep": "Bewaar dit document goed: met de licentiesleutel en de installatiecode kan de website worden geïnstalleerd.", "page": "Pagina"},
    "en": {"q_title": "Quote", "q_sub": "A proposal for your new easy2edit website. Approve it on your dashboard; you then get the installation code and the licence key.",
           "q_keep": "View, change or accept this quote on your dashboard under 'My easy2edit order'.", "title": "Installation order", "sub": "Your new easy2edit website is ready to be installed", "date": "Date", "licence": "Licence key", "code": "Installation code", "valid": "Valid until",
           "how": "How to install the website", "s1": "Open the installation of your new easy2edit website.", "s2": "In the first step choose 'I have an installation code'.",
           "s3": "Fill in the licence key and the installation code above and choose Use.", "s4": "Your details, the default installation and the hosting are then ready. You do not have to pay.",
           "data": "Details", "site": "Website", "url": "Address", "company": "Company", "kvk": "Chamber of Commerce no.", "address": "Company address", "contact": "Contact person", "email": "E-mail", "mobile": "Mobile",
           "preset": "Default installation", "hosting": "Hosting", "term": "Payment", "until": "Licence valid until", "reseller": "Reseller", "design": "Design", "d_custom": "Custom made, {0} hours", "d_rate": " x € {0} = € {1} (excl. VAT)", "d_template": "Template: {0}", "d_proposal": "Design proposal ({0} files)", "d_later": "No choice yet (later)", "month": "Monthly", "quarter": "Quarterly", "year": "Yearly",
           "keep": "Keep this document safe: with the licence key and the installation code the website can be installed.", "page": "Page"},
}


def build(data, code, licence, expires="", lang="nl", names=None):
    """The PDF (bytes). data = the fields of the order; names = {preset, hosting, reseller}: the readable names of the choices."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    t = dict(T.get(lang) or T["en"])
    if not code:  # a quote: no code and no key yet
        t.update({"title": t["q_title"], "sub": t["q_sub"], "keep": t["q_keep"]})
    names = names or {}
    esc = lambda v: str(v or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # noqa: E731

    def nl_date(v):
        try:
            return datetime.strptime(str(v or "")[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
        except ValueError:
            return ""

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=12 * mm, bottomMargin=15 * mm, title=f"{t['title']} {code}", author="easy2edit")
    st = lambda **k: ParagraphStyle("x", fontName=k.pop("font", "Helvetica"), **k)  # noqa: E731
    h1 = st(fontSize=24, leading=28, textColor=colors.HexColor(DARK), font="Helvetica-Bold")
    h2 = st(fontSize=12.5, leading=16, textColor=colors.HexColor(ORANGE), font="Helvetica-Bold", spaceBefore=8, spaceAfter=3)
    body = st(fontSize=9.8, leading=14, textColor=colors.HexColor(DARK))
    small = st(fontSize=8.2, leading=11.5, textColor=colors.HexColor(GREY))
    story = []
    logo = _logo()
    head = [Image(str(logo), width=48 * mm, height=48 * mm * 162 / 461) if logo else Paragraph("<b>easy2edit</b>", h1),
            Paragraph(f"<para align='right'><font color='{GREY}'>{t['date']}: {date.today().strftime('%d-%m-%Y')}</font></para>", body)]
    tb = Table([head], colWidths=[100 * mm, 70 * mm])
    tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 2.5, colors.HexColor(ORANGE)), ("BOTTOMPADDING", (0, 0), (-1, 0), 8)]))
    story += [tb, Spacer(1, 4 * mm), Paragraph(t["title"], h1), Paragraph(esc(t["sub"]), small), Spacer(1, 4 * mm)]

    def box(label, value, size):
        b = Table([[Paragraph(f"<para align='center'><font color='{GREY}'>{esc(label)}</font></para>", small)],
                   [Paragraph(f"<para align='center' leading='{size + 6}'><font name='Courier-Bold' size='{size}'>{esc(value)}</font></para>", body)]], colWidths=[83 * mm])
        b.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LIGHT)), ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(ORANGE)), ("TOPPADDING", (0, 0), (-1, 0), 8),
                               ("BOTTOMPADDING", (0, 0), (-1, 0), 0), ("TOPPADDING", (0, 1), (-1, 1), 2), ("BOTTOMPADDING", (0, 1), (-1, 1), 10), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
        return b
    if code:
        story.append(Table([[box(t["licence"], licence, 15), box(t["code"], code, 24)]], colWidths=[87 * mm, 83 * mm], style=[("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 4 * mm), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        if expires:
            story += [Spacer(1, 2 * mm), Paragraph(f"<para align='center'><font color='{GREY}'>{t['valid']}: <b>{nl_date(expires)}</b></font></para>", small)]
        story += [Paragraph(t["how"], h2)]
        steps = Table([[Paragraph(f"<font color='white'><b>{i}</b></font>", body), Paragraph(esc(t[f"s{i}"]), body)] for i in range(1, 5)], colWidths=[8 * mm, 162 * mm])
        steps.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor(ORANGE)), ("ALIGN", (0, 0), (0, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("LINEBELOW", (0, 0), (-1, -1), 2, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (1, 0), (1, -1), 8)]))
        story.append(steps)

    def kv(rows):
        tbl = Table([[Paragraph(f"<font color='{GREY}'>{esc(k)}</font>", body), Paragraph(f"<b>{esc(v)}</b>", body)] for k, v in rows if str(v or "").strip()], colWidths=[48 * mm, 122 * mm])
        tbl.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e3e3e5")), ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return tbl
    addr = system.compose_address({k: data.get(k, "") for k in system.ADDRESS_PARTS})
    if str(data.get("country") or "").strip():
        addr = f"{addr}, {data.get('country')}" if addr else str(data.get("country"))
    months = int(data.get("renew_months") or 12) if str(data.get("renew_months") or "12").isdigit() else 12
    # how it works: when the website can be installed, and where to follow the status
    hl = how_lines(data, names, lang if lang in HOW else "en")
    howbox = Table([[Paragraph(f"<font color='{ORANGE}'><b>•</b></font>", body), Paragraph(esc(x), body)] for x in hl], colWidths=[6 * mm, 164 * mm])
    howbox.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LIGHT)), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                                ("LEFTPADDING", (0, 0), (0, -1), 8), ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, -1), (-1, -1), 8)]))
    story += [Paragraph((HOW.get(lang) or HOW["en"])["how_title"], h2), howbox]
    story += [Paragraph(t["data"], h2), kv([(t["site"], data.get("site_name")), (t["url"], data.get("frontend_url")), (t["company"], data.get("company_name")), (t["kvk"], data.get("kvk")),
                                           (t["address"], addr), (t["contact"], " ".join(x for x in (data.get("contact_first_name"), data.get("contact_last_name")) if x)),
                                           (t["email"], data.get("contact_email")), (t["mobile"], data.get("mobile")), (t["preset"], names.get("preset")), (t["design"], design_label(data.get("design"), t)), (t["hosting"], names.get("hosting")),
                                           (t["term"], {1: t["month"], 3: t["quarter"]}.get(months, t["year"])), (t["until"], nl_date(data.get("license_until"))), (t["reseller"], names.get("reseller"))])]
    story += [Spacer(1, 5 * mm), Paragraph(esc(t["keep"]), small)]

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(ORANGE))
        canvas.rect(0, 0, A4[0], 4 * mm, stroke=0, fill=1)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(GREY))
        canvas.drawString(20 * mm, 9 * mm, " · ".join(x for x in ("easy2edit", names.get("status_site") or "easy2edit.com", code) if x)[:110])
        canvas.drawRightString(A4[0] - 20 * mm, 9 * mm, f"{t['page']} {d.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
