# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""An invitation gives a level (user, admin, superadmin, superadmin+): never more than the level of whoever invites."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts import invitations
from apps.accounts.models import Invitation, Role

User = get_user_model()
pytestmark = pytest.mark.django_db


def client(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


@pytest.fixture
def tokens(monkeypatch):
    got = {}
    monkeypatch.setattr(invitations, "_send_invite", lambda request, i, token, **kw: got.__setitem__(i.email, token))
    return got


def invite(c, email, access, **kw):
    return c.post("/api/invitations/", {"first_name": "Piet", "last_name": "Pols", "email": email, "access": access, "require_email_verify": False, "require_terms": False, **kw}, format="json")


def accept(email, tokens):
    r = APIClient().post(f"/api/invite/{tokens[email]}/", {"password": "Sterk-wachtwoord-123!"}, format="json")
    assert r.status_code == 201, r.content
    return User.objects.get(email=email)


def staff(email, plus=False):
    return User.objects.create(username=email, email=email, is_staff=True, is_superadmin_plus=plus)


def test_the_levels_are_never_higher_than_the_level_of_the_inviter(tokens):
    sa, plus = staff("sa@x.nl"), staff("plus@x.nl", True)
    assert invite(client(sa), "a@x.nl", "superplus").status_code == 400 and not Invitation.objects.filter(email="a@x.nl").exists()
    r = invite(client(sa), "b@x.nl", "superadmin")
    assert r.status_code == 201 and r.json()["access"] == "superadmin"
    assert invite(client(plus), "c@x.nl", "superplus").status_code == 201
    assert invite(client(plus), "d@x.nl", "nonsense").status_code == 400
    r = client(sa).get("/api/invitations/").json()
    assert r["max_access"] == 2 and r["levels"] == ["user", "admin", "superadmin", "superplus"]
    assert client(plus).get("/api/invitations/").json()["max_access"] == 3


def test_an_admin_can_only_invite_users_and_admins(tokens):
    from apps.core import entity

    role = Role.objects.filter(slug="admin").first() or Role.objects.create(name="Admin", slug="admin", description="")
    adm = User.objects.create(username="adm", email="adm@x.nl")
    adm.roles.add(role)
    entity.ensure_admins_group(adm)
    c = client(adm)
    r = invite(c, "u@x.nl", "superadmin")
    assert r.status_code == 400 and "access" in r.json()  # not more than his own level
    assert invite(c, "u3@x.nl", "superplus").status_code == 400
    assert invite(c, "u2@x.nl", "admin").status_code == 201 and invite(c, "u4@x.nl", "user").status_code == 201
    assert c.get("/api/invitations/").json()["max_access"] == 1


def test_the_accepted_account_gets_exactly_the_level(tokens):
    sa, plus = staff("sa@x.nl"), staff("plus@x.nl", True)
    invite(client(sa), "user@x.nl", "user")
    invite(client(sa), "admin@x.nl", "admin")
    invite(client(sa), "super@x.nl", "superadmin")
    invite(client(plus), "plus2@x.nl", "superplus")
    u, a, s, p = accept("user@x.nl", tokens), accept("admin@x.nl", tokens), accept("super@x.nl", tokens), accept("plus2@x.nl", tokens)
    assert not u.is_staff and not u.roles.exists()
    assert not a.is_staff and a.roles.filter(slug="admin").exists()  # the role Admin
    assert s.is_staff and not s.is_superadmin_plus
    assert p.is_staff and p.is_superadmin_plus


def test_a_level_is_cut_back_when_the_inviter_has_a_lower_level_by_the_time_of_acceptance(tokens):
    plus = staff("plus@x.nl", True)
    invite(client(plus), "later@x.nl", "superplus")
    User.objects.filter(pk=plus.pk).update(is_superadmin_plus=False)  # he is only a superadmin now
    got = accept("later@x.nl", tokens)
    assert got.is_staff and not got.is_superadmin_plus
    plus2 = staff("plus2@x.nl", True)
    invite(client(plus2), "gone@x.nl", "superadmin")
    User.objects.filter(pk=plus2.pk).delete()  # the inviter is gone
    gone = accept("gone@x.nl", tokens)
    assert not gone.is_staff
