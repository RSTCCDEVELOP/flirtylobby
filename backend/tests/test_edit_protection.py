# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Standaard en globale instellingen -> Instellingen -> Bewerkmodus van de website: on an address of the protected list (and not on the white list)
only a superadmin+ has the edit mode (no edit buttons, no page changes for anybody else)."""
import pytest
from django.contrib.auth import get_user_model

from apps.accounts.access import level
from apps.core import global_settings, system


def _user(email, **kw):
    return get_user_model().objects.create_user(username=email, email=email, password="Wachtwoord-123", **kw)


def test_the_patterns():
    m = global_settings.url_matches
    assert m("https://easy2edit.com", "easy2edit.*") and m("https://www.easy2edit.com/x", "easy2edit.*") and m("https://easy2edit.nl", "easy2edit.*")
    assert not m("https://demo.easy2edit.com", "easy2edit.*")  # * is one part: a subdomain has one part more
    assert m("https://demo.easy2edit.com", "*.easy2edit.com") and not m("https://easy2edit.com", "*.easy2edit.com")
    assert not m("https://klant.nl", "easy2edit.*") and not m("", "easy2edit.*")
    vals, err = global_settings.clean({"edit_protected": ["https://www.Easy2edit.com/", "easy2edit.*", "*.studio2.nl", ""]})
    assert not err and vals["edit_protected"] == "easy2edit.com, easy2edit.*, *.studio2.nl"
    assert "edit_whitelist" in global_settings.clean({"edit_whitelist": "ex@mple"})[1]  # not an address


@pytest.mark.django_db
def test_the_lists_and_the_white_list_wins():
    p = global_settings.edit_plus_only
    assert p("https://www.easy2edit.com") and not p("https://demo.easy2edit.com") and not p("https://klant.nl")  # the standard: easy2edit.*, white list demo.easy2edit.com
    global_settings.save(global_settings.clean({"edit_protected": "easy2edit.*, *.easy2edit.com"})[0])
    assert p("https://shop.easy2edit.com") and not p("https://demo.easy2edit.com")  # the white list always wins
    global_settings.save(global_settings.clean({"edit_whitelist": ""})[0])
    assert global_settings.get()["edit_whitelist"] == ""  # an empty list stays empty (it does not fall back to the standard)
    assert p("https://demo.easy2edit.com")
    global_settings.save(global_settings.clean({"edit_protected": []})[0])
    assert global_settings.get()["edit_protected"] == "" and not p("https://www.easy2edit.com")  # nothing protected


@pytest.mark.django_db
def test_only_a_superadmin_plus_has_the_edit_mode_on_a_protected_address():
    system.save({"frontend_url": "https://www.easy2edit.com"})  # this installation: on the protected list (easy2edit.*)
    sup = _user("sup@x.nl", is_staff=True)
    plus = _user("plus@x.nl", is_staff=True, is_superuser=True, is_superadmin_plus=True)
    assert level(sup, "edit_mode") == 0 and level(sup, "pages") == 3  # a superadmin: no edit mode, the rest of the rights stay
    assert level(plus, "edit_mode") == 3  # a superadmin+ keeps it
    system.save({"frontend_url": "https://demo.easy2edit.com"})  # the demo (white list): the normal rights
    assert level(get_user_model().objects.get(pk=sup.pk), "edit_mode") == 3
