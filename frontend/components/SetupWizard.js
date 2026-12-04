// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api, errorText, downloadPost } from "../lib/api";
import { tx, getLanguage } from "../lib/t";
import { useAuth } from "./AuthContext";
import { canAdmin } from "../lib/perms";
import { useModules } from "./Modules";
import { IconCheck, IconLeaf, IconReceipt, IconTree } from "./Icons";
import PhoneInput from "./PhoneInput";
import { confirmDialog } from "../lib/dialog";
import CostsInfo from "./CostsInfo";
import { revertSwitch } from "./LicenseChangePrompt";
import { money } from "../lib/format";
import KitScope from "../lib/ui-kit/KitScope";
import { RichText } from "./SmallEditor";
import AddressFinder from "./AddressFinder";
import KvkSearch from "./KvkSearch";

// the search panel of a step (easy2edit and KVK): one tinted block over the whole width, like the address finder
const FIND_BOX = { gridColumn: "1 / -1", display: "grid", gap: ".7rem", padding: ".85rem 1rem", borderRadius: "var(--e2e-radius, 10px)", border: "1px solid color-mix(in srgb, var(--e2e-primary, var(--blue)) 22%, transparent)", background: "color-mix(in srgb, var(--e2e-primary, var(--blue)) 6%, transparent)" };
import CodeInput from "./CodeInput";
import { setBlock, useSandboxFirst } from "../lib/firstRun";
import Loading from "./Loading";

// The basic data (name, main address, address, contact person, e-mail and phone numbers) are required. Are they empty when an administrator logs in? Then this wizard opens.
// Everybody who may administer can fill it in; only a superadmin may close it without filling it in (for this session).
const STEPS = [
  ["site", "Website", ["site_name", "company_name", "frontend_url"]],
  ["address", "Adres", ["street", "house_number", "postal_code", "city", "country"]],
  ["contact", "Contact", ["contact_first_name", "contact_last_name", "contact_email", "mobile"]],
  ["agree", "Voorwaarden", ["consent_ok"]],  // the terms of easy2edit: read to the end, then the consent with a code by e-mail or SMS (only when the licence is made now); a superadmin passes it with an @
  ["hosting", "Hosting", ["hosting"]],  // the hosting that goes with the licence (only when there is no licence yet): from the price list
  ["preset", "Standaard installatie", []],  // the standard installation decides what is in use and so what it costs: chosen between the hosting and the costs
  ["ai", "AI-tegoed", []],  // optional: AI credit to buy once the licence is made (it is bought in the next screen, at the payment page); before the costs
  ["trees", "Bomen planten", []],  // easy2edit plants trees with every website (the link with Ecologi is mandatory and always on); the choice and the cost; before the costs
  ["costs", "Kosten", ["license_until"]],
  ["pay", "Betalen", ["pay_ok"]],  // a Stripe subscription (test mode with test keys): the licence is made only after paying
  ["overview", "Overzicht", []],  // the last screen: everything of the licence together, with its number; Save makes it
   // what the website costs, from everything that is in use; the end date of the licence (only when there is no licence yet: it is made by itself)
];
// What is filled in is kept when the form is stopped (closed, left, the browser closed) and comes back the next time; it is cleared when the form was saved. Never the password, the code or the payment.
const DRAFT_FIELDS = ["site_name", "company_name", "frontend_url", "street", "house_number", "postal_code", "city", "country", "contact_first_name", "contact_last_name", "contact_email", "phone", "mobile", "hosting", "renew_months", "preset", "ai_amount"];
const draftKey = (uid) => `e2e_setup_draft:${uid || ""}`;
const loadDraft = (uid) => { try { const x = JSON.parse(localStorage.getItem(draftKey(uid)) || "null"); return x && typeof x === "object" && x.fields && Date.now() - (x.at || 0) < 30 * 864e5 ? x : null; } catch { return null; } };
const saveDraft = (uid, form, step) => { try { const f = {}; DRAFT_FIELDS.forEach((k) => { if (form[k] !== undefined && form[k] !== null && form[k] !== "") f[k] = form[k]; }); if (Object.keys(f).length) localStorage.setItem(draftKey(uid), JSON.stringify({ fields: f, step, at: Date.now() })); } catch { /* no storage */ } };
const clearDraft = (uid) => { try { localStorage.removeItem(draftKey(uid)); } catch { /* no storage */ } };

const SKIP_KEY = "e2e_setup_skipped";
// Only for testing: on this computer (localhost) a superadmin who types a single @ in any field gets all fields filled with made-up data.
// The main address as it is shown in the form: without https:// (the server adds it when it is saved); empty -> the address this website runs on (not on localhost).
const bareUrl = (u) => String(u || "").replace(/^https?:\/\//i, "").replace(/\/+$/, "");
const hostOfSite = () => (typeof window === "undefined" || /^(localhost|127\.|\[::1\])/.test(window.location.hostname) ? "" : window.location.host);
const CHIP = { textAlign: "left", display: "inline-flex", alignItems: "baseline", gap: ".5rem", padding: ".4rem .75rem", borderRadius: 999, cursor: "pointer", font: "inherit", color: "inherit" };  // a choice as a pill (company, contact person)
const TEST_DATA = { site_name: "Testwebsite", company_name: "Testbedrijf BV", frontend_url: "www.testbedrijf.nl", street: "Teststraat", house_number: "12", postal_code: "1234 AB", city: "Utrecht", country: "Nederland",
  contact_first_name: "Test", contact_last_name: "Gebruiker", contact_email: "demo@easy2edit.com", phone: "+31 301234567", mobile: "+31 612345678" };
const isLocal = () => typeof window !== "undefined" && ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);

// A switch that always shows (inline colours, no style of a set can hide it): grey and the knob left = off, theme colour and the knob right = on.
function Toggle({ on, onChange, label, id }) {
  return (
    <button type="button" id={id} role="switch" aria-checked={!!on} aria-label={label} onClick={() => onChange(!on)}
      style={{ flex: "none", position: "relative", width: 50, height: 28, padding: 0, borderRadius: 999, cursor: "pointer", border: `1px solid ${on ? "var(--e2e-primary, #e8803f)" : "#8f8a80"}`, background: on ? "var(--e2e-primary, #e8803f)" : "#b9b4aa", transition: "background .2s" }}>
      <span aria-hidden="true" style={{ position: "absolute", top: 3, left: on ? 25 : 3, width: 20, height: 20, borderRadius: "50%", background: "#fff", boxShadow: "0 1px 3px rgba(0,0,0,.35)", transition: "left .2s" }} />
    </button>
  );
}

