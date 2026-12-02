# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The plugin Designer-service: the master (requests of websites with a key, licence and limit; analysis of files into concepts; human control; versions) and a website (client)."""
import hashlib
import json
import shutil
import threading
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

SRC = Path(__file__).resolve().parents[2] / "plugins" / "designer-service"
RUN = "/api/plugins/run/designer-service/"
GOOD = {"model": "easy2edit-design", "version": 1, "key": "test-boxed", "name": "Test Boxed", "description": "A test design.", "tags": ["test"], "match": ["test boxed"], "layout_type": "boxed", "max_width": 1100,
        "container": {"radius": 8, "shadow": "soft", "padding": 0, "margin": 0}, "surfaces": {"page": "neutral-tint"}, "theme": {"header_layout": "classic", "header_style": "solid", "header_width": "content"},
        "menu": [{"title": "Home"}], "pages": [{"file": "index.html", "title": "Home", "description": "x", "sections": [{"tag": "ui-hero-split", "id": "hero", "goal": "Hero"}, {"tag": "ui-cta", "id": "cta", "goal": "CTA"}]}]}


@pytest.fixture
def svc(transactional_db, settings, tmp_path, media):
    from django.core.cache import cache

    from apps.core import designmodel, sitemanager
    from apps.plugins import installer, manifest, runtime, signing

    settings.PLUGINS_DIR = tmp_path / "plugins"
    shutil.copytree(SRC, settings.PLUGINS_DIR / "designer-service", ignore=shutil.ignore_patterns("__pycache__", "plugin.sig"))
    signing.dev_mode_allowed = lambda: True
    p = installer.register(manifest.parse((settings.PLUGINS_DIR / "designer-service" / "plugin.json").read_bytes()))
    p.enabled = True
    p.save()
    cache.clear()
    sitemanager.set_server(True)  # this installation is the master
    assert runtime.load(p) is None
    runtime.ensure_loaded(force=True)
    from django.db import connection

    with connection.cursor() as cur:  # (the tables of a plugin live on between the tests)
        for t in connection.introspection.table_names():
            if t.startswith("plg_designer_service_"):
                cur.execute(f'DELETE FROM "{t}"')
    yield p
    designmodel.EXTRA_SOURCES.pop("designer-service", None)
    runtime.unload("designer-service")
    sitemanager.set_server(False)


@pytest.fixture
def plus(transactional_db):
    from django.contrib.auth import get_user_model

    u = get_user_model().objects.create(username="plus", email="plus@example.com", is_staff=True, is_superuser=True, is_superadmin_plus=True)
    c = APIClient()
    c.force_authenticate(u)
    return c


def make_site(name="Site A", state="active", licence="active", iid="a" * 32):
    from apps.core.models import EasySite

    key = f"key-{iid[:6]}"
    EasySite.objects.create(instance_id=iid, name=name, url="https://a.example.com", token_hash=hashlib.sha256(key.encode()).hexdigest(), status=state, license_state=licence)
    return key


def ask(key, **kw):
    body = {"system": "You plan.", "prompt": "Plan the pages.", "purpose": "plan", **kw}
    return APIClient().post(RUN + "ai", body, format="json", HTTP_X_EASY2EDIT_KEY=key)


def test_the_service_needs_a_known_approved_licensed_site(svc, monkeypatch):
    from apps.integrations import ai

    monkeypatch.setattr(ai, "claude", lambda *a, **k: "A PLAN")
    assert ask("nope").status_code == 401  # unknown key
    assert ask(make_site(state="pending", iid="b" * 32)).status_code == 403  # waits for approval
    nolic = make_site(licence="none", iid="c" * 32)
    assert ask(nolic).status_code == 402  # no licence
    assert ask(nolic, role="superadmin+").json()["text"] == "A PLAN"  # a superadmin+ of the website always may connect
    assert ask(nolic, role="superadmin").json()["text"] == "A PLAN"  # so may a superadmin
    ok = make_site(iid="d" * 32)
    r = ask(ok)
    assert r.status_code == 200 and r.json()["text"] == "A PLAN" and r.json()["calls"] == 1
    assert ask(ok, purpose="chat").status_code == 400  # only the designer
    assert ask(ok, prompt="x" * 150_000).status_code == 400  # a size limit


