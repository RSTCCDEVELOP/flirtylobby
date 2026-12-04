# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""
Catalog of external systems that can be linked, with the settings each needs and a connection test.
To support a new system: add an entry to PROVIDERS and a test function.
"""
import ipaddress
import smtplib
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 10


def _http_get(url, headers):
    req = urllib.request.Request(url, headers={"User-Agent": "portal-connection-test", **headers})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            return True, f"Verbinding gelukt (HTTP {res.status})."
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return False, f"Toegang geweigerd (HTTP {e.code}): controleer de sleutel."
        if e.code == 400:
            return False, "Ongeldige aanvraag (HTTP 400): de sleutel lijkt onjuist."
        if e.code == 404:
            return False, "Niet gevonden (HTTP 404): controleer ID of URL."
        return False, f"Onverwacht antwoord (HTTP {e.code})."
    except Exception as e:
        return False, f"Geen verbinding: {e}"


def test_pexels(c):
    return _http_get("https://api.pexels.com/v1/search?query=nature&per_page=1", {"Authorization": c["api_key"]})


def postiz_base(c):
    """The public API of Postiz: the cloud (api.postiz.com) or a self-hosted server (its root address + /api/public/v1)."""
    root = str(c.get("base_url") or "").strip().rstrip("/")
    if not root:
        return "https://api.postiz.com/public/v1"
    return root if "/public/v1" in root else root + "/api/public/v1"


def test_postiz(c):
    """Postiz (social media planning): list the connected channels with the key as it is (no Bearer)."""
    root = str(c.get("base_url") or "").strip()
    if root and not root.startswith(("https://", "http://")):
        return False, "Het adres van de Postiz-server begint met https://"
    return _http_get(postiz_base(c) + "/integrations", {"Authorization": str(c.get("api_key") or "").strip()})


def test_unsplash(c):
    return _http_get("https://api.unsplash.com/search/photos?query=nature&per_page=1", {"Authorization": "Client-ID " + str(c["api_key"])})


def _mailchimp_host(key):
    """https://<dc>.api.mailchimp.com for a key like abc123-us21 (the datacentre is the part after the dash)."""
    dc = str(key or "").rsplit("-", 1)[-1]
    return f"https://{dc}.api.mailchimp.com" if dc.isalnum() and 2 <= len(dc) <= 6 and "-" in str(key) else ""


def test_mailchimp(c):
    import base64

    host = _mailchimp_host(c.get("api_key"))
    if not host:
        return False, "De API-sleutel van Mailchimp eindigt op een streepje en een datacentrum (bijvoorbeeld -us21)."
    auth = base64.b64encode(f"easy2edit:{c['api_key']}".encode()).decode()
    path = f"/3.0/lists/{urllib.parse.quote(str(c['list_id']))}" if c.get("list_id") else "/3.0/ping"
    return _http_get(host + path, {"Authorization": "Basic " + auth})


def test_brevo(c):
    return _http_get("https://api.brevo.com/v3/account", {"api-key": str(c.get("api_key") or "")})


def test_mailerlite(c):
    return _http_get("https://connect.mailerlite.com/api/subscribers?limit=1", {"Authorization": f"Bearer {c.get('api_key')}", "Accept": "application/json"})


def test_anthropic(c):
    if not c.get("api_key"):
        return False, "API-sleutel ontbreekt."
    return _http_get("https://api.anthropic.com/v1/models", {"x-api-key": c["api_key"], "anthropic-version": "2023-06-01"})


def test_openai(c):
    if not c.get("api_key"):
        return False, "API-sleutel ontbreekt."
    return _http_get("https://api.openai.com/v1/models", {"Authorization": f"Bearer {c['api_key']}"})


def test_ecologi(c):
    """Ecologi (planting trees): a test order of one tree with the key; nothing is bought."""
    key = (c.get("api_key") or "").strip()
    if not key:
        return False, "API-sleutel ontbreekt."
    from apps.ecologi import service

    return service.check_key(key)


