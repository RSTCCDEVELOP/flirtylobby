# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from django.core.management.base import BaseCommand

from apps.core import designmodel


class Command(BaseCommand):
    help = "Update what the layout designer knows (knowledge.json): every component, plugin, module and widget of easy2edit, also those that are not on or not installed. Says what is new."

    def handle(self, *a, **o):
        r = designmodel.sync()
        if r["first"]:
            self.stdout.write("knowledge.json made.")
        for kind, d in r["changed"].items():
            if d["added"]:
                self.stdout.write(self.style.SUCCESS(f"new {kind}: " + ", ".join(d["added"])))
            if d["removed"]:
                self.stdout.write(self.style.WARNING(f"gone {kind}: " + ", ".join(d["removed"])))
        if not r["changed"]:
            self.stdout.write("The designer knows everything that exists.")
        if r["uncovered"]:
            self.stdout.write(f"{len(r['uncovered'])} components are in no design of the library yet (add a design that uses them): " + ", ".join(r["uncovered"][:20]) + (" ..." if len(r["uncovered"]) > 20 else ""))
