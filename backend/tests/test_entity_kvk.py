# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The KVK search in the entity screen: search, profile, kind, contact persons that become users (the KVK itself is never called)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.integrations import kvk
from apps.integrations.models import Integration

User = get_user_model()


@pytest.fixture
def admin(db):
    u = User.objects.create_user("boss", "boss@x.nl", "pw12345678!", is_staff=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


def link():
    o = Integration(name="KVK", slug="kvk", provider="kvk", enabled=True)
    o.config = {"api_key": "abc", "omgeving": "production"}
    o.save()


def test_the_screen_only_offers_the_search_when_the_link_is_on(admin):
    assert admin.get("/api/entities/kvk/status/").json() == {"linked": False, "state": "off"}
    assert admin.post("/api/entities/kvk/search/", {"q": "rstcc"}, format="json").json() == {"linked": False, "results": []}
    link()
    assert admin.get("/api/entities/kvk/status/").json() == {"linked": True, "state": "ok"}


def test_only_somebody_with_entity_rights_searches(db):
    link()
    plain = User.objects.create_user("p", "p@x.nl", "pw12345678!")
    c = APIClient()
    c.force_authenticate(plain)
    assert c.get("/api/entities/kvk/status/").status_code == 403


def test_search_passes_the_place_with_a_name(admin, monkeypatch):
    link()
    seen = []
    monkeypatch.setattr(kvk, "_get", lambda path, params, cfg=None: (seen.append(params) or {"resultaten": []}))
    admin.post("/api/entities/kvk/search/", {"q": "Bakker", "plaats": "Utrecht"}, format="json")
    assert seen[-1]["naam"] == "Bakker" and seen[-1]["plaats"] == "Utrecht"
    admin.post("/api/entities/kvk/search/", {"q": "12345678", "plaats": "Utrecht"}, format="json")
    assert "plaats" not in seen[-1] and seen[-1]["kvkNummer"] == "12345678"


def test_the_kind_follows_the_legal_form():
    assert kvk.kind_of("Besloten vennootschap") == "bedrijf" and kvk.kind_of("Eenmanszaak") == "bedrijf"
    assert kvk.kind_of("Vereniging met volledige rechtsbevoegdheid") == "vereniging"
    assert kvk.kind_of("Stichting") == "organisatie" and kvk.kind_of("") == ""


def test_persons_come_from_the_profile_only_when_the_kvk_names_them():
    assert kvk.persons({"rechtsvorm": "Eenmanszaak"}, {}) == []
    got = kvk.persons({"functionarissen": [{"volledigeNaam": "Piet van Dam", "functie": "Directeur"}, {"voornamen": "Anna Maria", "geslachtsnaam": "Smit"}]})
    assert got[0] == {"first_name": "Piet", "last_name": "van Dam", "role": "Directeur"} and got[1]["first_name"] == "Anna" and got[1]["last_name"] == "Smit"


def test_contact_persons_become_users_and_are_linked_at_once(admin):
    link()
    e = admin.post("/api/entities/", {"name": "Bakker BV", "kind": "bedrijf"}, format="json").json()
    old = User.objects.create_user("oud", "oud@x.nl", "pw12345678!")
    r = admin.post(f"/api/entities/{e['id']}/kvk-persons/", {"persons": [
        {"first_name": "Piet", "last_name": "Bakker", "email": "piet@bakker.nl", "phone": "+31 6 1234 5678"},
        {"first_name": "Oud", "last_name": "Bestaand", "email": "OUD@x.nl"}]}, format="json")
    assert r.status_code == 200 and r.json() == {"created": 1, "linked": 1}
    piet = User.objects.get(email="piet@bakker.nl")
    assert piet.first_name == "Piet" and not piet.has_usable_password() and not piet.is_staff
    from apps.core.models import Entity

    assert set(Entity.objects.get(pk=e["id"]).users.values_list("email", flat=True)) == {"piet@bakker.nl", "oud@x.nl"}
    assert old.first_name == ""  # an account that was there is not changed
    assert admin.post(f"/api/entities/{e['id']}/kvk-persons/", {"persons": [{"first_name": "X", "email": "geen-mail"}]}, format="json").status_code == 400


def test_one_search_field_takes_a_name_and_a_place_and_a_part_of_a_name_is_found(admin, monkeypatch):
    link()
    seen = []

    def fake(path, params, cfg=None):
        seen.append(dict(params))
        if params.get("naam") == "RST Coach":
            return {"resultaten": []}  # the KVK matches whole words
        return {"resultaten": [{"kvkNummer": "1", "naam": "RST Coaching & Consultancy B.V.", "type": "hoofdvestiging"}, {"kvkNummer": "2", "naam": "RST Zorg", "type": "hoofdvestiging"}]}

    monkeypatch.setattr(kvk, "_get", fake)
    r = admin.post("/api/entities/kvk/search/", {"q": "RST, Maarssen"}, format="json").json()
    assert seen[-1]["naam"] == "RST" and seen[-1]["plaats"] == "Maarssen" and len(r["results"]) == 2
    r = admin.post("/api/entities/kvk/search/", {"q": "RST Coach"}, format="json").json()
    assert [x["naam"] for x in r["results"]] == ["RST Coaching & Consultancy B.V."]


PROFILE = {"kvkNummer": "72040033", "naam": "RST Coaching & Consultancy B.V.", "statutaireNaam": "RST Coaching & Consultancy B.V.", "formeleRegistratiedatum": "20180702", "totaalWerkzamePersonen": 3,
           "handelsnamen": [{"naam": "RST cc", "volgorde": 1}, {"naam": "RST dienstverlening", "volgorde": 2}],
           "sbiActiviteiten": [{"sbiCode": "70201", "sbiOmschrijving": "Activiteiten van organisatie-adviesbureaus", "indHoofdactiviteit": "Ja"}, {"sbiCode": "8559", "sbiOmschrijving": "Overig onderwijs", "indHoofdactiviteit": "Nee"}],
           "_embedded": {"eigenaar": {"rsin": "858958922", "rechtsvorm": "Besloten Vennootschap"},
                         "hoofdvestiging": {"vestigingsnummer": "000040176991", "adressen": [{"type": "bezoekadres", "straatnaam": "Ambachtsweg", "huisnummer": 46, "postcode": "3542DH", "plaats": "Utrecht", "land": "Nederland"}]}}}


def test_the_profile_gives_all_the_data_of_the_kvk(monkeypatch):
    monkeypatch.setattr(kvk, "_get", lambda path, params, cfg=None: PROFILE)
    d = kvk.profile("72040033", {"api_key": "x", "omgeving": "production"})
    f = d["fields"]
    assert f["rsin"] == "858958922" and f["establishment_no"] == "000040176991" and f["registered_on"] == "2018-07-02" and f["employees"] == 3
    assert f["legal_form"] == "Besloten Vennootschap" and f["trade_names"] == ["RST cc", "RST dienstverlening"]
    assert f["activities"][0] == {"code": "70201", "description": "Activiteiten van organisatie-adviesbureaus", "main": True} and f["activities"][1]["main"] is False
    assert d["kind"] == "bedrijf"


def test_the_new_fields_are_saved_with_the_entity_and_are_variables(admin):
    body = {"name": "RST", "kind": "bedrijf", "legal_form": "Besloten Vennootschap", "rsin": "858958922", "establishment_no": "000040176991", "registered_on": "2018-07-02", "employees": "3",
            "trade_names": ["RST cc", "rst cc", "", "RST dienstverlening"], "activities": [{"code": "70201", "description": "Advies", "main": True}, {}], "from_kvk": True}
    e = admin.post("/api/entities/", body, format="json").json()
    d = admin.get(f"/api/entities/{e['id']}/").json()["data"]
    assert d["legal_form"] == "Besloten Vennootschap" and d["employees"] == 3 and d["trade_names"] == ["RST cc", "RST dienstverlening"]
    assert d["activities"] == [{"code": "70201", "description": "Advies", "main": True}] and d["kvk_synced"]
    assert admin.post("/api/entities/", {"name": "X", "employees": "veel"}, format="json").status_code == 400
    own = admin.put("/api/entity/", {"name": "Eigen BV", "legal_form": "Stichting", "trade_names": ["Eigen"], "employees": 5}, format="json").json()
    v = admin.get("/api/entity/").json()["variables"]
    assert v["rechtsvorm"] == "Stichting" and v["handelsnamen"] == "Eigen" and v["werkzame_personen"] == "5" and own is not None
    admin.put("/api/entity/", {"name": "Eigen BV"}, format="json")  # an older screen that does not send them does not wipe them
    assert admin.get("/api/entity/").json()["variables"]["rechtsvorm"] == "Stichting"


def test_the_search_field_reads_a_website_or_an_email_domain(admin, monkeypatch):
    from apps.integrations import webfind

    link()
    monkeypatch.setattr(webfind, "scan", lambda url: {"pages": 2, "content": {"title": "Bakker"}, "fields": {"company_name": "Bakker BV", "phone": "+31 30 1234567", "email": "info@bakker.nl", "website": "https://bakker.nl", "vat_no": "NL123456789B01", "registration_no": "12345678"}})
    monkeypatch.setattr(kvk, "_get", lambda path, params, cfg=None: {"resultaten": [{"kvkNummer": "12345678", "naam": "Bakker B.V.", "type": "hoofdvestiging"}]})
    r = admin.post("/api/entities/kvk/search/", {"q": "info@bakker.nl"}, format="json").json()["results"]
    assert r[0]["kvk"] == "12345678" and r[0]["web"]["phone"] == "+31 30 1234567" and r[0]["web"]["vat_no"] == "NL123456789B01"
    monkeypatch.setattr(kvk, "_get", lambda path, params, cfg=None: {"resultaten": []})
    r = admin.post("/api/entities/kvk/search/", {"q": "www.bakker.nl"}, format="json").json()["results"]
    assert len(r) == 1 and r[0]["kvk"] == "" and r[0]["naam"] == "Bakker BV" and r[0]["type"] == "website"  # the data of the website alone
    assert "gratis maildienst" in admin.post("/api/entities/kvk/search/", {"q": "piet@gmail.com"}, format="json").json()["detail"]
    assert "telefoonnummer" in admin.post("/api/entities/kvk/search/", {"q": "+31 30 123 4567"}, format="json").json()["detail"]


def test_webfind_reads_the_structured_data_and_the_texts_of_a_page_and_never_the_own_network(monkeypatch):
    from apps.integrations import webfind

    assert webfind.classify("info@bakker.nl") == ("email", "bakker.nl") and webfind.classify("www.bakker.nl")[0] == "site" and webfind.classify("12345678")[0] == "name" and webfind.classify("030 123 4567")[0] == "phone"
    assert webfind.norm_phone("030-1234567") == "+31 30 1234567" and webfind.norm_phone("+31 (0)6 12345678") == "+31 6 12345678" and webfind.norm_phone("abc") == ""
    page = ('<html><head><title>Bakker | Brood</title><script type="application/ld+json">{"@type":"LocalBusiness","name":"Bakker BV","telephone":"030 1234567","email":"info@bakker.nl",'
            '"address":{"streetAddress":"Dorpsstraat 12","postalCode":"1234AB","addressLocality":"Utrecht","addressCountry":"NL"}}</script></head><body>KvK 12345678 - BTW NL123456789B01</body></html>')
    f = webfind.extract([page], "https://www.bakker.nl")
    assert f["company_name"] == "Bakker BV" and f["phone"] == "+31 30 1234567" and f["street"] == "Dorpsstraat" and f["house_number"] == "12" and f["city"] == "Utrecht"
    assert f["registration_no"] == "12345678" and f["vat_no"] == "NL123456789B01" and f["website"] == "https://www.bakker.nl"
    with pytest.raises(ValueError):
        webfind.scan("http://127.0.0.1:8001/")  # the own network is never read


def test_the_content_of_a_website_is_found_and_kept_with_the_entity(admin, monkeypatch):
    from apps.integrations import webfind

    page = ('<html><head><title>Bakker | Brood</title><meta name="description" content="Het beste brood van Utrecht."><meta property="og:image" content="/img/hero.jpg"></head><body>'
            '<nav><p>menu menu menu menu menu menu menu menu menu menu menu menu menu menu menu</p></nav>'
            '<p>Wij bakken al veertig jaar brood op de ouderwetse manier, met veel liefde en tijd voor elke dag.</p><a href="https://www.linkedin.com/company/bakker">in</a>'
            '<a href="https://www.facebook.com/bakkerbrood?x=1">fb</a></body></html>')
    c = webfind.content([page], "https://bakker.nl")
    assert c["title"] == "Bakker | Brood" and c["description"] == "Het beste brood van Utrecht." and c["image"] == "https://bakker.nl/img/hero.jpg"
    assert c["social"] == {"linkedin": "https://www.linkedin.com/company/bakker", "facebook": "https://www.facebook.com/bakkerbrood"} and c["about"].startswith("Wij bakken al veertig jaar")
    monkeypatch.setattr(webfind, "scan", lambda url: {"pages": 1, "fields": {"company_name": "Bakker BV"}, "content": c})
    r = admin.post("/api/entities/kvk/web/", {"url": "bakker.nl"}, format="json").json()
    assert r["fields"]["company_name"] == "Bakker BV" and r["content"]["description"] and r["content"]["scanned"]
    assert admin.post("/api/entities/kvk/web/", {"url": "Bakker"}, format="json").status_code == 400
    e = admin.post("/api/entities/", {"name": "Bakker BV", "web_info": {**r["content"], "social": {"linkedin": "https://x.nl/a", "evil": "https://e.nl", "x": "javascript:alert(1)"}, "image": "javascript:1"}}, format="json").json()
    d = admin.get(f"/api/entities/{e['id']}/").json()["data"]["web_info"]
    assert d["social"] == {"linkedin": "https://x.nl/a"} and "image" not in d and d["title"] == "Bakker | Brood"


def test_the_website_of_a_company_is_found_from_its_names_and_only_accepted_when_the_page_names_the_company(admin, monkeypatch):
    from apps.integrations import webfind

    assert webfind.candidates(["RST Coaching & Consultancy B.V."])[:3] == ["rstcoachingenconsultancy.nl", "rstcoachingenconsultancy.com", "rstcoachingenconsultancy.net"]
    ok = '<html><title>RST Coaching</title><body>RST Coaching, Ambachtsweg 46, 3542 DH Utrecht. KvK 72040033</body></html>'
    other = "<html><title>Domein te koop</title><body>Dit domein is te koop</body></html>"
    assert webfind.verify(ok, "72040033", ["RST Coaching"], "3542DH", "Utrecht") and webfind.verify(other, "72040033", ["RST Coaching"], "3542DH", "Utrecht") == []
    pages = {"https://rstcoaching.nl": ok, "https://rstcoaching.com": other}
    monkeypatch.setattr(webfind, "fetch", lambda u: pages.get(u))
    monkeypatch.setattr(webfind, "osm_site", lambda n, c: ("", {}))
    monkeypatch.setattr(webfind, "scan", lambda u: {"pages": 1, "fields": {"company_name": "RST Coaching", "phone": "+31 30 1234567", "website": u}, "content": {"title": "RST Coaching"}})
    r = admin.post("/api/entities/kvk/online/", {"name": "RST Coaching", "kvk": "72040033", "postal_code": "3542DH", "city": "Utrecht"}, format="json").json()
    assert r["found"] and r["website"] == "https://rstcoaching.nl" and r["source"] == "geraden" and "kvk" in r["why"] and r["fields"]["phone"] == "+31 30 1234567" and r["content"]["scanned"]
    pages.clear()
    assert admin.post("/api/entities/kvk/online/", {"name": "RST Coaching", "kvk": "72040033"}, format="json").json()["found"] is False
    assert admin.post("/api/entities/kvk/online/", {"name": "X", "website": "geen adres"}, format="json").status_code == 400