def test_a_site_has_a_limit_per_month_and_can_be_switched_off(svc, plus, monkeypatch):
    from apps.integrations import ai

    monkeypatch.setattr(ai, "claude", lambda *a, **k: "OK")
    key = make_site(iid="e" * 32)
    r = plus.patch(RUN + "admin/sites/" + "e" * 32, {"monthly_limit": 2}, format="json")
    assert r.status_code == 200
    assert ask(key).status_code == 200 and ask(key).status_code == 200
    assert ask(key).status_code == 429  # the limit of this month
    assert ask(key, role="superadmin+").status_code == 200  # a superadmin+ is not stopped by the limit
    assert ask(key, role="superadmin").status_code == 200  # nor a superadmin
    plus.patch(RUN + "admin/sites/" + "e" * 32, {"monthly_limit": 50, "blocked": True}, format="json")
    assert ask(key).status_code == 403  # switched off for this site
    sites = plus.get(RUN + "admin/sites").json()["sites"]
    assert sites[0]["calls"] == 4 and sites[0]["blocked"] is True


def test_the_ai_key_never_leaves_the_server_and_the_admin_is_superplus_only(svc, transactional_db):
    from django.contrib.auth import get_user_model

    staff = APIClient()
    staff.force_authenticate(get_user_model().objects.create(username="st", email="st@example.com", is_staff=True))
    assert staff.get(RUN + "admin/sites").status_code == 403 and staff.get(RUN + "admin/drafts").status_code == 403
    assert APIClient().get(RUN + "admin/sites").status_code == 401
    assert APIClient().get(RUN + "library").status_code in (401, 403)  # also the library needs the key of a site


def fake_threads(monkeypatch):
    class Sync:
        def __init__(self, target=None, args=(), daemon=None, **kw):
            self.target, self.args = target, args

        def start(self):
            self.target(*self.args)

        def is_alive(self):
            return False

        def join(self, *a):
            return None

    monkeypatch.setattr(threading, "Thread", Sync)


def run_analysis(plus, monkeypatch, models_answer, stop=False, fix=None):
    from apps.integrations import ai

    fake_threads(monkeypatch)
    monkeypatch.setattr(ai, "claude_stream", lambda *a, **k: json.dumps({"models": models_answer, "notes": "a note"}))
    monkeypatch.setattr(ai, "claude", lambda *a, **k: json.dumps({"models": [fix or GOOD]}))  # (the AI that corrects a model)
    job = plus.post(RUN + "admin/jobs", {}, format="json").json()
    f = SimpleUploadedFile("design.png", b"\x89PNG\r\n\x1a\n" + b"0" * 50, content_type="image/png")
    from PIL import Image
    import io

    buf = io.BytesIO()
    Image.new("RGB", (400, 300), "#aabbcc").save(buf, "PNG")
    f = SimpleUploadedFile("design.png", buf.getvalue(), content_type="image/png")
    assert plus.post(RUN + f"admin/jobs/{job['id']}/file", {"file": f}, format="multipart").status_code == 200
    if stop:
        plus.post(RUN + f"admin/jobs/{job['id']}/stop", {}, format="json")  # (not running yet: nothing to stop)
        from django.db import connection

        with connection.cursor() as cur:
            cur.execute('UPDATE "plg_designer_service_job" SET stop = 1 WHERE id = %s', [job["id"]])
    r = plus.post(RUN + f"admin/jobs/{job['id']}/start", {}, format="json")
    assert r.status_code == 200
    return plus.get(RUN + f"admin/jobs/{job['id']}").json()


