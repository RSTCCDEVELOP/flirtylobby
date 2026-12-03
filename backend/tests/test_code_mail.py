# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Every e-mail with a code shows the code as 000-000 in its own designed box, also when the sender forgot code=."""
import pytest

from apps.communication import layout

pytestmark = pytest.mark.django_db


def _html(body, code=None):
    s = {**layout.get(), "format": "html", "code_style": "card"}
    return layout.build_full("Je code", body, s=s, code=code)


def test_a_code_is_found_in_the_text_and_shown_grouped_in_its_box():
    assert layout.find_code("Je code om je aan te melden: 995372\n\nDe code is 10 minuten geldig.") == "995372"
    assert layout.find_code("Your code is 123-456.") == "123-456"
    assert layout.find_code("Bestelling 123456 is verzonden.") is None and layout.find_code("Code 1234567") is None
    text, html, _ = _html("Hallo Ronald,\n\nJe code om je installatie aan te melden:\n\n995372\n\nDe code is 10 minuten geldig.")
    assert "995-372" in text and "995372" not in text
    assert "995-372" in html and "995372" not in html and "font-size:36px" in html and "white-space:nowrap" in html


def test_the_reseller_mail_passes_its_code(monkeypatch):
    from apps.communication import sending
    from apps.core import reseller_signup

    seen = {}
    monkeypatch.setattr(sending, "send_email", lambda to, subject, body, **k: seen.update(body=body, **k))
    monkeypatch.setattr(reseller_signup, "find", lambda e: (None, None))
    monkeypatch.setattr(reseller_signup, "find_owner", lambda e: type("O", (), {"email": "o@x.nl", "get_full_name": lambda self: "O"})())
    reseller_signup.send("o@x.nl")
    assert seen["code"] and len(seen["code"]) == 6 and f"\n\n{seen['code']}\n\n" in seen["body"]
