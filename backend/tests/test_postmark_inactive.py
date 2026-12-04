# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""A login (a new reseller login too) must get its code: an address that Postmark marked inactive (an old bounce) is reactivated and the e-mail is sent again."""
import io
import json
import urllib.error

import pytest

from apps.communication import sending
from apps.integrations.models import Integration

pytestmark = pytest.mark.django_db


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _setup(monkeypatch, answers):
    from apps.core import modules

    monkeypatch.setattr(modules, "enabled", lambda k: True)
    Integration.objects.create(name="Postmark", slug="postmark", provider="postmark", enabled=True, config={"server_token": "t", "from_email": "info@x.nl"})
    calls = []

    def urlopen(req, timeout=10):
        calls.append(req.full_url)
        a = answers.pop(0)
        if isinstance(a, int):
            raise urllib.error.HTTPError(req.full_url, 422, "x", {}, io.BytesIO(json.dumps({"ErrorCode": a, "Message": "You tried to send to recipient(s) that have been marked as inactive."}).encode()))
        return _Resp(json.dumps(a).encode())

    monkeypatch.setattr(sending.urllib.request, "urlopen", urlopen)
    return calls


def test_an_inactive_address_is_reactivated_and_the_code_goes_out(monkeypatch):
    calls = _setup(monkeypatch, [406, {"Suppressions": [{"EmailAddress": "reseller@rstcc.net", "Status": "Deleted"}]}, {}])
    sending.send_email("reseller@rstcc.net", "Je code", "Je code: 123456", force_real=True)
    assert calls == ["https://api.postmarkapp.com/email", "https://api.postmarkapp.com/message-streams/outbound/suppressions/delete", "https://api.postmarkapp.com/email"]


def test_an_address_that_cannot_be_reactivated_gives_a_clear_message(monkeypatch):
    _setup(monkeypatch, [406, {"Suppressions": [{"EmailAddress": "spam@x.nl", "Status": "Failed", "Message": "Spam complaint"}]}])
    with pytest.raises(sending.DeliveryError, match="Suppressions"):
        sending.send_email("spam@x.nl", "Je code", "Je code: 123456", force_real=True)


def test_other_errors_are_not_retried(monkeypatch):
    calls = _setup(monkeypatch, [300])
    with pytest.raises(sending.DeliveryError):
        sending.send_email("a@x.nl", "Je code", "Je code: 123456", force_real=True)
    assert len(calls) == 1
