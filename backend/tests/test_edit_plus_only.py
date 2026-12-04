# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Standaard en globale instellingen -> Instellingen -> Bewerkmodus alleen voor een superadmin+: nobody else has the edit mode (no edit buttons, no page changes)."""
import pytest
from django.contrib.auth import get_user_model

from apps.accounts.access import level
from apps.core import global_settings


def _user(email, **kw):
    return get_user_model().objects.create_user(username=email, email=email, password="Wachtwoord-123", **kw)


@pytest.mark.django_db
def test_edit_mode_only_for_superadmin_plus():
    sup = _user("sup@x.nl", is_staff=True)
    plus = _user("plus@x.nl", is_staff=True, is_superuser=True, is_superadmin_plus=True)
    assert level(sup, "edit_mode") == 3  # off (standard): the normal rights
    assert global_settings.clean({"edit_plus_only": "on"})[0]["edit_plus_only"] == "1"
    from apps.core import system

    system.save({"frontend_url": "https://www.easy2edit.com"})  # this installation: easy2edit.com (in the list easy2edit.*)
    global_settings.save({"edit_plus_only": "1"})
    assert global_settings.edit_plus_only("https://www.easy2edit.com")
    sup, plus = get_user_model().objects.get(pk=sup.pk), get_user_model().objects.get(pk=plus.pk)  # (the levels are kept on the user object per request)
    assert level(sup, "edit_mode") == 0  # a superadmin: no edit mode
    assert level(sup, "pages") == 3  # the rest of the rights stay
    assert level(plus, "edit_mode") == 3  # a superadmin+ keeps it


def test_the_addresses_where_it_holds():
    m = global_settings.url_matches
    assert m("https://easy2edit.com", "easy2edit.*") and m("https://www.easy2edit.com/x", "easy2edit.*") and m("https://easy2edit.nl", "easy2edit.*")
    assert not m("https://demo.easy2edit.com", "easy2edit.*")  # a subdomain has one part more: the demo stays editable
    assert m("https://demo.easy2edit.com", "*.easy2edit.com") and not m("https://easy2edit.com", "*.easy2edit.com")
    assert not m("https://klant.nl", "easy2edit.*") and not m("", "easy2edit.*")
    vals, err = global_settings.clean({"edit_plus_urls": ["https://www.Easy2edit.com/", "easy2edit.*", "*.studio2.nl", ""]})
    assert not err and vals["edit_plus_urls"] == "easy2edit.com, easy2edit.*, *.studio2.nl"
    assert "edit_plus_urls" in global_settings.clean({"edit_plus_urls": "ex@mple"})[1]  # not an address


@pytest.mark.django_db
def test_only_on_the_addresses_in_the_list():
    global_settings.save({"edit_plus_only": "1", "edit_plus_urls": "easy2edit.*"})
    assert global_settings.edit_plus_only("https://www.easy2edit.com")
    assert not global_settings.edit_plus_only("https://demo.easy2edit.com")  # the demo: the normal rights
    assert not global_settings.edit_plus_only("https://klant.nl")  # another installation (the setting came with it as a default)
    global_settings.save({"edit_plus_only": "0"})
    assert not global_settings.edit_plus_only("https://www.easy2edit.com")  # the switch is off
