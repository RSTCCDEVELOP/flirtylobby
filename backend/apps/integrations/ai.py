# Copyright & Ownership Notice
# easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
# owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
# reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
# is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
# website https://rstcc.net

"""One place to call Claude through the Anthropic link (Admin -> API keys): used by the donation texts and the fake-users tool."""
import json
import time
import urllib.error
import urllib.request

from . import aiusage
from .models import Integration


def link():
    try:  # someone who works in the own system of an admin uses the own AI link of that admin
        user = aiusage.current_user()
        if aiusage.uses_tenant(user):
            own, _ = aiusage.tenant_links()
            if own:
                return own
    except Exception:  # noqa: BLE001
        pass
    obj = Integration.objects.filter(provider="anthropic", enabled=True).order_by("-superadmin_only", "id").first()  # AI always runs on an easy2edit link of the superadmin when there is one
    return obj if obj and obj.config.get("api_key") else None


import threading as _threading
from contextlib import contextmanager

_designer = _threading.local()


@contextmanager
def designer(purpose="design"):
    """Everything that the designer asks Claude inside this block goes to the designer service on the easy2edit server when this website uses it (plugin designer-service, a client): the AI key stays on
    the server, the website only sends the request. Without that plugin (or on the server itself) it runs here as before."""
    old = getattr(_designer, "purpose", "")
    _designer.purpose = purpose
    try:
        yield
    finally:
        _designer.purpose = old


def remote():
    """The designer service of a client website (an object with ask(system, prompt, ...)) when it must be used for this call, else None."""
    if not getattr(_designer, "purpose", ""):
        return None
    try:
        from apps.plugins import facade

        p = facade.provider("designer_service")
        return p if p is not None and p.use_remote() else None
    except Exception:  # noqa: BLE001 - never break the AI call
        return None


def available():
    """True when Claude is linked and switched on."""
    return link() is not None


def body_model(body):
    try:
        return json.loads(body).get("model", "")
    except Exception:  # noqa: BLE001
        return ""