def test_stripe(c):
    """A full key can read the balance. A restricted key (rk_…) only has the rights its owner ticked, so we try the endpoints a shop or
    donations need (payments, checkout) and say which right is missing when none works."""
    from .stripe_mode import TEST_PREFIX, effective, sandbox_on

    sandbox = sandbox_on(c)
    key = (effective(c).get("secret_key") or "").strip()
    if not key:
        return False, "Test secret key ontbreekt (sandbox-modus staat aan)." if sandbox else "Secret key ontbreekt."
    if sandbox and not key.startswith(TEST_PREFIX):
        return False, "In de sandbox-modus is een testsleutel nodig (sk_test_… of rk_test_…)."
    if key.startswith("pk_"):
        return False, "Dit is een publiceerbare sleutel (pk_…). Gebruik de geheime sleutel (sk_…) of een beperkte sleutel (rk_…)."
    head = {"Authorization": f"Bearer {key}"}
    denied = ""
    for path, what in (("balance", ""), ("payment_intents?limit=1", "beperkte sleutel: betalingen mogen gelezen worden"), ("checkout/sessions?limit=1", "beperkte sleutel: Checkout mag gelezen worden")):
        ok, msg = _http_get(f"https://api.stripe.com/v1/{path}", head)
        if ok:
            return True, f"Verbinding gelukt{f' ({what})' if what else ''}."
        if "HTTP 403" in msg:
            denied = "Deze sleutel mag niets lezen van saldo, betalingen of Checkout. Zet in Stripe (Ontwikkelaars → API-sleutels → beperkte sleutel) minstens 'PaymentIntents' of 'Checkout Sessions' op lezen/schrijven."
            continue
        return False, msg
    return False, denied or "Toegang geweigerd: controleer de sleutel."


def test_elevenlabs(c):
    key = (c.get("api_key") or "").strip()
    if not key:
        return False, "API-sleutel ontbreekt."
    ok, msg = _http_get("https://api.elevenlabs.io/v1/models", {"xi-api-key": key})
    if ok or "HTTP 401" in msg or "HTTP 403" not in msg:
        return ok, msg
    # a key limited to some rights may not read the models list: the user endpoint tells whether the key itself is valid
    return _http_get("https://api.elevenlabs.io/v1/user/subscription", {"xi-api-key": key})


def test_gemini(c):
    if not c.get("api_key"):
        return False, "API-sleutel ontbreekt."
    return _http_get("https://generativelanguage.googleapis.com/v1beta/models", {"x-goog-api-key": c["api_key"]})


def test_mollie(c):
    if not c.get("api_key"):
        return False, "API-sleutel ontbreekt."
    return _http_get("https://api.mollie.com/v2/methods", {"Authorization": f"Bearer {c['api_key']}"})


def test_postmark(c):
    if not c.get("server_token"):
        return False, "Server-token ontbreekt."
    return _http_get("https://api.postmarkapp.com/server", {"X-Postmark-Server-Token": c["server_token"], "Accept": "application/json"})


def test_bird(c):
    if not c.get("access_key") or not c.get("workspace_id"):
        return False, "Access key en workspace-ID zijn verplicht."
    ws = urllib.parse.quote(c["workspace_id"].strip(), safe="")
    return _http_get(f"https://api.bird.com/workspaces/{ws}/channels", {"Authorization": f"AccessKey {c['access_key']}"})


def test_spryng(c):
    from . import spryng

    return spryng.test(c)


def test_seven(c):
    from . import seven

    return seven.test(c)


def test_s3(c):
    import boto3
    from botocore.config import Config
    from botocore.exceptions import ClientError

    if not all(c.get(k) for k in ("bucket", "access_key", "secret_key")):
        return False, "Bucket, access key en secret key zijn verplicht."
    endpoint = (c.get("endpoint") or "").strip() or None
    if endpoint:
        parsed = urllib.parse.urlparse(endpoint)
        host = parsed.hostname
        if parsed.scheme not in ("http", "https") or not host or "." not in host:
            return False, "Het endpoint moet een volledig adres zijn, bv. https://ams3.digitaloceanspaces.com (niet de naam van de bucket)."
        if not _is_public_host(host):
            return False, "Alleen publieke endpoints zijn toegestaan."
    try:
        client = boto3.client(
            "s3", endpoint_url=endpoint, region_name=c.get("region") or "us-east-1",
            aws_access_key_id=c["access_key"], aws_secret_access_key=c["secret_key"],
            config=Config(connect_timeout=TIMEOUT, read_timeout=TIMEOUT, retries={"max_attempts": 1}),
        )
        client.head_bucket(Bucket=c["bucket"])
        return True, "Bucket bereikbaar."
    except ClientError as e:
        code = str(e.response.get("Error", {}).get("Code", ""))
        if code in ("404", "NoSuchBucket"):
            return False, "Bucket niet gevonden: controleer naam en regio."
        if code in ("403", "AccessDenied", "SignatureDoesNotMatch", "InvalidAccessKeyId"):
            return False, "Toegang geweigerd: controleer de sleutels en rechten."
        if code == "400":
            return False, "Ongeldige aanvraag: controleer regio en endpoint."
        return False, f"S3-fout: {code or e}"
    except Exception as e:
        return False, f"Geen verbinding: {e}"