def test_an_analysis_makes_concepts_removes_the_upload_and_checks_them(svc, plus, monkeypatch):
    j = run_analysis(plus, monkeypatch, [GOOD])
    assert j["status"] == "done" and j["progress"] == 100 and len(j["drafts"]) == 1
    assert any("Concept test-boxed" in x["m"] for x in j["log"])
    from django.core.files.storage import default_storage

    assert not default_storage.exists(j["files"][0]["path"])  # the uploaded file is removed (customer material)
    d = plus.get(RUN + "admin/drafts").json()["drafts"][0]
    assert d["state"] == "draft" and d["check"]["ok"] is True and d["check"]["layout"] == "boxed"
    from apps.core import designmodel

    assert designmodel.get("test-boxed") is None  # nothing is in the library before a person approves it


def test_a_stopped_analysis_stops(svc, plus, monkeypatch):
    j = run_analysis(plus, monkeypatch, [GOOD], stop=True)
    assert j["status"] == "stopped" and j["drafts"] == []


def test_the_files_are_checked_before_they_are_taken(svc, plus):
    job = plus.post(RUN + "admin/jobs", {}, format="json").json()
    bad = SimpleUploadedFile("evil.pdf", b"not a pdf at all", content_type="application/pdf")
    assert plus.post(RUN + f"admin/jobs/{job['id']}/file", {"file": bad}, format="multipart").status_code == 400
    exe = SimpleUploadedFile("run.exe", b"MZ", content_type="application/octet-stream")
    assert plus.post(RUN + f"admin/jobs/{job['id']}/file", {"file": exe}, format="multipart").status_code == 400
    assert plus.post(RUN + f"admin/jobs/{job['id']}/start", {}, format="json").status_code == 400  # nothing to analyse


def test_a_person_must_approve_and_a_model_with_gaps_needs_a_reason(svc, plus, monkeypatch):
    gap = {**GOOD, "key": "test-gap", "name": "Test Gap", "pages": [{"file": "index.html", "title": "Home", "description": "x", "sections": [{"tag": "ui-does-not-exist", "id": "x", "goal": "?"}]}]}
    run_analysis(plus, monkeypatch, [GOOD, gap], fix=gap)  # (the AI cannot repair the gap: it stays)
    drafts = {d["key"]: d for d in plus.get(RUN + "admin/drafts").json()["drafts"]}
    good, bad = drafts["test-boxed"], drafts["test-gap"]
    assert good["check"]["ok"] is True and bad["check"]["ok"] is False and bad["check"]["needs"]
    assert plus.post(RUN + f"admin/drafts/{good['id']}/approve", {}, format="json").status_code == 400  # confirm that it was looked at
    assert plus.post(RUN + f"admin/drafts/{bad['id']}/approve", {"reviewed": True}, format="json").status_code == 409  # gaps: a reason is needed
    assert plus.post(RUN + f"admin/drafts/{bad['id']}/approve", {"reviewed": True, "override_reason": "ok"}, format="json").status_code == 409  # a real reason
    r = plus.post(RUN + f"admin/drafts/{good['id']}/approve", {"reviewed": True}, format="json")
    assert r.status_code == 200 and r.json()["state"] == "active" and r.json()["version"] == 1
    from apps.core import designmodel

    assert designmodel.get("test-boxed")["name"] == "Test Boxed" and any(m["key"] == "test-boxed" for m in designmodel.library())  # now it is in the library of the designer
    plus.post(RUN + f"admin/drafts/{bad['id']}/reject", {"note": "no"}, format="json")
    assert not plus.get(RUN + "admin/drafts").json()["drafts"]


