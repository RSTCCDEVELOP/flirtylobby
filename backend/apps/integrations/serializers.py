# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

import re
from decimal import Decimal

from rest_framework import serializers

from . import lock, providers
from .models import Integration

COST_FIELDS = ["cost_enabled", "margin_pct", "monthly_fee_eur", "requests_per_month", "fee_per_request_eur", "cost_in_eur", "cost_out_eur", "cost_in_tokens", "cost_out_tokens", "off_when_empty", "mail_when_off"]  # only a superadmin+ sees and changes these
MASK = "••••"
REMOVE = "__remove__"  # sent by the form to clear a stored secret (an empty field means "unchanged")


def mask(value):
    return MASK + str(value)[-4:] if value else ""


class IntegrationSerializer(serializers.ModelSerializer):
    config = serializers.DictField(child=serializers.CharField(allow_blank=True), required=False)
    provider_label = serializers.SerializerMethodField()

    class Meta:
        model = Integration
        fields = ["id", "name", "slug", "provider", "provider_label", "enabled", "superadmin_only", "in_installation", "always_on", "locked", "lock_password", "allow_system", "allow_admin", "allow_superadmin", "allow_superplus", *COST_FIELDS, "off_reason", "config",
                  "last_test_ok", "last_test_at", "last_test_message"]
        read_only_fields = ["last_test_ok", "last_test_at", "last_test_message", "off_reason"]
        extra_kwargs = {"lock_password": {"write_only": True, "required": False, "allow_blank": True}}

    def validate_superadmin_only(self, value):
        """Only a superadmin may make a link a superadmin link (or take that off)."""
        req = self.context.get("request")
        if req is not None and not req.user.is_staff:
            if self.instance is not None:
                return self.instance.superadmin_only
            return False
        return value

    def _only_staff(self, name, value):
        req = self.context.get("request")
        if req is not None and not req.user.is_staff:
            return getattr(self.instance, name) if self.instance is not None else True
        return value

    def validate_allow_system(self, v):
        return self._only_staff("allow_system", v)

    def validate_allow_admin(self, v):
        return self._only_staff("allow_admin", v)

    def validate_allow_superadmin(self, v):
        return self._only_staff("allow_superadmin", v)

    def validate_allow_superplus(self, v):
        return self._only_staff("allow_superplus", v)

    def _plus_only(self, name, value):
        if not self._is_plus():
            return getattr(self.instance, name) if self.instance is not None else Integration._meta.get_field(name).get_default()
        return value

    def validate_cost_enabled(self, v):
        return self._plus_only("cost_enabled", v)

    def validate_margin_pct(self, v):
        return self._plus_only("margin_pct", v)

    def validate_monthly_fee_eur(self, v):
        return self._plus_only("monthly_fee_eur", v)

    def validate_fee_per_request_eur(self, v):
        return self._plus_only("fee_per_request_eur", v)

    def validate_requests_per_month(self, v):
        return self._plus_only("requests_per_month", v)

    def validate_cost_in_eur(self, v):
        return self._plus_only("cost_in_eur", v)

    def validate_cost_out_eur(self, v):
        return self._plus_only("cost_out_eur", v)

    def validate_cost_in_tokens(self, v):
        return self._plus_only("cost_in_tokens", v)

    def validate_cost_out_tokens(self, v):
        return self._plus_only("cost_out_tokens", v)

    def validate_off_when_empty(self, v):
        return self._plus_only("off_when_empty", v)

    def validate_mail_when_off(self, v):
        return self._plus_only("mail_when_off", v)

    def validate_in_installation(self, value):
        """Only a superadmin may say that a link goes with every installation."""
        req = self.context.get("request")
        if req is not None and not req.user.is_staff:
            return self.instance.in_installation if self.instance is not None else False
        return value

    def validate_always_on(self, value):
        """Only a superadmin+ may say that a link is always on (or take that off): it is what keeps the installation working."""
        req = self.context.get("request")
        if req is not None and not getattr(req.user, "is_superplus", False):
            return self.instance.always_on if self.instance is not None else False
        return value

    def _is_plus(self):
        req = self.context.get("request")
        return req is None or bool(getattr(req.user, "is_superplus", False))

    def validate_locked(self, value):
        """Only a superadmin+ says that a link has to be opened with a password first."""
        if not self._is_plus():
            return self.instance.locked if self.instance is not None else False
        return value

    def validate_lock_password(self, value):
        if value and not self._is_plus():
            raise serializers.ValidationError("Alleen een superadmin+ kan het wachtwoord instellen.")
        if value and len(value) < 8:
            raise serializers.ValidationError("Kies een wachtwoord van minstens 8 tekens.")
        return value

    def _never_zero(self, attrs):
        """A link whose costs are counted never costs 0 per request: when the prices are 0 the least that is taken is filled in (an estimate), and the tokens follow the euros."""
        from . import apicost

        inst = self.instance
        get = lambda k, d=0: attrs.get(k, getattr(inst, k, d) if inst is not None else d)  # noqa: E731
        if not get("cost_enabled", False) or not self._is_plus() or get("provider", getattr(inst, "provider", "")) in apicost.AI_PROVIDERS:
            return
        ein, eout, fee, monthly = (Decimal(str(get(k) or 0)) for k in ("cost_in_eur", "cost_out_eur", "fee_per_request_eur", "monthly_fee_eur"))
        if monthly > 0 and fee == 0:
            fee = apicost.fee_per_request(monthly, apicost.monthly_requests(inst, int(get("requests_per_month") or 0)) ["value"] if inst is not None else apicost.FALLBACK_REQUESTS)
            attrs["fee_per_request_eur"] = fee
        if ein + eout + fee <= 0:
            attrs["cost_in_eur"], ein = apicost.FLOOR_EUR, apicost.FLOOR_EUR
        try:
            if not int(get("cost_in_tokens") or 0) and ein + fee > 0:
                attrs["cost_in_tokens"] = apicost.tokens_for(ein + fee)
            if not int(get("cost_out_tokens") or 0) and eout > 0:
                attrs["cost_out_tokens"] = apicost.tokens_for(eout)
        except ValueError:
            pass

    def validate(self, attrs):
        self._never_zero(attrs)
        inst = self.instance
        locked = attrs.get("locked", inst.locked if inst is not None else False)
        if locked and not attrs.get("lock_password") and not (inst is not None and inst.lock_password):
            raise serializers.ValidationError({"lock_password": "Kies een wachtwoord om de koppeling mee te openen."})
        if inst is not None and inst.enabled and attrs.get("enabled") is False and attrs.get("always_on", inst.always_on):  # (a link that is off already and is saved as off again is no change: no error)
            raise serializers.ValidationError({"enabled": "Deze koppeling staat altijd aan (nodig voor de installatie). Zet eerst Altijd aan uit."})
        return super().validate(attrs)

    def get_provider_label(self, obj):
        return providers.PROVIDERS.get(obj.provider, {}).get("label", obj.provider)

    def validate_slug(self, value):
        if not re.fullmatch(r"[a-z0-9-]+", value):
            raise serializers.ValidationError("Alleen kleine letters, cijfers en streepjes.")
        return value

    def validate_provider(self, value):
        if value not in providers.PROVIDERS:
            raise serializers.ValidationError("Onbekende koppeling.")
        return value

    def to_representation(self, obj):
        data = super().to_representation(obj)
        req = self.context.get("request")
        data["locked"] = bool(obj.locked)
        data["unlocked"] = bool(req is not None and lock.is_open(req.user, obj))
        if obj.locked and not data["unlocked"]:  # a closed card: nothing of the link is shown until it is opened with its password
            return {k: data[k] for k in ("id", "name", "slug", "provider", "provider_label", "enabled", "superadmin_only", "in_installation", "always_on", "locked", "unlocked")} | {
                "config": {}, "last_test_ok": data.get("last_test_ok"), "last_test_at": None, "last_test_message": ""}
        if self._is_plus() and req is not None:
            from . import apicost

            data["usage"] = apicost.usage(obj)
            data["requests_avg"] = apicost.monthly_requests(obj)
            data["margin_default"] = str(apicost.default_margin())
            data["sell"] = apicost.sell_prices(Decimal(obj.cost_in_eur) + Decimal(obj.fee_per_request_eur), obj.cost_out_eur, obj.cost_in_tokens, obj.cost_out_tokens, apicost.effective_margin(obj))
            try:
                data["token_value_eur"] = str(apicost.eur_per_million())
            except Exception:  # noqa: BLE001
                data["token_value_eur"] = "0"
        else:
            for k in COST_FIELDS + ["off_reason"]:
                data.pop(k, None)
        spec = providers.PROVIDERS.get(obj.provider)
        stored = obj.config
        # Secrets never leave the server: only a masked hint
        data["config"] = {
            fl["key"]: mask(stored.get(fl["key"])) if fl["secret"] else stored.get(fl["key"], fl["default"])
            for fl in (spec["fields"] if spec else [])
        }
        return data

    def _merge(self, provider, old, incoming):
        spec = providers.PROVIDERS[provider]
        new = {}
        for fl in spec["fields"]:
            v = incoming.get(fl["key"], old.get(fl["key"], ""))
            if fl["secret"] and v == REMOVE:
                v = ""  # the admin pressed "Verwijderen" on this key
            elif fl["secret"] and (not v or v.startswith(MASK)):
                v = old.get(fl["key"], "")  # untouched secret: keep stored value
            new[fl["key"]] = v
        return new

    def _lock(self, validated, obj=None):
        """The typed password is kept as a hash; a link that is no longer locked loses its password."""
        raw = validated.pop("lock_password", "")
        if raw:
            validated["lock_password"] = lock.hash_password(raw)
        if validated.get("locked") is False:
            validated["lock_password"] = ""

    def create(self, validated):
        config = validated.pop("config", {})
        self._lock(validated)
        obj = Integration(**validated)
        obj.config = self._merge(obj.provider, {}, config)
        obj.save()
        self._always_on(obj)
        return obj

    def update(self, instance, validated):
        config = validated.pop("config", None)
        self._lock(validated, instance)
        for k, v in validated.items():
            setattr(instance, k, v)
        if validated.get("enabled") and not Integration.objects.get(pk=instance.pk).enabled:  # switched on again (by a person): the mail about the credit may be sent again, the reason is gone
            instance.credit_mailed, instance.off_reason = False, ""
        if config is not None:
            merged = self._merge(instance.provider, instance.config, config)
            if instance.provider == "s3" and (merged.get("encryption_key") or "") != (instance.config.get("encryption_key") or ""):
                from apps.medialib import filecrypt

                filecrypt.rewrap_all(merged.get("encryption_key") or "")  # encrypted files stay readable after the change
            instance.config = merged
            instance.last_test_ok = None  # settings changed: needs a new test
            instance.last_test_message = ""
        instance.save()
        if config is not None:  # the settings (the key) were saved: an always-on link with its key is on now
            self._always_on(instance)
        return instance

    def _always_on(self, obj):
        """An "Altijd aan" link that has its key is on (it is needed to finish the installation): also right after it was made or changed, not only at the next start."""
        from . import activation

        if obj.always_on and not obj.enabled and activation._has_key(obj):
            obj.enabled = True
            obj.save(update_fields=["enabled"])