def test_smtp(c):
    host, security = c.get("host"), c.get("security", "starttls")
    if not host:
        return False, "Server ontbreekt."
    try:
        port = int(c.get("port") or (465 if security == "ssl" else 587))
        smtp = smtplib.SMTP_SSL(host, port, timeout=TIMEOUT) if security == "ssl" else smtplib.SMTP(host, port, timeout=TIMEOUT)
        with smtp:
            if security == "starttls":
                smtp.starttls(context=ssl.create_default_context())
            if c.get("username"):
                smtp.login(c["username"], c.get("password", ""))
            else:
                smtp.noop()
        return True, "Verbinding en inloggen gelukt."
    except smtplib.SMTPAuthenticationError:
        return False, "Inloggen geweigerd: controleer gebruikersnaam en wachtwoord."
    except Exception as e:
        return False, f"Geen verbinding: {e}"


def _is_public_host(host):
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        return True
    except Exception:
        return False


def test_custom(c):
    base = (c.get("base_url") or "").strip()
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False, "Ongeldige URL (gebruik https://...)."
    if not _is_public_host(parsed.hostname):
        return False, "Alleen publieke adressen zijn toegestaan."
    headers = {}
    if c.get("api_key"):
        headers[c.get("header_name") or "Authorization"] = c["api_key"]
    return _http_get(base.rstrip("/") + "/" + (c.get("test_path") or "").lstrip("/"), headers)


def test_google_login(c):
    cid = (c.get("client_id") or "").strip()
    if not cid.endswith(".apps.googleusercontent.com"):
        return False, "Dit lijkt geen Google Client-ID (het eindigt op .apps.googleusercontent.com)."
    return True, "Client-ID ziet er goed uit. Zet bij Google Cloud je websiteadres bij 'Geautoriseerde JavaScript-bronnen'."


def test_kvk(c):
    """KVK Handelsregister: one search (free of charge) with the key in the chosen environment."""
    from . import kvk

    env = "test" if (c.get("omgeving") or "production") == "test" else "production"
    key = (c.get("api_key") or "").strip() or (kvk.TEST_KEY if env == "test" else "")
    if not key:
        return False, "API-sleutel ontbreekt."
    try:
        kvk._get("/v2/zoeken", {"naam": "test", "resultatenPerPagina": "1"}, {"api_key": key, "omgeving": env})
    except LookupError:
        pass  # nothing found is an answer too: the key works
    except ValueError as e:
        return False, str(e)
    return True, "Verbinding met de KVK gelukt" + (" (testomgeving)." if env == "test" else ".")


def test_apple_login(c):
    cid = (c.get("client_id") or "").strip()
    if not cid or " " in cid or "." not in cid:
        return False, "Vul de Services-ID in (bijvoorbeeld com.jouwbedrijf.web)."
    return True, "Services-ID ingevuld. Zet bij Apple de domeinnaam en de terugkeer-URL van je website bij deze Services-ID."


def f(key, label, kind="text", secret=False, default="", options=None, required=True, hint="", when=None):
    """when=(field, value): the field is only shown when that other field has that value (for example the test keys only in the sandbox mode). hint: a short explanation (a switch)."""
    return {"key": key, "label": label, "type": kind, "secret": secret, "default": default,
            "options": options, "required": required, **({"hint": hint} if hint else {}), **({"when": {"key": when[0], "value": when[1]}} if when else {})}


def model_field(default, options):
    """A model choice: pick from the list (or fetch the live list from the provider), or type any model ID."""
    return f("model", "Model", kind="model", default=default, required=False, options=[{"value": v, "label": l} for v, l in options])


