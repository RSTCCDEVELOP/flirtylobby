# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""Activate an account that was made for someone (the contact person of an easy2edit order or quote): he gets a link by e-mail,
chooses a password and is logged in. The link is signed, valid for 30 days and only while the account has no password yet
(once a password is set, the old link stops working)."""
from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.security.models import LoginThrottle

from .models import User
from .serializers import ProfileSerializer

SALT = "easy2edit.activate"
MAX_AGE = 30 * 24 * 3600
GONE = "Deze link is verlopen of al gebruikt. Log in, of kies 'Wachtwoord vergeten'."


def needs_activation(user):
    return bool(user and user.pk and not user.has_usable_password())


def make_token(user):
    return signing.dumps({"u": user.pk, "p": user.password[-12:]}, salt=SALT)


def link(user, site):
    """The activation link for this user, or "" when he already has a password (he then logs in as usual)."""
    return f"{site.rstrip('/')}/account-activeren?t={make_token(user)}" if site and needs_activation(user) else ""


def _user(token):
    try:
        d = signing.loads(str(token or ""), salt=SALT, max_age=MAX_AGE)
    except signing.BadSignature:
        return None
    u = User.objects.filter(pk=d.get("u")).first()
    if not u or u.password[-12:] != d.get("p") or not needs_activation(u):
        return None
    return u


def _ip(request):
    return request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR", "")


def _throttled(request):
    th, _ = LoginThrottle.objects.get_or_create(key=f"activate|{_ip(request)}"[:300])
    if timezone.now() - th.updated_at > timedelta(hours=1):
        th.failures = 0
    th.failures += 1
    th.save()
    return th.failures > 20


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def check(request):
    u = _user(request.data.get("t"))
    if not u:
        return Response({"detail": GONE}, status=status.HTTP_410_GONE)
    return Response({"first_name": u.first_name, "email": u.email})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def activate(request):
    if _throttled(request):
        return Response({"detail": "Te veel pogingen. Probeer het later opnieuw."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    u = _user(request.data.get("t"))
    if not u:
        return Response({"detail": GONE}, status=status.HTTP_410_GONE)
    pw = str(request.data.get("password") or "")
    try:
        validate_password(pw, u)
    except DjangoValidationError as e:
        return Response({"detail": " ".join(e.messages)}, status=status.HTTP_400_BAD_REQUEST)
    u.set_password(pw)
    u.is_active, u.email_verified = True, True  # the link came to his e-mail address
    u.save(update_fields=["password", "is_active", "email_verified"])
    token, _ = Token.objects.get_or_create(user=u)
    return Response({"token": token.key, "user": ProfileSerializer(u).data})
