# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net


"""The easy2edit creator: an order without paying gives an installation code (000-000) and a licence key; the new installation uses them in its onboarding."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.core import creator, license_price, presets, sitemanager
from apps.core.models import EasySite, Entity, InstallOrder, Reseller, ResellerLogin

User = get_user_model()


@pytest.fixture
def server(monkeypatch, db):
    monkeypatch.setattr(sitemanager, "server_enabled", lambda: True)
    monkeypatch.setattr(license_price, "hosting_options", lambda: [{"key": "shared", "label": "Gedeeld", "price": "5.00"}])
    from django.core.cache import cache

    cache.clear()


def form(**kw):
    return {"site_name": "Bakkerij Jansen", "company_name": "Bakkerij Jansen BV", "frontend_url": "bakkerijjansen.nl", "street": "Dorpsstraat", "house_number": "1",
            "postal_code": "1234 AB", "city": "Utrecht", "country": "Nederland", "contact_first_name": "Piet", "contact_last_name": "Jansen", "contact_email": "piet@bakkerijjansen.nl",
            "mobile": "+31612345678", "kvk": "12345678", "preset": presets.PRESETS[0]["key"], "hosting": "shared", "renew_months": 12, **kw}


def client(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


def test_a_superadmin_plus_makes_an_order_and_chooses_the_reseller(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2")
    res = client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk), format="json")
    assert res.status_code == 201, res.content
    o = InstallOrder.objects.get()
    assert len(o.code) == 7 and o.code[3] == "-" and o.code.replace("-", "").isdigit() and len(o.licence) == 19
    assert o.reseller == r and o.entity.name == "Bakkerij Jansen BV" and o.entity.registration_no == "12345678" and "bakkerijjansen.nl" in o.entity.domains
    assert o.person.email == "piet@bakkerijjansen.nl" and not o.person.has_usable_password() and o.person in o.entity.users.all()
    assert res.json()["order"]["code"] == o.code


def test_a_reseller_gets_his_own_reseller_whatever_he_sends(server):
    mine, other = Reseller.objects.create(name="Mijn"), Reseller.objects.create(name="Ander")
    ResellerLogin.objects.create(reseller=mine, email="rs@x.nl", active=True)
    u = User.objects.create(username="rs", email="rs@x.nl")
    res = client(u).post("/api/easy2edit/creator/", form(reseller_id=other.pk), format="json")
    assert res.status_code == 201, res.content
    assert InstallOrder.objects.get().reseller == mine
    assert client(u).get("/api/easy2edit/creator/").json()["may_choose_reseller"] is False


def test_somebody_else_may_not(server):
    u = User.objects.create(username="x", email="x@x.nl")
    assert client(u).post("/api/easy2edit/creator/", form(), format="json").status_code == 403


def test_missing_fields_are_refused(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    res = client(plus).post("/api/easy2edit/creator/", form(company_name="", preset="nope"), format="json")
    assert res.status_code == 400 and {"company_name", "preset"} <= set(res.json()["errors"])
    assert not InstallOrder.objects.exists()


def test_the_new_installation_uses_the_code(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", website="https://studio2.nl")
    client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk), format="json")
    o = InstallOrder.objects.get()
    site, key = EasySite.objects.create(instance_id="abc", status="pending"), "SITEKEY"
    site.token_hash = sitemanager._hash(key)
    site.save()
    anon = APIClient()
    assert anon.post("/api/easy2edit/creator/redeem/", {"licence": o.licence, "code": "999-999"}, format="json").status_code == 404
    res = anon.post("/api/easy2edit/creator/redeem/", {"licence": o.licence.lower().replace("-", ""), "code": o.code.replace("-", "")}, format="json", HTTP_X_EASY2EDIT_KEY=key)
    assert res.status_code == 200, res.content
    body = res.json()
    assert body["licence"] == o.licence and body["data"]["company_name"] == "Bakkerij Jansen BV" and body["reseller"]["name"] == "Studio2" and body["linked"]
    site.refresh_from_db()
    o.refresh_from_db()
    assert site.status == "active" and site.reseller == r and o.status == "used" and o.site == site
    assert anon.post("/api/easy2edit/creator/redeem/", {"licence": o.licence, "code": o.code}, format="json", HTTP_X_EASY2EDIT_KEY=key).status_code == 200  # the same website may ask again
    assert anon.post("/api/easy2edit/creator/redeem/", {"licence": o.licence, "code": o.code}, format="json").status_code == 409  # another one may not


def test_the_onboarding_takes_over_the_order_and_needs_no_payment(server, monkeypatch):
    from apps.core import setup_pay
    from apps.core.views import _reserved_number

    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    client(plus).post("/api/easy2edit/creator/", form(), format="json")
    o = InstallOrder.objects.get()
    admin = User.objects.create(username="adm", email="adm@x.nl")
    monkeypatch.setattr("apps.accounts.access.can_admin", lambda u: True)
    res = client(admin).post("/api/system/setup/order/", {"licence": o.licence, "code": o.code}, format="json")
    assert res.status_code == 200, res.content
    assert res.json()["fields"]["site_name"] == "Bakkerij Jansen" and res.json()["preset"] == presets.PRESETS[0]["key"]
    assert setup_pay.ok(admin) and _reserved_number() == o.licence


def test_a_cancelled_order_is_refused(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    c = client(plus)
    c.post("/api/easy2edit/creator/", form(), format="json")
    o = InstallOrder.objects.get()
    assert c.post(f"/api/easy2edit/creator/{o.pk}/", {"action": "cancel"}, format="json").json()["status"] == "cancelled"
    with pytest.raises(creator.CreatorError):
        creator.redeem(o.licence, o.code)


def test_next_finds_an_easy2edit_on_the_address_and_takes_its_installation_and_hosting(server, monkeypatch):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    EasySite.objects.create(instance_id="abc", name="Jansen", url="https://www.bakkerijjansen.nl", status="active", build="509", billing={"renew_months": 3})
    key = presets.PRESETS[1]["key"]
    asked = []

    def call_site(site, path, params=None, body=None, allow_blocked=False):
        asked.append((path, params))
        return {"choices": {"preset": key, "hosting": "shared", "renew_months": 12, "valid_until": "2027-05-01"}, "site": {"company_name": "Jansen BV", "kvk": "87654321", "phone": ""}}

    monkeypatch.setattr(sitemanager, "call_site", call_site)
    r = client(plus).get("/api/easy2edit/creator/lookup/", {"url": "bakkerijjansen.nl/"}).json()
    assert r["found"] and asked == [("info", {"part": "info"})]
    assert r["fill"]["preset"] == key and r["fill"]["hosting"] == "shared" and r["fill"]["renew_months"] == 12 and r["fill"]["license_until"] == "2027-05-01"
    assert r["fill"]["company_name"] == "Jansen BV" and "phone" not in r["fill"] and r["fill"]["site_name"] == "Jansen"
    assert client(plus).get("/api/easy2edit/creator/lookup/", {"url": "andere.nl"}).json() == {"found": False}


def test_lookup_uses_the_site_manager_when_the_website_does_not_answer(server, monkeypatch):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    EasySite.objects.create(instance_id="abc", name="Jansen", url="https://bakkerijjansen.nl", status="pending", install_name=presets.PRESETS[0]["name"], billing={"renew_months": 3})

    def call_site(*a, **k):
        raise sitemanager.RemoteError("pending", "Keur deze website eerst goed.")

    monkeypatch.setattr(sitemanager, "call_site", call_site)
    r = client(plus).get("/api/easy2edit/creator/lookup/", {"url": "https://bakkerijjansen.nl"}).json()
    assert r["found"] and r["warning"] == "Keur deze website eerst goed."
    assert r["fill"]["preset"] == presets.PRESETS[0]["key"] and r["fill"]["renew_months"] == 3 and "hosting" not in r["fill"]


def test_the_overview_shows_the_code_and_key_that_the_order_then_gets_and_the_pdf_is_made(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    c = client(plus)
    res = c.post("/api/easy2edit/creator/reserve/").json()
    assert c.post("/api/easy2edit/creator/reserve/").json()["code"] == res["code"]  # (the same until the order is made)
    pdf = c.post("/api/easy2edit/creator/pdf/", form(lang="nl"), format="json")
    assert pdf.status_code == 200 and pdf["Content-Type"] == "application/pdf" and pdf.content[:4] == b"%PDF"
    c.post("/api/easy2edit/creator/", form(), format="json")
    o = InstallOrder.objects.get()
    assert (o.code, o.licence) == (res["code"], res["licence"])
    assert c.get(f"/api/easy2edit/creator/{o.pk}/pdf/").content[:4] == b"%PDF"


def test_renew_gives_a_new_code_and_key_and_status_updates_reach_the_customer(server, monkeypatch):
    from apps.communication import sending

    sent = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **k: sent.append((to, subject)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    c = client(plus)
    c.post("/api/easy2edit/creator/", form(), format="json")
    o = InstallOrder.objects.get()
    old = (o.code, o.licence)
    r = c.post(f"/api/easy2edit/creator/{o.pk}/", {"action": "renew"}, format="json")
    assert r.status_code == 200 and (r.json()["code"], r.json()["licence"]) != old and sent[-1][0] == "piet@bakkerijjansen.nl"
    r = c.post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "stage": "inrichting", "text": "De teksten staan erin.", "notify": True}, format="json")
    assert r.json()["stage"] == "inrichting" and r.json()["updates"][0]["text"] == "De teksten staan erin." and "Inrichting" in sent[-1][1]
    assert c.post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "stage": "inrichting"}, format="json").status_code == 400  # (nothing new)
    me = client(o.person).get("/api/easy2edit/creator/mine/").json()["orders"]
    assert me[0]["stage"] == "inrichting" and me[0]["code"] == r.json()["code"] and "note" not in me[0]
    assert client(o.person).get(f"/api/easy2edit/creator/{o.pk}/pdf/").content[:4] == b"%PDF"
    other = User.objects.create(username="other", email="o@x.nl")
    assert client(other).get(f"/api/easy2edit/creator/{o.pk}/pdf/").status_code == 404


def test_remove_without_the_people_makes_the_person_inactive_and_with_them_removes_them(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    c = client(plus)
    c.post("/api/easy2edit/creator/", form(), format="json")
    o = InstallOrder.objects.get()
    pid, eid = o.person_id, o.entity_id
    assert c.delete(f"/api/easy2edit/creator/{o.pk}/?people=0").json() == {"removed": True, "person": "inactive", "entity": "kept", "files": 0, "invoices": 0, "invoices_kept": 0}
    assert not User.objects.get(pk=pid).is_active and Entity.objects.filter(pk=eid).exists() and not InstallOrder.objects.exists()
    c.post("/api/easy2edit/creator/", form(contact_email="kees@bakkerijjansen.nl"), format="json")
    o = InstallOrder.objects.get()
    pid2 = o.person_id
    User.objects.filter(pk=pid).delete()  # (the inactive person of the first order is gone, so the company is free)
    assert c.delete(f"/api/easy2edit/creator/{o.pk}/?people=1").json() == {"removed": True, "person": "deleted", "entity": "deleted", "files": 0, "invoices": 0, "invoices_kept": 0}
    assert not User.objects.filter(pk=pid2).exists() and not Entity.objects.filter(pk=eid).exists()


def test_deleting_a_reseller_moves_its_orders_and_websites_or_removes_them(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    gone, keep = Reseller.objects.create(name="Weg"), Reseller.objects.create(name="Blijft")
    c = client(plus)
    c.post("/api/easy2edit/creator/", form(reseller_id=gone.pk), format="json")
    site = EasySite.objects.create(instance_id="s1", url="https://a.nl", reseller=gone)
    with pytest.MonkeyPatch.context() as m:
        m.setattr(sitemanager, "server_enabled", lambda: True)
        info = c.get(f"/api/system/resellers/{gone.pk}/", {"links": 1}).json()
        assert info["orders"] == 1 and info["sites"] == 1 and {"id": keep.pk, "name": "Blijft"} in info["targets"]
        r = c.delete(f"/api/system/resellers/{gone.pk}/?move_to={keep.pk}").json()
    assert r["moved"]["orders"] == 1 and r["moved"]["sites"] == 1
    assert InstallOrder.objects.get().reseller == keep and EasySite.objects.get(pk=site.pk).reseller == keep and not Reseller.objects.filter(pk=gone.pk).exists()
    # without moving: the orders go, and with people=1 also the company and the person
    o = InstallOrder.objects.get()
    pid, eid = o.person_id, o.entity_id
    r = c.delete(f"/api/system/resellers/{keep.pk}/?people=1").json()
    assert r["removed_orders"] == 1 and r["persons"]["deleted"] == 1 and r["entities"]["deleted"] == 1
    assert not InstallOrder.objects.exists() and not User.objects.filter(pk=pid).exists() and not Entity.objects.filter(pk=eid).exists()


def test_the_pdf_name_has_the_company_and_the_address():
    from apps.core import creator

    assert creator.pdf_name("171-297", {"company_name": "RST Coaching & Consultancy B.V.", "frontend_url": "https://www.rstcc.net/x"}) == "easy2edit-order-RST-Coaching-Consultancy-B.V-rstcc.net-171-297.pdf"
    assert creator.pdf_name("171-297", {}) == "easy2edit-order-171-297.pdf"


def test_the_design_choice_custom_template_proposal_or_later(server, monkeypatch, tmp_path, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.core import templatepacks

    settings.SITE_DIR = tmp_path
    monkeypatch.setattr(templatepacks, "all_templates", lambda: {"starter": (None, {"name": "Starter"}, "product")})
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    c = client(plus)
    # no choice: later
    assert c.post("/api/easy2edit/creator/", form(), format="json").status_code == 201
    assert InstallOrder.objects.get().data["design"]["mode"] == "later"
    InstallOrder.objects.all().delete()
    # custom made needs hours; a template must exist
    assert "design" in c.post("/api/easy2edit/creator/", form(design={"mode": "custom"}), format="json").json()["errors"]
    assert "design" in c.post("/api/easy2edit/creator/", form(design={"mode": "template", "template": "nope"}), format="json").json()["errors"]
    assert c.post("/api/easy2edit/creator/", form(design={"mode": "custom", "hours": "12,5"}), format="json").status_code == 201
    assert InstallOrder.objects.get().data["design"] == {"mode": "custom", "hours": 12.5, "rate": None, "sites": [], "files": [], "text": ""}
    InstallOrder.objects.all().delete()
    assert "design" in c.post("/api/easy2edit/creator/", form(design={"mode": "custom", "hours": 4, "sites": ["geen website"]}), format="json").json()["errors"]
    assert "design" in c.post("/api/easy2edit/creator/", form(design={"mode": "custom", "hours": 4, "sites": [f"site{n}.nl" for n in range(6)]}), format="json").json()["errors"]
    assert c.post("/api/easy2edit/creator/", form(design={"mode": "custom", "hours": 4, "sites": ["www.mooi.nl", "", "https://ook.mooi.nl/pagina"]}), format="json").status_code == 201
    assert InstallOrder.objects.get().data["design"]["sites"] == ["https://www.mooi.nl", "https://ook.mooi.nl/pagina"]
    assert "12.5" in creator.design_label({"mode": "custom", "hours": 12.5})
    InstallOrder.objects.all().delete()
    assert c.post("/api/easy2edit/creator/", form(design={"mode": "template", "template": "starter"}), format="json").status_code == 201
    assert InstallOrder.objects.get().data["design"]["template_name"] == "Starter"
    InstallOrder.objects.all().delete()
    # a proposal: a picture or PDF is uploaded first; other files are refused
    assert c.post("/api/easy2edit/creator/design/", {"file": SimpleUploadedFile("x.exe", b"MZ")}, format="multipart").status_code == 400
    up = c.post("/api/easy2edit/creator/design/", {"file": SimpleUploadedFile("voorstel.pdf", b"%PDF-1.4", content_type="application/pdf")}, format="multipart")
    assert up.status_code == 201, up.content
    fid = up.json()["id"]
    assert "design" in c.post("/api/easy2edit/creator/", form(design={"mode": "proposal", "files": []}), format="json").json()["errors"]
    assert c.post("/api/easy2edit/creator/", form(design={"mode": "proposal", "files": [{"id": fid, "name": "voorstel.pdf"}, {"id": "0" * 24}]}), format="json").status_code == 201
    o = InstallOrder.objects.get()
    assert [x["id"] for x in o.data["design"]["files"]] == [fid]
    assert c.get(f"/api/easy2edit/creator/design/{fid}/").status_code == 200
    import shutil

    from apps.core import creator_pdf

    real = creator_pdf.build({"site_name": "X"}, "", "", "", "nl", {})  # a real PDF: its first page becomes the small picture of the tile
    up2 = c.post("/api/easy2edit/creator/design/", {"file": SimpleUploadedFile("echt.pdf", real, content_type="application/pdf")}, format="multipart").json()
    th = c.get(f"/api/easy2edit/creator/design/{up2['id']}/thumb/")
    if shutil.which("pdftoppm"):
        assert up2["thumb"] is True and th.status_code == 200 and th["Content-Type"] == "image/jpeg"
    else:
        assert th.status_code == 404
    other = User.objects.create(username="o", email="o@x.nl")
    assert client(other).get(f"/api/easy2edit/creator/design/{fid}/").status_code == 404
    creator.remove(o)
    assert not list((tmp_path / "private" / "creator_designs").glob(f"{fid}.*"))


def test_a_quote_has_no_code_and_its_customer_changes_and_approves_it(server, monkeypatch):
    from apps.core import creator_pdf

    sent = []
    monkeypatch.setattr(creator, "mail", lambda o, to=None: sent.append(("order", o.code)) or "piet@bakkerijjansen.nl")
    monkeypatch.setattr(creator, "mail_quote", lambda o, to=None: sent.append(("quote", o.pk)) or "piet@bakkerijjansen.nl")
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    res = client(plus).post("/api/easy2edit/creator/", form(kind="quote", send_mail=True), format="json")
    assert res.status_code == 201, res.content
    o = InstallOrder.objects.get()
    assert o.status == "quote" and o.code is None and o.licence is None and res.json()["order"]["kind"] == "quote"
    assert sent == [("quote", o.pk)]
    assert creator_pdf.build(o.data, "", "", "", "nl", creator.names_for(o.data, o.reseller))[:4] == b"%PDF"
    # the customer sees it on his dashboard, changes it and approves it
    piet = o.person
    c = client(piet)
    mine = c.get("/api/easy2edit/creator/mine/").json()["orders"]
    assert mine[0]["kind"] == "quote" and mine[0]["code"] == ""
    assert "live" in mine[0]["how"][0] and "bakkerijjansen.nl" in mine[0]["how"][0] and len(mine[0]["how"]) == 2  # no custom design: address live + where the status is
    assert len(creator.how_lines({"frontend_url": "x.nl", "design": {"mode": "custom"}}, {"reseller": "Studio2"})) == 3
    q = c.get(f"/api/easy2edit/creator/quote/{o.pk}/").json()
    assert q["quote"]["data"]["site_name"] == "Bakkerij Jansen" and q["may_choose_reseller"] is False
    assert c.put(f"/api/easy2edit/creator/quote/{o.pk}/", {**q["quote"]["data"], "site_name": "Bakkerij Jansen & Zn"}, format="json").status_code == 200
    o.refresh_from_db()
    assert o.data["site_name"] == "Bakkerij Jansen & Zn" and o.status == "quote"
    stranger = User.objects.create(username="s", email="s@x.nl")
    assert client(stranger).get(f"/api/easy2edit/creator/quote/{o.pk}/").status_code == 404
    acc = c.post(f"/api/easy2edit/creator/quote/{o.pk}/", {"action": "accept"}, format="json")
    assert acc.status_code == 200, acc.content
    o.refresh_from_db()
    assert o.status == "open" and o.code and o.licence and o.expires_at and o.data["stage"] == "besteld"
    assert sent[-1] == ("order", o.code)
    assert c.post(f"/api/easy2edit/creator/quote/{o.pk}/", {"action": "accept"}, format="json").status_code == 404  # no longer a quote


def test_the_hourly_rate_is_remembered_per_reseller(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2")
    c = client(plus)
    assert "design" in c.post("/api/easy2edit/creator/", form(reseller_id=r.pk, design={"mode": "custom", "hours": 10, "rate": "abc"}), format="json").json()["errors"]
    assert c.post("/api/easy2edit/creator/", form(reseller_id=r.pk, design={"mode": "custom", "hours": 10, "rate": "85,50"}), format="json").status_code == 201
    r.refresh_from_db()
    assert float(r.hourly_rate) == 85.5
    o = InstallOrder.objects.get()
    assert o.data["design"]["rate"] == 85.5 and "855,00" in creator.design_label(o.data["design"])
    tiles = c.get("/api/easy2edit/creator/").json()["resellers"]
    assert next(t for t in tiles if t["id"] == r.pk)["hourly_rate"] == "85.50"


def test_the_contact_person_gets_a_link_to_activate_his_account_and_is_logged_in(server, monkeypatch):
    from apps.accounts import activation
    from apps.communication import sending
    from apps.core import system

    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    real = system.get()
    monkeypatch.setattr(system, "get", lambda: {**real, "frontend_url": "https://api.easy2edit.com"})
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    assert client(plus).post("/api/easy2edit/creator/", form(kind="quote", send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    assert len(mails) == 1 and mails[0][0] == "piet@bakkerijjansen.nl" and "/account-activeren?t=" in mails[0][2]
    t = mails[0][2].split("account-activeren?t=")[1].split()[0]
    anon = APIClient()
    assert anon.post("/api/auth/activate/check/", {"t": t}, format="json").json()["email"] == "piet@bakkerijjansen.nl"
    assert anon.post("/api/auth/activate/check/", {"t": t + "x"}, format="json").status_code == 410
    assert anon.post("/api/auth/activate/", {"t": t, "password": "123"}, format="json").status_code == 400
    res = anon.post("/api/auth/activate/", {"t": t, "password": "Zon-Bakker-2026!x"}, format="json")
    assert res.status_code == 200, res.content
    assert res.json()["token"]
    o.person.refresh_from_db()
    assert o.person.check_password("Zon-Bakker-2026!x") and o.person.email_verified
    assert anon.post("/api/auth/activate/", {"t": t, "password": "Ander-Wachtwoord-99!"}, format="json").status_code == 410  # used: the link stops working
    # he has a password now: the next mail tells him to log in, without a link; a link never goes to another address
    assert "https://api.easy2edit.com/dashboard/" in creator.login_text(o, "https://api.easy2edit.com") and "account-activeren" not in creator.login_text(o, "https://api.easy2edit.com")
    new = User.objects.create(username="n", email="n@x.nl")
    new.set_unusable_password()
    new.save()
    o.person = new
    assert activation.link(new, "https://x.nl") and "account-activeren" not in creator.login_text(o, "https://x.nl", "other@x.nl")


def test_a_private_person_has_no_company_and_without_an_account_nothing_is_made(server, monkeypatch):
    from apps.communication import sending

    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append(body))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    res = client(plus).post("/api/easy2edit/creator/", form(customer_type="private", company_name="", kvk="999", send_mail=False), format="json")
    assert res.status_code == 201, res.content
    o = InstallOrder.objects.get()
    assert o.data["customer_type"] == "private" and o.data["company_name"] == "" and o.data["kvk"] == ""
    assert o.entity is None and o.person.email == "piet@bakkerijjansen.nl"  # an account, without a company
    # no account: no user and no company; the quote mail sends him to the reseller
    users = User.objects.count()
    res = client(plus).post("/api/easy2edit/creator/", form(contact_email="kees@x.nl", frontend_url="kees.nl", kind="quote", make_account=False, send_mail=True), format="json")
    assert res.status_code == 201, res.content
    q = InstallOrder.objects.get(pk=res.json()["order"]["id"])
    assert q.person is None and q.entity is None and User.objects.count() == users and not Entity.objects.filter(name="Bakkerij Jansen BV").exists()
    assert "reseller" in mails[-1] and "account-activeren" not in mails[-1]


def test_the_reseller_hears_what_the_customer_changed_and_that_he_approved(server, monkeypatch):
    from apps.communication import sending

    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl", contacts=[{"role": "sales", "name": "Sam", "email": "sales@studio2.nl"}])
    assert client(plus).post("/api/easy2edit/creator/", form(kind="quote", reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    c = client(o.person)
    data = c.get(f"/api/easy2edit/creator/quote/{o.pk}/").json()["quote"]["data"]
    mails.clear()
    assert c.put(f"/api/easy2edit/creator/quote/{o.pk}/", {**data, "city": "Amersfoort"}, format="json").status_code == 200
    assert mails and mails[-1][0] == "sales@studio2.nl" and "Plaats: Utrecht → Amersfoort" in mails[-1][2]
    n = len(mails)
    assert c.put(f"/api/easy2edit/creator/quote/{o.pk}/", {**data, "city": "Amersfoort"}, format="json").status_code == 200
    assert len(mails) == n  # nothing changed: no message
    assert client(plus).put(f"/api/easy2edit/creator/quote/{o.pk}/", {**data, "city": "Zeist"}, format="json").status_code == 200
    assert len(mails) == n  # the creator himself changed it: no message
    assert c.post(f"/api/easy2edit/creator/quote/{o.pk}/", {"action": "accept"}, format="json").status_code == 200
    assert mails[-1][0] == "sales@studio2.nl" and "akkoord" in mails[-1][1]


def test_the_creator_mails_the_login_again_and_makes_the_account_when_there_is_none(server, monkeypatch):
    from apps.communication import sending
    from apps.core import system

    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, body)))
    real = system.get()
    monkeypatch.setattr(system, "get", lambda: {**real, "frontend_url": "https://api.easy2edit.com"})
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    res = client(plus).post("/api/easy2edit/creator/", form(kind="quote", make_account=False, send_mail=False), format="json")
    o = InstallOrder.objects.get(pk=res.json()["order"]["id"])
    assert o.person is None and not mails
    assert client(plus).get(f"/api/easy2edit/creator/quote/{o.pk}/").json()["staff"] is True
    r = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "login"}, format="json")
    assert r.status_code == 200, r.content
    o.refresh_from_db()
    assert r.json()["mailed"] == "piet@bakkerijjansen.nl" and o.person and o.entity and "account-activeren" in mails[-1][1]
    assert client(o.person).get(f"/api/easy2edit/creator/quote/{o.pk}/").json()["staff"] is False


def test_links_point_to_the_local_frontend_only_while_testing(settings, db):
    from types import SimpleNamespace

    from apps.core import system

    live = system.origin(system.get()["frontend_url"]).rstrip("/")
    req = lambda origin: SimpleNamespace(headers={"Origin": origin})  # noqa: E731
    settings.DEBUG = True
    creator.use_origin(req("https://localhost:5173"))
    assert creator.site_url() == "https://localhost:5173"
    creator.use_origin(req("https://10.36.1.116:5173"))
    assert creator.site_url() == "https://10.36.1.116:5173"
    creator.use_origin(req("https://evil.example.com"))
    assert creator.site_url() == live  # not a local address
    settings.DEBUG = False
    creator.use_origin(req("https://localhost:5173"))
    assert creator.site_url() == live  # a live server: always its own address


def test_the_reseller_opens_the_order_as_the_customer_sees_it_and_they_write_to_each_other(server, monkeypatch):
    from apps.communication import sending

    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    d = client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()
    assert d["code"] == o.code and d["how"] and d["stage"] == "besteld"
    # the team: a new stage and a message, mailed to the customer
    mails.clear()
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "stage": "in_behandeling", "text": "We zijn begonnen.", "notify": True}, format="json").status_code == 200
    assert mails[-1][0] == "piet@bakkerijjansen.nl" and "We zijn begonnen." in mails[-1][2]
    # the customer answers: kept with the updates and mailed to the reseller
    c = client(o.person)
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/message/", {"text": "Mooi, dank je!"}, format="json").status_code == 200
    assert mails[-1][0] == "info@studio2.nl" and "Mooi, dank je!" in mails[-1][2]
    ups = c.get("/api/easy2edit/creator/mine/").json()["orders"][0]["updates"]
    assert ups[0]["from"] == "customer" and ups[1]["from"] == "team"
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/message/", {"text": " "}, format="json").status_code == 400
    stranger = User.objects.create(username="s", email="s@x.nl")
    assert client(stranger).post(f"/api/easy2edit/creator/mine/{o.pk}/message/", {"text": "hoi"}, format="json").status_code == 404
    assert client(o.person).get(f"/api/easy2edit/creator/{o.pk}/").status_code in (403, 404)


def test_messages_per_stage_with_files_and_mailing_one_update(server, monkeypatch, tmp_path, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.communication import sending

    settings.SITE_DIR = tmp_path
    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    up = client(plus).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("film.mp4", b"\x00" * 100, content_type="video/mp4")}, format="multipart")
    assert up.status_code == 201, up.content
    f = up.json()
    assert f["type"] == "video/mp4"
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("x.exe", b"MZ")}, format="multipart").status_code == 400
    # a message of the team about the stage Installatie, with the video, not mailed; then mailed with the button
    mails.clear()
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "text": "Zo ziet het eruit.", "files": [f, {"id": "f" * 24}], "notify": False, "topic": "installatie"}, format="json").status_code == 200
    o.refresh_from_db()
    u = o.data["updates"][-1]
    assert not mails and u["stage"] == "installatie" and [x["id"] for x in u["files"]] == [f["id"]] and o.data["stage"] == "besteld"
    m = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "mail_update", "update": u["id"]}, format="json")
    assert m.status_code == 200 and mails[-1][0] == "piet@bakkerijjansen.nl" and "film.mp4" in mails[-1][2]
    # the customer sees and plays the file, and answers in that stage with his own file; a stranger gets nothing
    c = client(o.person)
    assert c.get(f"/api/easy2edit/creator/{o.pk}/talk/files/{f['id']}/").status_code == 200
    stranger = User.objects.create(username="s", email="s@x.nl")
    assert client(stranger).get(f"/api/easy2edit/creator/{o.pk}/talk/files/{f['id']}/").status_code == 404
    assert client(stranger).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("a.png", b"x")}, format="multipart").status_code == 404
    g = c.post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("foto.png", b"\\x89PNG", content_type="image/png")}, format="multipart").json()
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/message/", {"text": "", "files": [g], "topic": "installatie"}, format="json").status_code == 200
    o.refresh_from_db()
    assert o.data["updates"][-1]["from"] == "customer" and o.data["updates"][-1]["stage"] == "besteld" and "foto.png" in mails[-1][2]  # installatie is not released yet: the current stage
    # moving the order to another stage puts the message in that stage
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "stage": "inrichting", "text": "Door naar inrichting.", "topic": "installatie"}, format="json").status_code == 200
    o.refresh_from_db()
    assert o.data["stage"] == "inrichting" and o.data["updates"][-1]["stage"] == "inrichting" and o.data["updates"][-1]["moved"]


def test_standard_tasks_per_stage(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    d = client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()
    assert [t["key"] for t in d["stage_tasks"]["in_behandeling"]][0] == "design" and d["tasks"] == {}
    ok = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "in_behandeling", "key": "design", "done": True}, format="json")
    assert ok.status_code == 200 and ok.json()["tasks"] == {"in_behandeling": ["design"]}
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "in_behandeling", "key": "design", "done": False}, format="json").json()["tasks"] == {"in_behandeling": []}
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "in_behandeling", "key": "nope", "done": True}, format="json").status_code == 400
    # the customer sees the tasks, but cannot tick them
    mine = client(o.person).get("/api/easy2edit/creator/mine/").json()["orders"][0]
    assert "stage_tasks" in mine and "tasks" in mine
    assert client(o.person).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "in_behandeling", "key": "design", "done": True}, format="json").status_code in (403, 404)
    # the customer approves only a task the team released, in a stage the order has reached (remarks go in the chat)
    c = client(o.person)
    client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "inrichting", "key": "controle", "ask": True}, format="json")
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/task/", {"stage": "inrichting", "key": "controle"}, format="json").status_code == 400  # a later stage: not yet
    o.refresh_from_db()
    o.data = {**o.data, "stage": "in_behandeling"}
    o.save()
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/task/", {"stage": "in_behandeling", "key": "huisstijl", "answer": "Blauw"}, format="json").status_code == 400
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "task", "stage": "in_behandeling", "key": "huisstijl", "ask": True}, format="json").json()["task_ask"]["in_behandeling"] == ["huisstijl"]
    assert c.post(f"/api/easy2edit/creator/mine/{o.pk}/task/", {"stage": "in_behandeling", "key": "huisstijl", "answer": "Blauw en Arial"}, format="json").status_code == 200
    o.refresh_from_db()
    assert o.data["task_answers"]["in_behandeling"]["huisstijl"]["ok"] is True and "huisstijl" in o.data["tasks"]["in_behandeling"]
    assert o.data["updates"][-1]["from"] == "customer" and o.data["updates"][-1]["text"] == "Huisstijl: akkoord"


def test_the_team_sees_the_orders_it_still_works_on(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    work = client(plus).get("/api/easy2edit/creator/mine/").json()["work"]
    assert [w["id"] for w in work] == [o.pk] and work[0]["stage"] == "besteld"
    assert "work" not in client(o.person).get("/api/easy2edit/creator/mine/").json()  # the customer has his own tile
    o.data = {**o.data, "stage": "opgeleverd"}
    o.save()
    w = client(plus).get("/api/easy2edit/creator/mine/").json()["work"][0]
    assert w["to_finish"] and w["invoice_open"]  # delivered, but not finished and not invoiced: still work
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "complete"}, format="json").json()["completed_at"]
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "complete"}, format="json").status_code == 400
    w = client(plus).get("/api/easy2edit/creator/mine/").json()["work"][0]
    assert w["completed"] and w["invoice_open"] and not w["to_finish"]  # finished, the invoice is still to be sent
    o.refresh_from_db()
    o.data = {**o.data, "tasks": {"opgeleverd": ["factuur"]}}
    o.save()
    assert client(plus).get("/api/easy2edit/creator/mine/").json()["work"] == []


def test_the_invoice_goes_to_the_customer(server, monkeypatch, tmp_path, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.communication import sending

    settings.SITE_DIR = tmp_path
    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    assert client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "files": []}, format="json").status_code == 400
    f = client(plus).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("factuur.pdf", b"%PDF-1.4 x", content_type="application/pdf")}, format="multipart").json()
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "files": [f]}, format="json")
    assert res.status_code == 200 and res.json()["invoice_sent"]
    o.refresh_from_db()
    assert o.data["updates"][-1]["stage"] == "opgeleverd" and o.data["updates"][-1]["files"][0]["name"] == "factuur.pdf" and mails[-2][0] == "piet@bakkerijjansen.nl"
    assert mails[-1][0] == "info@studio2.nl" and o.data["invoice"]["mode"] == "upload" and o.data["invoice"]["commission"]  # an own invoice: the reseller gets a commission note


def test_easy2edit_invoices_or_the_reseller_gets_a_commission_note(server, monkeypatch, tmp_path, settings):
    from apps.communication import sending
    from apps.core.models import Invoice

    settings.SITE_DIR = tmp_path
    mails = []
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **kw: mails.append((to, subject, body)))
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl", rst_share=40)
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    plan = client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()["invoice_plan"]
    assert plan["ex"] > 0 and plan["lines"][0]["key"] == "licence" and plan["commission"]["share"] == 40
    assert abs(plan["commission"]["lines"][0]["ex"] - round(plan["lines"][0]["ex"] * 0.4, 2)) < 0.02
    # easy2edit invoices the customer: an invoice to the customer, no commission note
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "easy2edit"}, format="json")
    assert res.status_code == 200 and res.json()["invoice_sent"] and res.json()["invoice"]["mode"] == "easy2edit"
    inv = Invoice.objects.get()
    assert inv.reseller == r and inv.person == o.person and inv.lines.count() >= 1
    assert inv.number in InstallOrder.objects.get().data["updates"][-1]["text"] and mails[-1][0] == "piet@bakkerijjansen.nl"
    # the reseller invoices later himself: a commission note for the reseller (once), the task is ticked off
    o.refresh_from_db()
    o.data = {k: v for k, v in o.data.items() if k not in ("tasks", "invoice")}
    o.save()
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "later"}, format="json").json()
    assert res["invoice"]["mode"] == "later" and res["invoice"]["commission"] and res["invoice_sent"]  # ticked off: the project can be finished
    note = Invoice.objects.get(number=res["invoice"]["commission"])
    assert note.bill_name == "Studio2" and note.reseller == r and note.person is None and mails[-1][0] == "info@studio2.nl"
    client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "later"}, format="json")
    assert Invoice.objects.count() == 2


def test_the_standard_reseller_gets_no_commission_note(server):
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="RST", email="info@rstcc.net", is_default=True)
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    assert client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()["invoice_plan"]["commission"] is None


def test_the_invoice_comes_from_the_own_administration_of_the_reseller(server, monkeypatch):
    from apps.communication import sending

    monkeypatch.setattr(sending, "send_email", lambda *a, **kw: None)
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "upload", "own": True, "files": []}, format="json").json()
    assert res["invoice_sent"] and res["invoice"]["own"] and res["invoice"]["commission"]
    o.refresh_from_db()
    assert "Studio2" in o.data["updates"][-1]["text"] and not o.data["updates"][-1]["files"]


def test_removing_an_order_cleans_up_its_files_and_invoices(server, monkeypatch, tmp_path, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.communication import sending
    from apps.core import creator
    from apps.core.models import Invoice

    settings.SITE_DIR = tmp_path
    monkeypatch.setattr(sending, "send_email", lambda *a, **kw: None)
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    f = client(plus).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("factuur.pdf", b"%PDF-1.4 x", content_type="application/pdf")}, format="multipart").json()
    client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "upload", "files": [f]}, format="json")  # a commission note
    client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "invoice", "mode": "easy2edit"}, format="json")  # an invoice to the customer
    assert Invoice.objects.count() == 2 and list(creator.msg_dir().glob(f"{o.pk}-*"))
    Invoice.objects.filter(bill_name="Studio2").update(status="paid")
    res = client(plus).delete(f"/api/easy2edit/creator/{o.pk}/").json()
    assert res["files"] == 1 and res["invoices"] == 1 and res["invoices_kept"] == 1
    assert not InstallOrder.objects.exists() and not list(creator.msg_dir().glob(f"{o.pk}-*")) and list(Invoice.objects.values_list("bill_name", flat=True)) == ["Studio2"]


def test_people_of_the_reseller_are_linked_to_a_project(server):
    from apps.core.models import ResellerLogin

    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    r = Reseller.objects.create(name="Studio2", email="info@studio2.nl")
    other = Reseller.objects.create(name="Ander", email="info@ander.nl")
    ResellerLogin.objects.create(reseller=r, email="jan@studio2.nl", name="Jan")
    ResellerLogin.objects.create(reseller=other, email="kees@ander.nl", name="Kees")
    assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    conf = client(plus).get("/api/easy2edit/creator/").json()
    assert conf["orders"][0]["team"] == ["plus@x.nl"] and {"jan@studio2.nl", "kees@ander.nl", "plus@x.nl"} <= {p["email"] for p in conf["people"]}
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "team", "team": ["jan@studio2.nl", "kees@ander.nl", "x@y.nl"]}, format="json").json()
    assert res["team"] == ["jan@studio2.nl"]  # only people of the reseller of this order (or the staff)


def test_a_reseller_sees_only_his_own_projects(server):
    from apps.core.models import ResellerLogin

    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    mine, other = Reseller.objects.create(name="Studio2", email="info@studio2.nl"), Reseller.objects.create(name="Ander", email="info@ander.nl")
    ResellerLogin.objects.create(reseller=mine, email="jan@studio2.nl", name="Jan")
    ResellerLogin.objects.create(reseller=other, email="kees@ander.nl", name="Kees")
    for r in (mine, other):
        assert client(plus).post("/api/easy2edit/creator/", form(reseller_id=r.pk, send_mail=False, site_name=r.name), format="json").status_code == 201
    jan = User.objects.create(username="jan", email="jan@studio2.nl")
    conf = client(jan).get("/api/easy2edit/creator/").json()
    assert [o["reseller"] for o in conf["orders"]] == ["Studio2"] and {p["email"] for p in conf["people"]} == {"jan@studio2.nl"}
    theirs = InstallOrder.objects.get(reseller=other)
    assert client(jan).get(f"/api/easy2edit/creator/{theirs.pk}/").status_code == 404


def test_the_design_picture_follows_the_newest_file_and_the_live_website(server, monkeypatch, tmp_path, settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.communication import sending
    from apps.core import siteshots

    settings.SITE_DIR = tmp_path
    monkeypatch.setattr(sending, "send_email", lambda *a, **kw: None)
    monkeypatch.setattr(siteshots, "capture", lambda url, **kw: b"\xff\xd8\xff jpg")
    plus = User.objects.create(username="plus", email="plus@x.nl", is_staff=True, is_superadmin_plus=True)
    assert client(plus).post("/api/easy2edit/creator/", form(send_mail=False), format="json").status_code == 201
    o = InstallOrder.objects.get()
    assert client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()["design_latest"] is None
    f = client(plus).post(f"/api/easy2edit/creator/{o.pk}/talk/files/", {"file": SimpleUploadedFile("ontwerp.png", b"\x89PNG x", content_type="image/png")}, format="multipart").json()
    client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "update", "text": "Het ontwerp", "files": [f]}, format="json")
    latest = client(plus).get(f"/api/easy2edit/creator/{o.pk}/").json()["design_latest"]
    assert latest["id"] == f["id"] and latest["name"] == "ontwerp.png"
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "design", "how": "latest"}, format="json").json()
    assert res["design"]["files"][0]["name"] == "ontwerp.png" and res["design_latest"] is None  # asked once per file
    pic = res["design"]["files"][0]["id"]
    assert client(plus).get(f"/api/easy2edit/creator/design/{pic}/").status_code == 200
    res = client(plus).post(f"/api/easy2edit/creator/{o.pk}/", {"action": "design", "how": "screenshot"}, format="json").json()
    assert res["design"]["files"][0]["name"].startswith("homepage-") and res["design"]["history"][0]["id"] == pic
