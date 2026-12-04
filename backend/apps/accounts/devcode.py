# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The development code 000-000: on a local development installation the code 000-000 is always accepted at login (and when signing up),
so a developer can log in without waiting for an e-mail or SMS.

NEVER in a live installation. All of these must hold, else the code is an ordinary wrong code:
- Django runs with DEBUG on (DJANGO_DEBUG=True; the production compose files force it off),
- the address the request was made to is local (localhost, 127.0.0.1, ::1, *.localhost, *.local or a private network address),
- the request comes from the same machine or the private network (not from the internet).
"""
import ipaddress
import logging
import re

from django.conf import settings

logger = logging.getLogger(__name__)

CODE = "000000"


def _private(value):
    try:
        ip = ipaddress.ip_address(str(value or "").strip().strip("[]"))
    except ValueError:
        return False
    return ip.is_loopback or ip.is_private or ip.is_link_local


def _local_host(host):
    host = str(host or "").strip().lower()
    host = host[1:host.index("]")] if host.startswith("[") and "]" in host else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith((".localhost", ".local")) or _private(host)


def allowed(request):
    """True only on a local development installation (see above)."""
    if not getattr(settings, "DEBUG", False) or request is None:
        return False
    try:
        host = request.get_host()
    except Exception:  # noqa: BLE001 - a host Django refuses: not local
        return False
    return _local_host(host) and _private(request.META.get("REMOTE_ADDR"))


def ok(request, code):
    """True when the code is 000-000 and this is a local development installation."""
    if re.sub(r"\D", "", str(code or "")) != CODE or not allowed(request):
        return False
    logger.warning("Development code 000-000 accepted (DEBUG, local) for %s", request.get_host())
    return True
