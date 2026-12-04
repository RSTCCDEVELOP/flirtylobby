# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The development code 000-000: only with DEBUG on, a local address and a caller on the local or private network. Never live."""
from django.test import RequestFactory, override_settings

from apps.accounts import devcode


def req(host="localhost:8001", ip="127.0.0.1"):
    return RequestFactory().post("/api/auth/login/verify/", HTTP_HOST=host, REMOTE_ADDR=ip)


@override_settings(DEBUG=True, ALLOWED_HOSTS=["*"])
def test_local_development_accepts_000_000():
    assert devcode.ok(req(), "000-000") and devcode.ok(req(), "000000")
    assert devcode.ok(req("10.36.1.116:5173", "10.36.1.20"), "000 000")  # the private network
    assert not devcode.ok(req(), "123-456")  # only 000-000


@override_settings(DEBUG=False, ALLOWED_HOSTS=["*"])
def test_never_without_debug():
    assert not devcode.ok(req(), "000-000")  # live (DEBUG off): an ordinary wrong code


@override_settings(DEBUG=True, ALLOWED_HOSTS=["*"])
def test_never_on_a_public_address_or_from_the_internet():
    assert not devcode.ok(req("www.klant.nl"), "000-000")  # a real domain
    assert not devcode.ok(req("api.easy2edit.com", "8.8.8.8"), "000-000")
    assert not devcode.ok(req("localhost:8001", "8.8.8.8"), "000-000")  # a caller from the internet with a forged host
