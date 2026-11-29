# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Per API link: which role may use it (system, admin, superadmin, superadmin+)."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.integrations import aiusage, utils
from apps.integrations.models import Integration, actor_role

User = get_user_model()


def link(**kw):
    o = Integration(name="Postmark", slug="postmark", provider="postmark", enabled=True, **kw)
    o.config = {"api_key": "k"}
    o.save()
    return o


@pytest.fixture
def people(transactional_db):
    return {
        "plain": User.objects.create(username="p", email="p@x.nl"),
        "superadmin": User.objects.create(username="s", email="s@x.nl", is_staff=True),
        "superplus": User.objects.create(username="sp", email="sp@x.nl", is_staff=True, is_superadmin_plus=True),
    }


def test_the_role_follows_who_is_logged_in(people):
    assert actor_role() == "system"
    assert aiusage.run_as(people["plain"].pk, actor_role) == "system"  # a member is the system working for the site
    assert aiusage.run_as(people["superadmin"].pk, actor_role) == "superadmin"
    assert aiusage.run_as(people["superplus"].pk, actor_role) == "superplus"


def test_a_link_is_only_used_by_the_roles_that_are_allowed(people, monkeypatch):
    link(allow_system=False, allow_superadmin=False)
    assert Integration.objects.filter(enabled=True).count() == 0  # the system may not
    run = lambda who, fn: aiusage.run_as(people[who].pk, fn)  # noqa: E731
    assert run("superplus", lambda: Integration.objects.filter(enabled=True).count()) == 1
    assert run("superadmin", lambda: Integration.objects.filter(enabled=True).count()) == 0
    assert run("superadmin", lambda: utils.is_active("postmark")) is False
    assert run("superplus", lambda: utils.is_active("postmark")) is True
    assert Integration.objects.filter(slug="postmark").count() == 1  # the admin screen still sees it


def test_all_roles_are_allowed_by_default(people):
    link()
    assert Integration.objects.filter(enabled=True).count() == 1
    for who in people:
        assert aiusage.run_as(people[who].pk, lambda: Integration.objects.filter(enabled=True).count()) == 1


def test_only_a_superadmin_changes_the_roles(people, monkeypatch):
    from apps.core import modules

    monkeypatch.setattr(modules, "enabled", lambda *_a, **_k: True)
    o = link()
    c = APIClient()
    c.force_authenticate(people["superadmin"])
    r = c.patch(f"/api/admin/integrations/{o.pk}/", {"allow_system": False, "allow_admin": False}, format="json")
    assert r.status_code == 200, r.content
    o.refresh_from_db()
    assert o.allow_system is False and o.allow_admin is False and o.allow_superadmin is True
    assert r.json()["allow_system"] is False
