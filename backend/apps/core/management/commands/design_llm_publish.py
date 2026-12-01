# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""The last step of "do design LLM learning": the models in the files become VERSIONS of the library of the designer service (the master), so the websites get them with their next sync and nobody has to run the
learning again. With the control: every new or changed model must pass the check (components, objects, theme, layout values); without --approve nothing is published (a report only).

  manage.py design_llm_publish                      the report: what is new, what changed, what is blocked
  manage.py design_llm_publish --approve [--note T] publish (only when nothing is blocked)"""
from django.core.management.base import BaseCommand, CommandError

from apps.plugins import facade


class Command(BaseCommand):
    help = "Publish the design models of the files as versions of the library of the designer service (with the control; --approve to do it)."

    def add_arguments(self, p):
        p.add_argument("--approve", action="store_true", help="publish (a person has looked at the report)")
        p.add_argument("--note", default="", help="a note for the versions (what was learned)")

    def handle(self, *a, **o):
        svc = facade.provider("designer_service")
        if svc is None or not hasattr(svc, "preview_files"):
            raise CommandError("The plugin Designer-service is not on.")
        r = svc.preview_files()
        if r is None:
            raise CommandError("This is not the easy2edit server (site manager server): the library is published there.")
        self.stdout.write(f"New: {len(r['new'])} · changed: {len(r['changed'])} · unchanged: {r['same']} · blocked: {len(r['blocked'])}")
        for k in r["new"]:
            self.stdout.write(f"  + {k}" + ("   BLOCKED" if k in r["blocked"] else ""))
        for k in r["changed"]:
            self.stdout.write(f"  ~ {k}" + ("   BLOCKED" if k in r["blocked"] else ""))
        for k, why in r["blocked"].items():
            self.stdout.write(self.style.ERROR(f"  ! {k}: " + "; ".join(why)))
        if r["blocked"]:
            raise CommandError("Not published: some models do not pass the control. Fix them and run this again.")
        if not o["approve"]:
            self.stdout.write("Nothing published (report only). Look at it and run again with --approve.")
            return
        done = svc.publish_files(o["note"])
        self.stdout.write(self.style.SUCCESS(f"Published: {done['added']} new, {done['changed']} changed versions. The websites get them with their next sync."))