def test_versions_can_be_rolled_back_and_the_site_gets_the_library(svc, plus, monkeypatch):
    from apps.core import designmodel

    run_analysis(plus, monkeypatch, [GOOD])
    d1 = plus.get(RUN + "admin/drafts").json()["drafts"][0]
    plus.post(RUN + f"admin/drafts/{d1['id']}/approve", {"reviewed": True}, format="json")
    v2 = {**GOOD, "name": "Test Boxed Two"}
    saved = plus.put(RUN + f"admin/drafts/{d1['id']}", {"data": v2}, format="json")  # (a state that is not a draft any more cannot be edited)
    assert saved.status_code == 404
    run_analysis(plus, monkeypatch, [v2])
    d2 = plus.get(RUN + "admin/drafts").json()["drafts"][0]
    assert d2["version"] == 2
    plus.post(RUN + f"admin/drafts/{d2['id']}/approve", {"reviewed": True}, format="json")
    assert designmodel.get("test-boxed")["name"] == "Test Boxed Two"
    models = plus.get(RUN + "admin/models").json()["models"]
    assert [v["version"] for v in models[0]["versions"]] == [2, 1] and models[0]["active"] == 2
    key = make_site(iid="f" * 32)
    lib = APIClient().get(RUN + "library", HTTP_X_EASY2EDIT_KEY=key).json()["models"]
    assert [m["data"]["name"] for m in lib] == ["Test Boxed Two"]  # a website gets the approved models only
    first = next(v for v in models[0]["versions"] if v["version"] == 1)
    assert plus.post(RUN + "admin/models/activate", {"id": first["id"]}, format="json").status_code == 200  # roll back
    assert designmodel.get("test-boxed")["name"] == "Test Boxed"
    plus.post(RUN + "admin/models/retire", {"key": "test-boxed"}, format="json")
    assert designmodel.get("test-boxed") is None


def test_a_website_asks_the_server_and_keeps_a_copy_of_the_library(svc, monkeypatch):
    """On a website (not the master) the designer asks go to the service; the AI key is not used here."""
    from apps.core import designmodel, sitemanager
    from apps.integrations import ai
    from apps.plugins import facade

    sitemanager.set_server(False)
    service = facade.provider("designer_service")
    assert service.use_remote() is True
    calls = []
    monkeypatch.setattr(service, "_call", lambda method, path, payload=None, timeout=60, role="": calls.append((method, path)) or ({"text": "FROM THE SERVER"} if path == "ai" else {"models": [{"key": "from-master", "version": 3, "data": {**GOOD, "key": "from-master", "name": "From Master"}}]}))
    monkeypatch.setattr(ai, "link", lambda: (_ for _ in ()).throw(AssertionError("the AI key of this website must not be used")))
    with ai.designer("plan"):
        assert ai.claude("s", "p") == "FROM THE SERVER"
        assert ai.claude_stream("s", "p") == "FROM THE SERVER"
    assert ("POST", "ai") in calls
    assert service.sync() == {"models": 1, "added": 1} and designmodel.get("from-master")["name"] == "From Master"
    assert service.sync() == {"models": 1, "added": 0}  # nothing changed
    monkeypatch.setattr(service, "_call", lambda *a, **k: {"models": []})
    service.sync()
    assert designmodel.get("from-master") is None  # what the master took back is gone here too


def test_outside_the_designer_the_ai_runs_as_before(svc, monkeypatch):
    from apps.integrations import ai

    monkeypatch.setattr(ai, "link", lambda: None)
    with pytest.raises(ValueError, match="Koppel Claude"):
        ai.claude("s", "p")  # not inside ai.designer(): never routed to the service


def test_the_service_is_a_fixed_part_of_every_website(svc):
    from apps.plugins import installer, switch
    from apps.plugins.models import Plugin

    assert "designer-service" in installer.ALWAYS_ON and "designer-service" in switch.ALWAYS_ON
    from apps.core import presets

    assert "designer-service" in presets.DEFAULT_PLUGINS  # installed with the configuration
    with pytest.raises(switch.SwitchError, match="vast onderdeel"):
        switch.set_enabled(Plugin.objects.get(name="designer-service"), False)  # it cannot be switched off


