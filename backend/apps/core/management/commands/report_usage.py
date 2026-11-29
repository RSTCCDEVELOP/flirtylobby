# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from django.core.management.base import BaseCommand

from apps.core import ledger


class Command(BaseCommand):
    help = "Tell the easy2edit main server what this website used (tokens of the AI and the APIs per day) and what its licence costs. The costs, the earnings and the invoices are made on the main server."

    def handle(self, *args, **opts):
        r = ledger.push()
        self.stdout.write("Verstuurd naar de main server." if r.get("ok") else "Niet verstuurd (geen verbinding of nog niet aangemeld).")