PROVIDERS = {
    "anthropic": {"label": "Claude (Anthropic)", "test": test_anthropic, "fields": [f("api_key", "API-sleutel", secret=True), model_field("claude-sonnet-5-5", [
        ("claude-fable-5-2", "Claude Fable 5.2"), ("claude-fable-5-1", "Claude Fable 5.1"), ("claude-opus-5-5", "Claude Opus 5.5"), ("claude-sonnet-5-5", "Claude Sonnet 5.5"), ("claude-haiku-5-5", "Claude Haiku 5.5")])]},
    "gemini": {"label": "Gemini (Google)", "test": test_gemini, "fields": [f("api_key", "API-sleutel", secret=True), model_field("gemini-2.5-flash", [
        ("gemini-2.5-pro", "Gemini 2.5 Pro"), ("gemini-2.5-flash", "Gemini 2.5 Flash"), ("gemini-2.5-flash-lite", "Gemini 2.5 Flash-Lite")])]},
    "openai": {"label": "OpenAI", "test": test_openai, "fields": [f("api_key", "API-sleutel", secret=True), model_field("gpt-4o", [
        ("gpt-4o", "GPT-4o"), ("gpt-4o-mini", "GPT-4o mini"), ("o3", "o3"), ("o4-mini", "o4-mini")])]},
    "elevenlabs": {"label": "ElevenLabs (stem en audio)", "test": test_elevenlabs, "fields": [f("api_key", "API-sleutel", secret=True), model_field("eleven_multilingual_v2", [
        ("eleven_multilingual_v2", "Multilingual v2"), ("eleven_flash_v2_5", "Flash v2.5 (snel)"), ("eleven_turbo_v2_5", "Turbo v2.5"), ("eleven_v3", "Eleven v3")]),
        f("voice_id", "Standaardstem (voice-ID, optioneel)", required=False)]},
    "s3": {"label": "S3-opslag", "test": test_s3, "fields": [
        f("bucket", "Bucket"), f("region", "Regio", default="eu-west-1"),
        f("endpoint", "Endpoint (alleen voor S3-compatibel, bv. Hetzner/Scaleway)", required=False),
        f("access_key", "Access key"), f("secret_key", "Secret key", secret=True),
        f("public_url", "Publieke URL (bucket-URL of CDN, optioneel)", required=False),
        f("prefix", "Map in de bucket (optioneel, bv. site)", required=False),
        f("encryption_key", "Hoofdsleutel", secret=True, required=False)]},
    "mailchimp": {"label": "Mailchimp (nieuwsbrief)", "test": test_mailchimp, "fields": [f("api_key", "API-sleutel (Mailchimp → Account → Extras → API keys, eindigt op bijvoorbeeld -us21)", secret=True), f("list_id", "Audience-ID (Mailchimp → Audience → Settings)", required=False)]},
    "brevo": {"label": "Brevo (nieuwsbrief)", "test": test_brevo, "fields": [f("api_key", "API-sleutel (Brevo → SMTP en API → API keys)", secret=True), f("list_id", "Lijst-ID (nummer van de lijst in Brevo)", required=False)]},
    "mailerlite": {"label": "MailerLite (nieuwsbrief)", "test": test_mailerlite, "fields": [f("api_key", "API-sleutel (MailerLite → Integrations → API)", secret=True), f("list_id", "Groep-ID (optioneel)", required=False)]},
    "pexels": {"label": "Pexels (gratis foto's en video's)", "test": test_pexels, "fields": [f("api_key", "API-sleutel (gratis aan te vragen op pexels.com/api)", secret=True)]},
    "postiz": {"label": "Postiz (social media plannen en publiceren)", "test": test_postiz, "fields": [
        f("api_key", "API-sleutel (Postiz → Settings → Developers → Public API)", secret=True),
        f("base_url", "Adres van je eigen Postiz-server (leeg = postiz.com)", required=False)]},
    "unsplash": {"label": "Unsplash (gratis foto's, geen video's)", "test": test_unsplash, "fields": [f("api_key", "Access Key (gratis aan te vragen op unsplash.com/developers)", secret=True)]},
    "ecologi": {"label": "Ecologi (bomen planten)", "test": test_ecologi, "fields": [
        f("api_key", "API-sleutel (Ecologi → Integrations → API keys)", secret=True),
        f("username", "Ecologi-gebruikersnaam (voor de openbare cijfers van je bomen, optioneel)", required=False)]},
    "kvk": {"label": "KVK Handelsregister (Nederlandse bedrijven zoeken)", "test": test_kvk, "fields": [
        f("api_key", "API-sleutel (KVK Developer Portal, developers.kvk.nl; leeg bij de testomgeving)", secret=True, required=False),
        f("omgeving", "Omgeving", kind="select", default="production",
          options=[{"value": "production", "label": "Productie (echte bedrijven, het zoeken is gratis, een bedrijfsprofiel kost enkele centen)"}, {"value": "test", "label": "Test (verzonnen bedrijven, gratis)"}], required=False)]},
    "stripe": {"label": "Stripe", "test": test_stripe, "fields": [
        f("sandbox", "Sandbox-modus (testomgeving van Stripe)", kind="switch", default="no", required=False,
          hint="Aan: alles wat deze koppeling gebruikt (licentie, AI-tegoed, webshop, donaties) gaat via de testomgeving van Stripe met de testsleutels hieronder. Echte Stripe-schermen en webhooks, geen echt geld. Uit: de live sleutels."),
        f("secret_key", "Secret key", secret=True, required=False, when=("sandbox", "no")),
        f("webhook_secret", "Webhook-geheim (whsec_…; komt vanzelf met Webhook instellen)", secret=True, required=False, when=("sandbox", "no")),
        f("test_secret_key", "Test secret key (sk_test_… of rk_test_…)", secret=True, required=False, when=("sandbox", "yes")),
        f("test_webhook_secret", "Test webhook-geheim (whsec_…; komt vanzelf met Webhook instellen in de sandbox-modus)", secret=True, required=False, when=("sandbox", "yes")),
        f("payment_methods", "Betaalmethoden in Stripe Checkout (niets kiezen = de instellingen van je Stripe-dashboard)", kind="multi", required=False,
          options=[{"value": "card", "label": "Creditcard"}, {"value": "ideal", "label": "iDEAL"}, {"value": "sepa_debit", "label": "SEPA-incasso"}, {"value": "bancontact", "label": "Bancontact"}]),
        f("descriptor", "Omschrijving op het bankafschrift (max. 22 tekens)", default="", required=False)]},
    "mollie": {"label": "Mollie", "test": test_mollie, "fields": [f("api_key", "API-sleutel (live_ of test_)", secret=True)]},
    "postmark": {"label": "Postmark", "test": test_postmark, "fields": [f("server_token", "Server-token", secret=True), f("from_email", "Afzender (e-mailadres, gevalideerd bij Postmark)", required=False)]},
    "bird": {"label": "Bird", "test": test_bird, "fields": [f("workspace_id", "Workspace-ID"), f("access_key", "Access key", secret=True), f("sms_channel_id", "SMS-kanaal-ID (voor het versturen van codes)", required=False)]},
    "spryng": {"label": "Spryng (sms)", "test": test_spryng, "fields": [
        f("api_key", "API-sleutel (Spryng, Developer Tools → API Keys)", secret=True),
        f("account_reference", "Account-nummer (accountReference, Spryng → Mijn account)"),
        f("originator", "Afzender (max. 11 letters of cijfers; leeg = de afzender van je Spryng-account)", default="", required=False),
        f("usage", "Gebruik van deze koppeling", kind="select", default="verification",
          options=[{"value": "verification", "label": "Alleen voor verificatiecodes (inloggen, aanmelden, akkoord, wachtwoord vergeten)"}, {"value": "messages", "label": "Voor verificatiecodes én berichten (meldingen, herinneringen)"}], required=False)]},
    "seven": {"label": "seven.io (sms)", "test": test_seven, "fields": [
        f("api_key", "API-sleutel (seven.io, Instellingen → API)", secret=True),
        f("originator", "Afzender (max. 11 letters of cijfers, of max. 16 cijfers; leeg = de standaardafzender van je account)", default="", required=False),
        f("usage", "Gebruik van deze koppeling", kind="select", default="verification",
          options=[{"value": "verification", "label": "Alleen voor verificatiecodes (inloggen, aanmelden, akkoord, wachtwoord vergeten)"}, {"value": "messages", "label": "Voor verificatiecodes én berichten (meldingen, herinneringen)"}], required=False)]},
    "smtp": {"label": "E-mail (SMTP)", "test": test_smtp, "fields": [
        f("host", "Server"), f("port", "Poort", default="587"),
        f("security", "Beveiliging", kind="select", default="starttls",
          options=[{"value": "starttls", "label": "STARTTLS"}, {"value": "ssl", "label": "SSL/TLS"}, {"value": "none", "label": "Geen"}]),
        f("username", "Gebruikersnaam", required=False), f("password", "Wachtwoord", secret=True, required=False),
        f("from_email", "Afzender (e-mailadres)", required=False)]},
    "google_login": {"label": "Inloggen met Google", "test": test_google_login, "fields": [f("client_id", "Client-ID (Google Cloud, type Webapplicatie)")]},
    "apple_login": {"label": "Inloggen met Apple", "test": test_apple_login, "fields": [f("client_id", "Services-ID (Apple Developer, Identifiers)")]},
    "custom": {"label": "Eigen API", "test": test_custom, "fields": [
        f("base_url", "Basis-URL"), f("test_path", "Testpad (optioneel)", required=False),
        f("header_name", "Headernaam", default="Authorization", required=False), f("api_key", "Sleutel/token", secret=True, required=False)]},
}


