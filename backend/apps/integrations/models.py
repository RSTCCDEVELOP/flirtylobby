# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

from decimal import Decimal

from django.db import models

from . import crypto


ROLES = ("system", "admin", "superadmin", "superplus")  # who may use a link: the system itself (no login, or a member of the site), an admin (rights in the admin area), a superadmin, a superadmin+


def actor_role():
    """The role that uses a link now: the person who is logged in (the request, or the user a background job runs for); nobody or a plain member = "system"."""
    from . import aiusage

    u = aiusage.current_user()
    if u is None:
        return "system"
    if getattr(u, "is_superplus", False):
        return "superplus"
    if u.is_staff or u.is_superuser:
        return "superadmin"
    try:
        return "admin" if u.permission_keys() else "system"
    except Exception:  # noqa: BLE001
        return "system"


class IntegrationQuerySet(models.QuerySet):
    """Every place that asks for the links that are on (filter(enabled=True)) only gets the links that the current role may use."""

    def filter(self, *args, **kwargs):
        qs = super().filter(*args, **kwargs)
        if kwargs.get("enabled") is True:
            qs = qs.exclude(**{f"allow_{actor_role()}": False})
        return qs


class Integration(models.Model):
    objects = IntegrationQuerySet.as_manager()
    name = models.CharField(max_length=100)
    # Stable key that portal features refer to, e.g. is_active("anthropic")
    slug = models.SlugField(max_length=50, unique=True)
    provider = models.CharField(max_length=30)
    enabled = models.BooleanField(default=False)
    superadmin_only = models.BooleanField(default=False)  # a link of the superadmins: only they see and change it (for example the AI link that the reseller pays for)
    locked = models.BooleanField(default=False)  # superadmin+ setting: this link is only shown (details, test, change) after it was opened with its password (see lock.py)
    lock_password = models.CharField(max_length=128, blank=True)  # hashed (never stored or shown as typed)
    always_on = models.BooleanField(default=False)  # superadmin setting: needed to finish the installation: switched on at every start (and cannot be switched off), no password needed (see activation.py)
    in_installation = models.BooleanField(default=False)  # superadmin setting: this link (with its key) goes with every installation and is available at once (see default_links.py)
    allow_system = models.BooleanField(default=True)  # may be used by the system itself (the website, background work, visitors and members)
    allow_admin = models.BooleanField(default=True)  # may be used when an admin (rights in the admin area) is logged in
    allow_superadmin = models.BooleanField(default=True)  # may be used when a superadmin is logged in
    allow_superplus = models.BooleanField(default=True)  # may be used when a superadmin+ is logged in
    cost_enabled = models.BooleanField(default=False)  # superadmin+: the use of this API is counted (price per request, in tokens) and taken from the central credit (the tokens system)
    cost_in_eur = models.DecimalField(max_digits=12, decimal_places=6, default=0)  # what the input of a request costs us (purchase price per request, euros)
    cost_out_eur = models.DecimalField(max_digits=12, decimal_places=6, default=0)  # what the output (the answer) of a request costs us (purchase price per request, euros)
    margin_pct = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)  # the margin on the purchase price of this link; empty = the standard margin of the system (Super admin -> License -> Producent, 35%)
    monthly_fee_eur = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # a fixed amount per month that the supplier charges for the connection (not per request): it is spread over the requests
    requests_per_month = models.PositiveIntegerField(default=0)  # how many requests per month the fixed amount is spread over; 0 = the average of the real use (statistics), without use an assumption
    fee_per_request_eur = models.DecimalField(max_digits=12, decimal_places=6, default=0)  # the fixed monthly amount spread over the requests, per request (set when the tokens are calculated); added to the input price
    cost_in_tokens = models.PositiveIntegerField(default=0)  # the same in input tokens (see apicost.tokens_for)
    cost_out_tokens = models.PositiveIntegerField(default=0)  # and in output tokens
    off_when_empty = models.BooleanField(default=False)  # switch the API off when the central AI credit is gone (or when the provider says that its balance is gone)
    mail_when_off = models.BooleanField(default=True)  # then e-mail the superadmin+ users, once (again after the credit was topped up or the API was switched on)
    credit_mailed = models.BooleanField(default=False)  # that mail was sent
    off_reason = models.CharField(max_length=200, blank=True)  # why the system switched it off (empty = by a person)
    config_encrypted = models.TextField(blank=True)  # all settings incl. secrets, encrypted at rest
    last_test_ok = models.BooleanField(null=True, blank=True)
    last_test_at = models.DateTimeField(null=True, blank=True)
    last_test_message = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def config(self):
        return crypto.decrypt(self.config_encrypted)

    @config.setter
    def config(self, value):
        self.config_encrypted = crypto.encrypt(value)


