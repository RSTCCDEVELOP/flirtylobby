# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""E-mail delivery through the active integration (Postmark or SMTP) using the addresses of the communication page."""
import json
import logging
import smtplib
import urllib.error
import urllib.request
from email.message import EmailMessage

from django.conf import settings as dj_settings

from apps.core import modules
from apps.integrations.models import Integration

logger = logging.getLogger(__name__)


class DeliveryError(Exception):
    def __init__(self, message, error_code=None):
        super().__init__(message)
        self.error_code = error_code  # the error code of the provider (Postmark: 406 = the recipient is inactive)


POSTMARK_INACTIVE = 406  # Postmark: the address is on the suppression list (hard bounce, spam complaint or manual)


def postmark_reactivate(token, addresses, stream="outbound"):
    """Take addresses off the Postmark suppression list of this stream, so e-mail to them goes out again (a new login must get its code).
    Postmark allows it for a hard bounce and a manual suppression, not for a spam complaint. -> the addresses that were reactivated."""
    req = urllib.request.Request(f"https://api.postmarkapp.com/message-streams/{stream}/suppressions/delete", method="POST",
                                 data=json.dumps({"Suppressions": [{"EmailAddress": a} for a in addresses]}).encode(),
                                 headers={"Content-Type": "application/json", "Accept": "application/json", "X-Postmark-Server-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            rows = json.loads(r.read(20000).decode("utf-8", "ignore") or "{}").get("Suppressions") or []
    except Exception as e:  # noqa: BLE001
        logger.warning("Postmark: reactivating %s failed: %s", addresses, e)
        return []
    done = [str(x.get("EmailAddress") or "") for x in rows if str(x.get("Status") or "").lower() == "deleted"]
    for x in rows:
        if str(x.get("Status") or "").lower() != "deleted":
            logger.warning("Postmark: %s not reactivated: %s", x.get("EmailAddress"), x.get("Message"))
    return done


def post_json(url, headers, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json", **headers})
    try:
        from apps.integrations import apicost

        apicost.track("postmark" if "postmarkapp.com" in url else "bird" if "bird.com" in url else "", "POST")
        with urllib.request.urlopen(req, timeout=10):
            return
    except urllib.error.HTTPError as e:
        try:  # the provider says why (Postmark: {"ErrorCode": 400, "Message": "Sender signature not found ..."})
            data = json.loads(e.read(3000).decode("utf-8", "ignore"))
            why, code = str(data.get("Message") or "")[:200], data.get("ErrorCode")
        except Exception:  # noqa: BLE001
            why, code = "", None
        raise DeliveryError(f"Verzenden mislukt (HTTP {e.code}){': ' + why if why else ''}.", code)
    except Exception as e:
        raise DeliveryError(f"Verzenden mislukt: {e}")


def email_integration(slug=None):
    """The mail link to send through: the one with this slug (when it is on and a mail provider), else the first mail link that is on."""
    if not modules.enabled("integrations"):
        return None
    if slug:
        obj = Integration.objects.filter(enabled=True, provider__in=("postmark", "smtp"), slug=slug).first()
        if obj:
            return obj
    for p in ("postmark", "smtp"):
        obj = Integration.objects.filter(enabled=True, provider=p).first()
        if obj:
            return obj
    return None


def send_email(to, subject, body, purpose=None, from_addr=None, base_url=None, api_base=None, code=None, attachments=None, integration=None, reply_to=None, force_real=False, headers=None, html=None):
    """Send an e-mail (plain text or HTML, see Communicatie -> E-mailopmaak). Sender and reply-to come from the communication page (fallback: the integration's own sender).
    force_real=True: the e-mail is really sent, also in the sandbox and on a development computer (the onboarding as a reseller: the code and the password must arrive); when no e-mail is linked it is an error, never a silent "logged"."""
    from apps.sandbox import service as sandbox

    from .service import sender

    if sandbox.active("email") and not force_real:  # sandbox: capture instead of sending
        sandbox.capture("email", to, subject, body + (f"\n\n[bijlage: {', '.join(a[0] for a in attachments)}]" if attachments else ""), sender=from_addr or sender("email_from", purpose) or "")
        return "sandbox"
    obj = email_integration(integration)
    if not obj:
        if dj_settings.DEBUG and not force_real:
            logger.warning("E-mail to %s (DEBUG, not sent): %s", to, subject)
            return "logged"
        raise DeliveryError("E-mail is niet gekoppeld.")
    from . import layout

    text, html_body, inline = layout.build_full(subject, body, base_url, api_base, code=code)
    if html is not None:  # a message that brings its own html (a newsletter): the text part is the body as it is, nothing of the system layout is added
        text, html_body, inline = body, html, []
    c = obj.config
    frm = from_addr or sender("email_from", purpose) or c.get("from_email")
    if not frm:
        raise DeliveryError("Geen afzender ingesteld: voeg er een toe bij Admin → Communicatie.")
    reply = reply_to or sender("email_reply", purpose)
    if obj.provider == "postmark":
        payload = {"From": frm, "To": to, "Subject": subject, "TextBody": text, "MessageStream": "outbound"}
        if html_body:
            payload["HtmlBody"] = html_body
            if inline:  # the logo travels inside the message
                import base64

                payload["Attachments"] = [{"Name": f"{cid}.{mime.split('/')[-1]}", "Content": base64.b64encode(data).decode(), "ContentType": mime, "ContentID": f"cid:{cid}"} for cid, data, mime in inline]
        if reply:
            payload["ReplyTo"] = reply
        if headers:
            payload["Headers"] = [{"Name": k, "Value": str(v)} for k, v in headers.items()]
        if attachments:
            import base64 as _b64

            payload["Attachments"] = payload.get("Attachments", []) + [{"Name": n, "Content": _b64.b64encode(d).decode(), "ContentType": m} for n, d, m in attachments]
        try:
            return post_json("https://api.postmarkapp.com/email", {"X-Postmark-Server-Token": c["server_token"]}, payload)
        except DeliveryError as e:
            if e.error_code != POSTMARK_INACTIVE:
                raise
            # the address is inactive at Postmark (an old bounce): take it off the suppression list and send once more
            addrs = [a.strip() for a in str(to).split(",") if "@" in a]
            if not postmark_reactivate(c["server_token"], addrs, payload["MessageStream"]):
                raise DeliveryError(f"Het e-mailadres {to} is bij Postmark geblokkeerd (eerder een bounce of een spammelding) en kon niet automatisch worden vrijgegeven. "
                                    "Geef het vrij in Postmark (Suppressions) of gebruik een ander e-mailadres.", e.error_code)
            logger.info("Postmark: %s reactivated, sending again", addrs)
            return post_json("https://api.postmarkapp.com/email", {"X-Postmark-Server-Token": c["server_token"]}, payload)
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = frm, to, subject
    if reply:
        msg["Reply-To"] = reply
    for hk, hv in (headers or {}).items():
        msg[hk] = str(hv)
    msg.set_content(text)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
        for cid, data, mime in inline:  # the logo travels inside the message
            msg.get_payload()[-1].add_related(data, *mime.split("/"), cid=f"<{cid}>")
    for n, d, m in attachments or []:
        msg.add_attachment(d, maintype=m.split("/")[0], subtype=m.split("/")[1], filename=n)
    try:
        security = c.get("security", "starttls")
        port = int(c.get("port") or (465 if security == "ssl" else 587))
        smtp = smtplib.SMTP_SSL(c["host"], port, timeout=10) if security == "ssl" else smtplib.SMTP(c["host"], port, timeout=10)
        with smtp:
            if security == "starttls":
                smtp.starttls()
            if c.get("username"):
                smtp.login(c["username"], c.get("password", ""))
            smtp.send_message(msg)
    except Exception as e:
        raise DeliveryError(f"Verzenden mislukt: {e}")


def _counted(fn):
    """Every e-mail that goes out (or fails) is counted in Statistieken."""
    import functools

    @functools.wraps(fn)
    def run(*a, **k):
        from apps.plugins.facade import stats

        try:
            r = fn(*a, **k)
        except DeliveryError:
            stats.record("communication", "email_failed", k.get("purpose") or "")
            raise
        stats.record("communication", "email_sent", k.get("purpose") or "overig")
        return r
    return run


send_email = _counted(send_email)
