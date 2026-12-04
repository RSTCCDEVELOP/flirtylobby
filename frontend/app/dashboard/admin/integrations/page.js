// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { tx } from "../../../../lib/t";
import { confirmDialog } from "../../../../lib/dialog";
import { useCallback, useEffect, useRef, useState } from "react";
import PhoneInput from "../../../../components/PhoneInput";
import { useAuth } from "../../../../components/AuthContext";
import { lvl } from "../../../../lib/perms";
import Collapsible from "../../../../components/Collapsible";
import { IconCard, IconKey, IconLock, IconSettings, IconShield } from "../../../../components/Icons";
import Tabs from "../../../../components/Tabs";
import CodeInput from "../../../../components/CodeInput";
import { api, errorText } from "../../../../lib/api";
import { alertDialog } from "../../../../lib/dialog";
import Paged from "../../../../components/Paged";
import ViewBar from "../../../../components/ViewBar";
import { useView } from "../../../../lib/useView";
import S3Browser from "../../../../components/S3Browser";
import ApiLinksUpdate from "../../../../components/ApiLinksUpdate";
import { resetIntegrationsCache } from "../../../../lib/integrations";
import { matches } from "../../../../lib/useView";

const statusOf = (i) => (i.last_test_ok === true ? "ok" : i.last_test_ok === false ? "fail" : "none");
const STATUS_TEXT = { ok: "Verbinding OK", fail: "Test mislukt", none: "Nog niet getest", wait: "Testen…" };


// the groups of the picker ("+ Nieuwe koppeling"): which system belongs where
const CATS = [["ai", "AI en stem"], ["pay", "Betalen"], ["msg", "E-mail en sms"], ["store", "Opslag"], ["media", "Foto's en video's"], ["login", "Inloggen"], ["green", "Duurzaamheid"], ["biz", "Bedrijfsgegevens"], ["other", "Overig"]];
const CAT_OF = { anthropic: "ai", gemini: "ai", openai: "ai", elevenlabs: "ai", stripe: "pay", mollie: "pay", postmark: "msg", mailchimp: "msg", brevo: "msg", mailerlite: "msg", smtp: "msg", bird: "msg", spryng: "msg", seven: "msg", s3: "store", pexels: "media", unsplash: "media", google_login: "login", apple_login: "login", ecologi: "green", kvk: "biz", custom: "other" };

