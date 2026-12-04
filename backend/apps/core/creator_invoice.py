# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The invoice of a creator order (the task "Factuur verstuurd" in the stage Opgeleverd). The team chooses:
- easy2edit: easy2edit makes the invoice to the customer (the licence for the period he chose, the hosting and a design made to measure) and mails it;
- upload: the reseller sends his own invoice (a PDF);
- later: the reseller invoices the customer later himself (the task is ticked off, so the project can be finished).
When easy2edit does not invoice the customer, the reseller collects the money: easy2edit then makes a commission note (provisienota) for the reseller,
following the settings: the share of RST over the software (the reseller's own share, else the default of the price list) plus the purchase price of the hosting.
The standard reseller (the house itself) gets no commission note. Every invoice is made once per order (the references of its lines are unique)."""
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import Invoice, InvoiceLine

MODES = ("easy2edit", "upload", "later")
TWO = Decimal("0.01")


def _q(v):
    return Decimal(v).quantize(TWO)


def plan(order):
    """What the order costs for its period (ex VAT) and what the reseller owes when he invoices himself.
    -> {months, vat_rate, lines: [{key, label, ex}], ex, vat, incl, commission: {reseller, share, lines, ex, vat, incl} | None}"""
    from . import presets, pricing, resellers

    d = order.data or {}
    cfg = pricing.load()
    vat = Decimal(str(cfg.get("vat_rate", 21)))
    months = int(d.get("renew_months") or 12)
    disc = next((Decimal(str(p.get("discount", 0))) for p in (cfg.get("periods") or {}).values() if int(p.get("months", 0)) == months), Decimal(0))
    factor = Decimal(months) * (100 - disc) / 100
    p = presets.BY_KEY.get(str(d.get("preset") or ""))
    try:
        mods, plugs = (presets._wanted_modules(p), presets.plugins_for(p)) if p else (set(), [])
    except Exception:  # noqa: BLE001 - a preset that can not be read: the base price
        mods, plugs = set(), []
    monthly, _ = pricing.price_of(mods, plugs, d.get("hosting"))
    hp, ho = pricing.hosting_price(d.get("hosting"))
    soft, host = _q((monthly - hp) * factor), _q(hp * factor)
    period = {1: "1 maand", 3: "3 maanden", 12: "12 maanden"}.get(months, f"{months} maanden")
    lines = [{"key": "licence", "label": f"Licentie easy2edit ({period}{f', {disc:g}% korting' if disc else ''})", "ex": soft}]
    if host > 0:
        lines.append({"key": "hosting", "label": f"Hosting: {ho['label']} ({period})", "ex": host})
    des = d.get("design") or {}
    if des.get("mode") == "custom" and des.get("rate") not in (None, ""):
        try:
            amount = _q(Decimal(str(des.get("hours") or 0)) * Decimal(str(des["rate"])))
        except Exception:  # noqa: BLE001
            amount = Decimal(0)
        if amount > 0:
            lines.append({"key": "design", "label": f"Design op maat ({Decimal(str(des.get('hours'))):g} uur)", "ex": amount})
    out = {"months": months, "vat_rate": float(vat), **_sum(lines, vat), "commission": None}
    r = order.reseller
    if r and not r.is_default and r.pk != resellers.default_id():
        share = resellers.share_of(r)
        cl = [{"key": "commission", "label": f"Provisie easy2edit: {share:g}% over de licentie ({period})", "ex": _q(soft * share / 100)}]
        cost = _q(Decimal(str(ho.get("cost") or 0)) * factor) if ho else Decimal(0)
        if cost > 0:
            cl.append({"key": "hosting_cost", "label": f"Inkoop hosting: {ho['label']} ({period})", "ex": cost})
        cl = [x for x in cl if x["ex"] > 0]
        if cl:
            out["commission"] = {"reseller": r.name, "share": float(share), **_sum(cl, vat)}
    return out


def _sum(lines, vat):
    ex = sum((x["ex"] for x in lines), Decimal(0))
    incl = sum((_q(x["ex"] * (100 + vat) / 100) for x in lines), Decimal(0))
    return {"lines": lines, "ex": ex, "vat": incl - ex, "incl": incl}


def public(p):
    """The plan as JSON (numbers as floats)."""
    f = lambda x: {**x, "lines": [{**l, "ex": float(l["ex"])} for l in x["lines"]], "ex": float(x["ex"]), "vat": float(x["vat"]), "incl": float(x["incl"])}  # noqa: E731
    return {**f(p), "commission": f(p["commission"]) if p.get("commission") else None}


@transaction.atomic
def _make(order, ref, part, bill, reseller, entity, person, note):
    """One invoice of this order (made once: the reference of its first line is unique). -> the invoice."""
    from . import invoicing

    old = InvoiceLine.objects.filter(ref=f"{ref}-{part['lines'][0]['key']}").select_related("invoice").first()
    if old:
        return old.invoice
    now = timezone.now()
    inv = Invoice.objects.create(number=invoicing._number(now), site=order.site, reseller=reseller, entity=entity, person=person, bill_kind=bill["kind"], bill_name=bill["name"][:160],
                                 bill_vat=bill.get("vat", "")[:40], bill_email=bill.get("email", "")[:160], bill_address=bill.get("address") or {}, period=now.strftime("%Y-%m"),
                                 due_at=(now + timedelta(days=invoicing.DUE_DAYS)).date(), note=note[:300])
    vat = invoicing.vat_rate()
    for l in part["lines"]:
        InvoiceLine.objects.create(invoice=inv, kind={"licence": "licence", "hosting": "hosting", "hosting_cost": "hosting"}.get(l["key"], "other"), description=l["label"][:200],
                                   amount_incl=_q(l["ex"] * (100 + vat) / 100), vat_rate=vat, ref=f"{ref}-{l['key']}")
    return inv


def invoicing_total(inv):
    from . import invoicing

    return invoicing.totals(inv)["incl"]


def _address(x, keys=("street", "house_number", "postal_code", "city", "country")):
    return {k: str((x or {}).get(k) or "") for k in keys}


def customer_invoice(order):
    """The invoice of easy2edit to the customer of the order. -> the invoice."""
    d, e = order.data or {}, order.entity
    p = plan(order)
    if p["ex"] <= 0:
        from .creator import CreatorError

        raise CreatorError("Deze order heeft geen bedrag om te factureren.")
    if e:
        bill = {"kind": "company", "name": e.legal_name or e.name or "", "vat": e.vat_no or "", "email": e.email or d.get("contact_email") or "", "address": {k: getattr(e, k) or "" for k in ("street", "house_number", "postal_code", "city", "country")}}
    else:
        who = f"{d.get('contact_first_name', '')} {d.get('contact_last_name', '')}".strip()
        bill = {"kind": "person", "name": who or d.get("contact_email") or "", "email": d.get("contact_email") or "", "address": _address(d)}
    return _make(order, f"order-{order.pk}", p, bill, order.reseller, e, order.person, f"Order {order.pk}: {d.get('site_name') or ''}")


def commission_note(order):
    """The commission note of easy2edit to the reseller of the order (when the reseller invoices the customer himself). -> the invoice, or None (no reseller, the standard reseller, nothing owed)."""
    from . import resellers

    p = plan(order)
    c, r = p.get("commission"), order.reseller
    if not c or not r:
        return None
    ent = resellers.entity_of(r)
    fin = resellers.first_of(resellers.people_of(r.contacts), "financial").get("email") or r.email or ""
    bill = {"kind": "company", "name": r.name, "vat": r.vat_id or "", "email": fin, "address": _address(r.address)}
    inv = _make(order, f"order-{order.pk}-reseller", c, bill, r, ent, None, f"Provisienota order {order.pk}: {(order.data or {}).get('site_name') or ''}")
    _mail_reseller(order, inv, c, fin)
    return inv


def _mail_reseller(order, inv, c, to):
    from apps.communication import sending

    from . import creator

    if "@" not in str(to):
        return
    d = order.data or {}
    eur = lambda v: f"€ {v:.2f}".replace(".", ",")  # noqa: E731
    lines = "\n".join(f"- {l['label']}: {eur(l['ex'])}" for l in c["lines"])
    body = (f"Je factureert de klant van de order {d.get('site_name') or order.pk} zelf. Daarom maakt easy2edit een provisienota voor je.\n\n"
            f"Provisienota {inv.number}\n{lines}\nTotaal ex btw: {eur(c['ex'])}\nBtw: {eur(c['vat'])}\nTotaal: {eur(c['incl'])}\n\n"
            f"Je vindt de nota onder Facturen: {creator.site_url()}/dashboard/invoices\n")
    try:
        sending.send_email(to, f"Provisienota {inv.number}: {d.get('site_name') or ''}", body)
    except Exception:  # noqa: BLE001 - the note is made; the e-mail is a courtesy
        pass