KEY_URLS = {  # where a key is asked for, changed or bought (opens in another tab); a system without a page of its own has none
    "anthropic": "https://console.anthropic.com/settings/keys", "gemini": "https://aistudio.google.com/apikey", "openai": "https://platform.openai.com/api-keys", "elevenlabs": "https://elevenlabs.io/app/settings/api-keys",
    "s3": "https://console.aws.amazon.com/iam/home#/security_credentials", "mailchimp": "https://admin.mailchimp.com/account/api/", "brevo": "https://app.brevo.com/settings/keys/api", "mailerlite": "https://dashboard.mailerlite.com/integrations/api",
    "pexels": "https://www.pexels.com/api/new/", "unsplash": "https://unsplash.com/oauth/applications", "ecologi": "https://ecologi.com/", "postiz": "https://platform.postiz.com/settings", "kvk": "https://developers.kvk.nl/", "stripe": "https://dashboard.stripe.com/apikeys",
    "mollie": "https://my.mollie.com/dashboard/developers/api-keys", "postmark": "https://account.postmarkapp.com/servers", "bird": "https://app.bird.com/", "spryng": "https://portal.spryngsms.com/", "seven": "https://app.seven.io/settings/api",
    "google_login": "https://console.cloud.google.com/apis/credentials", "apple_login": "https://developer.apple.com/account/resources/identifiers/list/serviceId",
}