export default function Integrations() {
  const { user, setUser } = useAuth();
  const L = lvl(user, "integrations");
  const [items, setItems] = useState([]);
  const [providers, setProviders] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);
  const [modal, setModal] = useState(null);
  const [picker, setPicker] = useState(null);  // the "+": a searchable choice of the system to link: {q, cat}
  const view = useView("integrations");
  const [browse, setBrowse] = useState(null); // S3 link whose files are being browsed
  const [pw, setPw] = useState(null); // opening a locked link: {i, password, error, busy}
  const [smsT, setSmsT] = useState(null); // the sms screens: {i, step: "phone" | "code" | "done", phone, token, code, sandbox_code, error, busy}

  const load = useCallback(() => {
    resetIntegrationsCache();
    return api("/admin/integrations/").then(setItems).catch((e) => setError(errorText(e)));
  }, []);

  useEffect(() => {
    load();
    api("/admin/integration-providers/").then(setProviders).catch(() => {});
  }, [load]);

  const spec = (p) => providers.find((x) => x.provider === p);

  // links that are always on are tested when the page loads (once per link): the result shows at once (green when the API answers)
  const [checking, setChecking] = useState([]);
  const checked = useRef(new Set());
  useEffect(() => {
    if (L < 2) return;
    const todo = items.filter((i) => i.always_on && i.enabled && (!i.locked || i.unlocked) && !checked.current.has(i.id));
    if (!todo.length) return;
    todo.forEach((i) => checked.current.add(i.id));
    setChecking((c) => [...c, ...todo.map((i) => i.id)]);
    (async () => {
      for (const i of todo) {
        try {
          const r = await api(`/admin/integrations/${i.id}/test/`, { method: "POST" });
          setItems((list) => list.map((x) => (x.id === i.id ? r : x)));
        } catch { /* the card keeps its old status */ }
        setChecking((c) => c.filter((id) => id !== i.id));
      }
    })();
  }, [items, L]);

  async function act(id, fn) {
    setBusy(id);
    setError("");
    try { await fn(); await load(); }
    catch (e) {
      // the link was changed or removed elsewhere (another tab, an import): show the current list instead of a dead button
      if (e.status === 404) { await load(); setError(tx("Deze koppeling bestaat niet meer; de lijst is ververst. Probeer het opnieuw.")); } else setError(errorText(e));
    }
    setBusy(null);
  }

  // export / import of all links (with keys), locked with a password, to move them to the live site
  const [xfer, setXfer] = useState(null); // { mode: "export" | "import", password, bundle, name, error }
  async function runXfer(e) {
    e.preventDefault();
    try {
      if (xfer.mode === "export") {
        const b = await api("/admin/integrations/export/", { method: "POST", body: { password: xfer.password } });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([JSON.stringify(b, null, 2)], { type: "application/json" }));
        a.download = "easy2edit-api-koppelingen.json";
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
        setXfer(null);
        await alertDialog(tx("Het bestand is gedownload en met je wachtwoord beveiligd. Bewaar het veilig en verwijder het na het importeren."));
      } else {
        const r = await api("/admin/integrations/import/", { method: "POST", body: { bundle: xfer.bundle, password: xfer.password } });
        setXfer(null); await load();
        await alertDialog(r.detail);
      }
    } catch (err) { setXfer((x) => ({ ...x, error: errorText(err) })); }
  }
  async function pickFile(f) {
    if (!f) return;
    try { const bundle = JSON.parse(await f.text()); setXfer((x) => ({ ...x, bundle, name: f.name, error: "" })); }
    catch { setXfer((x) => ({ ...x, bundle: null, name: "", error: tx("Dit bestand kan niet gelezen worden.") })); }
  }

  // the models this key may use, straight from the provider (the list under the field; any model ID can still be typed)
  async function fetchModels() {
    setModal((m) => ({ ...m, loadingModels: true, error: "" }));
    try {
      const r = await api("/admin/integrations/models/", { method: "POST", body: { provider: modal.provider, id: modal.id, api_key: modal.config.api_key || "" } });
      setModal((m) => ({ ...m, models: r.models, loadingModels: false, notice: `${r.models.length} ${tx("modellen gevonden. Kies er een in het veld Model.")}` }));
    } catch (e) { setModal((m) => ({ ...m, loadingModels: false, error: errorText(e) })); }
  }

  // random 32-byte key (base64) for the file encryption: copied to the clipboard so it can be stored safely right away
  const genKey = async (k) => {
    const b = crypto.getRandomValues(new Uint8Array(32));
    const key = btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_");
    setModal((m) => ({ ...m, config: { ...m.config, [k]: key } }));
    let copied = false;
    try { await navigator.clipboard.writeText(key); copied = true; }
    catch {
      try { const t = document.createElement("textarea"); t.value = key; t.style.position = "fixed"; t.style.opacity = "0"; document.body.appendChild(t); t.select(); copied = document.execCommand("copy"); t.remove(); } catch {}
    }
    await alertDialog(`${copied ? tx("De nieuwe sleutel is naar je klembord gekopieerd.") : tx("Kopiëren naar het klembord lukte niet: kopieer de sleutel hieronder zelf.")}\n\n${key}\n\n${tx("Plak hem nu in je wachtwoordmanager of een veilig bestand: zonder deze sleutel zijn versleutelde bestanden niet meer te openen na een nieuwe installatie. Druk daarna op Opslaan. Bestaande versleutelde bestanden blijven leesbaar.")}`);
  };

  // remove the stored master key (the files are wrapped again with the key from the environment, or the default, so they stay readable)
  const dropKey = async (k) => {
    if (!(await confirmDialog(tx("De hoofdsleutel verwijderen? Versleutelde bestanden blijven leesbaar: ze worden opnieuw ingepakt met de sleutel uit de omgeving, of met de standaardsleutel. Het verwijderen gebeurt bij Opslaan."), { danger: true }))) return;
    setModal((m) => ({ ...m, config: { ...m.config, [k]: "__remove__" } }));
  };

  // the SMS screens: 1. a test code is sent to a phone, 2. the code that arrived is entered (the same steps as a verification)
  const smsSend = async (e) => {
    e?.preventDefault();
    setSmsT((t) => ({ ...t, busy: true, error: "" }));
    try {
      const r = await api(`/admin/integrations/${smsT.i.id}/sms-test/`, { method: "POST", body: { phone: smsT.phone } });
      if (r.phone_saved) setUser((u) => ({ ...u, phone: r.phone_saved }));  // the number is now in the profile
      setSmsT((t) => ({ ...t, busy: false, step: "code", token: r.token, sandbox_code: r.sandbox_code || "", code: "" }));
    } catch (err) {
      if (err?.data?.phone_saved) setUser((u) => ({ ...u, phone: err.data.phone_saved }));  // (also when the sending failed: the number was typed and is kept)
      setSmsT((t) => ({ ...t, busy: false, error: errorText(err) }));
    }
  };
  const smsCheck = async (e) => {
    e?.preventDefault();
    setSmsT((t) => ({ ...t, busy: true, error: "" }));
    try {
      await api(`/admin/integrations/${smsT.i.id}/sms-verify/`, { method: "POST", body: { token: smsT.token, code: smsT.code } });
      setSmsT((t) => ({ ...t, busy: false, step: "done" }));
      load();
    } catch (err) { setSmsT((t) => ({ ...t, busy: false, error: errorText(err) })); }
  };
  // a link that has to be opened with a password first: until then it is a closed card
  const openLink = async (e) => {
    e?.preventDefault();
    setPw((p) => ({ ...p, busy: true, error: "" }));
    try {
      const r = await api(`/admin/integrations/${pw.i.id}/unlock/`, { method: "POST", body: { password: pw.password } });
      setItems((list) => list.map((x) => (x.id === r.id ? r : x)));
      setPw(null);
    } catch (err) { setPw((p) => ({ ...p, busy: false, error: errorText(err) })); }
  };
  const closeLink = async (i) => { try { const r = await api(`/admin/integrations/${i.id}/lock/`, { method: "POST" }); setItems((list) => list.map((x) => (x.id === r.id ? r : x))); } catch (err) { setError(errorText(err)); } };
  const toggle = (i) => act(i.id, () => api(`/admin/integrations/${i.id}/`, { method: "PATCH", body: { enabled: !i.enabled } }));
  const test = (i) => act(i.id, () => api(`/admin/integrations/${i.id}/test/`, { method: "POST" }));
  const remove = async (i) => (await confirmDialog(tx("Koppeling \"{0}\" verwijderen? Functies die ervan afhangen stoppen.", i.name), { danger: true })) && act(i.id, () => api(`/admin/integrations/${i.id}/`, { method: "DELETE" }));

  function openNew() {
    setPicker({ q: "", cat: "" });
  }
  const choose = (provider) => { setPicker(null); pick(provider, { name: "", slug: "", config: {} }); };
  // choose a system: fill in defaults and suggest a name/slug (unless already typed)
  function pick(provider, base) {
    const p = spec(provider);
    const slugOf = provider.replace(/_/g, "-");  // a slug has only letters, digits and hyphens (google_adres -> google-adres)
    const taken = items.some((i) => i.slug === slugOf);
    setModal({
      ...base,
      provider,
      name: base.name && base.name !== spec(base.provider)?.label ? base.name : p.label,
      slug: base.slug && base.slug !== base.provider ? base.slug : taken ? "" : slugOf,
      config: defaults(p),
    });
  }
  const defaults = (p) => Object.fromEntries(p.fields.map((f) => [f.key, f.default]));

  async function save(e) {
    e.preventDefault();
    const { id, error: _e, models: _m, notice: _n, loadingModels: _l, tab: _t, testing: _g, ...body } = modal;
    try {
      const saved = await (id ? api(`/admin/integrations/${id}/`, { method: "PATCH", body }) : api("/admin/integrations/", { method: "POST", body }));
      setModal(null);
      await load();
      // a saved link is always tested again at once (new key, new settings): the card shows the new result
      if (saved?.id) {
        checked.current.add(saved.id);
        setChecking((c) => [...c, saved.id]);  // the card shows "Testen…" while it runs
        try { await act(saved.id, () => api(`/admin/integrations/${saved.id}/test/`, { method: "POST" })); } finally { setChecking((c) => c.filter((x) => x !== saved.id)); }
      }
    } catch (err) {
      if (err.status === 404) { setModal(null); await load(); setError(tx("Deze koppeling bestaat niet meer; de lijst is ververst. Probeer het opnieuw.")); return; }
      setModal({ ...modal, error: errorText(err) });
    }
  }

  // the Test button of the edit screen: changes that are not saved yet are saved first (the screen stays open), then the link is tested and the result shows at once
  const WATCH = ["name", "enabled", "superadmin_only", "in_installation", "always_on", "locked", "allow_system", "allow_admin", "allow_superadmin", "allow_superplus", "cost_enabled", "off_when_empty"];
  const dirty = !!modal && (!modal.id || (() => {
    const o = items.find((x) => x.id === modal.id);
    return !o || WATCH.some((k) => !!o[k] !== !!modal[k]) || (user?.is_superadmin_plus && ["cost_in_eur", "cost_out_eur", "cost_in_tokens", "cost_out_tokens", "margin_pct", "monthly_fee_eur", "requests_per_month", "fee_per_request_eur"].some((k) => Number(o[k] || 0) !== Number(modal[k] || 0))) || JSON.stringify(o.config || {}) !== JSON.stringify(modal.config || {}) || !!modal.lock_password;
  })());
  async function testModal(e) {
    const form = e.currentTarget.form;
    if (form && !form.reportValidity()) return;
    const { id, error: _e, models: _m, notice: _n, loadingModels: _l, tab: _t, testing: _g, ...body } = modal;
    setModal((m) => ({ ...m, testing: true, error: "", notice: "" }));
    try {
      let rid = id;
      if (dirty) {
        const saved = await (id ? api(`/admin/integrations/${id}/`, { method: "PATCH", body }) : api("/admin/integrations/", { method: "POST", body }));
        rid = saved.id;
      }
      const r = await api(`/admin/integrations/${rid}/test/`, { method: "POST" });
      await load();
      setModal((m) => ({ ...m, id: rid, config: r.config || m.config, lock_password: "", last_test_ok: r.last_test_ok, last_test_at: r.last_test_at, last_test_message: r.last_test_message, testing: false }));
    } catch (err) {
      setModal((m) => ({ ...m, testing: false, error: errorText(err) }));
    }
  }

  async function setupStripeWebhook() {
    setModal((m) => ({ ...m, webhookBusy: true, error: "", notice: "" }));
    try {
      const r = await api("/system/license/stripe/", { method: "POST", body: { setup_webhook: true } });
      await load();
      setModal((m) => ({ ...m, webhookBusy: false, notice: r.message, config: { ...m.config, webhook_secret: "••••" } }));
    } catch (err) { setModal((m) => ({ ...m, webhookBusy: false, error: errorText(err) })); }
  }

  const isAi = ["anthropic", "openai", "gemini"].includes(modal?.provider);
  const loadAi = () => { if (isAi && modal?.id && !modal.ai) calcTokens(); };

  // Kosten (superadmin+): the purchase price per request in euros -> tokens, and the credit in tokens
  async function calcTokens() {
    setModal((m) => ({ ...m, calc: true, error: "", calcNote: null, calcErr: "" }));
    try {
      const r = await api(`/admin/integrations/${modal.id}/cost-tokens/`, { method: "POST", body: { lookup: true, in_eur: modal.cost_in_eur || "0", out_eur: modal.cost_out_eur || "0", margin: modal.margin_pct == null ? "" : modal.margin_pct, monthly_eur: modal.monthly_fee_eur || "0", requests_per_month: modal.requests_per_month || 0 } });
      if (r.ai) { setModal((m) => ({ ...m, calc: false, ai: r.ai, token_value_eur: r.eur_per_million })); return; }  // an AI supplier is priced per token: what it costs the end user
      setModal((m) => ({ ...m, calc: false, cost_in_eur: r.in_eur, cost_out_eur: r.out_eur, monthly_fee_eur: r.monthly_eur, fee_per_request_eur: r.fee_per_request, requests_basis: { value: r.requests_per_month, source: r.requests_source, counted: r.requests_counted }, cost_in_tokens: r.in_tokens ?? 0, cost_out_tokens: r.out_tokens ?? 0, sell: r.sell, margin_default: modal.margin_pct == null ? r.margin : modal.margin_default, token_value_eur: r.eur_per_million,
        calcNote: r.note ? { note: r.note, source: r.source, estimated: !!r.estimated } : null, calcErr: r.lookup_error || "" }));
    } catch (err) { setModal((m) => ({ ...m, calc: false, error: errorText(err) })); }
  }

  const allFields = modal && spec(modal.provider)?.fields;
  const fieldVal = (k) => modal.config?.[k] ?? allFields?.find((x) => x.key === k)?.default ?? "";
  const fields = allFields && allFields.filter((f) => !f.when || String(fieldVal(f.when.key)) === f.when.value);  // a field with "when" only shows when that other field has that value (the Stripe test keys only in the sandbox mode)
  const tabbed = true;  // every link has tabs: general, settings and access
  const itab = ["fields", "access", ...(user?.is_superadmin_plus ? ["cost"] : [])].includes(modal?.tab) ? modal.tab : "general";

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{tx("API keys")}</h1>
          <p className="muted" style={{ margin: 0 }}>{tx("Koppel externe systemen. Staat een koppeling uit, dan is de bijbehorende functie in de portal niet actief.")}</p>
        </div>
        <div className="head-actions">
          {L >= 3 && <ApiLinksUpdate onChanged={load} />}
          {L >= 3 && <button className="btn" onClick={() => setXfer({ mode: "export", password: "" })}>{tx("Exporteren")}</button>}
          {L >= 3 && <button className="btn" onClick={() => setXfer({ mode: "import", password: "", bundle: null })}>{tx("Importeren")}</button>}
          {L >= 3 && <button className="btn primary" onClick={openNew} disabled={!providers.length}>{tx("+ Nieuwe koppeling")}</button>}
        </div>
      </div>
      {error && <div className="alert">{error}</div>}

      <Collapsible id="integrations-list" title={tx("Koppelingen")}>
      <ViewBar view={view} count={`${items.length}`} placeholder={tx("Zoek een koppeling…")} />
      <Paged id="integrations" query={view.q}>
      <div className={`api-grid${view.cls}`}>
        {items.filter((i) => view.match(i.name, i.slug, i.provider, i.provider_label, spec(i.provider)?.label, spec(i.provider)?.title, spec(i.provider)?.description, i.last_test_message)).map((i) => {
          const st = checking.includes(i.id) ? "wait" : statusOf(i);
          return (
            <div className="card api-card" key={i.id}>
              <div className="api-head">
                <span className={`dot ${st}`} title={STATUS_TEXT[st]} />
                <div className="api-title">
                  <strong title={i.name}>{i.name}</strong>
                  <span className="api-chips">
                    {i.superadmin_only && <span className="api-chip" title={tx("Alleen superadmins zien en wijzigen deze koppeling")}>{tx("Superadmin")}</span>}
                    {i.in_installation && <span className="api-chip" title={tx("Systeemkoppeling: gaat mee met elke installatie")}><span className="api-chip-ico" aria-hidden="true"><IconLock /></span>{tx("Standaard")}</span>}
                    {i.always_on && <span className="api-chip" title={tx("Altijd aan: nodig voor de installatie")}>{tx("Altijd aan")}</span>}
                    {i.provider === "stripe" && i.config?.sandbox === "yes" && <span className="api-chip" title={tx("Sandbox-modus: via de testomgeving van Stripe, geen echt geld")}>{tx("Sandbox")}</span>}
                    {i.locked && <span className="api-chip" title={tx("Eerst met een wachtwoord openen")}><span className="api-chip-ico" aria-hidden="true"><IconKey /></span>{i.unlocked ? tx("Geopend") : tx("Vergrendeld")}</span>}
                  </span>
                </div>
                <label className="switch" title={i.always_on ? tx("Altijd aan: nodig voor de installatie") : i.enabled ? tx("Actief") : tx("Uit")}>
                  <input type="checkbox" checked={i.enabled} disabled={L < 2 || !!i.always_on || (i.locked && !i.unlocked)} onChange={() => toggle(i)} />
                  <span />
                </label>
              </div>
              <div className="api-body">
                {i.locked && !i.unlocked ? (<>
                  <span className="muted">{i.provider_label}</span>
                  <span className="int-msg none">{tx("Deze koppeling is vergrendeld. Open hem met het wachtwoord om hem te zien.")}</span>
                </>) : (<>
                <span className="muted">{i.provider_label} · <code>{i.slug}</code></span>
                {(() => {
                  const mf = spec(i.provider)?.fields.find((x) => x.type === "model");
                  if (!mf) return null;
                  const m = i.config?.model || mf.default;  // empty = the default of this link
                  const label = mf.options?.find((o) => o.value === m)?.label;
                  return <span className="api-model" title={tx("Actief model")}>{tx("Model")}: <strong>{label || m}</strong>{label && label !== m && <code> {m}</code>}{!i.config?.model && <small className="muted"> ({tx("standaard")})</small>}</span>;
                })()}
                {(i.provider === "spryng" || i.provider === "seven") && <span className="api-model" title={tx("Waarvoor deze koppeling gebruikt mag worden")}>{tx("Gebruik")}: <strong>{i.config?.usage === "messages" ? tx("verificatie en berichten") : tx("alleen verificatiecodes")}</strong></span>}
                <span className={`int-msg ${st}`}>{st === "wait" ? tx(STATUS_TEXT.wait) : i.last_test_message || tx(STATUS_TEXT[st])}</span>
                {user?.is_superadmin_plus && i.off_reason && !i.enabled && <span className="int-msg fail">{i.off_reason}</span>}
                </>)}
              </div>
              <div className="api-actions">
                {i.locked && !i.unlocked ? (
                  L >= 2 && <button className="btn sm primary" onClick={() => setPw({ i, password: "", error: "", busy: false })}>{tx("Openen")}</button>
                ) : (<>
                  {i.provider === "s3" && L >= 3 && <button className="btn sm" onClick={() => setBrowse(i)} disabled={!i.enabled} title={i.enabled ? "" : tx("Zet de koppeling eerst aan")}>{tx("Bladeren")}</button>}
                  {L >= 2 && (i.provider === "spryng" || i.provider === "seven" || i.provider === "bird") && <button className="btn sm" onClick={() => setSmsT({ i, step: "phone", phone: user?.phone || "", own: !!user?.phone, token: "", code: "", sandbox_code: "", error: "", busy: false })}>{tx("Sms-test")}</button>}
                  {L >= 2 && <button className="btn sm" onClick={() => test(i)} disabled={busy === i.id}>{busy === i.id ? tx("Testen…") : tx("Test")}</button>}
                  {L >= 2 && <button className="btn sm" onClick={() => setModal({ ...i })}>{tx("Wijzig")}</button>}
                  {L >= 3 && !i.enabled && (!(i.always_on || i.in_installation) || user?.is_superadmin_plus) && <button className="btn sm danger" onClick={() => remove(i)}>{tx("Verwijder")}</button>}
                  {i.locked && L >= 2 && <button className="btn sm" onClick={() => closeLink(i)}>{tx("Vergrendelen")}</button>}
                  {spec(i.provider)?.key_url && <a className="btn sm key-link" href={spec(i.provider).key_url} target="_blank" rel="noopener noreferrer" title={tx("Opent de pagina waar je een sleutel aanvraagt, wijzigt of koopt, in een nieuw tabblad")}>{tx("Sleutel aanvragen of wijzigen")} <IconKey /></a>}
                </>)}
              </div>
            </div>
          );
        })}
        {!items.length && <p className="muted">{tx("Nog geen koppelingen.")}</p>}
      </div>
      </Paged>
      </Collapsible>

      {pw && (
        <div className="overlay" onClick={() => setPw(null)}>
          <form className="card modal form" onClick={(e) => e.stopPropagation()} onSubmit={openLink}>
            <h2>{tx("Koppeling openen")}: {pw.i.name}</h2>
            <p className="muted" style={{ margin: 0, fontSize: ".9rem" }}>{tx("Deze koppeling is vergrendeld. Vul het wachtwoord in om hem 30 minuten te openen.")}</p>
            <label>{tx("Wachtwoord")}<input type="password" autoComplete="off" autoFocus required value={pw.password} onChange={(e) => setPw({ ...pw, password: e.target.value })} /></label>
            {pw.error && <div className="alert">{pw.error}</div>}
            <div className="row">
              <button type="button" className="btn" onClick={() => setPw(null)}>{tx("Annuleren")}</button>
              <button className="btn primary" disabled={pw.busy || !pw.password}>{pw.busy ? tx("Openen…") : tx("Openen")}</button>
            </div>
          </form>
        </div>
      )}

      {smsT && (
        <div className="overlay" onClick={() => setSmsT(null)}>
          <form className="card modal form" onClick={(e) => e.stopPropagation()} onSubmit={smsT.step === "phone" ? smsSend : smsCheck}>
            <h2>{tx("Sms-test")}: {smsT.i.name}</h2>
            {smsT.step === "phone" && (<>
              <p className="muted" style={{ margin: 0, fontSize: ".9rem" }}>{tx("Er wordt een testcode per sms gestuurd. Vul die daarna in om te controleren dat de koppeling werkt.")}</p>
              <label>{tx("Mobiel nummer")}<PhoneInput value={smsT.phone || ""} onChange={(v) => setSmsT((x) => ({ ...x, phone: v, own: false }))} /></label>
              <span className="muted" style={{ fontSize: ".85rem" }}>{smsT.own ? tx("Dit is het nummer van je eigen profiel. Pas het aan om een ander nummer te testen.") : user?.phone ? tx("Je kunt ook het nummer van je profiel gebruiken: {0}", user.phone) : tx("Je hebt geen mobiel nummer in je profiel: vul hier het nummer in waarmee je wilt testen.")}</span>
            </>)}
            {smsT.step === "code" && (<>
              <p className="muted" style={{ margin: 0, fontSize: ".9rem" }}>{tx("De code is verstuurd naar {0}. Vul hem hieronder in (geldig 10 minuten).", smsT.phone)}</p>
              {smsT.sandbox_code && <div className="alert">{tx("Sandbox: er is niets verstuurd. De code is")} <strong>{smsT.sandbox_code}</strong></div>}
              <div className="code-field"><span>{tx("Code")}</span><CodeInput value={smsT.code} onChange={(c) => setSmsT({ ...smsT, code: c })} autoFocus invalid={!!smsT.error} onResend={smsSend} /></div>
            </>)}
            {smsT.step === "done" && <div className="alert ok">{tx("De sms is aangekomen en de code klopt: de koppeling werkt.")}</div>}
            {smsT.error && <div className="alert">{smsT.error}</div>}
            <div className="row">
              <button type="button" className="btn" onClick={() => setSmsT(null)}>{smsT.step === "done" ? tx("Sluiten") : tx("Annuleren")}</button>
              {smsT.step === "phone" && <button className="btn primary" disabled={smsT.busy}>{smsT.busy ? tx("Versturen…") : tx("Stuur testcode")}</button>}
              {smsT.step === "code" && <button className="btn primary" disabled={smsT.busy || String(smsT.code).replace(/\D/g, "").length < 6}>{smsT.busy ? tx("Controleren…") : tx("Controleer code")}</button>}
            </div>
          </form>
        </div>
      )}

      {browse && <S3Browser integration={browse} onClose={() => setBrowse(null)} />}

      {xfer && (
        <div className="overlay" onClick={() => setXfer(null)}>
          <form className="card modal form" onClick={(e) => e.stopPropagation()} onSubmit={runXfer}>
            <h2>{xfer.mode === "export" ? tx("API-koppelingen exporteren") : tx("API-koppelingen importeren")}</h2>
            <p className="muted" style={{ margin: 0, fontSize: ".9rem" }}>
              {xfer.mode === "export"
                ? tx("Alle koppelingen inclusief hun sleutels gaan in één bestand, beveiligd met een wachtwoord dat je nu kiest. Zonder dat wachtwoord is het bestand onleesbaar.")
                : tx("Kies het exportbestand en vul het wachtwoord in. Nieuwe koppelingen worden aangemaakt, bestaande met dezelfde sleutelnaam worden bijgewerkt.")}
            </p>
            {xfer.mode === "import" && (
              <label>{tx("Exportbestand")}<input type="file" accept="application/json,.json" onChange={(e) => pickFile(e.target.files?.[0])} required /></label>
            )}
            <label>{tx("Wachtwoord")}<input type="password" autoComplete="new-password" minLength={8} required value={xfer.password} onChange={(e) => setXfer({ ...xfer, password: e.target.value })} /></label>
            {xfer.error && <div className="alert">{xfer.error}</div>}
            <div className="row">
              <button type="button" className="btn" onClick={() => setXfer(null)}>{tx("Annuleren")}</button>
              <button className="btn primary" disabled={xfer.mode === "import" && !xfer.bundle}>{xfer.mode === "export" ? tx("Exporteren") : tx("Importeren")}</button>
            </div>
          </form>
        </div>
      )}

      {picker && (
        <div className="overlay" onClick={() => setPicker(null)}>
          <div className="card modal int-picker" role="dialog" aria-label={tx("Koppeling toevoegen")} onClick={(e) => e.stopPropagation()}>
            <div className="int-picker-head"><h2 style={{ margin: 0 }}>{tx("Koppeling toevoegen")}</h2><button type="button" className="pb-panelx" onClick={() => setPicker(null)} aria-label={tx("Sluiten")}>×</button></div>
            <input className="int-picker-search" type="search" autoFocus placeholder={tx("Zoek een systeem, bv. Stripe, Claude of sms…")} value={picker.q} onChange={(e) => setPicker({ ...picker, q: e.target.value })} aria-label={tx("Zoeken")} />
            <div className="int-picker-cats" role="tablist">
              {[["", "Alles"], ...CATS].map(([k, l]) => <button type="button" key={k} role="tab" aria-selected={picker.cat === k} className={`int-chip${picker.cat === k ? " on" : ""}`} onClick={() => setPicker({ ...picker, cat: k })}>{tx(l)}</button>)}
            </div>
            <div className="int-picker-body">
              {(() => {
                const list = providers.filter((p) => (!picker.cat || (CAT_OF[p.provider] || "other") === picker.cat) && matches(picker.q, p.label, p.provider, p.description, p.title));
                if (!list.length) return <p className="muted" style={{ margin: 0 }}>{tx("Geen systeem gevonden.")}</p>;
                return CATS.map(([ck, cl]) => {
                  const rows = list.filter((p) => (CAT_OF[p.provider] || "other") === ck);
                  if (!rows.length) return null;
                  return (
                    <section key={ck}>
                      {!picker.cat && <h4 className="int-picker-group">{tx(cl)}</h4>}
                      <div className="int-picker-grid">
                        {rows.map((p) => (
                          <button type="button" key={p.provider} className="int-tile" onClick={() => choose(p.provider)}>
                            <span className="int-ico" aria-hidden="true">{p.label.trim()[0]}</span>
                            <span className="int-tile-text"><strong>{p.label}</strong>{items.some((i) => i.provider === p.provider) && <small className="muted">{tx("al gekoppeld")}</small>}</span>
                            <span className="int-plus" aria-hidden="true">+</span>
                          </button>
                        ))}
                      </div>
                    </section>
                  );
                });
              })()}
            </div>
          </div>
        </div>
      )}

      {modal && fields && (
        <div className="overlay" onClick={() => setModal(null)}>
          <form className="card modal form int-modal" onClick={(e) => e.stopPropagation()} onSubmit={save} onInvalidCapture={(e) => { const t = e.target.closest?.("[data-tab]")?.dataset.tab; if (tabbed && t && t !== itab) setModal((m) => ({ ...m, tab: t })); }}>
            <h2>{modal.id ? tx("Koppeling wijzigen") : tx("Nieuwe koppeling")}</h2>
            {tabbed && <Tabs value={itab} onChange={(k) => { setModal({ ...modal, tab: k }); if (k === "cost") setTimeout(loadAi, 0); }} tabs={[["general", "Algemeen", <IconSettings key="g" />], ["fields", "Instellingen", <IconKey key="k" />], ["access", "Toegang", <IconShield key="a" />], ...(user?.is_superadmin_plus ? [["cost", "Kosten", <IconCard key="c" />]] : [])]} />}
            <div className="int-tab" data-tab="general" style={itab !== "general" ? { display: "none" } : undefined}>
              <div className="int-head">
                <span className="int-ico" aria-hidden="true">{(spec(modal.provider)?.label || "?").trim()[0]}</span>
                <div className="int-head-txt"><small className="muted">{tx("Systeem")}</small><strong>{spec(modal.provider)?.label}</strong></div>
                {!modal.id && <button type="button" className="btn sm" onClick={() => { setModal(null); setPicker({ q: "", cat: "" }); }}>{tx("Ander systeem kiezen")}</button>}
              </div>
              <div className="int-two">
                <label>{tx("Naam")}<input value={modal.name} onChange={(e) => setModal({ ...modal, name: e.target.value })} required /></label>
                <label>{tx("Sleutelnaam (slug)")}
                  <input value={modal.slug} onChange={(e) => setModal({ ...modal, slug: e.target.value.toLowerCase() })} pattern="[a-z0-9\-]+" required disabled={!!modal.id} placeholder={tx("bv. anthropic")} />
                </label>
              </div>
              {user?.is_staff && (
                <div className="int-opts">
                <label className="check sec-toggle int-opt"><span className="switch"><input type="checkbox" checked={!!modal.superadmin_only} onChange={(e) => setModal({ ...modal, superadmin_only: e.target.checked })} /><span /></span>
                  <span>{tx("Superadmin-koppeling")}<small className="muted" style={{ display: "block" }}>{tx("Alleen superadmins zien en wijzigen deze koppeling, bijvoorbeeld de AI-koppeling die de reseller betaalt.")}</small></span></label>
                  <label className="check sec-toggle int-opt"><span className="switch"><input type="checkbox" checked={!!modal.in_installation} onChange={(e) => setModal({ ...modal, in_installation: e.target.checked })} /><span /></span>
                  <span>{tx("In elke installatie meenemen")}<small className="muted" style={{ display: "block" }}>{tx("Deze koppeling gaat met haar sleutel mee met elke nieuwe installatie, staat aan en is meteen beschikbaar zonder instellen. Gebruik dit alleen voor een sleutel die elke installatie mag delen.")}</small></span></label>
                  {user?.is_superadmin_plus && <label className="check sec-toggle int-opt"><span className="switch"><input type="checkbox" checked={!!modal.locked} onChange={(e) => setModal({ ...modal, locked: e.target.checked })} /><span /></span>
                  <span>{tx("Eerst met wachtwoord openen")}<small className="muted" style={{ display: "block" }}>{tx("De koppeling is een gesloten kaart tot iemand hem met het wachtwoord opent (30 minuten). Dan pas zijn instellingen, test en wijzigen zichtbaar.")}</small>
                    {modal.locked && <input type="password" autoComplete="new-password" minLength={8} placeholder={modal.id && !modal.lock_password ? tx("Nieuw wachtwoord (leeg = ongewijzigd)") : tx("Kies een wachtwoord (minstens 8 tekens)")} value={modal.lock_password || ""} onChange={(e) => setModal({ ...modal, lock_password: e.target.value })} style={{ marginTop: ".4rem" }} />}</span></label>}
                  {user?.is_superadmin_plus && <label className="check sec-toggle int-opt"><span className="switch"><input type="checkbox" checked={!!modal.always_on} onChange={(e) => setModal({ ...modal, always_on: e.target.checked })} /><span /></span>
                  <span>{tx("Altijd aan bij opstarten")}<small className="muted" style={{ display: "block" }}>{tx("Nodig om de installatie af te maken: de koppeling wordt bij elke start vanzelf aangezet en kan niet uit. Er is geen wachtwoord nodig om hem te activeren (de sleutel komt uit de omgeving van de server of van de easy2edit-server). Alleen een superadmin+ kan dit instellen.")}</small></span></label>}
                </div>
              )}
            </div>
            <div className="form-grid int-tab" data-tab="fields" style={itab !== "fields" ? { display: "none" } : undefined}>
              {fields.map((f) => f.type === "switch" ? (
                <label key={f.key} className="check sec-toggle int-opt" style={{ gridColumn: "1 / -1", alignItems: "flex-start" }}>
                  <span className="switch"><input type="checkbox" checked={fieldVal(f.key) === "yes"} onChange={(e) => setModal({ ...modal, config: { ...modal.config, [f.key]: e.target.checked ? "yes" : "no" } })} /><span /></span>
                  <span style={{ display: "grid", gap: ".2rem" }}><strong>{tx(f.label)}</strong>{f.hint && <small className="muted">{tx(f.hint)}</small>}</span>
                </label>
              ) : f.type === "multi" ? (
                <div key={f.key} style={{ gridColumn: "1 / -1", display: "grid", gap: ".5rem" }}>
                  <span>{f.label}</span>
                  <div className="int-opts">
                    {f.options.map((o) => {
                      const cur = String(modal.config[f.key] || "").split(",").filter(Boolean);
                      return (
                        <label key={o.value} className="check sec-toggle int-opt" style={{ alignItems: "center" }}>
                          <span className="switch"><input type="checkbox" checked={cur.includes(o.value)} onChange={(e) => setModal({ ...modal, config: { ...modal.config, [f.key]: (e.target.checked ? [...cur, o.value] : cur.filter((x) => x !== o.value)).join(",") } })} /><span /></span>
                          <span>{tx(o.label)}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <label key={f.key}>{f.label}
                  {f.type === "select" ? (
                    <select value={modal.config[f.key] ?? ""} onChange={(e) => setModal({ ...modal, config: { ...modal.config, [f.key]: e.target.value } })}>
                      {f.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                    </select>
                  ) : f.type === "model" ? (
                    <div className="key-row">
                      <input list={`models-${modal.provider}`} value={modal.config[f.key] ?? ""} placeholder={f.default} autoComplete="off"
                        onChange={(e) => setModal({ ...modal, config: { ...modal.config, [f.key]: e.target.value } })} />
                      <datalist id={`models-${modal.provider}`}>
                        {[...(modal.models || []), ...f.options.filter((o) => !(modal.models || []).some((m) => m.value === o.value))].map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                      </datalist>
                      <button type="button" className="btn sm" disabled={modal.loadingModels} onClick={fetchModels}>{modal.loadingModels ? tx("Ophalen…") : tx("Modellen ophalen")}</button>
                    </div>
                  ) : (
                    <div className={f.key === "encryption_key" ? "key-row" : "fld"}>
                    <input
                      type={f.secret ? "password" : "text"}
                      disabled={modal.config[f.key] === "__remove__"}
                      autoComplete="off"
                      value={modal.config[f.key] === "__remove__" ? "" : (modal.config[f.key] ?? "")}
                      required={f.required && !(f.secret && modal.id)}
                      placeholder={modal.config[f.key] === "__remove__" ? tx("Wordt verwijderd bij Opslaan") : f.secret && modal.id ? tx("Leeg laten = ongewijzigd") : ""}
                      onChange={(e) => setModal({ ...modal, config: { ...modal.config, [f.key]: e.target.value } })}
                    />
                    {f.key === "encryption_key" && (
                      <>
                        <button type="button" className="btn sm" onClick={() => genKey(f.key)}>{tx("Genereer een sleutel")}</button>
                        {modal.id && (modal.config[f.key] || "").startsWith("•") && <button type="button" className="btn sm danger" onClick={() => dropKey(f.key)}>{tx("Verwijderen")}</button>}
                      </>
                    )}
                    </div>
                  )}
                </label>
              ))}
              {modal.provider === "stripe" && modal.id && user?.is_superadmin_plus && modal.superadmin_only && (
                <div className="int-status" style={{ gridColumn: "1 / -1", justifyContent: "space-between", flexWrap: "wrap" }}>
                  <span>{tx("De webhook voor de licentiebetalingen wordt via de Stripe API ingesteld: het webhook-geheim komt hier vanzelf in.")}</span>
                  <button type="button" className="btn" disabled={modal.webhookBusy} onClick={setupStripeWebhook}>{modal.webhookBusy ? tx("Bezig…") : tx("Webhook instellen in Stripe")}</button>
                </div>
              )}
              <p className="int-hint" style={{ gridColumn: "1 / -1" }}>{tx("Sleutels worden versleuteld opgeslagen en nooit meer getoond. Na het opslaan druk je op Test.")}</p>
            </div>
            <div className="int-tab" data-tab="access" style={itab !== "access" ? { display: "none" } : undefined}>
              <p className="int-note">{tx("Kies wie deze API mag gebruiken. De API werkt alleen wanneer iemand met zo'n rol is ingelogd (of, bij Systeem, wanneer de website of een achtergrondtaak hem gebruikt). Staat een rol uit, dan doet de API voor die rol niet mee.")}</p>
              <div className="int-roles">
                {[["system", "Systeem", "De website zelf: bezoekers, leden en achtergrondtaken zonder inlog."], ["admin", "Admin", "Een ingelogde beheerder met rechten in het beheergedeelte."], ["superadmin", "Superadmin", "Een ingelogde superadmin."], ["superplus", "Superadmin+", "Een ingelogde superadmin+."]].map(([k, label, hint]) => (
                  <label key={k} className="check sec-toggle int-opt" data-help={tx(hint)}>
                    <span className="switch"><input type="checkbox" checked={modal[`allow_${k}`] !== false} disabled={!user?.is_staff} onChange={(e) => setModal({ ...modal, [`allow_${k}`]: e.target.checked })} /><span /></span>
                    <span>{tx(label)}<small className="muted" style={{ display: "block" }}>{tx(hint)}</small></span>
                  </label>
                ))}
              </div>
              {!user?.is_staff && <p className="muted" style={{ margin: 0 }}>{tx("Alleen een superadmin kan dit wijzigen.")}</p>}
            </div>
            {user?.is_superadmin_plus && (
              <div className="int-tab" data-tab="cost" style={itab !== "cost" ? { display: "none" } : undefined}>
                <p className="int-note">{tx("Wat het gebruik van deze API ons kost: de inkoopprijs per request in euro's, voor de input en de output, omgerekend naar tokens (de eenheid van het AI-gebruik). Elke request gaat via het centrale tokensysteem van het tegoed af. Alleen een superadmin+ ziet dit.")}</p>
                <label className="check sec-toggle int-opt" data-help={tx("Tel elke request van deze API mee: de kosten in tokens komen in het gebruik en gaan van het tegoed af.")}>
                  <span className="switch"><input type="checkbox" checked={!!modal.cost_enabled} onChange={(e) => setModal({ ...modal, cost_enabled: e.target.checked })} /><span /></span>
                  <span>{tx("Kosten bijhouden")}<small className="muted" style={{ display: "block" }}>{tx("Uit = de requests worden niet geteld en er gaat niets van het tegoed af.")}</small></span>
                </label>
                {isAi ? (
                  <div style={{ display: "grid", gap: ".6rem" }}>
                    <div style={{ display: "flex", gap: ".7rem", alignItems: "center", flexWrap: "wrap" }}>
                      <button type="button" className="btn" disabled={modal.calc || !modal.id} onClick={calcTokens}>{modal.calc ? tx("Bezig…") : tx("Prijzen berekenen")}</button>
                      <small className="muted">{modal.id ? tx("Een AI-aanbieder rekent per token. De inkoopprijzen en de marges staan bij Admin → AI (prijzen); hier zie je wat het de eindgebruiker kost.") : tx("Sla de koppeling eerst op om te kunnen berekenen.")}</small>
                    </div>
                    {modal.ai && (
                      <div style={{ overflowX: "auto" }}>
                        <p className="muted" style={{ margin: "0 0 .4rem" }}>{tx("Prijs per 1 miljoen tokens")} · {modal.ai.model} · {tx("btw")} {modal.ai.vat}%{modal.ai.source === "geen" ? ` · ${tx("geen prijs bekend: stel hem in bij Admin → AI")}` : ""}</p>
                        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: ".82rem" }}>
                          <thead><tr style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.12))" }}>
                            <th style={{ textAlign: "left", padding: ".3rem .4rem" }} />{[tx("Marge"), tx("Input excl. btw"), tx("Input incl. btw"), tx("Output excl. btw"), tx("Output incl. btw")].map((h) => <th key={h} style={{ textAlign: "right", padding: ".3rem .4rem", fontWeight: 600, whiteSpace: "nowrap" }}>{h}</th>)}</tr></thead>
                          <tbody>
                            <tr style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.07))" }}><td style={{ padding: ".35rem .4rem" }}>{tx("Inkoop")}</td><td style={{ textAlign: "right" }}>—</td><td style={{ textAlign: "right" }}>€ {modal.ai.purchase.in}</td><td /><td style={{ textAlign: "right" }}>€ {modal.ai.purchase.out}</td><td /></tr>
                            {modal.ai.groups.map((g) => (
                              <tr key={g.key} style={{ borderBottom: "1px solid var(--line, rgba(0,0,0,.07))" }}>
                                <td style={{ padding: ".35rem .4rem" }}>{tx(g.label)}</td><td style={{ textAlign: "right" }}>{g.margin_in}%</td>
                                <td style={{ textAlign: "right" }}>€ {g.ex.in}</td><td style={{ textAlign: "right", fontWeight: 600 }}>€ {g.incl.in}</td><td style={{ textAlign: "right" }}>€ {g.ex.out}</td><td style={{ textAlign: "right", fontWeight: 600 }}>€ {g.incl.out}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                ) : (
                  <>
                <div className="int-four">
                  <label>{tx("Inkoop input (€)")}<input type="number" min="0" step="any" value={modal.cost_in_eur ?? ""} onChange={(e) => setModal({ ...modal, cost_in_eur: e.target.value })} /></label>
                  <label>{tx("Inkoop output (€)")}<input type="number" min="0" step="any" value={modal.cost_out_eur ?? ""} onChange={(e) => setModal({ ...modal, cost_out_eur: e.target.value })} /></label>
                  <label>{tx("Input-tokens")}<input type="number" min="0" step="1" value={modal.cost_in_tokens ?? ""} onChange={(e) => setModal({ ...modal, cost_in_tokens: e.target.value })} /></label>
                  <label>{tx("Output-tokens")}<input type="number" min="0" step="1" value={modal.cost_out_tokens ?? ""} onChange={(e) => setModal({ ...modal, cost_out_tokens: e.target.value })} /></label>
                  <label>{tx("Vast per maand (€)")}<input type="number" min="0" step="any" value={modal.monthly_fee_eur ?? ""} onChange={(e) => setModal({ ...modal, monthly_fee_eur: e.target.value })} /></label>
                  <label title={tx("Leeg = het gemiddelde van het echte gebruik")}>{tx("Requests per maand")}<input type="number" min="0" step="1" value={modal.requests_per_month || ""} placeholder={tx("gemiddelde")} onChange={(e) => setModal({ ...modal, requests_per_month: e.target.value })} /></label>
                  <label title={tx("Leeg = de standaard marge van het systeem (Super admin → Licentie → Producent).")}>{tx("Marge (%)")}<input type="number" min="0" max="1000" step="any" value={modal.margin_pct ?? ""} placeholder={`${tx("standaard")} ${modal.margin_default ?? "35"}`} onChange={(e) => setModal({ ...modal, margin_pct: e.target.value === "" ? null : e.target.value, sell: null })} /></label>
                  <div className="int-sell"><small className="muted">{tx("Verkoop per 1M tokens")}</small>
                    {modal.sell && Number(modal.sell.in_per_million) + Number(modal.sell.out_per_million) > 0
                      ? <span>{tx("in")} € {modal.sell.in_per_million} · {tx("uit")} € {modal.sell.out_per_million}</span>
                      : <span className="muted">—</span>}
                  </div>
                </div>
                <div style={{ display: "flex", gap: ".7rem", alignItems: "center", flexWrap: "wrap" }}>
                  <button type="button" className="btn" disabled={modal.calc || !modal.id} data-help={tx("Vraagt aan Claude wat de aanbieder van deze API per request rekent (de inkoopprijs, van de prijslijst op internet), zet dat in de velden, rekent het om naar input- en output-tokens en berekent de verkoopprijs per token met de marge (standaard 35%). Lukt het opvragen niet, dan worden de ingevulde prijzen omgerekend.")} onClick={calcTokens}>{modal.calc ? tx("Prijs opvragen…") : tx("AI-tokens berekenen")}</button>
                  <small className="muted">{modal.id ? (modal.token_value_eur && Number(modal.token_value_eur) > 0 ? `${tx("1 miljoen tokens is")} € ${modal.token_value_eur}` : "") : tx("Sla de koppeling eerst op om te kunnen berekenen.")}</small>
                </div>
                {Number(modal.monthly_fee_eur) > 0 && (modal.requests_basis || modal.requests_avg) && (() => {
                  const b = modal.requests_basis || modal.requests_avg;
                  return <small className="muted">{`€ ${modal.monthly_fee_eur} ${tx("per maand verdeeld over")} ${Number(b.value).toLocaleString()} ${tx("requests per maand")} (${b.source === "statistiek" ? `${tx("gemiddelde uit het gebruik")}, ${b.counted} ${tx("requests geteld")}` : b.source === "ingesteld" ? tx("door jou ingesteld") : tx("aanname: er is nog geen gebruik")}) = € ${modal.fee_per_request_eur} ${tx("per request")}`}</small>;
                })()}
                {modal.calcErr && <div className="alert">{modal.calcErr} {tx("De ingevulde prijzen zijn omgerekend.")}</div>}
                {modal.calcNote && <div className="alert ok">{modal.calcNote.estimated ? tx("Schatting van de inkoopprijs") : tx("Inkoopprijs gevonden")}: {modal.calcNote.note} {modal.calcNote.source && /^https?:\/\//.test(modal.calcNote.source) && <a href={modal.calcNote.source} target="_blank" rel="noopener noreferrer">{tx("Prijslijst")}</a>}</div>}
                {modal.sell && <small className="muted">{tx("Verkoopprijs per request")}: {tx("input")} € {modal.sell.in_eur} · {tx("output")} € {modal.sell.out_eur} ({tx("marge")} {modal.sell.margin}%)</small>}
                  </>
                )}
                <p className="int-hint">{tx("Het tegoed loopt via het centrale tokensysteem (Dashboard → AI): de tokens van elke request komen in het AI-gebruik en gaan af van het tegoed van wie de API gebruikt.")}</p>
                <div className="int-opts">
                  <label className="check sec-toggle int-opt" data-help={tx("Zet de API uit zodra het tegoed op is, of als de aanbieder zegt dat er geen tegoed meer is.")}>
                    <span className="switch"><input type="checkbox" checked={!!modal.off_when_empty} onChange={(e) => setModal({ ...modal, off_when_empty: e.target.checked })} /><span /></span>
                    <span>{tx("Uitzetten als er geen tegoed meer is")}<small className="muted" style={{ display: "block" }}>{tx("Geldt niet voor een koppeling die altijd aan moet staan.")}</small></span>
                  </label>
                  <label className="check sec-toggle int-opt" data-help={tx("Stuurt één e-mail naar de superadmin+ gebruikers als de API door een tegoedtekort wordt uitgezet. Pas na bijvullen of opnieuw aanzetten volgt weer een e-mail.")}>
                    <span className="switch"><input type="checkbox" checked={modal.mail_when_off !== false} onChange={(e) => setModal({ ...modal, mail_when_off: e.target.checked })} /><span /></span>
                    <span>{tx("E-mail de superadmin+ als hij door tegoedtekort is uitgezet")}<small className="muted" style={{ display: "block" }}>{tx("Eén keer, niet bij elke test.")}</small></span>
                  </label>
                </div>
                {modal.off_reason && <div className="alert">{tx("Door het systeem uitgezet:")} {modal.off_reason}</div>}
                {modal.usage && <div className="int-status"><span>{tx("Laatste 30 dagen")}: {modal.usage.requests} {tx("requests")} · {Number(modal.usage.tokens_in).toLocaleString()} {tx("input-tokens")} · {Number(modal.usage.tokens_out).toLocaleString()} {tx("output-tokens")} · € {modal.usage.eur}</span></div>}
              </div>
            )}
            {modal.notice && <div className="alert ok">{modal.notice}</div>}
            {modal.error && <div className="alert">{modal.error}</div>}
            {modal.id && modal.last_test_at !== undefined && !dirty && <div className={`int-status ${modal.testing ? "wait" : statusOf(modal)}`}><span className={`dot ${modal.testing ? "wait" : statusOf(modal)}`} /><span>{modal.testing ? tx(STATUS_TEXT.wait) : modal.last_test_message || tx(STATUS_TEXT[statusOf(modal)])}</span></div>}
            <div className="row int-foot">
              {L >= 2 && <button type="button" className="btn" disabled={modal.testing} data-help={tx("Test de verbinding met dit systeem. Wijzigingen die je nog niet hebt opgeslagen worden eerst opgeslagen. Het resultaat zie je direct onder in dit scherm.")} onClick={testModal}>{modal.testing ? tx("Testen…") : dirty ? tx("Opslaan en testen") : tx("Test")}</button>}
              <span style={{ flex: 1 }} />
              {spec(modal.provider)?.key_url && <a className="btn key-link" href={spec(modal.provider).key_url} target="_blank" rel="noopener noreferrer" title={tx("Opent de pagina waar je een sleutel aanvraagt, wijzigt of koopt, in een nieuw tabblad")}>{tx("Sleutel aanvragen of wijzigen")} <IconKey /></a>}
              <button type="button" className="btn" onClick={() => setModal(null)}>{tx("Annuleren")}</button>
              <button className="btn primary">{tx("Opslaan")}</button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
