# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from django.core.management.base import BaseCommand

from apps.core import ledger


class Command(BaseCommand):
    help = "On the main server: make the invoice lines of a month (the licence and the use of AI tokens and APIs of every website). Default: last month. Safe to run twice."

    def add_arguments(self, parser):
        parser.add_argument("--period", help="YYYY-MM")

    def handle(self, *args, period=None, **opts):
        n = ledger.bill_month(period)
        self.stdout.write(f"{n} factuurregel(s) gemaakt.")