class AiSettings(models.Model):
    """The prices and the margin of the AI use (one row): what a million tokens cost (in and out, per model family) and what is added on top of it for every group."""

    currency = models.CharField(max_length=5, default="EUR")  # the currency of the prices that are charged
    cost_currency = models.CharField(max_length=5, default="USD")  # the currency of what the AI supplier charges us
    rate = models.DecimalField(max_digits=14, decimal_places=6, default=Decimal("0.92"))  # 1 unit of the purchase currency = this much of the selling currency
    rate_at = models.DateTimeField(null=True, blank=True)
    rate_note = models.CharField(max_length=200, blank=True)  # where the rate came from
    margin_in = models.DecimalField(max_digits=7, decimal_places=2, default=0)  # percent on top of the price of an input token
    margin_out = models.DecimalField(max_digits=7, decimal_places=2, default=0)  # percent on top of the price of an output token
    bill_internal = models.BooleanField(default=True)  # the AI use of superadmins and of the system is also for the account of the customer (booked on the group of the site): ON by default, so the costs of what is designed on a website run up (live window, reports)
    credit_required = models.BooleanField(default=True)  # users and admins can only use AI with a credit they bought (the superadmin manages this)
    superadmin_bypass = models.BooleanField(default=False)  # a superadmin (or higher) may use AI without having bought credit (the superadmin manages this)
    users_may_use = models.BooleanField(default=True)  # plain users (not admins) may use the AI at all: off = nothing is sent to the AI for them (the superadmin manages this)
    topup_min = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("5"))
    topup_max = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("100"))
    topup_step = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("5"))
    margins = models.JSONField(default=dict, blank=True)  # the margin per group: {"user": {"in": %, "out": %}, "admin": {...}, "super": {...}}; "super" is the reseller (also for the site group)
    prices = models.JSONField(default=dict, blank=True)  # {"sonnet": {"in": 3, "out": 15}, ...} per million tokens, in the currency above; the key is a part of the model name
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def load(cls):
        return cls.objects.first() or cls.objects.create()


class AiUsage(models.Model):
    """One call to the AI: who, from where in the system, which model, how many tokens, how long, and what it cost (at the prices and the margin of that moment)."""

    GROUPS = [("user", "Gebruiker"), ("admin", "Admin"), ("super", "Superadmin"), ("system", "Systeem"), ("site", "Website")]
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    user_label = models.CharField(max_length=254, blank=True)  # the e-mail address at that moment (stays when the account is deleted)
    group = models.CharField(max_length=7, choices=GROUPS, default="system", db_index=True)
    source = models.CharField(max_length=80, blank=True, db_index=True)  # where in the system: the part of the code that asked
    purpose = models.CharField(max_length=80, blank=True)
    provider = models.CharField(max_length=12, default="anthropic", db_index=True)  # anthropic, openai, gemini
    model = models.CharField(max_length=60, blank=True)
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    ok = models.BooleanField(default=True)
    owner = models.CharField(max_length=6, default="system", db_index=True)  # "system" = the AI of the superadmin (reseller); "tenant" = the own AI and Stripe of an admin, for his users
    billable = models.BooleanField(default=True)  # False = a cost of the reseller himself (no margin, not charged to the customer)
    error = models.CharField(max_length=120, blank=True)
    web = models.BooleanField(default=False)  # with the web search of Claude
    images = models.PositiveSmallIntegerField(default=0)
    cost = models.DecimalField(max_digits=12, decimal_places=6, default=0)  # what it costs us, in the purchase currency (price of the tokens)
    rate = models.DecimalField(max_digits=14, decimal_places=6, default=1)  # the rate of that moment: purchase currency -> selling currency
    charged = models.DecimalField(max_digits=12, decimal_places=6, default=0)  # what is charged, in the selling currency (with the margin)
    ref = models.CharField(max_length=40, blank=True, db_index=True)  # what the call was made for ("design:<id>": a design of the AI creator), to count the costs of one design

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["created_at", "group"])]


class AiAccount(models.Model):
    """The AI credit of one user, in the currency that is charged."""

    user = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="ai_account")
    balance = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    welcomed = models.BooleanField(default=False)  # the explanation of the AI credit was shown (first login as admin)
    temp_balance = models.DecimalField(max_digits=12, decimal_places=4, default=0)  # the part of the balance that a superadmin took without paying: it goes back to 0 at logout
    updated_at = models.DateTimeField(auto_now=True)


class AiLedger(models.Model):
    """Every change of a credit: bought (topup), used (usage), put in or taken out by the superadmin (adjust)."""

    KINDS = [("topup", "Gekocht"), ("usage", "Gebruikt"), ("adjust", "Aangepast door de superadmin"), ("temp", "Tijdelijk tegoed")]
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=8, choices=KINDS)
    amount = models.DecimalField(max_digits=12, decimal_places=4)  # + put in, - used
    balance_after = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    note = models.CharField(max_length=200, blank=True)
    payment_ref = models.CharField(max_length=40, blank=True, db_index=True)
    by = models.CharField(max_length=254, blank=True)  # who did it (superadmin), for an adjustment
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class AiTopup(models.Model):
    """A purchase of credit that is being paid: the credit is added when the payment is paid."""

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="+")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="EUR")
    payment_ref = models.CharField(max_length=40, unique=True)
    session_id = models.CharField(max_length=120, blank=True)  # the Stripe Checkout session of the system Stripe account
    via = models.CharField(max_length=10, default="")  # stripe (the system Stripe account) or the payment engine (sandbox)
    settled = models.BooleanField(default=False)  # on account: the invoice is paid
    settled_at = models.DateTimeField(null=True, blank=True)
    payer_entity = models.PositiveIntegerField(null=True, blank=True)  # the company that pays this purchase (one of the companies of the user); empty = the person pays himself
    payer_name = models.CharField(max_length=160, blank=True)  # its name at the moment of the purchase (for the ledger and the payment page)
    status = models.CharField(max_length=8, default="open")  # open, paid, failed
    created_at = models.DateTimeField(auto_now_add=True)


class AiTenant(models.Model):
    """The own AI credit system of an admin for his users: it works when the admin has his own AI link and his own Stripe link (not marked as superadmin links).
    Then his users use his AI link, pay him through his Stripe link, and the margin is his."""

    enabled = models.BooleanField(default=False)
    credit_required = models.BooleanField(default=True)
    topup_min = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("5"))
    topup_max = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("100"))
    topup_step = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("5"))
    margin_in = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0"))
    margin_out = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0"))
    updated_at = models.DateTimeField(auto_now=True)
