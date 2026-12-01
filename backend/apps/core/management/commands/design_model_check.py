# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

import json

from django.core.management.base import BaseCommand

from apps.core import designmodel


class Command(BaseCommand):
    help = "Check every design model of the library (apps/core/design_models) against the component set and the theme: what can be built now and what is missing."

    def handle(self, *a, **o):
        from django.core.management import call_command

        call_command("design_model_sync", stdout=self.stdout)  # the check also brings what the designer knows up to date (new components, plugins, modules)
        for m in designmodel.library():
            r = designmodel.check(designmodel.get(m["key"]))
            state = "OK" if r["ok"] else f"{len(r['needs'])} missing, {len(r['errors'])} errors"
            self.stdout.write(f"{m['key']:34} {state}")
            for n in r["needs"]:
                self.stdout.write(f"    - {n['kind']}: {n['what']} ({n['where']})")
            for k, v in r["errors"].items():
                self.stdout.write(self.style.ERROR(f"    ! {k}: {v}"))