def catalog():
    return [{"provider": k, "label": v["label"], "fields": v["fields"], "key_url": KEY_URLS.get(k, "")} for k, v in PROVIDERS.items()]


# ── live model lists (the "Modellen ophalen" button) ─────────────────────────
def _get_json(url, headers):
    import json

    req = urllib.request.Request(url, headers={"User-Agent": "portal-connection-test", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
        return json.loads(res.read())


def list_models(provider, c):
    """[{value, label}] of the models this key may use. Raises ValueError with a readable message."""
    key = (c.get("api_key") or "").strip()
    if not key:
        raise ValueError("Vul eerst de API-sleutel in (of sla de koppeling op).")
    try:
        if provider == "anthropic":
            d = _get_json("https://api.anthropic.com/v1/models?limit=100", {"x-api-key": key, "anthropic-version": "2023-06-01"})
            return [{"value": m["id"], "label": m.get("display_name") or m["id"]} for m in d.get("data", [])]
        if provider == "openai":
            d = _get_json("https://api.openai.com/v1/models", {"Authorization": f"Bearer {key}"})
            skip = ("embedding", "whisper", "tts", "dall-e", "moderation", "image", "audio", "realtime", "transcribe", "davinci", "babbage")
            return [{"value": m["id"], "label": m["id"]} for m in sorted(d.get("data", []), key=lambda x: x["id"]) if not any(s in m["id"] for s in skip)]
        if provider == "gemini":
            d = _get_json(f"https://generativelanguage.googleapis.com/v1beta/models?pageSize=100&key={urllib.parse.quote(key)}", {})
            return [{"value": m["name"].split("/", 1)[-1], "label": m.get("displayName") or m["name"]} for m in d.get("models", [])
                    if "generateContent" in m.get("supportedGenerationMethods", [])]
        if provider == "elevenlabs":
            d = _get_json("https://api.elevenlabs.io/v1/models", {"xi-api-key": key})
            return [{"value": m["model_id"], "label": m.get("name") or m["model_id"]} for m in d]
    except urllib.error.HTTPError as e:
        raise ValueError("Toegang geweigerd: controleer de API-sleutel." if e.code in (401, 403) else f"Het ophalen mislukte (HTTP {e.code}).")
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Geen verbinding: {e}")
    raise ValueError("Deze koppeling heeft geen lijst met modellen.")