export default function SetupWizard() {
  const { user } = useAuth();
  const mods = useModules();
  const first = useSandboxFirst(!!user?.is_staff); // the onboarding done again: the form comes after the first questions (welcome, licence check, terms, sandbox, manual)
  const allowed = !!user && (user.is_staff || canAdmin(user, mods));
  const uid = user?.id;
  const withDraft = (base) => { const dr = loadDraft(uid); return dr ? { ...base, ...dr.fields } : base; };  // what was typed before and not saved comes back
  const [d, setD] = useState(null);
  const [form, setForm] = useState({});
  const [ord, setOrd] = useState({ licence: "", code: "", busy: false, msg: null, used: null });  // "I have an installation code": an order of the easy2edit creator (no payment)
  const [step, setStep] = useState("site");
  const [error, setError] = useState("");
  const [errs, setErrs] = useState({});
  const [busy, setBusy] = useState(false);
  const [closed, setClosed] = useState(false);
  const [costs, setCosts] = useState(null);
  const [termsDoc, setTermsDoc] = useState(null); // the terms and conditions of easy2edit (step Voorwaarden)
  const [termsErr, setTermsErr] = useState(false);
  const [termsRead, setTermsRead] = useState(false); // read to the end: only then the consent is asked
  const termsBox = useRef(null);
  const [presetList, setPresetList] = useState(null); // the standard installations (read when the step is opened)
  const [presetBusy, setPresetBusy] = useState(false);
  const [costInfo, setCostInfo] = useState(false);
  const [upd, setUpd] = useState(null);  // update mode: a module or plugin was switched on or off and the licence price changed: {old, new, delta, number}; the licence is updated with a new agreement
  const [done, setDone] = useState(null);  // the licence that was made: shown when everything is saved
  const [invCode, setInvCode] = useState("");  // the code that confirms paying on account (like the terms)
  const [pay, setPay] = useState({ busy: false, error: "" });  // the payment step (Stripe)
  const [finder, setFinder] = useState({ q: "", busy: false, results: null, entity: null, contacts: null, error: "" });  // the search for a company that is known on the easy2edit server (name, address, postcode or e-mail)
  const [owner, setOwner] = useState({ source: "email", checked: "", status: "", challenge: "", hint: "", code: "", busy: false, error: "" });  // the contact e-mail is known on the easy2edit server: "" | "found" | "code" | "done"
  const [consent, setConsent] = useState({ method: "email", sent: false, busy: false, error: "", shown: "" });  // the consent with the licence: a code (000-000) by e-mail or SMS
  const [forced, setForced] = useState(false);  // opened again by hand (button on the Basisgegevens page), also when everything is filled in

  useEffect(() => {
    if (!allowed) return;
    try { if (sessionStorage.getItem(SKIP_KEY)) { setClosed(true); return; } } catch { /* no storage */ }
    api("/system/setup/").then((r) => { setD(r); setForm(withDraft({ ...(r.settings || {}), frontend_url: bareUrl(r.settings?.frontend_url) || hostOfSite(), license_until: r.license_until || "", renew_months: r.renew_months || 12, hosting: r.hosting_current || r.hosting_default || "shared", consent_ok: r.consent_ok && !user?.is_staff ? "1" : "", pay_ok: r.pay?.ok && !user?.is_staff ? "1" : "" })); { const dr = loadDraft(uid); if (dr && ["site", "address", "contact"].includes(dr.step)) setStep(dr.step); } }).catch(() => {});
  }, [allowed]);

  useEffect(() => {
    if (!allowed) return undefined;
    const again = (to, detail) => (detail?.mode === "update" ? api("/system/license/update/reset/", { method: "POST", body: {} }).catch(() => {}) : Promise.resolve()).then(() => api("/system/setup/")).then((r) => { setD(r); setForm(withDraft({ ...(r.settings || {}), frontend_url: bareUrl(r.settings?.frontend_url) || hostOfSite(), license_until: r.license_until || "", renew_months: r.renew_months || 12, hosting: r.hosting_current || r.hosting_default || "shared", consent_ok: r.consent_ok && !user?.is_staff ? "1" : "", pay_ok: r.pay?.ok && !user?.is_staff ? "1" : "" })); setErrs({}); setError(""); setUpd(detail?.mode === "update" ? detail.change : null); setStep(detail?.mode === "update" ? "costs" : typeof to === "string" ? to : "site"); setClosed(false); setForced(true); }).catch(() => {});
    const onOpen = (e) => again(undefined, e?.detail);
    window.addEventListener("open-setup-wizard", onOpen);
    try { // back from Stripe: is the session paid? Then the wizard goes on with the agreement
      const qs = new URLSearchParams(window.location.search);
      if (qs.get("setup_paid") && qs.get("session_id")) {
        window.history.replaceState(null, "", window.location.pathname);
        api("/system/setup/pay/confirm/", { method: "POST", body: { session_id: qs.get("session_id") } }).then(() => again("overview")).catch((e) => { again("pay").then(() => setError(errorText(e))); });
      } else if (qs.get("setup_cancel")) { window.history.replaceState(null, "", window.location.pathname); again("pay"); }
    } catch { /* no address bar */ }
    try { if (sessionStorage.getItem("e2e_open_setup")) { sessionStorage.removeItem("e2e_open_setup"); again(); } } catch { /* no storage */ }  // asked for on another page (the licence question): open now
    return () => window.removeEventListener("open-setup-wizard", onOpen);
  }, [allowed]);

  useEffect(() => { // the hosting options come from the price list: read them again when they are not there (an older answer of the server)
    if (step === "hosting" && d && !(d.hosting_options || []).length) api("/system/setup/").then((r) => { setD(r); setForm((f) => ({ ...f, hosting: f.hosting || r.hosting_default || "shared" })); }).catch(() => {});
  }, [step, d]); // eslint-disable-line react-hooks/exhaustive-deps

  // The terms: the chosen language, then Dutch and English when that one is empty. A failed or empty answer is never kept: it is asked again (a few times by itself, or with the button).
  const loadTerms = async () => {
    setTermsErr(false);
    for (let i = 0; i < 3; i += 1) {
      for (const lang of [...new Set([getLanguage(), "nl", "en"])]) {
        try { const r = await api(`/system/terms/?lang=${lang}`); if (r?.body) { setTermsDoc(r); return; } } catch { /* try the next one */ }
      }
      await new Promise((r) => setTimeout(r, 800));
    }
    setTermsDoc(null); setTermsErr(true);
  };
  useEffect(() => { // the terms of easy2edit for the step Voorwaarden
    if (step !== "agree" || termsDoc?.body) return;
    loadTerms();
  }, [step]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // a text that fits without scrolling counts as read
    const el = termsBox.current;
    if (step === "agree" && el && termsDoc && el.scrollHeight <= el.clientHeight + 8) setTermsRead(true);
  }, [step, termsDoc]);
  useEffect(() => { // the password of the contact person (made a user with admin rights when the licence is made): a new one for the overview
    if (step === "overview" && d?.needs_license && !form.contact_password) api("/system/setup/password/").then((r) => setForm((f) => ({ ...f, contact_password: r.password }))).catch(() => {});
  }, [step, d?.needs_license]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // the standard installations with their price: for the step "Standaard installatie" (administrators see the ones that were released for them)
    if (step !== "preset" || presetList) return;
    api("/system/presets/").then((l) => { const list = user?.is_staff ? l : l.filter((x) => x.admin); setPresetList(list); setForm((f) => ({ ...f, preset: f.preset || (list.find((x) => x.active) || list[0] || {}).key || "" })); /* the one in use; nothing known: the first one */ }).catch(() => setPresetList([]));
  }, [step]); // eslint-disable-line react-hooks/exhaustive-deps

  const [aiInfo, setAiInfo] = useState(null); // the offer of AI credit (the slider): read when the step "AI-tegoed" is opened
  useEffect(() => {
    if (step !== "ai" || aiInfo) return;
    api("/ai/me/").then(setAiInfo).catch(() => setAiInfo({ module: false }));
  }, [step]); // eslint-disable-line react-hooks/exhaustive-deps
  const [treesInfo, setTreesInfo] = useState(null);
  const [treesOn, setTreesOn] = useState(true);
  useEffect(() => {
    if (step !== "trees" || treesInfo) return;
    api("/ecologi/onboarding/").then((r) => { setTreesInfo(r); setTreesOn(!r.asked || r.linked); }).catch(() => setTreesInfo({ error: true, per_tree: 0.8, service_fee: 0, currency: "EUR", examples: [] }));
  }, [step]); // eslint-disable-line react-hooks/exhaustive-deps
  const chooseTrees = async (on) => { setTreesOn(on); try { await api("/ecologi/onboarding/", { method: "POST", body: { choice: on ? "yes" : "no" } }); } catch { /* shown again at the next login (onboarding) */ } };
  const setAiAmount = (v) => { setForm((f) => ({ ...f, ai_amount: v ? String(v) : "" })); try { if (v) sessionStorage.setItem("e2e_ai_amount", String(v)); else sessionStorage.removeItem("e2e_ai_amount"); } catch {} };

  useEffect(() => { // the costs of everything that is in use (read when the tab is opened)
    if ((step === "costs" || step === "pay" || step === "overview") && !costs) api("/system/license/usage/").then(setCosts).catch(() => setCosts({ items: [], error: true }));
  }, [step]); // eslint-disable-line react-hooks/exhaustive-deps

  // what is known about the logged in person (the server's suggestion, and the profile of the login itself) is read in when a step is shown: only the fields that are still empty
  useEffect(() => {
    if (!d?.needed && !forced) return;
    const known = { contact_first_name: user?.first_name, contact_last_name: user?.last_name, contact_email: user?.email, mobile: user?.phone, ...(d.suggest || {}) };
    setForm((f) => {
      const o = { ...f };
      STEPS.find((x) => x[0] === step)[2].forEach((k) => { if (!String(o[k] || "").trim() && String(known[k] || "").trim()) o[k] = String(known[k]).trim(); });
      return o;
    });
  }, [step, d, user, forced]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {  // a superadmin: the code is filled in at once (nothing is sent, nothing is pressed)
    if (step === "agree" && user?.is_staff && !upd && form.consent_ok !== "1" && !form.consent_code) setForm((f) => ({ ...f, consent_code: "000-000" }));
  }, [step, user?.is_staff, upd, form.consent_ok, form.consent_code]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {  // a superadmin: the code for paying on account is filled in at once
    if (step === "pay" && user?.is_staff && form.pay_invoice === "1" && form.pay_ok !== "1" && !invCode) setInvCode("000-000");
  }, [step, user?.is_staff, form.pay_invoice, form.pay_ok, invCode]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {  // everything that is filled in is kept (also when the form is stopped)
    if (!allowed || !d || closed || done || upd) return undefined;
    const t = setTimeout(() => saveDraft(uid, form, step), 400);
    return () => clearTimeout(t);
  }, [form, step, allowed, d, closed, done, upd, uid]);
  const waiting = !forced && !done && (first.welcomeOpen || first.licenseMessageOpen || (user?.is_staff && !first.known)); // the very first question (colour) and the licence message come before the form
  const shown = !!allowed && !closed && !!(d?.needed || forced || done) && typeof document !== "undefined" && !waiting;
  useEffect(() => { // while the form (where the licence is made) or the screen "licence made" is open, the terms, the AI and the rest wait for it; they follow when it is closed
    setBlock("setup", shown);
    return () => setBlock("setup", false);
  }, [shown]);
  if (!shown) return null;
  const again = !upd && !!d && !d.needs_license;  // the onboarding done again with a licence: the same screens, the hosting and the payment period can be changed (the price update follows after saving)
  const steps = upd ? STEPS.filter((x) => ["costs", "agree", "pay", "overview"].includes(x[0])).map((x) => (x[0] === "costs" ? [x[0], x[1], []] : x)) : STEPS.filter((x) => (x[0] !== "trees" || user?.is_staff)).filter((x) => (x[0] !== "hosting" && x[0] !== "agree" && x[0] !== "pay" && x[0] !== "overview") || (d.needs_license && (x[0] !== "pay" || d.pay?.provider || user?.is_staff || user?.is_superadmin_plus)) || (again && x[0] === "hosting")).map((x) => ((x[0] === "costs" && !d.needs_license) || (again && x[0] === "hosting") ? [x[0], x[1], []] : x));
  const hostOpt = d.needs_license ? (d.hosting_options || []).find((o) => o.key === form.hosting) : null;  // the chosen hosting: a line of the price (not in the base price)
  const hostPrice = hostOpt ? Number(hostOpt.price) : 0;
  const set = (k) => (e) => { setForm((f) => ({ ...f, [k]: e.target.value })); setErrs((x) => ({ ...x, [k]: "" })); };
  const empty = (k) => !String(form[k] || "").trim();
  const stepIdx = steps.findIndex((s) => s[0] === step);
  const stepDone = (s) => !steps.find((x) => x[0] === s)[2].some(empty);
  const checkStep = () => {
    const bad = {};
    steps[stepIdx][2].forEach((k) => { if (empty(k)) bad[k] = tx("Dit veld is verplicht."); });
    setErrs((x) => ({ ...x, ...bad }));
    return !Object.keys(bad).length;
  };
  // what is known about the logged in person is read when you go to a step: only the fields that are still empty
  const fill = (key) => setForm((f) => { const o = { ...f }; steps.find((s) => s[0] === key)[2].forEach((k) => { if (!String(o[k] || "").trim() && d.suggest?.[k]) o[k] = d.suggest[k]; }); return o; });
  const next = async () => {
    if (!checkStep()) return;
    if (step === "preset" && form.preset && presetList && !(presetList.find((x) => x.key === form.preset) || {}).active) {  // another installation than the one in use: it is set now, so the costs follow it (no data is removed)
      setPresetBusy(true); setError("");
      try { await api(`/system/presets/${form.preset}/apply/`, { method: "POST", body: { overwrite_pages: false } }); setCosts(null); await api("/system/presets/").then((l) => setPresetList(user?.is_staff ? l : l.filter((x) => x.admin))).catch(() => {}); window.dispatchEvent(new Event("presets-changed")); }
      catch (e) { setError(errorText(e)); setPresetBusy(false); return; }
      setPresetBusy(false);
    }
    const n = steps[stepIdx + 1][0]; fill(n); setStep(n);
  };
  const saveUpdate = async () => {  // update mode: the licence runs on with the new price (same number)
    setBusy(true); setError("");
    try { const r = await api("/system/license/update/", { method: "POST", body: {} }); setForced(false); setUpd(null); window.dispatchEvent(new Event("setup-saved")); setDone({ ...r.license, updated: true, old: r.old, new: r.new }); }
    catch (e) { setError(errorText(e)); if (e?.data?.errors?.consent) setStep("agree"); else if (e?.data?.errors?.pay) setStep("pay"); }
    setBusy(false);
  };
  const changeHostingAndUpdate = async (before) => {  // the hosting or the period changed: it is set, then the update screen (agreement and payment) shows the new price; cancelling puts it back
    try {
      const h = await api("/system/license/hosting/", { method: "POST", body: { hosting: form.hosting || "", renew_months: Number(form.renew_months) || 12 } });
      const c = await api("/system/license/change/");
      setForced(false); setClosed(true); setBusy(false);
      window.dispatchEvent(new Event("setup-saved"));
      if (c?.changed) window.dispatchEvent(new CustomEvent("open-setup-wizard", { detail: { mode: "update", change: { ...c, hosting_prev: h.prev } } }));
      else window.location.reload();
    } catch (e) { setError(errorText(e)); setBusy(false); }
  };
  const save = async () => {
    if (upd) return saveUpdate();
    if (!checkStep()) return;
    setBusy(true); setError("");
    const hostChanged = again && ((form.hosting || "") !== (d.hosting_current || "") || Number(form.renew_months) !== Number(d.renew_months || 12));  // (hosting or period of the licence that is there)
    try { const r = await api("/system/setup/", { method: "PUT", body: form }); setD(r); if (!r.needed && hostChanged) { await changeHostingAndUpdate(d); return; } if (r.needed) setError(tx("Niet alle verplichte velden zijn ingevuld.")); else { clearDraft(uid); setForced(false); window.dispatchEvent(new Event("setup-saved")); /* the last screen: "Voltooid" with "Afronden en verder gaan" (also when the licence was there already or the onboarding is done again); the reload that follows brings the next steps (terms, installation, AI, design wizard) */ setDone(r.license?.number && d.needs_license ? r.license : { finished: true, number: r.license?.number || "", client: form.company_name, main_url: form.frontend_url, valid_until: r.license?.valid_until }); } }
    catch (e) {
      const bad = Object.fromEntries(Object.entries(e?.data?.errors || {}).map(([k, v]) => [k, tx(v)]));  // each message in the chosen language
      setError(Object.keys(bad).length ? Object.values(bad).join(" ") : errorText(e));
      setErrs(bad);
      const first = bad.consent ? steps.find((s) => s[0] === "agree") : steps.find((s) => s[2].some((k) => bad[k]));
      if (first) setStep(first[0]);
    }
    setBusy(false);
  };
  const closeWizard = () => { // closing the update screen before it is finished: the decision is undone (the switched module or plugin goes back) and the code and payment are cleared
    if (upd) { const c = upd; setUpd(null); api("/system/license/update/reset/", { method: "POST", body: {} }).catch(() => {}); revertSwitch(c); }
    setForced(false); setClosed(true);
  };
  const skip = () => { try { sessionStorage.setItem(SKIP_KEY, "1"); } catch { /* no storage */ } setClosed(true); };
  // the fields are the form components of the set (ui-form-fields): e2e-field, e2e-label, e2e-input, e2e-error
  const field = (k, label, { type = "text", span, ...rest } = {}) => (
    <div key={k} className="e2e-field" style={span ? { gridColumn: span } : undefined}>
      <label className="e2e-label" htmlFor={`sw-${k}`}><span>{label} <span style={{ color: "var(--e2e-danger)" }} aria-hidden="true">*</span></span></label>
      <input id={`sw-${k}`} className={`e2e-input${errs[k] ? " e2e-input--error" : ""}`} type={type} value={form[k] || ""} onChange={set(k)} aria-invalid={errs[k] ? "true" : undefined} aria-required="true" {...rest} />
      {errs[k] && <span className="e2e-error">{errs[k]}</span>}
    </div>
  );
  const phoneField = (k, label, req) => (
    <div key={k} className="e2e-field">
      <label className="e2e-label" htmlFor={`sw-${k}`}><span>{label}{req && <> <span style={{ color: "var(--e2e-danger)" }} aria-hidden="true">*</span></>}</span></label>
      <PhoneInput id={`sw-${k}`} value={form[k] || ""} onChange={(v) => { setForm((f) => ({ ...f, [k]: v })); setErrs((x) => ({ ...x, [k]: "" })); }} invalid={!!errs[k]} required={req} />
      {errs[k] && <span className="e2e-error">{errs[k]}</span>}
    </div>
  );
  const pct = Math.round((steps.filter((s) => stepDone(s[0])).length / steps.length) * 100);
  // the consent: send a code, check it (the code has the form 000-000)
  const canMail = !!d.consent_methods?.email || (isLocal() && user?.is_staff), canSms = !!d.consent_methods?.sms || (isLocal() && user?.is_staff);
  const startPay = async () => {
    setPay({ busy: true, error: "" });
    try { const r = await api("/system/setup/pay/", { method: "POST", body: form }); window.location.assign(r.url); }
    catch (e) { setPay({ busy: false, error: errorText(e) }); }
  };
  const payTest = async () => { // only for testing, on localhost: as if it was paid
    setPay({ busy: true, error: "" });
    try { await api("/system/setup/pay/test/", { method: "POST", body: {} }); setForm((f) => ({ ...f, pay_ok: "1" })); setPay({ busy: false, error: "" }); } catch (e) { setPay({ busy: false, error: errorText(e) }); }
  };
  const payNone = async () => { // not paying: a warning first; the licence then runs for a short time only
    if (!(await confirmDialog(tx("Als je niet betaalt, gaat je website binnenkort in free mode. Wil je toch doorgaan zonder te betalen?"), { okLabel: tx("Toch doorgaan"), cancelLabel: tx("Annuleren") }))) return;
    setPay({ busy: true, error: "" });
    try { await api("/system/setup/pay/none/", { method: "POST", body: { hosting: form.hosting, renew_months: form.renew_months } }); setForm((f) => ({ ...f, pay_ok: "1", pay_none_done: "1", pay_invoice_done: "" })); setPay({ busy: false, error: "" }); }
    catch (e) { setPay({ busy: false, error: errorText(e) }); }
  };
  const payUpdate = async (choice) => { // update mode: after the code, the new amount is confirmed (paid the way the licence is paid) or not paid
    if (choice === "none" && !(await confirmDialog(tx("Als je niet betaalt, gaat je website binnenkort in free mode. Wil je toch doorgaan zonder te betalen?"), { okLabel: tx("Toch doorgaan"), cancelLabel: tx("Annuleren") }))) return;
    setPay({ busy: true, error: "" });
    try { await api("/system/license/update/pay/", { method: "POST", body: { choice } }); setForm((f) => ({ ...f, pay_ok: "1", pay_none_done: choice === "none" ? "1" : "" })); setPay({ busy: false, error: "" }); }
    catch (e) { setPay({ busy: false, error: errorText(e) }); }
  };
  const downloadPdf = async () => { // the licence overview as a PDF (with the easy2edit logo)
    setPay((p) => ({ ...p, error: "" }));
    try { await downloadPost("/system/setup/pdf/", { ...form, lang: getLanguage(), pay: form.pay_none_done === "1" ? "none" : form.pay_invoice_done === "1" ? "invoice" : form.pay_ok === "1" ? "stripe" : "open" }, `easy2edit-licence-${(upd ? upd.number : d.license_number) || ""}.pdf`.replace("-.pdf", ".pdf")); }
    catch (e) { setPay((p) => ({ ...p, error: errorText(e) })); }
  };
  const payInvoice = async () => { // a superadmin: the licence is paid on account (an invoice)
    setPay({ busy: true, error: "" });
    try { await api("/system/setup/pay/invoice/", { method: "POST", body: { hosting: form.hosting, renew_months: form.renew_months } }); setForm((f) => ({ ...f, pay_ok: "1", pay_invoice_done: "1", pay_none_done: "" })); setPay({ busy: false, error: "" }); }
    catch (e) { setPay({ busy: false, error: errorText(e) }); }
  };
  const typeInvCode = (raw) => { let v = String(raw || "").replace(/\D/g, "").slice(0, 6); v = v.length > 3 ? `${v.slice(0, 3)}-${v.slice(3)}` : v; setInvCode(v); setPay((p) => ({ ...p, error: "" })); };
  const confirmInvoice = async (bypass) => {  // paying on account must be confirmed with a code, like the terms; a superadmin can bypass (the code is filled in already)
    setPay({ busy: true, error: "" });
    try { await api("/system/setup/consent/verify/", { method: "POST", body: { code: bypass || (user?.is_staff && invCode === "000-000") ? "@" : invCode } }); }
    catch (e) { setPay({ busy: false, error: errorText(e) }); return; }
    await payInvoice();
  };
  const method = canMail && (consent.method === "email" || !canSms) ? "email" : "sms";  // SMS only when the SMS service (API keys) is on
  const sendCode = async () => {
    setConsent((c) => ({ ...c, busy: true, error: "" }));
    try {
      const to = method === "email" ? form.contact_email : String(form.mobile || "").replace(/[\s-]/g, "");
      const r = await api("/system/setup/consent/", { method: "POST", body: { method, to } });
      setConsent((c) => ({ ...c, busy: false, sent: true, shown: r.code || "" }));
      return r.code || "";
    } catch (e) { setConsent((c) => ({ ...c, busy: false, error: errorText(e) })); return ""; }
  };
  const checkCode = async (code) => {
    setConsent((c) => ({ ...c, busy: true, error: "" }));
    try { await api("/system/setup/consent/verify/", { method: "POST", body: { code } }); setForm((f) => ({ ...f, consent_ok: "1" })); setErrs((x) => ({ ...x, consent_ok: "" })); setConsent((c) => ({ ...c, busy: false })); }
    catch (e) { setConsent((c) => ({ ...c, busy: false, error: errorText(e) })); }
  };
  const typeCode = async (raw) => {  // raw: the digits from the code boxes, or "@" (a superadmin shortcut)
    let v = raw;
    if (v === "@" && user?.is_staff) {  // a superadmin passes the code with an @ (also on a live website): approved at once
      setConsent((c) => ({ ...c, busy: true, error: "" }));
      try { await api("/system/setup/consent/verify/", { method: "POST", body: { code: "@" } }); setForm((f) => ({ ...f, consent_code: "000-000", consent_ok: "1" })); setErrs((x) => ({ ...x, consent_ok: "" })); setConsent((c) => ({ ...c, busy: false })); }
      catch (err) { setConsent((c) => ({ ...c, busy: false, error: errorText(err) })); }
      return;
    }
    if (v === "@" && user?.is_staff && isLocal()) { const c = consent.shown || await sendCode(); if (c) setForm((f) => ({ ...f, consent_code: c, consent_ok: "" })); return; }  // only for testing on this computer: an @ puts the code in the field (not approved yet: that happens with Next)
    v = v.replace(/\D/g, "").slice(0, 6);
    v = v.length > 3 ? `${v.slice(0, 3)}-${v.slice(3)}` : v;
    setForm((f) => ({ ...f, consent_code: v }));
    if (v.length === 7) checkCode(v);
  };
  const OWNER_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
  const lookupOwner = async () => {  // the contact e-mail is left: is it known on the easy2edit server already?
    const email = String(form.contact_email || "").trim().toLowerCase();
    if (!OWNER_RE.test(email) || email === owner.checked || d?.license_server?.mode !== "linked") return;
    setOwner({ source: "email", checked: email, status: "", challenge: "", hint: "", code: "", busy: false, error: "" });
    try { const r = await api("/system/setup/owner/lookup/", { method: "POST", body: { email } }); if (r.exists) setOwner((o) => (o.checked === email ? { ...o, status: "found" } : o)); } catch { /* the form never waits for this */ }
  };
  const searchCompanies = async () => {  // the search field next to the company name: name, address, postcode or e-mail address (a part is enough)
    const q = String(finder.q || "").trim();
    if (q.length < 3) return;
    setOwner({ source: "entity", checked: "", status: "", challenge: "", hint: "", code: "", busy: false, error: "" });
    setFinder((f) => ({ ...f, busy: true, results: null, entity: null, contacts: null, fromAddress: false, error: "" }));
    try { const r = await api("/system/setup/owner/search/", { method: "POST", body: { q } }); setFinder((f) => ({ ...f, busy: false, results: r.results || [] })); }
    catch (e) { setFinder((f) => ({ ...f, busy: false, results: [], error: errorText(e) })); }
  };
  const kvkOk = !!(user?.is_staff || user?.is_superadmin_plus);  // the KVK button: only for a superadmin and a superadmin+
  const fillFromKvk = (f) => {  // a company chosen in the KVK popup: the name and the address (the KVK wins), phone, e-mail and website only where nothing is filled in yet
    const v = (x) => String(x || "").trim();
    setForm((o) => ({ ...o, company_name: v(f.company_name) || o.company_name, street: v(f.street) || o.street, house_number: v(f.house_number) || o.house_number, postal_code: v(f.postal_code) || o.postal_code,
      city: v(f.city) || o.city, country: v(f.country) || o.country || "Nederland", phone: o.phone || v(f.phone), contact_email: o.contact_email || v(f.email), frontend_url: o.frontend_url || v(f.website).replace(/^https?:\/\//i, "").replace(/\/+$/, "") }));
    setErrs((x) => ({ ...x, company_name: "", street: "", house_number: "", postal_code: "", city: "", country: "" }));
    if (v(f.postal_code) && v(f.house_number)) lookupAddress({ postal_code: v(f.postal_code).replace(/\s/g, ""), house_number: v(f.house_number) });
  };
  const useOrder = async () => {  // the licence key and the installation code of the easy2edit creator: everything of the order is filled in, and no payment is needed
    setOrd((o) => ({ ...o, busy: true, msg: null }));
    try {
      const r = await api("/system/setup/order/", { method: "POST", body: { licence: ord.licence, code: ord.code } });
      const fresh = await api("/system/setup/").catch(() => null);
      if (fresh) setD(fresh);
      const filled = Object.fromEntries(Object.entries(r.fields || {}).filter(([, v]) => String(v || "").trim()));
      setForm((f) => ({ ...f, ...filled, frontend_url: bareUrl(filled.frontend_url || f.frontend_url), hosting: r.hosting || f.hosting, renew_months: r.renew_months || f.renew_months, license_until: r.license_until || f.license_until, preset: r.preset || f.preset, pay_ok: "1" }));
      setErrs({});
      setOrd((o) => ({ ...o, busy: false, used: r, msg: { ok: true, text: tx("De gegevens van de order zijn ingevuld. Je hoeft niet te betalen; de licentie krijgt sleutel {0}.", r.licence) } }));
    } catch (e) { setOrd((o) => ({ ...o, busy: false, msg: { ok: false, text: errorText(e) } })); }
  };
  const orderBox = d?.needs_license && !upd && (
    <div style={{ ...FIND_BOX, gridColumn: "1 / -1" }}>
      <strong style={{ fontSize: ".9rem" }}>{tx("Ik heb een installatiecode")}</strong>
      <small className="muted">{tx("Heb je van je reseller of van easy2edit een licentiesleutel en een installatiecode gekregen? Vul ze hier in: je gegevens, de installatie en de hosting worden ingevuld en je hoeft niet te betalen.")}</small>
      <div style={{ display: "flex", gap: ".5rem", flexWrap: "wrap", alignItems: "stretch" }}>
        <input className="e2e-input" style={{ flex: "2 1 220px", minWidth: 0, fontFamily: "ui-monospace, monospace" }} placeholder="XXXX-XXXX-XXXX-XXXX" aria-label={tx("Licentiesleutel")} value={ord.licence} onChange={(e) => setOrd((o) => ({ ...o, licence: e.target.value.toUpperCase() }))} autoComplete="off" />
        <input className="e2e-input" style={{ flex: "1 1 110px", minWidth: 0, fontFamily: "ui-monospace, monospace" }} placeholder="000-000" aria-label={tx("Installatiecode")} inputMode="numeric" value={ord.code} onChange={(e) => { const dg = e.target.value.replace(/\D/g, "").slice(0, 6); setOrd((o) => ({ ...o, code: dg.length > 3 ? `${dg.slice(0, 3)}-${dg.slice(3)}` : dg })); }} autoComplete="off" />
        <button type="button" className="btn" disabled={ord.busy || ord.licence.replace(/[^A-Z0-9]/g, "").length !== 16 || ord.code.length !== 7} onClick={useOrder}>{ord.busy ? tx("Bezig…") : tx("Gebruiken")}</button>
      </div>
      {ord.msg && <div className={ord.msg.ok ? "alert ok" : "alert"} style={{ margin: 0 }}>{ord.msg.text}</div>}
    </div>
  );
  const kvkRow = kvkOk && (  // the KVK button with what it does, in the tinted search panel of the step
    <div style={{ display: "flex", alignItems: "center", gap: ".75rem", flexWrap: "wrap" }}>
      <KvkSearch canEdit asButton noPersons initial={form.company_name} onFill={fillFromKvk} />
      <span className="e2e-hint" style={{ flex: "1 1 16rem", margin: 0 }}>{tx("Zoek het bedrijf in het Handelsregister van de KVK: naam en adres worden ingevuld (alleen voor superadmins).")}</span>
    </div>
  );

  const lookupAddress = async (r) => {  // the chosen address: does a company of the easy2edit server have it already? Then the contact person can be chosen from the linked names
    if (!["linked", "server"].includes(d?.license_server?.mode)) return;
    setOwner({ source: "entity", checked: "", status: "", challenge: "", hint: "", code: "", busy: false, error: "" });
    setFinder((f) => ({ ...f, results: null, entity: null, contacts: null, fromAddress: false, error: "" }));
    try {
      const x = await api("/system/setup/owner/address/", { method: "POST", body: { street: r.street || "", house_number: r.house_number || "", postal_code: r.postal_code || "", city: r.city || "" } });
      if ((x.results || []).length) { setFinder((f) => ({ ...f, results: x.results, fromAddress: true })); if (x.results.length === 1) pickCompany(x.results[0]); }  // one company: its linked persons are shown at once
    } catch { /* the form never waits for this */ }
  };
  const pickCompany = async (c) => {  // a company of the results: who is the contact person? (the names that are linked to it)
    setOwner({ source: "entity", checked: "", status: "", challenge: "", hint: "", code: "", busy: false, error: "" });
    setFinder((f) => ({ ...f, entity: c, contacts: null, busy: true, error: "" }));
    try { const r = await api("/system/setup/owner/contacts/", { method: "POST", body: { entity: String(c.id) } }); setFinder((f) => ({ ...f, busy: false, contacts: r.contacts || [] })); }
    catch (e) { setFinder((f) => ({ ...f, busy: false, contacts: [], error: errorText(e) })); }
  };
  const pickContact = async (c, u) => {  // the contact person is chosen: the code goes to that person
    setOwner({ source: "entity", checked: String(c.id), entity: c.id, user: u.id, status: "found", challenge: "", hint: "", code: "", busy: true, error: "" });
    try { const r = await api("/system/setup/owner/send/", { method: "POST", body: { entity: String(c.id), user: String(u.id) } }); setOwner((o) => ({ ...o, busy: false, status: "code", challenge: r.challenge, hint: r.hint, code: "" })); }
    catch (e) { setOwner((o) => ({ ...o, busy: false, status: "found", error: errorText(e) })); }
  };
  const sendOwnerCode = async () => {
    setOwner((o) => ({ ...o, busy: true, error: "" }));
    try { const r = await api("/system/setup/owner/send/", { method: "POST", body: owner.source === "company" ? { company: owner.checked } : { email: owner.checked } }); setOwner((o) => ({ ...o, busy: false, status: "code", challenge: r.challenge, hint: r.hint, code: "" })); }
    catch (e) { setOwner((o) => ({ ...o, busy: false, error: errorText(e) })); }
  };
  const typeOwnerCode = async (raw) => {
    let v = String(raw || "").replace(/\D/g, "").slice(0, 6);
    v = v.length > 3 ? `${v.slice(0, 3)}-${v.slice(3)}` : v;
    setOwner((o) => ({ ...o, code: v, error: "" }));
    if (v.length !== 7) return;
    setOwner((o) => ({ ...o, busy: true }));
    try {
      const r = await api("/system/setup/owner/fetch/", { method: "POST", body: { challenge: owner.challenge, code: v } });
      setForm((f) => ({ ...f, ...(r.fields || {}) }));  // the data of the person and the company fill the form
      setErrs({});
      setOwner((o) => ({ ...o, busy: false, status: "done" }));
    } catch (e) { setOwner((o) => ({ ...o, busy: false, code: "", error: errorText(e) })); }
  };
  const co = owner.source !== "email";
  const ownerBox = owner.status ? (
    <div className="e2e-stack" data-easy2edit-tag="ui-alerts" style={owner.source === "entity" ? { gap: ".4rem" } : { gridColumn: "1 / -1", gap: ".6rem", padding: ".75rem .9rem", border: "1px solid var(--e2e-border, #e5e0d8)", borderRadius: "var(--e2e-radius, 10px)" }}>
      {owner.status === "none" && <span className="e2e-hint">{owner.error || tx("Dit bedrijf is niet gevonden bij easy2edit. Vul de gegevens zelf in.")}</span>}
      {owner.status === "found" && owner.source === "entity" && (owner.error ? <span className="e2e-error">{owner.error}</span> : <span className="e2e-hint">{tx("Bezig…")}</span>)}
      {owner.status === "found" && owner.source !== "entity" && <>
        <strong>{co ? tx("Dit bedrijf is al bekend bij easy2edit.") : tx("Dit e-mailadres is al bekend bij easy2edit.")}</strong>
        <span className="e2e-hint">{co ? `${tx("Wil je alle gegevens overnemen? Je krijgt eerst een code per e-mail, die gaat naar")} ${owner.hint}.` : tx("Wil je de gegevens downloaden en laten invullen? Je krijgt eerst een code per e-mail.")}</span>
        {owner.error && <span className="e2e-error">{owner.error}</span>}
        <div><button type="button" className="btn primary" disabled={owner.busy} onClick={sendOwnerCode}>{co ? tx("Alles overnemen") : tx("Gegevens downloaden")}</button></div>
      </>}
      {owner.status === "code" && <>
        <span className="e2e-hint">{tx("De code is verstuurd naar")} {owner.hint}. {tx("Vul de code in om de gegevens in te vullen.")}</span>
        <CodeInput value={owner.code} onChange={typeOwnerCode} invalid={!!owner.error} label={tx("Code")} />
        {owner.error && <span className="e2e-error">{owner.error}</span>}
      </>}
      {owner.status === "done" && <span className="e2e-hint"><IconCheck width={14} height={14} style={{ verticalAlign: "-2px", marginRight: ".3rem" }} />{tx("De gegevens zijn ingevuld. Controleer ze en pas ze zo nodig aan.")}</span>}
    </div>
  ) : null;
  const foundBlock = (finder.results || owner.source === "entity") && (finder.results || owner.status) && (
                  <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: ".5rem", padding: ".55rem .8rem", border: "1px solid color-mix(in srgb, var(--e2e-primary, var(--blue)) 28%, var(--e2e-border, #e5e0d8))", borderRadius: "var(--e2e-radius, 10px)", background: "color-mix(in srgb, var(--e2e-primary, var(--blue)) 6%, var(--e2e-bg, #fff))" }}>
                    {finder.fromAddress && finder.results?.length > 0 && <span className="e2e-hint"><strong>{tx("Dit adres staat al bij easy2edit.")}</strong> {tx("Is dit jouw bedrijf? Kies het bedrijf en daarna de contactpersoon, dan vullen we de gegevens in.")}</span>}
                    {finder.results && <>
                      {finder.error && <span className="e2e-error">{finder.error}</span>}
                      {!finder.results.length && !finder.error && <span className="e2e-hint">{tx("Geen bedrijf gevonden bij easy2edit. Vul de gegevens zelf in.")}</span>}
                      {(finder.results.length > 0 || (finder.entity && finder.contacts)) && <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".6rem 1.8rem" }}>
                      {finder.results.length > 0 && (
                        <div style={{ display: "inline-flex", flexWrap: "wrap", alignItems: "center", gap: ".5rem" }}>
                          <span className="e2e-hint" style={{ fontSize: ".72rem", fontWeight: 700, letterSpacing: ".05em", textTransform: "uppercase", opacity: .65 }}>{tx("Bedrijf")}</span>
                          {finder.results.map((c) => {
                            const on = finder.entity?.id === c.id;
                            return <button key={c.id} type="button" onClick={() => pickCompany(c)} aria-pressed={on} style={{ ...CHIP, border: `1px solid ${on ? "var(--e2e-primary, var(--blue))" : "var(--e2e-border, #e5e0d8)"}`, background: on ? "color-mix(in srgb, var(--e2e-primary, var(--blue)) 16%, var(--e2e-bg, #fff))" : "var(--e2e-bg, #fff)" }}><strong>{c.name}</strong>{c.city && <span className="e2e-hint">{c.city}</span>}</button>;
                          })}
                        </div>
                      )}
                      {finder.entity && finder.contacts && (
                        <div style={{ display: "inline-flex", flexWrap: "wrap", alignItems: "center", gap: ".5rem" }} title={tx("Wie ben jij? Kies de contactpersoon van {0}", finder.entity.name)}>
                          <span className="e2e-hint" style={{ fontSize: ".72rem", fontWeight: 700, letterSpacing: ".05em", textTransform: "uppercase", opacity: .65 }}>{tx("Contactpersoon")}</span>
                          {!finder.contacts.length && <span className="e2e-hint">{tx("Er zijn geen personen aan dit bedrijf gekoppeld.")}</span>}
                          {finder.contacts.map((u) => <button key={u.id} type="button" disabled={owner.busy} onClick={() => pickContact(finder.entity, u)} aria-pressed={owner.user === u.id && owner.source === "entity"} style={{ ...CHIP, border: `1px solid ${owner.user === u.id && owner.source === "entity" ? "var(--e2e-primary, var(--blue))" : "var(--e2e-border, #e5e0d8)"}`, background: owner.user === u.id && owner.source === "entity" ? "color-mix(in srgb, var(--e2e-primary, var(--blue)) 16%, var(--e2e-bg, #fff))" : "var(--e2e-bg, #fff)" }}><strong>{u.name}</strong></button>)}
                        </div>
                      )}
                      </div>}
                    </>}
                    {owner.source === "entity" && ownerBox}
                  </div>
                );
  const go = (s) => { const i = steps.findIndex((x) => x[0] === s); if (i <= stepIdx || steps.slice(0, i).every((x) => stepDone(x[0]))) { if (i > stepIdx) fill(s); setStep(s); } };
  return createPortal(
    <div className="overlay" role="dialog" aria-modal="true" aria-label={tx("Licentiegegevens")}>
      {done ? (
      <div className="card modal" style={{ maxWidth: 520, width: "100%", padding: "1.6rem 1.8rem" }}>
        <KitScope tag="ui-alerts">
          <div className="e2e-stack" style={{ gap: "1.1rem", textAlign: "center", alignItems: "center" }}>
            <span className="e2e-alert__icon" style={{ width: 44, height: 44 }}><IconCheck width={22} height={22} /></span>
            <h2 style={{ margin: 0 }}>{done.updated ? tx("Licentie bijgewerkt") : done.finished ? tx("Voltooid") : tx("Licentie aangemaakt")}</h2>
            {done.number && <div style={{ width: "100%", padding: "1rem", borderRadius: "var(--e2e-radius, 10px)", background: "var(--e2e-surface, #f4f6fa)", border: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.12)))" }}>
              <span className="e2e-hint">{tx("Licentienummer")}</span>
              <div style={{ fontFamily: "monospace", fontSize: "1.45rem", fontWeight: 700, letterSpacing: ".06em", userSelect: "all", wordBreak: "break-all" }}>{done.number}</div>
            </div>}
            <div className="e2e-stack" style={{ gap: ".25rem" }}>
              {done.updated && <span><strong>{money(done.old)} → {money(done.new)}</strong> {tx("per maand")} · {tx("incl. btw")}</span>}
              {done.client && <span>{done.client}</span>}
              {done.main_url && <span className="e2e-hint">{done.main_url.replace(/^https?:\/\//, "")}</span>}
              {!done.updated && form.contact_password && <span className="e2e-hint">{tx("Wachtwoord contactpersoon")}: <code style={{ userSelect: "all" }}>{form.contact_password}</code> · {tx("per e-mail verstuurd naar {0}", form.contact_email)}</span>}
              {done.valid_until && <span className="e2e-hint">{tx("Verlengdatum")}: {new Date(done.valid_until).toLocaleDateString(getLanguage(), { day: "numeric", month: "long", year: "numeric" })}</span>}
            </div>
            <div className="e2e-row" style={{ gap: ".6rem", justifyContent: "center", flexWrap: "wrap" }}>
              <button type="button" className="e2e-btn e2e-btn--outline" onClick={downloadPdf} style={{ gap: ".5rem" }}><span style={{ display: "inline-flex", width: 18, height: 18 }}><IconReceipt /></span>{tx("Download PDF")}</button>
              <button type="button" className="e2e-btn" onClick={() => { const updated = !!done?.updated; setDone(null); setClosed(true); window.dispatchEvent(new Event("setup-saved")); if (!updated) window.location.reload(); }}>{tx("Afronden en verder gaan")}</button>  {/* a licence was made: the page loads again so the next screens of the onboarding follow (terms, AI, design wizard) */}
            </div>
          </div>
        </KitScope>
      </div>
      ) : (
      <div className="card modal" style={{ maxWidth: 860, width: "100%", maxHeight: "94vh", padding: 0, display: "flex", flexDirection: "column", overflow: "hidden" }}
        onInputCapture={(e) => { if (user?.is_staff && isLocal() && e.target?.tagName === "INPUT" && e.target.id !== "sw-consent_code" && e.target.value === "@") { setForm((f) => ({ ...f, ...TEST_DATA })); setErrs({}); setError(""); } }}>
        <KitScope tag="ui-form-fields" className="sw-col">
          <div className="sw-wrap">
            <div className="sw-head">
            <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: ".8rem", flexWrap: "wrap" }}>
              <div style={{ minWidth: 0 }}>
                <h2 style={{ margin: 0 }}>{upd ? tx("Licentie bijwerken") : tx("Licentiegegevens")}</h2>
                <p className="e2e-hint" style={{ margin: ".3rem 0 0" }}>{upd ? tx("De prijs van de licentie is veranderd. Controleer de kosten en geef akkoord om de licentie bij te werken.") : tx("Vul de gegevens van deze website in. Alle velden zijn verplicht.")}</p>
              </div>
              {(() => { // where the licence comes from: the easy2edit licence server, or only this computer
                const ls = d.license_server || { mode: "local" };
                const look = { linked: ["var(--e2e-success, #2f9e6a)", tx("Gekoppeld aan easy2edit (licentieserver)")], server: ["var(--e2e-primary)", tx("Dit is de easy2edit licentieserver")], disconnected: ["var(--e2e-secondary, #939497)", tx("Lokaal: ontkoppeld van easy2edit")], local: ["var(--e2e-secondary, #939497)", tx("Lokaal: niet gekoppeld aan easy2edit")] }[ls.mode] || [];
                return (
                  <div role="status" data-easy2edit-tag="ui-badge" style={{ display: "inline-flex", alignItems: "center", gap: ".45rem", padding: ".3rem .7rem", maxWidth: "100%", flex: "0 1 auto", borderRadius: "var(--e2e-radius, 10px)", background: `color-mix(in srgb, ${look[0]} 16%, var(--e2e-bg, #fff))`, border: `1px solid color-mix(in srgb, ${look[0]} 45%, var(--e2e-bg, #fff))`, fontSize: ".8rem", fontWeight: 600 }}>
                    <span aria-hidden="true" style={{ width: 10, height: 10, borderRadius: "50%", background: look[0], flex: "0 0 auto" }} />
                    <span style={{ minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{look[1]}{ls.url ? <span style={{ fontWeight: 400, opacity: .75 }}> · {ls.url.replace(/^https?:\/\//, "")}</span> : null}</span>
                  </div>
                );
              })()}
            </div>
            <div className="e2e-progress" role="progressbar" aria-valuenow={pct} aria-valuemin="0" aria-valuemax="100" data-easy2edit-tag="ui-progress"><span style={{ width: `${pct}%` }} /></div>
            <div className="e2e-tabs" data-easy2edit-tag="ui-tabs">
              <div className="e2e-tabs__list" role="tablist">
                {steps.map((s, i) => <button key={s[0]} type="button" role="tab" className="e2e-tabs__tab" aria-selected={step === s[0]} onClick={() => go(s[0])}>{i + 1}. {tx(s[1])}{stepDone(s[0]) && <IconCheck width={14} height={14} style={{ marginLeft: ".35rem", verticalAlign: "-2px" }} />}</button>)}
              </div>
            </div>
            </div>
            <div className={`sw-body${step === "costs" ? " fit" : ""}`}>
            {error && <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{error}</div></div>}
            <form className="e2e-grid" style={{ "--e2e-min": "min(100%, 340px)" }} onSubmit={(e) => { e.preventDefault(); if (stepIdx < steps.length - 1) next(); else save(); }}>
              {step === "site" && <>
                {orderBox}
                {field("site_name", tx("Naam van de website"))}
                {field("frontend_url", tx("Hoofd-URL"), { placeholder: "www.voorbeeld.nl", inputMode: "url", title: tx("Het hoofdadres van de website, zonder pad of slash erachter. Dit staat ook op het licentiescherm.") })}
                <div className="e2e-field" style={{ gridColumn: "1 / -1" }}>
                  <label className="e2e-label" htmlFor="sw-company_name"><span>{tx("Bedrijfsnaam")} <span style={{ color: "var(--e2e-danger)" }} aria-hidden="true">*</span></span></label>
                  <input id="sw-company_name" className={`e2e-input${errs.company_name ? " e2e-input--error" : ""}`} value={form.company_name || ""} onChange={set("company_name")} autoComplete="organization" aria-invalid={errs.company_name ? "true" : undefined} aria-required="true" />
                  {errs.company_name && <span className="e2e-error">{errs.company_name}</span>}
                </div>
                {(d?.license_server?.mode === "linked" || kvkOk) && (
                  <div style={FIND_BOX}>
                    <strong style={{ fontSize: ".9rem" }}>{tx("Bedrijf opzoeken")}</strong>
                    {d?.license_server?.mode === "linked" && (
                      <div className="e2e-field">
                        <label className="e2e-label" htmlFor="sw-company_find"><span>{tx("Bestaand bedrijf zoeken bij easy2edit")}</span></label>
                        <div style={{ display: "flex", gap: ".5rem", alignItems: "stretch" }}>
                          <input id="sw-company_find" type="search" className="e2e-input" style={{ flex: 1, minWidth: 0 }} value={finder.q} placeholder={tx("Naam, adres, postcode of e-mailadres")} onChange={(e) => setFinder((f) => ({ ...f, q: e.target.value }))} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); searchCompanies(); } }} autoComplete="off" />
                          <button type="button" className="btn" disabled={finder.busy || finder.q.trim().length < 3} onClick={searchCompanies}>{finder.busy && !finder.entity ? tx("Bezig…") : tx("Zoeken")}</button>
                        </div>
                      </div>
                    )}
                    {kvkRow}
                  </div>
                )}
                {foundBlock}
              </>}
              {step === "address" && <>
                <div className="e2e-field">
                  <label className="e2e-label" htmlFor="sw-company_name_ro"><span>{tx("Bedrijfsnaam")}</span></label>
                  <div style={{ display: "flex", gap: ".5rem", alignItems: "stretch" }}>
                    <input id="sw-company_name_ro" className="e2e-input" value={form.company_name || ""} readOnly aria-readonly="true" tabIndex={-1} style={{ flex: 1, minWidth: 0, opacity: .8, cursor: "default", background: "color-mix(in srgb, var(--e2e-primary, var(--blue)) 5%, var(--e2e-bg, #fff))" }} />
                  </div>
                  <span className="e2e-hint">{tx("De bedrijfsnaam verander je bij Website.")}</span>
                </div>
                <AddressFinder span="auto" onQuery={(q) => { const m = String(q).match(/(\d{4})\s?([A-Za-z]{2})(?:\s+(\d{1,5}\s?[A-Za-z]?))?/); if (m) lookupAddress({ postal_code: m[1] + m[2].toUpperCase(), house_number: (m[3] || "").replace(/\s/g, "") }); }} onPick={(r) => { setForm((f) => ({ ...f, street: r.street || f.street, house_number: r.house_number || "", postal_code: r.postal_code || f.postal_code, city: r.city || f.city, country: r.country || f.country })); setErrs((x) => ({ ...x, street: "", house_number: "", postal_code: "", city: "", country: "" })); lookupAddress(r); }} />
                {kvkOk && <div style={FIND_BOX}>{kvkRow}</div>}
                {foundBlock}
                {field("street", tx("Straat"), { autoComplete: "address-line1", span: "1 / -1" })}
                {field("house_number", tx("Huisnummer"), { maxLength: 12 })}
                {field("postal_code", tx("Postcode"), { maxLength: 10, autoComplete: "postal-code" })}
                {field("city", tx("Plaats"), { autoComplete: "address-level2" })}
                {field("country", tx("Land"), { placeholder: "Nederland" })}
              </>}
              {step === "contact" && <>
                {field("contact_first_name", tx("Voornaam contactpersoon"), { autoComplete: "given-name" })}
                {field("contact_last_name", tx("Achternaam contactpersoon"), { autoComplete: "family-name" })}
                {field("contact_email", tx("Contact e-mail"), { type: "email", autoComplete: "email", span: "1 / -1", onBlur: lookupOwner })}
                {owner.source === "email" && ownerBox}
                {phoneField("phone", tx("Telefoon"), false)}
                {phoneField("mobile", tx("Mobiel nummer"), true)}
              </>}
              {step === "preset" && (
                <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: ".6rem" }} role="radiogroup" aria-label={tx("Standaard installatie")}>
                  <span className="e2e-hint">{tx("Kies het soort website. De standaard installatie bepaalt welke modules en plugins aan staan en dus wat het kost.")}</span>
                  {!presetList ? <span className="e2e-hint">{tx("Bezig…")}</span> : !presetList.length ? <span className="e2e-hint">{tx("Er zijn geen standaard installaties beschikbaar.")}</span> : presetList.map((o) => (
                    <label key={o.key} className="e2e-check" style={{ display: "flex", flexDirection: "row", alignItems: "flex-start", gap: ".7rem", padding: ".7rem .9rem", border: `1px solid ${form.preset === o.key ? "var(--e2e-primary)" : "var(--e2e-line, rgba(0,0,0,.12))"}`, borderRadius: "var(--e2e-radius, 10px)", cursor: "pointer" }}>
                      <input type="radio" name="sw-preset" style={{ flex: "0 0 auto", marginTop: ".2rem" }} checked={form.preset === o.key} disabled={presetBusy} onChange={() => setForm((f) => ({ ...f, preset: o.key }))} />
                      <span style={{ flex: 1 }}><strong>{tx(o.name)}</strong>{o.active && <span className="e2e-badge" style={{ marginLeft: ".5rem" }}>{tx("In gebruik")}</span>}<br /><small className="e2e-hint">{tx(o.desc)}</small></span>
                      {o.price?.monthly != null && <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>{money(o.price.monthly)} {tx("per maand")}</span>}
                    </label>
                  ))}
                  <span className="e2e-hint">{tx("Prijzen per maand, exclusief btw. Een andere installatie kiezen haalt geen gegevens weg.")}</span>
                </div>
              )}
              {step === "trees" && (
                <div className="eco" style={{ gridColumn: "1 / -1", display: "grid", gap: ".9rem" }}>
                  <p className="muted" style={{ margin: 0 }}>{tx("Laat je website bomen planten. Bezoekers, het energiegebruik en jouw eigen bijdrage planten samen bomen met Ecologi; easy2edit plant er zelf ook elke maand één voor je website. Bezoekers zien het resultaat in het energievenster onderaan de website.")}</p>
                  <div className="eco-panel" style={{ display: "flex", flexDirection: "row", alignItems: "center", gap: ".9rem", borderColor: treesOn ? "var(--eco-green)" : undefined }}>
                    <Toggle id="sw-trees" on={treesOn} onChange={chooseTrees} label={tx("Bomen planten met easy2edit")} />
                    <label htmlFor="sw-trees" style={{ flex: 1, minWidth: 0, display: "grid", gap: ".1rem", cursor: "pointer" }}><strong style={{ color: "var(--eco-deep)" }}>{tx("Bomen planten met easy2edit")}</strong><small className="muted">{tx("Begint in testmodus: er wordt niets gekocht totdat jij dat zelf aanzet.")}</small></label>
                    <span className="eco-ic" style={{ position: "static", flex: "none", background: "color-mix(in srgb, var(--eco-leaf) 40%, transparent)" }}><IconTree /></span>
                  </div>
                  {treesInfo && !treesInfo.error && (
                    <>
                      <div className="eco-tiles">
                        <div className="eco-tile t-green"><span>{tx("Prijs per boom")}</span><strong style={{ fontVariantNumeric: "tabular-nums" }}>{money(treesInfo.per_tree, treesInfo.currency)}</strong><span className="eco-ic"><IconLeaf /></span></div>
                        <div className="eco-tile t-sea"><span>{tx("Beheer en overzicht")}</span><strong style={{ fontVariantNumeric: "tabular-nums" }}>{money(treesInfo.service_fee, treesInfo.currency)}</strong><small>{tx("per maand, ex btw (bij je licentie)")}</small></div>
                      </div>
                      {(treesInfo.examples || []).length > 0 && (
                        <div className="eco-panel">
                          <strong style={{ color: "var(--eco-deep)" }}>{tx("Wat kost het per maand?")}</strong>
                          <div className="eco-rows">
                            {treesInfo.examples.map((x) => (
                              <div key={x.trees} className="eco-row"><span>{x.trees} {tx("bomen per maand")}</span><strong style={{ fontVariantNumeric: "tabular-nums", minWidth: "6rem", textAlign: "right" }}>{money(x.amount, treesInfo.currency)}</strong></div>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  )}
                  <small className="muted">{tx("De koppeling met Ecologi (API) is verplicht en staat altijd aan. De sleutel komt van de easy2edit-server; je hoeft niets in te vullen.")}</small>
                </div>
              )}
              {step === "ai" && (() => {
                const p = aiInfo?.proposal, cur = aiInfo?.currency || "EUR", on = !!form.ai_amount;
                return (
                  <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: ".8rem" }}>
                    <span className="e2e-hint">{tx("easy2edit gebruikt AI (Claude) voor onder meer vertalen, teksten en het importeren van een website. Gebruikers en admins kunnen AI pas gebruiken als er AI-tegoed is. Superadmins hebben zelf geen tegoed nodig.")}</span>
                    {!aiInfo ? <span className="e2e-hint">{tx("Bezig…")}</span> : aiInfo.module === false || !p ? <span className="e2e-hint">{tx("AI staat niet aan in deze installatie.")}</span> : (
                      <>
                        <label className="e2e-check" style={{ display: "flex", flexDirection: "row", alignItems: "center", gap: ".7rem", padding: ".7rem .9rem", border: `1px solid ${on ? "var(--e2e-primary)" : "var(--e2e-line, rgba(0,0,0,.15))"}`, borderRadius: "var(--e2e-radius, 10px)", cursor: "pointer" }}>
                          <Toggle on={on} onChange={(v) => setAiAmount(v ? p.suggest : 0)} label={tx("Ik wil AI-tegoed kopen")} />
                          <span style={{ flex: 1 }}><strong>{tx("Ik wil AI-tegoed kopen")}</strong><br /><small className="e2e-hint">{tx("Je betaalt het na het aanmaken van de licentie, op de betaalpagina. Je kunt dit later ook doen.")}</small></span>
                        </label>
                        {on && (
                          <div className="ai-slider" style={{ padding: ".2rem .4rem" }}>
                            <div className="ai-slider-val" style={{ fontWeight: 700, fontSize: "1.3rem" }}>{money(Number(form.ai_amount), cur)}</div>
                            <input type="range" style={{ width: "100%" }} min={p.min} max={p.max} step={p.step} value={Number(form.ai_amount)} onChange={(e) => setAiAmount(Number(e.target.value))} aria-label={tx("Bedrag")} />
                            <div style={{ display: "flex", justifyContent: "space-between" }}><small className="e2e-hint">{money(p.min, cur)}</small><small className="e2e-hint">{tx("Voorstel")}: {money(p.suggest, cur)}</small><small className="e2e-hint">{money(p.max, cur)}</small></div>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                );
              })()}
              {step === "hosting" && (
                <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: ".6rem" }} role="radiogroup" aria-label={tx("Hosting")}>
                  {(d.hosting_options || []).map((o) => (
                    <label key={o.key} className="e2e-check" style={{ display: "flex", flexDirection: "row", alignItems: "flex-start", gap: ".7rem", padding: ".7rem .9rem", border: `1px solid ${form.hosting === o.key ? "var(--e2e-primary)" : "var(--e2e-line, rgba(0,0,0,.12))"}`, borderRadius: "var(--e2e-radius, 10px)", background: form.hosting === o.key ? "var(--e2e-primary-soft, transparent)" : "transparent", cursor: "pointer" }}>
                      <input type="radio" name="sw-hosting" style={{ flex: "0 0 auto", marginTop: ".2rem" }} checked={form.hosting === o.key} onChange={() => { setForm((f) => ({ ...f, hosting: o.key })); setErrs((x) => ({ ...x, hosting: "" })); }} />
                      <span style={{ flex: 1 }}><strong>{o.label}</strong><br /><small className="e2e-hint">{o.desc}</small></span>
                      <span style={{ whiteSpace: "nowrap", fontWeight: 600 }}>{money(o.price)} {tx("per maand")}</span>
                    </label>
                  ))}
                  {again && (
                    <div className="e2e-stack" style={{ gap: ".4rem" }}>
                      <strong>{tx("Betalen")}</strong>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: ".5rem" }}>
                        {[[1, "per maand"], [3, "per kwartaal"], [12, "per jaar"]].map(([m, l]) => <button key={m} type="button" className={`btn${Number(form.renew_months) === m ? " primary" : ""}`} aria-pressed={Number(form.renew_months) === m} onClick={() => setForm((f) => ({ ...f, renew_months: m }))}>{tx(l)}</button>)}
                      </div>
                    </div>
                  )}
                  <span className="e2e-hint">{tx("De prijs van de hosting staat apart in de kosten en zit niet in de basisprijs. Prijzen inclusief btw, uit de prijslijst.")}</span>
                  {errs.hosting && <span className="e2e-error">{errs.hosting}</span>}
                </div>
              )}
              {step === "pay" && upd && (() => {
                const now = new Date(), days = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate(), left = days - now.getDate() + 1;
                const diff = Math.round((Number(upd.delta) * left / days) * 100) / 100, invoice = upd.payment_method === "invoice";
                return (
                  <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: "1rem" }}>
                    <div style={{ paddingBottom: "1rem", borderBottom: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.15)))" }}>
                      <strong style={{ fontSize: "1.05rem" }}>{tx("Betaal de wijziging")}</strong>
                      <p style={{ margin: ".3rem 0 0" }}>{invoice ? tx("De licentie wordt op rekening betaald: het nieuwe bedrag staat op de factuur die iedere 1e van de maand wordt verstuurd.") : tx("De licentie loopt via een abonnement: het nieuwe bedrag wordt vanaf nu via je abonnement berekend, het verschil van deze maand naar rato.")}</p>
                    </div>
                    <div className="e2e-grid" style={{ "--e2e-min": "170px" }}>
                      <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx("Verschil tot einde van de maand")}</span><strong style={{ fontSize: "1.35rem" }}>{diff > 0 ? "+" : ""}{money(diff)}</strong></div>
                      <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx("Daarna per maand")}</span><strong style={{ fontSize: "1.35rem" }}>{money(upd.new)}</strong><span className="e2e-hint">{tx("incl. btw")}</span></div>
                    </div>
                    {form.pay_ok === "1" ? (
                      form.pay_none_done === "1"
                        ? <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{tx("Niet betaald. De licentie loopt maar kort; daarna gaat je website in free mode.")}</div></div>
                        : <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon"><IconCheck width={14} height={14} /></span><div>{tx("Betaling bevestigd. Je kunt doorgaan naar het overzicht.")}</div></div>
                    ) : (
                      <div className="e2e-row" style={{ gap: ".7rem", alignItems: "center", flexWrap: "wrap" }}>
                        <button type="button" className="e2e-btn" disabled={pay.busy} onClick={() => payUpdate("confirm")}>{invoice ? tx("Op rekening") : tx("Betaling bevestigen")}</button>
                        <button type="button" className="e2e-btn e2e-btn--outline" disabled={pay.busy} onClick={() => payUpdate("none")}>{tx("Betaal niet")}</button>
                      </div>
                    )}
                    {pay.error && <span className="e2e-error">{pay.error}</span>}
                    {form.pay_ok !== "1" && <span className="e2e-hint">{tx("Je kunt pas verder als de betaling is bevestigd, of kies Betaal niet.")}</span>}
                  </div>
                );
              })()}
              {step === "pay" && !upd && (() => {
                const mo = Number(costs?.monthly || 0), per = [1, 3, 12].includes(Number(form.renew_months)) ? Number(form.renew_months) : 12;
                const pr = (costs?.periods || []).find((x) => Number(x.months) === per), disc = pr ? Number(pr.discount) : 0;
                const price = (mo + hostPrice) * per * (1 - disc / 100), perMonth = price / per, now = new Date();
                const days = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate(), left = days - now.getDate() + 1;
                const perLabel = per === 1 ? "Daarna per maand" : per === 3 ? "Daarna per kwartaal" : "Daarna per jaar";
                return (
                  <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: "1rem" }}>
                    <div style={{ paddingBottom: "1rem", borderBottom: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.15)))" }}>
                      <strong style={{ fontSize: "1.05rem" }}>{tx("Betaal het abonnement")}</strong>
                      <p style={{ margin: ".3rem 0 0" }}>{tx("Je betaalt via Stripe. Het abonnement start op de 1e van de maand: eerst betaal je de dagen tot het einde van deze maand naar rato, daarna elke periode het volledige bedrag.")}</p>
                    </div>
                    {!costs ? <span className="e2e-hint">{<Loading compact />}</span> : (
                      <div className="e2e-grid" style={{ "--e2e-min": "170px" }}>
                        <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx("Nu tot einde van de maand")}</span><strong style={{ fontSize: "1.35rem" }}>{money(Math.round((perMonth * left / days) * 100) / 100)}</strong></div>
                        {form.ai_amount && <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx("AI-tegoed")}</span><strong style={{ fontSize: "1.35rem" }}><span style={{ color: "#f97316", marginRight: ".35rem" }} aria-hidden="true">+</span>{money(Number(form.ai_amount))}</strong><span className="e2e-hint">{tx("eenmalig")}</span></div>}
                        {form.ai_amount && <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx("Totaal nu te betalen")}</span><strong style={{ fontSize: "1.35rem" }}><span style={{ color: "var(--e2e-primary)", marginRight: ".35rem" }} aria-hidden="true">=</span>{money(Math.round((perMonth * left / days + Number(form.ai_amount)) * 100) / 100)}</strong><span className="e2e-hint">{tx("het AI-tegoed betaal je na het aanmaken van de licentie")}</span></div>}
                        <div className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{tx(perLabel)}</span><strong style={{ fontSize: "1.35rem" }}>{money(Math.round(price * 100) / 100)}</strong><span className="e2e-hint">{tx("incl. btw")}</span></div>
                      </div>
                    )}
                    {d.pay?.mode === "test" && <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">i</span><div><strong>{tx("Testmodus")}</strong><br />{tx("Gebruik de testkaart 4242 4242 4242 4242, een datum in de toekomst en een willekeurige CVC.")}</div></div>}
                    {form.pay_ok === "1" ? (
                      form.pay_none_done === "1"
                        ? <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{tx("Niet betaald. De licentie loopt maar kort; daarna gaat je website in free mode.")}</div></div>
                        : <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon"><IconCheck width={14} height={14} /></span><div>{form.pay_invoice_done === "1" ? tx("Op rekening gekozen. Je kunt doorgaan naar het overzicht.") : tx("Betaald. Je kunt doorgaan naar het overzicht.")}</div></div>
                    ) : (
                      <>
                        {form.pay_invoice === "1" && <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">i</span><div>{tx("De factuur wordt iedere 1e van de maand verstuurd.")}</div></div>}
                        {form.pay_invoice === "1" && (
                          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 280px), 1fr))", gap: "1rem 1.6rem", alignItems: "start", padding: ".9rem 1rem", border: "1px solid color-mix(in srgb, var(--e2e-primary, var(--blue)) 25%, var(--e2e-line, var(--line)))", borderRadius: "var(--e2e-radius, 10px)", background: "color-mix(in srgb, var(--e2e-primary, var(--blue)) 5%, var(--e2e-bg, #fff))" }}>
                            <div className="e2e-stack" style={{ gap: ".6rem", alignItems: "flex-start" }}>
                              <strong>{tx("Bevestig op rekening met een code")}</strong>
                              <span className="e2e-hint">{consent.sent ? tx("De code is verstuurd. Die is 10 minuten geldig.") : `${tx("De code gaat naar")} ${method === "email" ? form.contact_email : form.mobile}`}{consent.shown ? ` · ${tx("Code")}: ${consent.shown}` : ""}</span>
                              <div style={{ display: "flex", gap: ".6rem", flexWrap: "wrap" }}>
                                <button type="button" className="e2e-btn e2e-btn--outline" style={{ height: 42, margin: 0 }} disabled={consent.busy || (!canMail && !canSms)} onClick={sendCode}>{consent.sent ? tx("Opnieuw versturen") : tx("Code versturen")}</button>
                                {user?.is_staff && <button type="button" className="e2e-btn e2e-btn--outline" style={{ height: 42, margin: 0 }} disabled={pay.busy} onClick={() => confirmInvoice(true)}>{tx("Bypass (superadmin)")}</button>}
                              </div>
                              {consent.error && <span className="e2e-error">{consent.error}</span>}
                            </div>
                            <div className="e2e-field" style={{ alignItems: "flex-start" }}>
                              <label className="e2e-label" htmlFor="sw-inv_code"><span>{tx("Code")}</span></label>
                              <CodeInput value={invCode} onChange={typeInvCode} invalid={!!pay.error} label={tx("Code")} />
                            </div>
                          </div>
                        )}
                        {!d.pay?.provider && form.pay_invoice !== "1" && <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{tx("Stripe is niet gekoppeld voor de licentie (Super admin → Licentie → Betalen). Kies Op rekening om door te gaan.")}</div></div>}
                        <div className="e2e-row" style={{ gap: ".7rem", alignItems: "center", flexWrap: "wrap" }}>
                          {form.pay_invoice === "1"
                            ? <button type="button" className="e2e-btn" disabled={pay.busy || invCode.length !== 7} onClick={() => confirmInvoice(false)}>{tx("Op rekening")}</button>
                            : d.pay?.provider
                              ? <button type="button" className="e2e-btn" disabled={pay.busy} onClick={startPay}>{pay.busy ? tx("Je wordt doorgestuurd naar Stripe…") : tx("Betalen met Stripe")}</button>
                              : isLocal() && user?.is_staff ? <button type="button" className="e2e-btn" disabled={pay.busy} onClick={payTest}>{tx("Betaal (test)")}</button> : null}
                          <button type="button" className="e2e-btn e2e-btn--outline" disabled={pay.busy} onClick={payNone}>{tx("Betaal niet")}</button>
                          {(user?.is_staff || user?.is_superadmin_plus) && (
                            <label className="e2e-switch" data-easy2edit-tag="ui-form-fields" style={{ display: "inline-flex", flexDirection: "row", alignItems: "center", gap: ".5rem", marginLeft: "auto", whiteSpace: "nowrap" }}><input type="checkbox" checked={form.pay_invoice === "1"} onChange={(e) => setForm((f) => ({ ...f, pay_invoice: e.target.checked ? "1" : "" }))} /> {tx("Op rekening (factuur)")}</label>
                          )}
                        </div>

                      </>
                    )}
                    {pay.error && <span className="e2e-error">{pay.error}</span>}
                    {form.pay_ok !== "1" && <span className="e2e-hint">{tx("Je kunt pas verder als de betaling is gelukt, of kies Betaal niet.")}</span>}
                  </div>
                );
              })()}
              {step === "overview" && (() => {
                const mo = Number(costs?.monthly || 0), per = [1, 3, 12].includes(Number(form.renew_months)) ? Number(form.renew_months) : 12;
                const pr = (costs?.periods || []).find((x) => Number(x.months) === per), disc = pr ? Number(pr.discount) : 0;
                const price = (mo + hostPrice) * per * (1 - disc / 100);
                const perLabel = tx(per === 1 ? "Per maand" : per === 3 ? "Per kwartaal" : "Per jaar");
                const how = form.pay_none_done === "1" ? tx("Niet betaald (free mode na korte tijd)") : form.pay_invoice_done === "1" ? tx("Op rekening") : form.pay_ok === "1" ? tx("Betaald") : "";
                const rows = [
                  [tx("Opdrachtgever"), form.company_name || form.site_name],
                  [tx("Naam van de website"), form.site_name],
                  [tx("Hoofd-URL"), form.frontend_url],
                  [tx("Adres"), [[form.street, form.house_number].filter(Boolean).join(" "), [form.postal_code, form.city].filter(Boolean).join(" "), form.country].filter(Boolean).join(", ")],
                  [tx("Contactpersoon"), [form.contact_first_name, form.contact_last_name].filter(Boolean).join(" ")],
                  [tx("Contact e-mail"), form.contact_email],
                  [tx("Mobiel nummer"), form.mobile],
                  ...(!upd && d.needs_license && form.contact_password ? [[tx("Wachtwoord contactpersoon"), form.contact_password]] : []),
                  [tx("Hosting"), hostOpt ? hostOpt.label : ""],
                  [tx("Standaard installatie"), (presetList || []).find((x) => x.key === form.preset)?.name ? tx((presetList || []).find((x) => x.key === form.preset).name) : ""],
                  ...(!upd && form.ai_amount ? [[tx("AI-tegoed"), `${money(Number(form.ai_amount))} · ${tx("te betalen na het aanmaken van de licentie")}`]] : []),
                  [tx("Abonnement"), `${perLabel}${disc > 0 ? ` · ${tx("korting")} ${disc}%` : ""}`],
                  [tx("Prijs"), `${money(Math.round(price * 100) / 100)} ${perLabel.toLowerCase()} · ${tx("incl. btw")}`],
                  [tx("Verlengdatum"), form.license_until ? new Date(form.license_until).toLocaleDateString(getLanguage(), { day: "numeric", month: "long", year: "numeric" }) : ""],
                  [tx("Betaling"), how],
                ].filter((r) => r[1]);
                return (
                  <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: "1rem" }}>
                    <div style={{ textAlign: "center", padding: ".9rem 1rem", borderRadius: "var(--e2e-radius, 10px)", background: "var(--e2e-surface, #f4f6fa)", border: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.12)))" }} data-easy2edit-tag="ui-kpi">
                      <span className="e2e-hint">{tx("Licentienummer")}</span>
                      <div style={{ fontFamily: "monospace", fontSize: "1.5rem", fontWeight: 700, letterSpacing: ".06em", userSelect: "all" }}>{upd ? upd.number : d.license_number}</div>
                      <span className="e2e-hint">{upd ? tx("Dit is je bestaande licentie: het nummer blijft hetzelfde.") : tx("Het nummer wordt actief zodra je opslaat.")}</span>
                    </div>
                    <div className="e2e-table-wrap" data-easy2edit-tag="ui-data-table">
                      <table className="e2e-table"><tbody>
                        {rows.map(([l, v]) => <tr key={l}><td style={{ width: "38%", opacity: .75 }}>{l}</td><td><strong>{v}</strong></td></tr>)}
                      </tbody></table>
                    </div>
                    {!upd && d.needs_license && (
                      <div className="e2e-field" data-easy2edit-tag="ui-form-fields">
                        <label className="e2e-label" htmlFor="sw-contact_password"><span>{tx("Wachtwoord van de contactpersoon")}</span></label>
                        <div className="e2e-row" style={{ gap: ".5rem", flexWrap: "nowrap" }}>
                          <input id="sw-contact_password" className="e2e-input" style={{ fontFamily: "monospace", flex: 1 }} value={form.contact_password || ""} onChange={(e) => setForm((f) => ({ ...f, contact_password: e.target.value }))} autoComplete="off" spellCheck={false} />
                          <button type="button" className="e2e-btn e2e-btn--outline" onClick={() => api("/system/setup/password/").then((r) => setForm((f) => ({ ...f, contact_password: r.password }))).catch(() => {})} aria-label={tx("Nieuw wachtwoord")} title={tx("Nieuw wachtwoord")}>{tx("Vernieuwen")}</button>
                        </div>
                        <span className="e2e-hint">{tx("De contactpersoon wordt als gebruiker met beheerrechten aangemaakt, in de groep Admins en gekoppeld aan het bedrijf. Dit wachtwoord staat in het overzicht en de PDF en wordt per e-mail naar hem gestuurd.")}</span>
                      </div>
                    )}
                    {form.pay_none_done === "1" && <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{tx("Niet betaald. De licentie loopt maar kort; daarna gaat je website in free mode.")}</div></div>}
                    <div className="e2e-row" style={{ justifyContent: "center" }}>
                      <button type="button" className="e2e-btn e2e-btn--outline" onClick={downloadPdf} data-easy2edit-tag="ui-button-variants" style={{ gap: ".5rem" }}><span style={{ display: "inline-flex", width: 18, height: 18 }}><IconReceipt /></span>{tx("Download PDF")}</button>
                    </div>
                    {pay.error && <span className="e2e-error" style={{ textAlign: "center" }}>{pay.error}</span>}
                  </div>
                );
              })()}
              {step === "agree" && (
                <div className="e2e-stack" style={{ gridColumn: "1 / -1", gap: "1rem" }}>
                  <div style={{ paddingBottom: ".6rem", borderBottom: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.15)))" }}>
                    <strong style={{ fontSize: "1.05rem" }}>{tx("Algemene voorwaarden van easy2edit")}</strong>
                    <p style={{ margin: ".3rem 0 0" }}>{tx("Lees de voorwaarden helemaal door, tot het einde. Daarna vragen we je akkoord te geven met een code die je per e-mail of SMS krijgt.")}</p>
                  </div>
                  {form.consent_ok !== "1" && !upd && (
                    <div className="e2e-stack" style={{ gap: ".4rem" }}>
                      <div ref={termsBox} tabIndex={0} role="region" aria-label={tx("Algemene voorwaarden van easy2edit")}
                        onScroll={(e) => { const el = e.currentTarget; if (el.scrollTop + el.clientHeight >= el.scrollHeight - 12) setTermsRead(true); }}
                        style={{ maxHeight: "34vh", overflowY: "auto", padding: ".8rem 1rem", border: "1px solid var(--e2e-line, var(--line, rgba(0,0,0,.2)))", borderRadius: "var(--e2e-radius, 10px)", background: "var(--e2e-surface, #fff)" }}>
                        {termsDoc ? (termsDoc.title && <h3 style={{ marginTop: 0 }}>{termsDoc.title}</h3>) : null}
                        {termsDoc ? <RichText value={termsDoc.body} /> : termsErr ? <span className="e2e-hint" role="alert">{tx("De voorwaarden konden niet worden geladen.")} <button type="button" className="e2e-btn e2e-btn--sm" onClick={loadTerms}>{tx("Opnieuw laden")}</button></span> : <span className="e2e-hint">{<Loading compact />}</span>}
                      </div>
                      <span className="e2e-hint">{termsRead ? tx("Je hebt de voorwaarden tot het einde gelezen.") : tx("Scroll naar het einde van de voorwaarden om akkoord te kunnen geven.")}</span>
                    </div>
                  )}
                  {form.consent_ok === "1" ? (
                    <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon"><IconCheck width={14} height={14} /></span><div>{user?.is_staff ? tx("Als superadmin hoef je geen code in te geven. Ga verder naar de betaling.") : tx("Akkoord gegeven. Ga verder naar de betaling.")}</div></div>
                  ) : (!termsRead && !upd && !user?.is_staff) ? null : (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 300px), 1fr))", gap: "1rem 1.6rem", alignItems: "start", padding: ".9rem 1rem", border: "1px solid color-mix(in srgb, var(--e2e-primary, var(--blue)) 25%, var(--e2e-line, var(--line)))", borderRadius: "var(--e2e-radius, 10px)", background: "color-mix(in srgb, var(--e2e-primary, var(--blue)) 5%, var(--e2e-bg, #fff))" }}>
                      <div className="e2e-stack" style={{ gap: ".8rem", alignItems: "flex-start", textAlign: "left" }}>
                        {!canMail && !canSms && <div className="e2e-alert" role="alert" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">!</span><div>{tx("Er is geen e-mail- of SMS-koppeling actief (API keys), dus er kan geen code worden verstuurd.")}</div></div>}
                        <div className="e2e-field" style={{ alignItems: "flex-start" }}>
                          {canMail && canSms && <span className="e2e-label">{tx("Code versturen via")}</span>}
                          <div style={{ display: "flex", alignItems: "stretch", gap: ".6rem", flexWrap: "wrap" }}>
                            {canMail && canSms && (
                              <div className="e2e-tabs e2e-pills" data-easy2edit-tag="ui-tabs-pills" style={{ margin: 0 }}><div className="e2e-tabs__list" role="radiogroup" aria-label={tx("Code versturen via")} style={{ height: 42, alignItems: "stretch" }}>
                                {[["email", "E-mail"], ["sms", "SMS"]].map(([m, l]) => (
                                  <button key={m} type="button" role="radio" className="e2e-tabs__tab" aria-checked={method === m} aria-selected={method === m} onClick={() => setConsent((c) => ({ ...c, method: m, sent: false, shown: "", error: "" }))}>{l}</button>
                                ))}
                              </div></div>
                            )}
                            <button type="button" className="e2e-btn e2e-btn--outline" style={{ height: 42, margin: 0 }} disabled={consent.busy || (!canMail && !canSms) || (!termsRead && !upd)} title={!termsRead && !upd ? tx("Scroll eerst naar het einde van de voorwaarden.") : undefined} onClick={sendCode}>{consent.sent ? tx("Opnieuw versturen") : tx("Code versturen")}</button>
                          </div>
                        </div>
                        <span className="e2e-hint">{consent.sent ? tx("De code is verstuurd. Die is 10 minuten geldig.") : `${tx("De code gaat naar")} ${method === "email" ? form.contact_email : form.mobile}`}{consent.shown ? ` · ${tx("Code")}: ${consent.shown}` : ""}</span>
                      </div>
                      <div className="e2e-field" aria-disabled={!termsRead && !upd ? "true" : undefined} style={{ alignItems: "flex-start", ...(!termsRead && !upd ? { opacity: .45, pointerEvents: "none" } : {}) }}>
                        <label className="e2e-label" htmlFor="sw-consent_code"><span>{tx("Code")} <span style={{ color: "var(--e2e-danger)" }} aria-hidden="true">*</span></span></label>
                        <CodeInput kind="terms" value={form.consent_code || ""} onChange={typeCode} onAt={user?.is_staff && (termsRead || upd) ? () => typeCode("@") : undefined} invalid={!!(consent.error || errs.consent_ok)} label={tx("Code")} />
                        {(consent.error || errs.consent_ok) && <span className="e2e-error">{consent.error || errs.consent_ok}</span>}
                      </div>
                    </div>
                  )}
                </div>
              )}
              {step === "costs" && (
                <div className="e2e-stack sw-fit-costs" style={{ gridColumn: "1 / -1", gap: ".8rem" }}>
                  {!costs ? <span className="e2e-hint">{<Loading compact />}</span> : <>
                    {upd && <div className="e2e-alert" role="status" data-easy2edit-tag="ui-alerts"><span className="e2e-alert__icon">i</span><div><strong>{Number(upd.delta) > 0 ? tx("De licentie wordt duurder") : tx("De licentie wordt goedkoper")}</strong><br />{money(upd.old)} → <strong>{money(upd.new)}</strong> {tx("per maand")} ({Number(upd.delta) > 0 ? "+" : ""}{money(upd.delta)}) · {tx("incl. btw")}</div></div>}
                    {(() => { // the subscription starts on the 1st: until the end of this month you pay in proportion, after that the full month price
                      const now = new Date(), lang = getLanguage(), mo = Number(costs.monthly || 0), per = [1, 3, 12].includes(Number(form.renew_months)) ? Number(form.renew_months) : 12;
                      const days = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate(), left = days - now.getDate() + 1;
                      const pr = (costs.periods || []).find((x) => Number(x.months) === per);  // the discount of the chosen subscription (price list > Subscriptions)
                      const disc = pr ? Number(pr.discount) : 0, price = (mo + hostPrice) * per * (1 - disc / 100), perMonth = price / per;
                      const fmt = (d) => d.toLocaleDateString(lang, { day: "numeric", month: "long" });
                      const tiles = [
                        [tx("Nu tot einde van de maand"), money(Math.round((perMonth * left / days) * 100) / 100), `${fmt(now)} – ${fmt(new Date(now.getFullYear(), now.getMonth() + 1, 0))}`],
                        ...(form.ai_amount ? [[tx("AI-tegoed"), money(Number(form.ai_amount)), tx("eenmalig"), true]] : []),  // AI credit chosen in the step AI-tegoed: next to the first amount, with a + in another colour
                        [tx(per === 1 ? "Daarna per maand" : per === 3 ? "Daarna per kwartaal" : "Daarna per jaar"), money(Math.round(price * 100) / 100), `${tx("vanaf")} ${fmt(new Date(now.getFullYear(), now.getMonth() + 1, 1))}`],  // the price of the chosen subscription: the price per month times its months
                        [tx("Per maand"), money(Math.round(perMonth * 100) / 100), disc > 0 ? `${tx("korting")} ${disc}% · ${tx("incl. btw")}` : tx("incl. btw")],
                      ];
                      return (
                        <div className="e2e-grid" style={{ "--e2e-min": "150px" }}>
                          {tiles.map(([l, v, sub, plus]) => (
                            <div key={l} className="e2e-field" data-easy2edit-tag="ui-kpi"><span className="e2e-hint">{l}</span><strong style={{ fontSize: "1.35rem" }}>{plus && <span style={{ color: "#f97316", marginRight: ".35rem" }} aria-hidden="true">+</span>}{v}</strong><span className="e2e-hint">{sub}</span></div>
                          ))}
                        </div>
                      );
                    })()}
                    <span className="e2e-hint">{tx("Het abonnement gaat altijd in op de 1e van de maand. Voor de rest van deze maand betaal je naar rato van het aantal dagen; vanaf de 1e van de volgende maand betaal je de volledige maandprijs.")}</span>
                    {d.needs_license && (
                      <>
                      <div className="e2e-row" style={{ alignItems: "flex-start", gap: "1rem", flexWrap: "wrap" }}>
                      <div className="e2e-field">
                        <span className="e2e-label">{tx("Abonnement")}</span>
                        <div className="e2e-tabs e2e-pills" data-easy2edit-tag="ui-tabs-pills" style={{ minHeight: 46, display: "flex", alignItems: "center" }}><div className="e2e-tabs__list" role="radiogroup" aria-label={tx("Abonnement")}>
                          {[[1, "Per maand"], [3, "Per kwartaal"], [12, "Per jaar"]].map(([m, l]) => (
                            <button key={m} type="button" role="radio" className="e2e-tabs__tab" aria-checked={Number(form.renew_months) === m} aria-selected={Number(form.renew_months) === m} onClick={() => setForm((f) => { const e = new Date(); e.setMonth(e.getMonth() + m); return { ...f, renew_months: m, license_until: e.toISOString().slice(0, 10) }; })}>{tx(l)}</button>
                          ))}
                        </div></div>
                      </div>
                      <div className="e2e-field">
                        <label className="e2e-label" htmlFor="sw-license_until"><span>{tx("Verlengdatum")} <span style={{ color: "var(--e2e-danger)" }} aria-hidden="true">*</span></span></label>
                        <input id="sw-license_until" className={`e2e-input${errs.license_until ? " e2e-input--error" : ""}`} type="date" min={new Date(Date.now() + 864e5).toISOString().slice(0, 10)} value={form.license_until || ""} onChange={set("license_until")} aria-required="true" style={{ maxWidth: 240 }} />
                        {errs.license_until && <span className="e2e-error">{errs.license_until}</span>}
                        
                      </div>
                      </div>
                      <span className="e2e-hint">{tx("Standaard één jaar. De licentie wordt automatisch gemaakt met de gegevens die je hebt ingevuld.")}</span>
                      </>
                    )}
                    <div className="e2e-table-wrap" data-easy2edit-tag="ui-data-table">
                      <table className="e2e-table">
                        <thead><tr><th>{tx("Onderdeel")}</th><th style={{ textAlign: "right" }}>{tx("Per maand")}</th></tr></thead>
                        <tbody>
                          {(() => { const base = Number(costs.monthly || 0) - (costs.items || []).reduce((t, i) => t + Number(i.price || 0), 0); return base > 0.005 ? <tr><td>{tx("Basisprijs en backups")}</td><td style={{ textAlign: "right" }}>{money(base)}</td></tr> : null; })()}
                          {hostOpt && hostPrice > 0 && <tr><td>{tx("Hosting")}: {hostOpt.label}</td><td style={{ textAlign: "right" }}>{money(hostPrice)}</td></tr>}
                          {(costs.items || []).map((i) => <tr key={`${i.kind}:${i.key}`}><td>{i.label}</td><td style={{ textAlign: "right" }}>{money(i.price)}</td></tr>)}
                          {!(costs.items || []).length && <tr><td colSpan={2} className="e2e-hint">{tx("Er zijn geen kosten.")}</td></tr>}
                        </tbody>
                      </table>
                    </div>
                    <div className="e2e-row" style={{ gap: ".5rem", alignItems: "center", flexWrap: "wrap" }}><span className="e2e-hint">{tx("De kosten van AI zijn niet meegerekend in de licentie.")}</span><button type="button" className="e2e-btn e2e-btn--outline e2e-btn--sm" onClick={() => setCostInfo(true)}>{tx("Uitleg over de kosten")}</button></div>
                    
                  </>}
                </div>
              )}
              <button type="submit" hidden />
            </form>
            </div>
            <div className="e2e-row sw-foot" style={{ justifyContent: "space-between", gap: ".6rem", flexWrap: "wrap" }} data-easy2edit-tag="ui-button-variants">
              <div>{forced ? <button type="button" className="e2e-btn e2e-btn--ghost" onClick={closeWizard}>{tx("Sluiten")}</button> : d.can_skip && <button type="button" className="e2e-btn e2e-btn--ghost" onClick={skip}>{tx("Nu niet invullen")}</button>}</div>
              <div className="e2e-row" style={{ gap: ".6rem" }}>
                {stepIdx > 0 && <button type="button" className="e2e-btn e2e-btn--outline" onClick={() => setStep(steps[stepIdx - 1][0])}>{tx("Vorige")}</button>}
                {step === "agree" && !upd && user?.is_staff && form.consent_ok !== "1" && <button type="button" className="e2e-btn e2e-btn--outline" disabled={consent.busy} onClick={() => typeCode("@")} title={tx("Als superadmin kun je de code overslaan.")}>{tx("Bypass (superadmin)")}</button>}
                {stepIdx < steps.length - 1
                  ? <button type="button" className="e2e-btn" disabled={presetBusy || (step === "pay" && form.pay_ok !== "1") || (step === "agree" && form.consent_ok !== "1" && (String(form.consent_code || "").length !== 7 || consent.busy || (!termsRead && !user?.is_staff)))} onClick={step === "agree" && form.consent_ok !== "1" ? () => (user?.is_staff && form.consent_code === "000-000" ? typeCode("@") : checkCode(form.consent_code)) : next}>{tx("Volgende")}</button>
                  : <button type="button" className="e2e-btn" disabled={busy} onClick={save}>{tx("Opslaan")}</button>}
              </div>
            </div>
          </div>
        </KitScope>
      </div>
      )}
      {costInfo && <CostsInfo onClose={() => setCostInfo(false)} />}
    </div>, document.body);
}