def claude(system, prompt, max_tokens=2500, timeout=90, web=False, images=None):
    """The text Claude answers. images = [(media_type, base64 data)] are sent along with the prompt. Raises ValueError with a readable message."""
    rem = remote()
    if rem:
        return rem.ask(system, prompt, max_tokens=max_tokens, timeout=timeout, images=images, purpose=_designer.purpose)
    obj = link()
    if not obj:
        raise ValueError("Koppel Claude eerst bij Admin → API keys (Anthropic) en zet de koppeling aan.")
    aiusage.gate(obj.config.get("model") or "claude-sonnet-5-5", (system, prompt), max_tokens, len(images or []))  # is there enough credit for this call? (when credit is required); if not, nothing is sent
    content = ([{"type": "image", "source": {"type": "base64", "media_type": mt, "data": data}} for mt, data in images] + [{"type": "text", "text": prompt}]) if images else prompt
    payload = {"model": obj.config.get("model") or "claude-sonnet-5-5", "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": content}]}
    if web:  # Claude searches the internet itself (the web search tool of Anthropic)
        payload["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}]
    body = json.dumps(payload).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={"x-api-key": obj.config["api_key"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
    from apps.plugins.facade import stats

    purpose = " ".join(str(system or "").split()[:6])[:60]
    started, mdl, nimg = time.time(), body_model(body), len(images or [])
    rid = aiusage.begin(mdl, system, prompt, web)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            data = json.loads(res.read())
    except urllib.error.HTTPError as e:
        aiusage.end(rid)
        stats.record("ai", "call", body_model(body)), stats.record("ai", "error", f"HTTP {e.code}")
        aiusage.record(mdl, None, started, False, f"HTTP {e.code}", web, nimg, system)
        raise ValueError(f"Claude gaf een fout (HTTP {e.code}). Controleer de koppeling en het tegoed.")
    except Exception as e:  # noqa: BLE001
        aiusage.end(rid)
        stats.record("ai", "call", body_model(body)), stats.record("ai", "error", "verbinding")
        aiusage.record(mdl, None, started, False, "verbinding", web, nimg, system)
        raise ValueError(f"Geen verbinding met Claude: {e}")
    aiusage.end(rid)
    usage = data.get("usage") or {}
    aiusage.record(mdl, usage, started, True, "", web, nimg, system)
    stats.record("ai", "call", body_model(body))
    stats.record("ai", "purpose", purpose)
    stats.record("ai", "tokens_in", body_model(body), int(usage.get("input_tokens") or 0))
    stats.record("ai", "tokens_out", body_model(body), int(usage.get("output_tokens") or 0))
    return "".join(b.get("text", "") for b in data.get("content", []))


def claude_stream(system, prompt, max_tokens=4000, timeout=300, web=False, on_event=None, cancel=None, images=None):
    """Like claude(), but streamed so the caller can show what happens: on_event(kind, text) with kind "search" (a web search: the query), "found" (results came in) and "write" (the answer is being written).
    Returns the text. Raises ValueError with a readable message.
    cancel: a function that is called for every piece that comes in; when it raises (a ValueError), the answer is stopped at once: the connection is closed, so nothing more is written (and paid)."""
    rem = remote()
    if rem:
        return rem.ask(system, prompt, max_tokens=max_tokens, timeout=timeout, images=images, purpose=_designer.purpose, cancel=cancel, on_event=on_event)
    obj = link()
    if not obj:
        raise ValueError("Koppel Claude eerst bij Admin → API keys (Anthropic) en zet de koppeling aan.")
    aiusage.gate(obj.config.get("model") or "claude-sonnet-5-5", (system, prompt), max_tokens, len(images or []))
    content = ([{"type": "image", "source": {"type": "base64", "media_type": mt, "data": data}} for mt, data in images] + [{"type": "text", "text": prompt}]) if images else prompt  # screenshots go along with the question
    payload = {"model": obj.config.get("model") or "claude-sonnet-5-5", "max_tokens": max_tokens, "system": system, "stream": True, "messages": [{"role": "user", "content": content}]}
    if web:
        payload["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}]
    body = json.dumps(payload).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={"x-api-key": obj.config["api_key"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
    from apps.plugins.facade import stats

    emit = on_event or (lambda *_a: None)
    started, mdl = time.time(), body_model(body)
    text, kinds, partial, usage = [], {}, {}, {}
    rid = aiusage.begin(mdl, system, prompt, web)  # visible in the live window; the costs grow with every piece that comes in
    written = [0]
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            for raw in res:
                if cancel:
                    cancel()
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                try:
                    ev = json.loads(line[5:].strip())
                except ValueError:
                    continue
                t, i = ev.get("type"), ev.get("index")
                if t == "content_block_start":
                    b = ev.get("content_block") or {}
                    kinds[i] = b.get("type")
                    partial[i] = ""
                    if b.get("type") == "thinking":
                        emit("think", "")
                    elif b.get("type") == "web_search_tool_result":
                        emit("found", "")
                    elif b.get("type") == "text":
                        emit("write", "")
                elif t == "content_block_delta":
                    d = ev.get("delta") or {}
                    if d.get("type") == "text_delta":
                        text.append(d.get("text", ""))
                        written[0] += len(d.get("text", ""))
                    elif d.get("type") == "thinking_delta":
                        written[0] += len(d.get("thinking", ""))  # thinking is paid as output too
                    elif d.get("type") == "input_json_delta":
                        partial[i] = partial.get(i, "") + d.get("partial_json", "")
                        written[0] += len(d.get("partial_json", ""))
                    aiusage.progress(rid, written_chars=written[0])  # the costs grow with everything that is written, whatever it is
                elif t == "content_block_stop" and kinds.get(i) == "server_tool_use":
                    try:
                        emit("search", str(json.loads(partial.get(i) or "{}").get("query") or ""))
                    except ValueError:
                        emit("search", "")
                elif t == "message_start":
                    usage.update((ev.get("message") or {}).get("usage") or {})
                    aiusage.progress(rid, tokens_in=usage.get("input_tokens"))  # the exact tokens of the request
                elif t == "message_delta":
                    usage.update(ev.get("usage") or {})
                    aiusage.progress(rid, tokens_out=usage.get("output_tokens"))
                    if (ev.get("delta") or {}).get("stop_reason") == "max_tokens":
                        raise ValueError("Het antwoord van de AI werd afgebroken (te lang). Probeer het nog eens.")
                elif t == "error":
                    raise ValueError("Claude gaf een fout: " + str((ev.get("error") or {}).get("message") or "onbekend"))
    except urllib.error.HTTPError as e:
        aiusage.end(rid)
        stats.record("ai", "call", body_model(body)), stats.record("ai", "error", f"HTTP {e.code}")
        aiusage.record(mdl, None, started, False, f"HTTP {e.code}", web, 0, system)
        raise ValueError(f"Claude gaf een fout (HTTP {e.code}). Controleer de koppeling en het tegoed.")
    except ValueError as e:
        aiusage.end(rid)
        aiusage.record(mdl, usage, started, False, str(e), web, 0, system)  # (what was used before the error is counted)
        raise
    except Exception as e:  # noqa: BLE001
        aiusage.end(rid)
        stats.record("ai", "call", body_model(body)), stats.record("ai", "error", "verbinding")
        aiusage.record(mdl, None, started, False, "verbinding", web, 0, system)
        raise ValueError(f"Geen verbinding met Claude: {e}")
    aiusage.end(rid)
    aiusage.record(mdl, usage, started, True, "", web, 0, system)
    stats.record("ai", "call", body_model(body))
    stats.record("ai", "purpose", " ".join(str(system or "").split()[:6])[:60])
    stats.record("ai", "tokens_in", body_model(body), int(usage.get("input_tokens") or 0))
    stats.record("ai", "tokens_out", body_model(body), int(usage.get("output_tokens") or 0))
    return "".join(text)