def test_the_tile_and_the_page_are_for_a_superadmin_plus_only(svc, plus):
    from django.contrib.auth import get_user_model

    staff = APIClient()
    staff.force_authenticate(get_user_model().objects.create(username="st2", email="st2@example.com", is_staff=True, is_superuser=True))
    names = lambda c: [x["name"] for x in c.get("/api/plugins/menu/?scope=admin").json()]  # noqa: E731
    assert "designer-service" not in names(staff) and "designer-service" in names(plus)
    assert staff.get(RUN + "admin/overview").status_code == 403 and plus.get(RUN + "admin/overview").status_code == 200


def test_models_of_the_code_become_versions_after_an_update_with_the_control(svc, plus, monkeypatch):
    """"do design LLM learning" changes the files: the master makes versions of them, the websites get them with their next sync, nobody runs the learning again."""
    from apps.core import designmodel
    from apps.plugins import facade

    svc_ = facade.provider("designer_service")
    new = {**GOOD, "key": "learned-one", "name": "Learned One"}
    monkeypatch.setattr(designmodel, "file_models", lambda: [new])
    r = plus.post(RUN + "admin/publish", {"note": "learned from a PDF"}, format="json").json()
    assert r["added"] == 1 and r["changed"] == 0 and r["blocked"] == {}
    key = make_site(iid="1" * 32)
    lib = APIClient().get(RUN + "library", HTTP_X_EASY2EDIT_KEY=key).json()["models"]
    assert [(m["key"], m["version"]) for m in lib] == [("learned-one", 1)]  # a website gets it with its next sync
    assert plus.post(RUN + "admin/publish", {}, format="json").json()["same"] == 1  # nothing changed: no new version
    changed = {**new, "description": "Improved after a new PDF."}
    monkeypatch.setattr(designmodel, "file_models", lambda: [changed])
    assert plus.get(RUN + "admin/publish").json()["changed"] == ["learned-one"]  # the report
    assert plus.post(RUN + "admin/publish", {}, format="json").json()["changed"] == 1
    versions = plus.get(RUN + "admin/models").json()["models"][0]["versions"]
    assert [v["version"] for v in versions] == [2, 1] and versions[0]["state"] == "active" and versions[0]["source"] == "file"  # versions are kept: a wrong one can be rolled back
    assert APIClient().get(RUN + "library", HTTP_X_EASY2EDIT_KEY=key).json()["models"][0]["version"] == 2
    # the control: a model that does not pass the check is not published
    broken = {**new, "key": "learned-bad", "name": "Bad", "pages": [{"file": "index.html", "title": "H", "description": "x", "sections": [{"tag": "ui-nope", "id": "x", "goal": "?"}]}]}
    monkeypatch.setattr(designmodel, "file_models", lambda: [changed, broken])
    r = plus.post(RUN + "admin/publish", {}, format="json").json()
    assert "learned-bad" in r["blocked"] and r["added"] == 0
    assert svc_.preview_files()["blocked"].keys() == {"learned-bad"}


def test_the_publish_command_reports_first_and_publishes_only_with_approval(svc, monkeypatch):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    from apps.core import designmodel
    from apps.plugins.models import Plugin  # noqa: F401

    new = {**GOOD, "key": "learned-two", "name": "Learned Two"}
    monkeypatch.setattr(designmodel, "file_models", lambda: [new])
    call_command("design_llm_publish")  # the report only
    from apps.plugins import facade

    assert facade.provider("designer_service").preview_files()["new"] == ["learned-two"]
    call_command("design_llm_publish", approve=True, note="x")
    assert facade.provider("designer_service").preview_files() == {"new": [], "changed": [], "same": 1, "blocked": {}}
    bad = {**new, "key": "learned-three", "pages": [{"file": "index.html", "title": "H", "description": "x", "sections": [{"tag": "ui-nope", "id": "x", "goal": "?"}]}]}
    monkeypatch.setattr(designmodel, "file_models", lambda: [new, bad])
    with pytest.raises(CommandError, match="Not published"):
        call_command("design_llm_publish", approve=True)
