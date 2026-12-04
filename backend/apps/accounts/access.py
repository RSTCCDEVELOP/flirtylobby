# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""
Module access levels: 0 none, 1 gebruik (use), 2 bewerken (edit), 3 beheer (manage: add/delete items).
A user's level per module = the highest of: superadmin (3 everywhere), the permission keys of their roles,
and the grants given to them or to their roles (Admin -> Modules -> poppetje).
"""
LEVEL_NAMES = {1: "Gebruik", 2: "Bewerken", 3: "Beheer"}
SECURITY = ["security_basic", "geo", "age_gate", "gambling", "cookies", "word_filter", "twofa"]

# permission key (roles page) -> {module: level}
PERM_LEVELS = {
    "users.manage": {"users": 3}, "roles.manage": {"roles": 3}, "languages.manage": {"languages": 3},
    "integrations.manage": {"integrations": 3}, "communication.manage": {"communication": 3}, "seo.manage": {"seo": 3}, "community.manage": {"profiles": 3, "messages": 3, "chat": 3, "discover": 3, "directconnect": 3}, "products.manage": {"orders": 3}, "orders.manage": {"orders": 3}, "sandbox.manage": {"sandbox": 3}, "branding.manage": {"branding": 3}, "media.manage": {"media": 3},
    "theme.manage": {"theme": 3}, "pages.manage": {"pages": 3, "templates": 3}, "security.manage": {m: 3 for m in SECURITY},
    "content.edit": {"edit_mode": 2, "media": 1},
}


def levels(user):
    """{module: level} for this user (cached on the user object for the request)."""
    if hasattr(user, "_levels"):
        return user._levels
    from apps.core import modules

    if user.is_staff:
        out = {m["key"]: 3 for m in modules.MODULES}
    else:
        out = {}
        bump = lambda m, lv: out.__setitem__(m, max(out.get(m, 0), lv))  # noqa: E731
        for key in user.permission_keys():
            for m, lv in PERM_LEVELS.get(key, {}).items():
                bump(m, lv)
        from .models import ModuleGrant

        role_ids = list(user.all_roles().values_list("id", flat=True)) if modules.enabled("roles") else []
        group_ids = list(user.user_groups.values_list("id", flat=True))
        from django.db.models import Q

        for g in ModuleGrant.objects.filter(Q(user=user) | Q(role_id__in=role_ids) | Q(group_id__in=group_ids)):
            bump(g.module, g.level)
    if not (user.is_staff and getattr(user, "is_superadmin_plus", False)):  # the easy2edit modules ("Alleen superadmin+") are for a superadmin+ only: nobody else has a level there
        for k in modules.owner_only_keys():
            out.pop(k, None)
    if "edit_mode" in out and not (user.is_staff and getattr(user, "is_superadmin_plus", False)):
        from apps.core import global_settings

        if global_settings.edit_plus_only():  # the edit mode of the website is for a superadmin+ only: nobody else sees the edit buttons or may change a page
            out.pop("edit_mode", None)
    if "log" not in out and any(v >= 2 for v in out.values()):  # the log (Logboek) is for admins too (anybody who may edit something): they read the lines of their own rank and lower
        out["log"] = 1
    user._levels = out
    return out


def can_admin(user):
    """May this person still log in during the maintenance mode: superadmins and everybody who has edit rights (level 2+) in some module."""
    return bool(user and user.is_authenticated and (user.is_staff or any(v >= 2 for v in levels(user).values())))


def level(user, module):
    return levels(user).get(module, 0) if user and user.is_authenticated else 0
