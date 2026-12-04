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
    global_settings.save({"edit_plus_only": "1"})
    assert global_settings.edit_plus_only()
    sup, plus = get_user_model().objects.get(pk=sup.pk), get_user_model().objects.get(pk=plus.pk)  # (the levels are kept on the user object per request)
    assert level(sup, "edit_mode") == 0  # a superadmin: no edit mode
    assert level(sup, "pages") == 3  # the rest of the rights stay
    assert level(plus, "edit_mode") == 3  # a superadmin+ keeps it
