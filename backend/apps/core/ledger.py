# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The costs and the earnings live on the easy2edit MAIN server, never on the website of the end user.

Website side: `report()` / `push()` tell the main server what this website used (tokens of the AI and the APIs, per day) and what its licence costs. It goes along with the ping at every login of an
administrator and with the command `report_usage`.
Main side: `store()` keeps it (`SiteUsage`, `EasySite.billing`); `earnings()` works out, per website and in total, per week, month, quarter and year, what the end user costs (incl. VAT), and what the
reseller and the product (the producer) earn on it: the licence (the producer gets its share of the software price, the reseller the rest and the profit on the hosting) and the use of tokens and APIs (the margin on the
purchase price, split by the producer margins: token margin and reseller margin). A reseller sees his own websites and his own earnings (login on the main server); a superadmin+ sees everything.
`bill_month()` makes the invoice lines of a month (licence and use) in the invoices of the main server (core/invoicing.py), once per website and month."""
import logging
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from . import sitemanager
from .models import EasySite, SiteUsage

logger = logging.getLogger(__name__)
KEYS = ("week", "month", "quarter", "year")
DAYS = {"week": 7, "month": 30, "quarter": 91, "year": 365}
TWO = Decimal("0.01")
q2 = lambda v: Decimal(str(v)).quantize(TWO, rounding=ROUND_HALF_UP)  # noqa: E731


# ── website side ──
def usage_rows(days=45):
    """What this website used per day: [{day, kind (ai | api), requests, tokens_in, tokens_out, cost_eur, charged_eur}]. The days are sent again (the main server replaces them)."""
    from apps.integrations.models import AiUsage

    since = timezone.now() - timedelta(days=days)
    cost = ExpressionWrapper(F("cost") * F("rate"), output_field=DecimalField(max_digits=24, decimal_places=10))
    qs = (AiUsage.objects.filter(created_at__gte=since, ok=True).annotate(d=TruncDate("created_at")).values("d", "provider")
          .annotate(n=Count("id"), ti=Sum("tokens_in"), to=Sum("tokens_out"), c=Sum(cost), ch=Sum("charged")))
    acc = {}
    for r in qs:
        k = (r["d"].isoformat(), "api" if r["provider"] == "api" else "ai")
        a = acc.setdefault(k, {"requests": 0, "tokens_in": 0, "tokens_out": 0, "cost_eur": Decimal(0), "charged_eur": Decimal(0)})
        a["requests"] += r["n"]
        a["tokens_in"] += int(r["ti"] or 0)
        a["tokens_out"] += int(r["to"] or 0)
        a["cost_eur"] += Decimal(r["c"] or 0)
        a["charged_eur"] += Decimal(r["ch"] or 0)
    return [{"day": d, "kind": kind, **{k: (str(v) if isinstance(v, Decimal) else v) for k, v in a.items()}} for (d, kind), a in sorted(acc.items())]


def billing_snapshot():
    """The licence price of this website, for the main server: per month incl. VAT, the hosting in it and what the host charges."""
    from . import license_price, pricing
    from .models import License

    lic = License.objects.filter(pk=1).first()
    month = license_price.monthly(lic) if lic else Decimal(0)
    hl = license_price.hosting_line(lic) if lic else None
    cost = Decimal(0)
    if hl:
        o = next((x for x in pricing.hosting_options() if x["key"] == hl["key"]), None)
        cost = Decimal(str(o.get("cost") or 0)) if o else Decimal(0)
    return {"price_incl_month": str(q2(month)), "hosting_incl_month": str(q2(hl["price"])) if hl else "0.00", "hosting_cost_ex_month": str(q2(cost)), "renew_months": int(lic.renew_months) if lic else 12,
            "vat_rate": str(pricing.load()["vat_rate"])}


def report():
    return {"rows": usage_rows(), "billing": billing_snapshot()}


def push():
    """Send the use and the licence price to the main server. The main server itself keeps it directly. Never raises."""
    try:
        if sitemanager.disabled() and not sitemanager.server_enabled():
            return {"ok": False}
        data = report()
        if sitemanager.server_enabled():
            site = EasySite.objects.filter(instance_id=sitemanager.instance_id()).first()
            if site:
                store(site, data)
            return {"ok": True}
        key = sitemanager._state().get("token") or ""
        if not key:
            return {"ok": False}
        api = sitemanager.global_settings.get()["api_url"]
        sitemanager._post(f"{api}/api/easy2edit/usage/", data, key)
        return {"ok": True}
    except Exception:  # noqa: BLE001  (reporting never breaks anything)
        logger.warning("usage report not sent", exc_info=True)
        return {"ok": False}


# ── main side ──
def _dec(v, hi=Decimal("1e9")):
    try:
        d = Decimal(str(v))
    except (InvalidOperation, ValueError):
        return Decimal(0)
    return d if Decimal(0) <= d <= hi else Decimal(0)


def store(site, data):
    """A website reports what it used and what its licence costs. The days that are in the report are replaced. -> number of rows."""
    n = 0
    for r in (data.get("rows") if isinstance(data, dict) else None) or []:
        try:
            day = date.fromisoformat(str(r.get("day"))[:10])
        except (ValueError, TypeError):
            continue
        kind = r.get("kind")
        if kind not in ("ai", "api") or day > timezone.now().date() + timedelta(days=1) or day < timezone.now().date() - timedelta(days=400):
            continue
        SiteUsage.objects.update_or_create(site=site, day=day, kind=kind, defaults={
            "requests": int(_dec(r.get("requests"), Decimal("1e9"))), "tokens_in": int(_dec(r.get("tokens_in"), Decimal("1e15"))), "tokens_out": int(_dec(r.get("tokens_out"), Decimal("1e15"))),
            "cost_eur": _dec(r.get("cost_eur")), "charged_eur": _dec(r.get("charged_eur"))})
        n += 1
    b = data.get("billing") if isinstance(data, dict) and isinstance(data.get("billing"), dict) else None
    if b:
        site.billing = {"price_incl_month": str(_dec(b.get("price_incl_month"), Decimal("100000"))), "hosting_incl_month": str(_dec(b.get("hosting_incl_month"), Decimal("100000"))),
                        "hosting_cost_ex_month": str(_dec(b.get("hosting_cost_ex_month"), Decimal("100000"))), "renew_months": int(min(max(_dec(b.get("renew_months"), Decimal(60)), 1), 60)) or 12,
                        "vat_rate": str(_dec(b.get("vat_rate"), Decimal(50)))}
        site.save(update_fields=["billing"])
    return n


def _shares(site):
    from . import pricing, resellers

    prod = pricing.producer()
    share = (resellers.share_of(site.reseller) if site.reseller_id else resellers.default_share()) / 100
    tm, rm = Decimal(str(prod["token_margin"])), Decimal(str(prod["reseller_margin"]))
    return share, (rm / tm if tm > 0 else Decimal(0))


def site_report(site, today=None):
    """One website: {costs, reseller, product} = {fixed | ai | api | total: {week | month | quarter | year: Decimal}}. Costs are incl. VAT; the earnings are ex VAT."""
    from . import pricing

    today = today or timezone.now().date()
    b = site.billing or {}
    vat = Decimal(str(b.get("vat_rate") or pricing.load()["vat_rate"])) / 100
    share, res_frac = _shares(site)
    month_incl = Decimal(str(b.get("price_incl_month") or 0)) if site.license_state == "active" else Decimal(0)
    host_incl = Decimal(str(b.get("hosting_incl_month") or 0)) if month_incl else Decimal(0)
    host_cost = Decimal(str(b.get("hosting_cost_ex_month") or 0))
    disc = {int(p.get("months", 0)): Decimal(str(p.get("discount", 0))) for p in (pricing.load().get("periods") or {}).values()}
    months = {"week": Decimal(12) / 52, "month": Decimal(1), "quarter": Decimal(3), "year": Decimal(12)}
    price = {"week": month_incl * 12 / 52, "month": month_incl, "quarter": month_incl * 3 * (100 - disc.get(3, 0)) / 100, "year": month_incl * 12 * (100 - disc.get(12, 0)) / 100}
    host_frac = host_incl / month_incl if month_incl else Decimal(0)
    costs, res, prod = ({k: {} for k in ("fixed", "ai", "api", "total")} for _ in range(3))
    for k in KEYS:
        incl = price[k]
        ex = incl / (1 + vat)
        host_ex = ex * host_frac
        soft_ex = ex - host_ex
        profit = max(host_ex - host_cost * months[k], Decimal(0)) if host_ex else Decimal(0)
        costs["fixed"][k] = q2(incl)
        prod["fixed"][k] = q2(soft_ex * share)
        res["fixed"][k] = q2(soft_ex - soft_ex * share + profit)
        since = today - timedelta(days=DAYS[k])
        for kind in ("ai", "api"):
            a = SiteUsage.objects.filter(site=site, kind=kind, day__gte=since).aggregate(c=Sum("cost_eur"), ch=Sum("charged_eur"))
            charged, cost = Decimal(a["ch"] or 0), Decimal(a["c"] or 0)
            margin = max(charged - cost, Decimal(0))
            costs[kind][k] = q2(charged * (1 + vat))
            res[kind][k] = q2(margin * res_frac)
            prod[kind][k] = q2(margin - margin * res_frac)
    for d in (costs, res, prod):
        d["total"] = {k: q2(sum(d[x][k] for x in ("fixed", "ai", "api"))) for k in KEYS}
    return {"costs": costs, "reseller": res, "product": prod}


def _sum(reports, who):
    out = {x: {k: Decimal(0) for k in KEYS} for x in ("fixed", "ai", "api", "total")}
    for r in reports:
        for x in out:
            for k in KEYS:
                out[x][k] += r[who][x][k]
    return out


def _ser(d):
    return {x: {k: str(q2(v)) for k, v in per.items()} for x, per in d.items()}


def reseller_ids(user):
    from . import invoicing

    return invoicing.reseller_ids(user)


def earnings(user, reseller_id=None):
    """What the main server tells this person: a superadmin+ all websites (and who earns what), a reseller his own websites without the earnings of the product. None when this is no main server or
    the person may not see it. -> {role, periods, totals: {costs, reseller, product?}, sites: [...]}"""
    if not sitemanager.server_enabled():
        return None
    plus = bool(getattr(user, "is_superplus", False))
    rids = reseller_ids(user)
    if not plus and not rids:
        return None
    qs = EasySite.objects.exclude(status="blocked").select_related("reseller")
    if not plus:
        qs = qs.filter(reseller_id__in=rids)
    elif reseller_id:
        qs = qs.filter(reseller_id=reseller_id)
    sites = list(qs)
    reports = [(s, site_report(s)) for s in sites]
    rows = []
    for s, r in reports:
        row = {"id": s.pk, "name": s.name or s.url, "url": s.url, "reseller": s.reseller.name if s.reseller_id else "", "license": s.license_state, "costs": _ser(r["costs"]), "reseller_earnings": _ser(r["reseller"])}
        if plus:
            row["product_earnings"] = _ser(r["product"])
        rows.append(row)
    totals = {"costs": _ser(_sum([r for _, r in reports], "costs")), "reseller": _ser(_sum([r for _, r in reports], "reseller"))}
    if plus:
        totals["product"] = _ser(_sum([r for _, r in reports], "product"))
    from . import pricing

    return {"role": "superadmin+" if plus else "reseller", "vat_rate": float(pricing.load()["vat_rate"]), "periods": list(KEYS), "totals": totals, "sites": rows}


# ── invoices (main) ──
def _payer(site):
    """Who the invoice is made out to: the company of the website on the main server (found on its domain), else the owner of the website."""
    from . import invoicing, siteowners
    from django.contrib.auth import get_user_model

    from .models import Entity

    host = siteowners.host_of(site.url)
    company = invoicing._by_domain(Entity, host, is_own=False)
    if company:
        return {"kind": "company", "name": company.legal_name or company.name, "vat": company.vat_no or "", "email": company.email or "", "is_own": False,
                "address": {k: getattr(company, k) or "" for k in ("street", "house_number", "postal_code", "city", "country")}}
    owner = invoicing._by_domain(get_user_model(), host)
    if owner:
        return {"kind": "person", "name": (owner.get_full_name() or owner.email)[:160], "vat": "", "email": owner.email or "", "is_own": False, "address": {}, "user_email": owner.email or ""}
    return {"kind": "person", "name": (site.name or site.url)[:160], "vat": "", "email": "", "is_own": False, "address": {}}


def bill_month(period=None):
    """Make the invoice lines of a month on the main server: the licence (the price per month incl. VAT) and the use of AI tokens and APIs (what was charged, plus VAT), once per website and month (the
    reference is unique). -> number of lines made."""
    from . import invoicing

    if not sitemanager.server_enabled():
        return 0
    today = timezone.now().date()
    if not period:
        first = today.replace(day=1)
        period = (first - timedelta(days=1)).strftime("%Y-%m")
    y, m = int(period[:4]), int(period[5:7])
    start = date(y, m, 1)
    end = (date(y + (m == 12), (m % 12) + 1, 1)) - timedelta(days=1)
    made = 0
    for site in EasySite.objects.filter(status="active"):
        b = site.billing or {}
        vat = Decimal(str(b.get("vat_rate") or 21)) / 100
        payer = _payer(site)
        lines = []
        if site.license_state == "active" and Decimal(str(b.get("price_incl_month") or 0)) > 0:
            lines.append((f"licence-{site.pk}-{period}", "licence", f"Licentie easy2edit {period}", Decimal(str(b["price_incl_month"]))))
        for kind, label in (("ai", "AI-tokens"), ("api", "API's")):
            a = SiteUsage.objects.filter(site=site, kind=kind, day__gte=start, day__lte=end).aggregate(ch=Sum("charged_eur"), n=Sum("requests"))
            amount = q2(Decimal(a["ch"] or 0) * (1 + vat))
            if amount > 0:
                lines.append((f"usage-{kind}-{site.pk}-{period}", "ai" if kind == "ai" else "other", f"{label} gebruikt in {period} ({int(a['n'] or 0)} requests)", amount))
        for ref, kind, desc, amount in lines:
            before = invoicing.InvoiceLine.objects.filter(ref=ref).exists()
            invoicing.add_charge(site, {"ref": ref, "kind": kind, "description": desc, "amount_incl": str(amount), "vat_rate": str(vat * 100), "payer": payer})
            made += 0 if before else 1
    return made
