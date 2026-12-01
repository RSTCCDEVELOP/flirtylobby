# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from django.db import models


class Page(models.Model):
    """A page / menu item of the website. `system` = built into the app (Home, Producten, …), `content` = own page
    (text edited in edit mode, lives at /p/<key>), `link` = a link to any URL."""

    KINDS = [("system", "Systeempagina"), ("content", "Eigen pagina"), ("link", "Link"), ("menu", "Menu-item")]
    AUDIENCE = [("all", "Iedereen"), ("members", "Alleen ingelogde users"), ("guests", "Alleen bezoekers (niet ingelogd)")]

    key = models.SlugField(max_length=60, unique=True)
    kind = models.CharField(max_length=8, choices=KINDS, default="content")
    title = models.JSONField(default=dict)  # {"nl": "...", "en": "..."}
    url = models.CharField(max_length=300, blank=True)  # system pages and links; content pages use /p/<key>
    module = models.CharField(max_length=50, blank=True)  # the page is only available while this module is on
    enabled = models.BooleanField(default=True)  # off = the page does not exist for visitors
    in_menu = models.BooleanField(default=False)  # shown in the header menu
    new_tab = models.BooleanField(default=False)
    audience = models.CharField(max_length=8, choices=AUDIENCE, default="all")
    devices = models.JSONField(default=dict, blank=True)  # on which devices the item is shown: {"desktop": bool, "tablet": bool, "mobile": bool}; missing = shown
    cta = models.BooleanField(default=False)  # the item is shown as a button (call to action)
    icon = models.CharField(max_length=24, blank=True, default="")  # a one-colour icon before the name in the side menu (a key of components/MenuIcons.js; empty = none)
    label_link = models.BooleanField(default=False)  # a text-only item: its name also opens the overview page of the item
    slugs = models.JSONField(default=dict, blank=True)  # the address in every language: {"nl": "abonnementen", "en": "subscriptions", ...}; they all lead to this one page
    scope = models.CharField(max_length=8, default="public", db_index=True)  # "public": the website (/p/<key>, header menu); "private": behind the login (/dashboard/<key>, menu of the dashboard)
    access = models.JSONField(default=dict, blank=True)  # who may open the page: {} = everybody (see audience); {"users": [ids], "groups": [ids]} = only those users and the members of those groups
    setup = models.JSONField(default=dict, blank=True)  # the setup of this page only: {"theme": key of a theme, "header": "show"|"hide", "footer": "show"|"hide"}; what is not set follows the theme in use
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    order = models.PositiveIntegerField(default=0)
    source = models.CharField(max_length=40, blank=True, db_index=True)  # "import:<id>" for pages that come from a site import
    background = models.JSONField(default=dict, blank=True)  # {"type": "image"|"video", "media": MediaItem id, "overlay": 0-0.9}
    design = models.TextField(blank=True, default="")  # a page that was taken over 1 to 1 from an html file: the whole html (shown in a sandboxed frame, __MEDIA__/ = the media address); empty = a normal page
    topblock = models.JSONField(default=dict, blank=True)  # the row at the top of the page: {"on", "items": [{"icon", "text": {lang: text}}], "align", "size", "divider", "bg", "fg"} (see topblock.py)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "id"]

    def path_in(self, lang):
        """The address of this page in a language (zh and ar use the English one; the canonical one when there is none)."""
        sl = self.slugs or {}
        s = sl.get(lang) or (sl.get("en") if lang != "nl" else "")  # a language without an address of its own uses the English one
        if s and self.scope == "public" and self.kind in ("system", "content", "link"):
            return "/" + s.strip("/")
        return self.path

    def all_paths(self):
        """Every address that leads to this page (the canonical one first)."""
        out = [self.path] if self.path else []
        for s in (self.slugs or {}).values():
            if s and self.scope == "public":
                p = "/" + s.strip("/")
                if p not in out:
                    out.append(p)
        return out

    @property
    def path(self):
        if self.kind == "menu":  # a menu item has an overview page of its own (its sub pages) on the website; behind the login it has none
            return f"/menu/{self.key}" if self.scope == "public" else ""
        if self.kind == "content":
            if self.scope == "private":
                return f"/dashboard/{self.key}"
            return self.url or f"/p/{self.key}"  # a standard page has an address of its own (/community), an own page /p/<key>
        return self.url


class PageLayout(models.Model):
    """The blocks of one page, built in edit mode: rows of columns (a grid) with items (text, picture, system object) in the cells.
    {"rows": [{"id", "cols": 1-4, "gap": "sm|md|lg", "cells": [{"id", "halign": left|center|right, "valign": top|center|bottom, "items": [{"id", "type": text|image|object, "ref"}]}]}]}"""

    key = models.CharField(max_length=80, unique=True)  # page key ("home", an own page key, …)
    data = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class MenuSettings(models.Model):
    """Singleton (pk=1): the look of the header menu per device (computer, tablet, phone): the form, the behaviour of the sub menus and the style of the items."""

    data = models.JSONField(default=dict, blank=True)


class PageTemplate(models.Model):
    """A saved design template of a page: its setup (theme, header, footer, space) and its background. It can be loaded on other pages, and exported to / imported from json."""

    name = models.CharField(max_length=120)
    data = models.JSONField(default=dict, blank=True)  # {"setup": {...}, "background": {...}}
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]
