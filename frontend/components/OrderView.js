// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// One easy2edit order as its customer sees it (Mijn easy2edit-order), in two tabs: Info (the key and the code, how it works, the design files)
// and Updates: per stage a conversation in a chat layout (the other side left, your own messages right) with pictures, videos and PDFs.
// The reseller and the superadmin who open the order in the creator (staff) use the same view: they also move the order to another stage
// and mail an update to the customer. The customer answers in the same place.
// onUpdate({stage, topic, text, notify, files}) / onMessage({topic, text, files}) / onMailUpdate(id) -> a promise of true when done.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { apiBase, apiUpload, downloadFile, errorText, getToken } from "../lib/api";
import { tx } from "../lib/t";
import { confirmDialog } from "../lib/dialog";
import DesignThumb from "./DesignThumb";
import { IconCheck, IconCopy, IconMail, IconPaperclip, IconSend, IconVideo, IconX } from "./Icons";
import { IconDownload, IconEye } from "./Icons";
import Tabs from "./Tabs";
import InfoTip from "./InfoTip";

export const nlDate = (v) => (v ? String(v).slice(0, 10).split("-").reverse().join("-") : "");
export const STATUS = { quote: "Offerte", open: "Klaar om te installeren", used: "Geïnstalleerd", expired: "Code verlopen", cancelled: "Ingetrokken" };
const ACCEPT = "image/jpeg,image/png,image/webp,image/gif,application/pdf,video/mp4,video/quicktime,video/webm,.m4v";

// A code with a button that puts it on the clipboard; a short message next to it says that it worked (or that it did not).
function CopyValue({ label, value, size, spacing }) {
  const [done, setDone] = useState("");
  const copy = async () => {
    let ok = true;
    try { await navigator.clipboard.writeText(value); }
    catch {
      const t = document.createElement("textarea"); t.value = value; document.body.appendChild(t); t.select();
      try { ok = document.execCommand("copy"); } catch { ok = false; }
      t.remove();
    }
    setDone(ok ? "ok" : "fail"); setTimeout(() => setDone(""), 2500);
  };
  if (!value) return null;
  return (
    <div>
      <small className="muted">{tx(label)}</small>
      <div style={{ display: "flex", alignItems: "center", gap: ".5rem", flexWrap: "wrap" }}>
        <span style={{ fontFamily: "ui-monospace, monospace", fontSize: size, fontWeight: 700, letterSpacing: spacing, whiteSpace: "nowrap" }}>{value}</span>
        <button type="button" className="btn" onClick={copy} title={tx("Kopiëren naar het klembord")} aria-label={tx("Kopiëren naar het klembord")} style={{ display: "inline-flex", alignItems: "center", gap: ".3rem", padding: ".25rem .6rem", fontSize: ".85rem" }}>
          {done === "ok" ? <IconCheck /> : <IconCopy />}{tx("Kopiëren")}
        </button>
        {done && <small role="status" style={{ color: done === "ok" ? "var(--green, #15803d)" : "var(--red, #b91c1c)", fontWeight: 600 }}>{tx(done === "ok" ? "Gekopieerd naar het klembord" : "Kopiëren is niet gelukt")}</small>}
      </div>
    </div>
  );
}

// The data of the order in a table of two columns: what was ordered, for whom, and when.
function OrderFacts({ o }) {
  const url = String(o.frontend_url || "");
  const rows = [
    ["Website", o.site_name],
    ["Adres", url && <a href={url} target="_blank" rel="noopener noreferrer">{url}</a>],
    ["Bedrijf", o.company_name],
    ["Contactpersoon", [o.contact, o.contact_email].filter(Boolean).join(" · ")],
    ["Reseller", o.reseller],
    ["Standaard installatie", o.preset_label || o.preset],
    ["Hosting", o.hosting_label || o.hosting],
    ["Periode", o.renew_months ? tx("{0} maanden", o.renew_months) : ""],
    ["Licentie tot", nlDate(o.license_until)],
    ["Besteld op", nlDate(o.created_at)],
    ["Geïnstalleerd op", nlDate(o.used_at)],
  ].filter(([, v]) => v);
  if (!rows.length) return null;
  return (
    <div className="pgs-card" style={{ display: "grid", gap: ".5rem" }}>
      <strong>{tx("Ordergegevens")}</strong>
      <dl style={{ display: "grid", gridTemplateColumns: "minmax(120px, max-content) 1fr", gap: ".35rem 1.2rem", margin: 0 }}>
        {rows.map(([k, v]) => <div key={k} style={{ display: "contents" }}><dt className="muted" style={{ fontSize: ".9rem" }}>{tx(k)}</dt><dd style={{ margin: 0, overflowWrap: "anywhere" }}>{v}</dd></div>)}
      </dl>
    </div>
  );
}

export default function OrderView({ o, staff = false, busy = false, onUpdate, onMessage, onMailUpdate, onPoll, onTask, onAnswer, onInvoice, onComplete: onCompleteRaw, onDesign, actions = null }) {
  const onComplete = onCompleteRaw ? async () => {  // finished: a picture of the homepage of the live website becomes the design picture (in the background)
    const ok = await onCompleteRaw();
    if (ok !== false && onDesign) onDesign({ how: "screenshot", quiet: true });
    return ok;
  } : null;
  const [invoicing, setInvoicing] = useState(false);  // the pop-up that sends the invoice
  // While the order is open: every 30 seconds look for new messages in the background (only when this tab of the browser is visible).
  const poll = useRef(onPoll);
  poll.current = onPoll;
  useEffect(() => {
    const t = setInterval(() => { if (document.visibilityState === "visible") poll.current?.(); }, 30000);
    const back = () => { if (document.visibilityState === "visible") poll.current?.(); };
    document.addEventListener("visibilitychange", back);
    window.addEventListener("focus", back);  // back to this window: look at once
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", back); window.removeEventListener("focus", back); };
  }, []);
  const st = o.stages || [];
  // the tab (and the stage looked at) stay after a refresh of the page: kept per order in this browser tab
  const keep = `order-view-${o.id}`;
  const kept = () => { try { return JSON.parse(sessionStorage.getItem(keep) || "{}"); } catch { return {}; } };
  const [tab, setTab] = useState("info");
  useEffect(() => { const k = kept(); if (k.tab) setTab(k.tab); const i = (o.stages || []).findIndex((x) => x.key === k.topic); const now = (o.stages || []).findIndex((x) => x.key === o.stage); if (k.topic && i >= 0 && (staff || i <= now)) setTopic(k.topic); }, [o.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const [topic, setTopic] = useState(o.stage);  // the stage whose conversation is shown (and that a new message is about)
  useEffect(() => { try { sessionStorage.setItem(keep, JSON.stringify({ tab, topic })); } catch { /* private mode */ } }, [tab, topic]); // eslint-disable-line react-hooks/exhaustive-deps
  const was = useRef(o.stage);
  useEffect(() => {  // the order moved to another stage (seen in the background): who looked at the stage it was in, follows it
    if (o.stage !== was.current) { setTopic((t) => (t === was.current ? o.stage : t)); was.current = o.stage; }
  }, [o.stage]);
  const ups = o.updates || [];
  const count = (k) => ups.filter((u) => u.stage === k).length;
  const at = Math.max(0, st.findIndex((x) => x.key === o.stage));
  return (
    <section className="card" style={{ display: "grid", gap: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap", alignItems: "center" }}>
        <div><h2 style={{ margin: 0 }}>{o.site_name}</h2><small className="muted">{[o.company_name, o.frontend_url].filter(Boolean).join(" · ")}</small></div>
        <span style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>
          {o.completed_at && <span className="badge ok">{tx("Project afgerond")} · {nlDate(o.completed_at)}</span>}
          {(o.invoice || {}).mode === "later" ? <span className="badge">{tx("Reseller factureert later")}</span>
            : o.stage === "opgeleverd" && !o.invoice_sent && <span className="badge">{tx("Factuur nog niet verstuurd")}</span>}
          <span className={`badge${o.status === "used" ? " ok" : ""}`}>{tx(STATUS[o.status] || o.status)}</span>
        </span>
      </div>
      <Tabs tabs={[["info", "Info"], ["updates", "Updates", null, ups.length || null]]} value={tab} onChange={setTab} />
      {tab === "info" && <>
        <ol className="wz-steps">{st.map((x, i) => <li key={x.key} className={i === at ? "on" : i < at ? "done" : ""}><button type="button" disabled><span className="wz-n">{i < at ? "✓" : i + 1}</span><span>{tx(x.label)}</span></button></li>)}</ol>
        <WithDesign o={o} staff={staff} busy={busy} onDesign={onDesign}>
          {!!(o.code || o.licence) && (
            <div className="pgs-card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".8rem 2rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
              <CopyValue label="Licentiesleutel" value={o.licence} size="1.2rem" />
              <CopyValue label="Installatiecode" value={o.code} size="1.5rem" spacing=".1em" />
              <small className="muted" style={{ flex: "1 1 200px" }}>{o.status === "used" ? tx("De website is geïnstalleerd op {0}.", nlDate(o.used_at)) : tx("Vul deze bij de eerste stap van de installatie in. Geldig tot {0}.", nlDate(o.expires_at))}</small>
            </div>
          )}
          <OrderFacts o={o} />
          {!!(o.how || []).length && o.status !== "used" && (
            <div className="pgs-card" style={{ display: "grid", gap: ".4rem" }}>
              <strong>{tx("Hoe werkt het")}</strong>
              <ul style={{ margin: 0, paddingLeft: "1.1rem", display: "grid", gap: ".3rem" }}>{o.how.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </div>
          )}
        </WithDesign>
        {actions && <div className="row" style={{ justifyContent: "flex-start", gap: ".5rem" }}>{actions}</div>}
      </>}
      {tab === "updates" && <>
        <ol className="wz-steps">{st.map((x, i) => {
          const n = count(x.key);
          return <li key={x.key} className={x.key === topic ? "on" : i < at ? "done" : ""}><button type="button" disabled={!staff && i > at} title={!staff && i > at ? tx("Deze fase is nog niet vrijgegeven") : tx("De berichten van deze fase")} onClick={() => setTopic(x.key)}>
            <span className="wz-n">{i < at && x.key !== topic ? "✓" : i + 1}</span><span>{tx(x.label)}{n ? ` (${n})` : ""}</span></button></li>;
        })}</ol>
        <LiveSite o={o} topic={topic} />
        <StageTasks o={o} staff={staff} topic={topic} busy={busy} onTask={onTask} onAnswer={staff || (o.stages || []).findIndex((x) => x.key === topic) <= at ? onAnswer : null} onInvoice={onInvoice ? () => setInvoicing(true) : null} />
        <Chat o={o} staff={staff} topic={topic} busy={busy} onMailUpdate={onMailUpdate} />
        {(staff ? onUpdate : onMessage) && <Composer o={o} staff={staff} busy={busy} topic={topic} onUpdate={onUpdate} onMessage={onMessage} onMoved={setTopic} />}
        {staff && onUpdate && <FinishStage o={o} topic={topic} busy={busy} onDesign={onDesign} onUpdate={onUpdate} onMoved={setTopic} onComplete={onComplete} onInvoice={onInvoice ? () => setInvoicing(true) : null} />}
        {invoicing && <InvoiceDialog o={o} busy={busy} onClose={() => setInvoicing(false)} onSend={async (x) => {
          const ok = await onInvoice(x);
          if (ok && x.mode === "later" && o.stage === "opgeleverd" && !o.completed_at && onComplete) {  // invoiced later by the reseller: the project can be finished now
            setInvoicing(false);
            if (await confirmDialog(tx("De reseller factureert later. Het project nu afronden? Het gaat naar de lijst Afgeronde projecten en de klant krijgt er een bericht en een e-mail over."), { okLabel: tx("Project afronden") })) await onComplete();
          }
          return ok;
        }} />}
      </>}
    </section>
  );
}

// The standard tasks of a stage as blocks. The team ticks them off with a click, and switches "Vrijgeven aan de klant" on for a task the customer must fill in:
// the customer then sees its question and answers it in the block (it is ticked off and sent to the reseller as a message). Otherwise the customer only looks.
function StageTasks({ o, staff, topic, busy, onTask, onAnswer, onInvoice }) {
  const ask = (o.task_ask || {})[topic] || [];
  const list = ((o.stage_tasks || {})[topic] || []).filter((t) => staff || !t.hidden || ask.includes(t.key));  // a hidden task (the address, the SSL certificate) the customer sees only when the team asks him
  if (!list.length) return null;
  const done = (o.tasks || {})[topic] || [];
  const answers = (o.task_answers || {})[topic] || {};
  const ready = list.filter((t) => done.includes(t.key)).length;
  return (
    <div style={{ display: "grid", gap: ".5rem" }}>
      <strong style={{ fontSize: ".95rem" }}>{tx("Taken in deze fase")} <small className="muted" style={{ fontWeight: 500 }}>{ready}/{list.length}</small></strong>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(230px, 1fr))", gap: ".6rem" }}>
        {list.map((t) => <TaskTile key={t.key} t={t} topic={topic} staff={staff} busy={busy} on={done.includes(t.key)} asked={ask.includes(t.key)} answer={answers[t.key]} onTask={onTask} onAnswer={onAnswer} onInvoice={onInvoice ? () => onInvoice() : null} />)}
      </div>
    </div>
  );
}

function TaskTile({ t, topic, staff, busy, on, asked, answer, onTask, onAnswer, onInvoice }) {
  const mayApprove = !staff && asked && !on && !!onAnswer;  // the customer: a click on the block (or its circle) approves it
  const invoice = staff && t.action === "invoice" && !on && !!onInvoice;  // ticking off "Factuur verstuurd": first send the invoice
  const click = busy ? null : staff && onTask ? () => (invoice ? onInvoice() : onTask(topic, t.key, { done: !on })) : mayApprove ? () => onAnswer(topic, t.key) : null;
  return (
    <div role={click ? "button" : undefined} tabIndex={click ? 0 : undefined} onClick={click || undefined} onKeyDown={click ? (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); click(); } } : undefined}
      title={click ? (staff ? (on ? tx("Weer open zetten") : invoice ? tx("Factuur versturen") : tx("Afvinken")) : tx("Akkoord geven")) : undefined}
      style={{ display: "grid", gap: ".5rem", alignContent: "start", padding: ".7rem .8rem", borderRadius: 12, cursor: click ? "pointer" : "default",
        border: `1px solid ${on ? "color-mix(in srgb, #22c55e 45%, var(--line))" : asked ? "color-mix(in srgb, var(--blue) 45%, var(--line))" : "var(--line)"}`,
        background: on ? "color-mix(in srgb, #22c55e 12%, var(--card))" : "color-mix(in srgb, var(--blue) 5%, var(--card))" }}>
      <span style={{ display: "flex", alignItems: "center", gap: ".55rem" }}>
        <span style={{ flex: "none", width: 22, height: 22, borderRadius: 999, display: "inline-flex", alignItems: "center", justifyContent: "center",
          border: `2px solid ${on ? "#16a34a" : mayApprove ? "var(--blue)" : "var(--line)"}`, background: on ? "#16a34a" : "var(--card)", color: "#fff" }}>{on && <IconCheck width={14} height={14} />}</span>
        <span style={{ fontWeight: 600, textDecoration: on ? "line-through" : "none", opacity: on ? 0.75 : 1 }}>{tx(t.label)}</span>
      </span>
      {staff && t.question && (
        <label className="check" onClick={(e) => e.stopPropagation()} style={{ display: "inline-flex", alignItems: "center", gap: ".45rem", margin: 0, fontWeight: 500, fontSize: ".85rem", justifySelf: "start" }}>
          <span className="switch"><input type="checkbox" checked={asked} disabled={busy} onChange={(e) => onTask?.(topic, t.key, { ask: e.target.checked })} /><span /></span>
          <span>{tx("Vrijgeven aan de klant")}</span>
        </label>
      )}
      {staff && asked && !on && <small className="muted">{tx("Wacht op het akkoord van de klant")}</small>}
      {invoice && <small className="muted">{tx("Nog niet verstuurd: klik om de factuur te versturen")}</small>}
      {mayApprove && <>
        <small>{tx(t.question)}</small>
        <small className="muted">{tx("Klik op het blok om akkoord te geven. Opmerkingen of vragen? Schrijf ze in de chat hieronder.")}</small>
      </>}
      {(answer?.ok || answer?.text) && <small className="muted">{tx("Akkoord van de klant")}{answer.at ? ` · ${nlDate(answer.at)}` : ""}</small>}
    </div>
  );
}

const eur = (v) => `€ ${Number(v || 0).toFixed(2).replace(".", ",")}`;

// The amounts of an invoice: its lines (ex VAT), the VAT and the total.
function MoneyLines({ part }) {
  return (
    <div style={{ display: "grid", gap: ".25rem", fontSize: ".9rem" }}>
      {part.lines.map((l) => <div key={l.key} style={{ display: "flex", justifyContent: "space-between", gap: "1rem" }}><span>{l.label}</span><span>{eur(l.ex)}</span></div>)}
      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem" }} className="muted"><span>{tx("Btw")}</span><span>{eur(part.vat)}</span></div>
      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", fontWeight: 600 }}><span>{tx("Totaal incl. btw")}</span><span>{eur(part.incl)}</span></div>
    </div>
  );
}

// The invoice of the order. Three choices: easy2edit makes the invoice and mails it; the team uploads its own invoice (a PDF); or the reseller invoices later himself.
// When easy2edit does not invoice the customer, the reseller gets a commission note of easy2edit (following the settings). "Annuleren" leaves the task open.
function InvoiceDialog({ o, busy, onSend, onClose }) {
  const plan = o.invoice_plan;
  const [mode, setMode] = useState(plan && plan.ex > 0 ? "easy2edit" : "upload");
  const [files, setFiles] = useState([]);
  const [own, setOwn] = useState(false);  // the invoice goes out from the reseller's own administration: nothing to upload
  const [text, setText] = useState(tx("Hierbij de factuur van je nieuwe easy2edit-website."));
  const [up, setUp] = useState(null);
  const [err, setErr] = useState("");
  const [over, setOver] = useState(false);
  const pick = useRef(null);
  const add = async (list) => {
    setErr("");
    for (const file of Array.from(list || []).slice(0, 5)) {
      setUp({ name: file.name, pct: 0 });
      try { const form = new FormData(); form.append("file", file); const r = await apiUpload(`/easy2edit/creator/${o.id}/talk/files/`, form, (pct) => setUp({ name: file.name, pct })); setFiles((x) => [...x, r]); }
      catch (e) { setErr(errorText(e)); }
    }
    setUp(null);
  };
  if (typeof document === "undefined") return null;
  const choices = [
    { key: "easy2edit", label: tx("Factuur van easy2edit"), help: tx("easy2edit maakt de factuur en mailt hem naar de klant"), off: !(plan && plan.ex > 0) },
    { key: "upload", label: tx("Eigen factuur uploaden"), help: tx("Je stuurt je eigen factuur (PDF) naar de klant") },
    { key: "later", label: tx("Later factureren"), help: tx("Je factureert de klant later zelf; de taak wordt afgevinkt") },
  ];
  const ok = mode === "upload" ? (own || !!files.length) && !up : mode === "easy2edit" ? !!(plan && plan.ex > 0) : true;
  const go = async () => { if (await onSend({ mode, files: mode === "upload" && !own ? files : [], text, own: mode === "upload" && own })) onClose(); };
  const fee = mode !== "easy2edit" && plan?.commission;
  return createPortal(
    <div className="overlay" onClick={onClose} style={{ zIndex: 3000 }}>
      <div className="card modal" role="dialog" aria-label={tx("Factuur")} onClick={(e) => e.stopPropagation()} style={{ width: "min(620px, 94vw)", display: "grid", gap: ".8rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: ".6rem" }}>
          <strong style={{ flex: 1 }}>{tx("Hoe wordt de klant gefactureerd?")}</strong>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={tx("Sluiten")}><IconX /></button>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))", gap: ".5rem" }}>
          {choices.map((c) => {
            const on = mode === c.key;
            return (
              <button key={c.key} type="button" disabled={c.off} onClick={() => setMode(c.key)} aria-pressed={on}
                style={{ textAlign: "left", display: "grid", gap: ".2rem", padding: ".7rem .8rem", borderRadius: 12, cursor: c.off ? "not-allowed" : "pointer", font: "inherit", color: "var(--text)", opacity: c.off ? .5 : 1,
                  border: `2px solid ${on ? "var(--blue)" : "var(--line)"}`, background: on ? "color-mix(in srgb, var(--blue) 10%, var(--card))" : "color-mix(in srgb, var(--text) 4%, var(--card))" }}>
                <strong style={{ fontSize: ".92rem" }}>{c.label}</strong><small className="muted">{c.help}</small>
              </button>
            );
          })}
        </div>
        {mode === "easy2edit" && plan && <div style={{ padding: ".8rem", borderRadius: 12, background: "color-mix(in srgb, var(--text) 4%, var(--card))" }}><MoneyLines part={plan} /></div>}
        {mode === "upload" && <label className="check" style={{ display: "inline-flex", alignItems: "center", gap: ".45rem", margin: 0, fontWeight: 500, justifySelf: "start" }}>
          <span className="switch"><input type="checkbox" checked={own} onChange={(e) => setOwn(e.target.checked)} /><span /></span>
          <span>{tx("De factuur komt uit de eigen administratie van de reseller")}</span>
          <InfoTip text={tx("Je verstuurt de factuur vanuit je eigen boekhouding. Er hoeft niets te worden geüpload; de klant krijgt in de chat een bericht dat de factuur van de reseller komt.")} />
        </label>}
        {mode === "upload" && !own && <>
          <input ref={pick} type="file" multiple accept="application/pdf,image/jpeg,image/png" hidden onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
          <button type="button" onClick={() => pick.current?.click()} disabled={!!up}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files); }}
            style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: ".6rem", padding: "1rem", borderRadius: 12, cursor: "pointer", font: "inherit", color: "var(--text)",
              border: `2px dashed ${over ? "var(--blue)" : "var(--line)"}`, background: over ? "color-mix(in srgb, var(--blue) 12%, var(--card))" : "var(--card)" }}>
            <IconPaperclip width={18} height={18} /><span><strong>{tx("Sleep de factuur hierheen")}</strong> <span className="muted">{tx("of klik om te kiezen")}</span></span>
          </button>
          {(!!files.length || up) && <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>
            {files.map((f) => <span key={f.id} className="badge" style={{ display: "inline-flex", alignItems: "center", gap: ".3rem" }}>{f.name}
              <button type="button" aria-label={tx("Verwijderen")} onClick={() => setFiles((x) => x.filter((y) => y.id !== f.id))} style={{ background: "none", border: 0, padding: 0, cursor: "pointer", color: "inherit", display: "inline-flex" }}><IconX width={12} height={12} /></button></span>)}
            {up && <span className="badge">{up.name} · {up.pct}%</span>}
          </div>}
        </>}
        {mode !== "later" && !(mode === "upload" && own) && <label>{tx("Bericht bij de factuur")}<textarea rows={2} value={text} onChange={(e) => setText(e.target.value)} /></label>}
        {fee && <div style={{ padding: ".8rem", borderRadius: 12, display: "grid", gap: ".4rem", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
          <strong style={{ fontSize: ".92rem" }}>{tx("Provisienota voor {0}", fee.reseller)}<InfoTip text={tx("Factureert easy2edit de klant niet, dan maakt easy2edit een provisienota voor de reseller: het aandeel van easy2edit over de licentie en de inkoop van de hosting, volgens de instellingen.")} /></strong>
          <MoneyLines part={fee} />
        </div>}
        {err && <small className="err">{err}</small>}
        <div style={{ display: "flex", justifyContent: "flex-end", gap: ".5rem", flexWrap: "wrap" }}>
          <button type="button" className="btn" onClick={onClose}>{tx("Annuleren")}</button>
          <button type="button" className="btn primary" disabled={busy || !ok} onClick={go}>
            {mode === "later" ? <><IconCheck width={15} height={15} /> {tx("Later factureren")}</> : mode === "upload" && own ? <><IconCheck width={15} height={15} /> {tx("Afvinken")}</> : <><IconSend width={15} height={15} /> {mode === "easy2edit" ? tx("Factuur maken en versturen") : tx("Versturen naar de klant")}</>}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  );
}

// Finish the stage that is open: the order goes to the next stage, with a message to the customer (and an e-mail).
function FinishStage({ o, topic, busy, onUpdate, onMoved, onComplete, onInvoice, onDesign }) {
  const st = o.stages || [];
  const at = st.findIndex((x) => x.key === o.stage);
  const next = st[at + 1];
  if (topic !== o.stage) return null;
  if (!next) return <CompleteProject o={o} busy={busy} onComplete={onComplete} onInvoice={onInvoice} />;
  const list = (o.stage_tasks || {})[o.stage] || [];
  const open = list.filter((t) => !((o.tasks || {})[o.stage] || []).includes(t.key));
  const finish = async () => {
    const warn = open.length ? tx("Nog open: {0}.", open.map((t) => tx(t.label)).join(", ")) + " " : "";
    if (!(await confirmDialog(warn + tx("De fase {0} afronden en de order naar {1} zetten? De klant krijgt er een bericht en een e-mail over.", tx(st[at].label), tx(next.label)), { okLabel: tx("Stap afronden") }))) return;
    if (!(await onUpdate({ stage: next.key, topic: next.key, text: `De fase ${st[at].label} is afgerond. We gaan verder met ${next.label}.`, finished: true, notify: true, files: [] }))) return;
    onMoved?.(next.key);
    const latest = o.design_latest;  // at every finished stage: the design picture to the newest file of the messages?
    if (latest && onDesign && (await confirmDialog(tx("Het designbeeld bijwerken naar het laatste bestand: {0}?", latest.name), { okLabel: tx("Design bijwerken"), cancelLabel: tx("Niet nu") }))) await onDesign({ how: "latest", fid: latest.id });
  };
  return (
    <div style={{ display: "flex", justifyContent: "flex-end", alignItems: "center", gap: ".8rem", flexWrap: "wrap" }}>
      {!!open.length && <small className="muted">{tx("{0} taken nog open", open.length)}</small>}
      <button type="button" className="btn primary" disabled={busy} onClick={finish}><IconCheck width={15} height={15} /> {tx("Stap afronden: naar {0}", tx(next.label))}</button>
    </div>
  );
}

// From the stage Installatie on: the live website, to look at it, log in and work on it; remarks about it go in the chat below.
function LiveSite({ o, topic }) {
  const st = (o.stages || []).map((x) => x.key);
  const raw = String(o.frontend_url || "").trim();
  if (!raw || st.indexOf(topic) < st.indexOf("installatie") || st.indexOf("installatie") < 0) return null;
  const url = /^https?:\/\//i.test(raw) ? raw : `https://${raw}`;
  return (
    <div className="pgs-card" style={{ display: "flex", alignItems: "center", gap: ".6rem 1rem", flexWrap: "wrap", background: "color-mix(in srgb, var(--blue) 8%, var(--card))" }}>
      <span style={{ flex: "1 1 220px", minWidth: 0 }}>
        <strong>{tx("De live website")}</strong> <small className="muted" style={{ overflowWrap: "anywhere" }}>{url.replace(/^https?:\/\//i, "")}</small>
        <br /><small className="muted">{tx("Bekijk de website en werk er verder aan. Opmerkingen? Schrijf ze in de chat hieronder.")}</small>
      </span>
      <a className="btn primary" href={url} target="_blank" rel="noopener noreferrer">{tx("Website openen")}</a>
      <a className="btn" href={`${url.replace(/\/+$/, "")}/login`} target="_blank" rel="noopener noreferrer">{tx("Inloggen om te bewerken")}</a>
    </div>
  );
}

// The last stage (Opgeleverd): finish the project, so it goes to the list of finished orders. The invoice that is not sent yet stays visible.
function CompleteProject({ o, busy, onComplete, onInvoice }) {
  if (!onComplete) return null;
  const finish = async () => {
    const warn = o.invoice_sent ? "" : tx("De factuur is nog niet verstuurd; dat blijft zichtbaar tot hij is verstuurd.") + " ";
    if (await confirmDialog(warn + tx("Het project afronden? Het gaat naar de lijst Afgeronde projecten en de klant krijgt er een bericht en een e-mail over."), { okLabel: tx("Project afronden") })) await onComplete();
  };
  return (
    <div style={{ display: "flex", justifyContent: "flex-end", alignItems: "center", gap: ".8rem", flexWrap: "wrap" }}>
      {!o.invoice_sent && onInvoice && <button type="button" className="btn" disabled={busy} onClick={onInvoice}><IconSend width={15} height={15} /> {tx("Factuur versturen")}</button>}
      {o.completed_at ? <span className="badge ok">{tx("Project afgerond")} · {nlDate(o.completed_at)}</span>
        : <button type="button" className="btn primary" disabled={busy} onClick={finish}><IconCheck width={15} height={15} /> {tx("Project afronden")}</button>}
    </div>
  );
}

// The conversation of one stage: the other side on the left, your own messages on the right; a change of stage as a line in the middle.
function Chat({ o, staff, topic, busy, onMailUpdate }) {
  const st = o.stages || [];
  const label = (k) => tx(st.find((x) => x.key === k)?.label || k);
  const list = [...(o.updates || [])].filter((u) => u.stage === topic).reverse();  // oldest first, as in a chat
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [topic, list.length]);
  return (
    <div style={{ display: "grid", gap: ".55rem", padding: "1rem", borderRadius: 14, background: "color-mix(in srgb, var(--blue) 4%, var(--bg, #f4f6f8))", minHeight: 160, maxHeight: 560, overflowY: "auto" }}>
      {!list.length && <p className="muted" style={{ margin: "auto", textAlign: "center" }}>{tx("Nog geen berichten in de fase {0}.", label(topic))}</p>}
      {list.map((u) => {
        const team = u.from !== "customer";
        const mine = staff ? team : !team;
        return (
          <div key={u.id} style={{ display: "grid", gap: ".35rem", justifyItems: mine ? "end" : "start" }}>
            {u.moved && <div style={{ justifySelf: "center" }}><span className="badge">{tx("Fase")}: {label(u.stage)}</span></div>}
            {(u.text || (u.files || []).length) ? (
              <div style={{ maxWidth: "min(78%, 560px)", display: "grid", gap: ".4rem", padding: ".55rem .75rem", borderRadius: mine ? "14px 14px 4px 14px" : "14px 14px 14px 4px",
                background: mine ? "color-mix(in srgb, #22c55e 20%, var(--card))" : "var(--card)", border: `1px solid ${mine ? "color-mix(in srgb, #22c55e 45%, var(--line))" : "var(--line)"}`, boxShadow: "0 1px 2px rgba(0,0,0,.06)" }}>
                <small style={{ fontWeight: 700, color: mine ? "color-mix(in srgb, #15803d 85%, var(--text))" : "var(--blue)" }}>{u.by || (team ? tx("Team") : tx("Klant"))}{team ? "" : ` · ${tx("klant")}`}</small>
                {u.text && <div style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{u.finished ? tx("De fase {0} is afgerond. We gaan verder met {1}.", label(u.finished), label(u.stage)) : u.text}</div>}
                {!!(u.files || []).length && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))", gap: ".4rem" }}>{u.files.map((f) => <TalkFile key={f.id} orderId={o.id} f={f} />)}</div>}
                <div style={{ display: "flex", gap: ".5rem", justifyContent: "flex-end", alignItems: "center" }}>
                  {staff && team && onMailUpdate && (
                    <button type="button" className="btn sm" disabled={busy} title={tx("Deze update mailen naar de klant")} onClick={() => onMailUpdate(u.id)} style={{ display: "inline-flex", alignItems: "center", gap: ".3rem", padding: ".25rem .6rem", fontSize: ".85rem" }}>
                      <IconMail width={14} height={14} /> {u.mailed ? tx("Opnieuw mailen") : tx("Mailen")}</button>
                  )}
                  {u.mailed && <small className="muted">{tx("Gemaild")}</small>}
                  <small className="muted">{nlDate(u.at)} {String(u.at).slice(11, 16)}</small>
                </div>
              </div>
            ) : !u.moved ? null : <small className="muted" style={{ justifySelf: "center" }}>{nlDate(u.at)} {String(u.at).slice(11, 16)}{u.by ? ` · ${u.by}` : ""}</small>}
          </div>
        );
      })}
      <div ref={end} />
    </div>
  );
}

// Write a message about this stage, with pictures, videos and PDFs (choose, drop, or paste with Ctrl+V). Staff: also move the order to the chosen stage and mail it.
function Composer({ o, staff, busy, topic, onUpdate, onMessage, onMoved }) {
  const [text, setText] = useState("");
  const box = useRef(null);
  const [stage, setStage] = useState(o.stage);  // staff: the stage the order is in (another one moves it)
  useEffect(() => { setStage(o.stage); }, [o.stage]);
  const [files, setFiles] = useState([]);
  const [up, setUp] = useState(null);  // {name, pct} while a file is uploading
  const [err, setErr] = useState("");
  const [notify, setNotify] = useState(true);
  const [over, setOver] = useState(false);
  const pick = useRef(null);
  const st = o.stages || [];
  const label = (k) => tx(st.find((x) => x.key === k)?.label || k);
  const add = async (list) => {
    setErr("");
    for (const file of Array.from(list || []).slice(0, Math.max(0, 10 - files.length))) {
      setUp({ name: file.name, pct: 0 });
      try {
        const form = new FormData(); form.append("file", file);
        const r = await apiUpload(`/easy2edit/creator/${o.id}/talk/files/`, form, (pct) => setUp({ name: file.name, pct }));
        setFiles((x) => [...x, r]);
      } catch (e) { setErr(errorText(e)); }
    }
    setUp(null);
  };
  const moving = staff && stage !== o.stage;
  const send = async () => {
    const done = staff ? await onUpdate?.({ stage, topic: moving ? stage : topic, text, notify, files }) : await onMessage?.({ topic, text, files });
    if (done) { setText(""); setFiles([]); if (moving) onMoved?.(stage); }
  };
  return (
    <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setOver(false); }} onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files); }}
      style={{ display: "grid", gap: ".6rem", padding: ".8rem", borderRadius: 14, background: "color-mix(in srgb, var(--blue) 5%, var(--card))" }}>
      <strong>{staff ? tx("Bericht aan de klant") : tx("Bericht aan je reseller")} <small className="muted" style={{ fontWeight: 400 }}>· {tx("fase")} {label(moving ? stage : topic)}</small></strong>
      <textarea ref={box} rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder={staff ? tx("Bijvoorbeeld: het design is klaar, kijk je even mee?") : tx("Een vraag of een wijziging? Schrijf het hier.")}
        onPaste={(e) => { if (e.clipboardData?.files?.length) { e.preventDefault(); add(e.clipboardData.files); } }} />
      <input ref={pick} type="file" multiple accept={ACCEPT} hidden onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
      <button type="button" disabled={!!up || files.length >= 10} onClick={() => pick.current?.click()}
        style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: ".6rem", flexWrap: "wrap", padding: "1rem", borderRadius: 12, cursor: "pointer", font: "inherit", color: "var(--text)",
          border: `2px dashed ${over ? "var(--blue)" : "var(--line)"}`, background: over ? "color-mix(in srgb, var(--blue) 12%, var(--card))" : "var(--card)", transition: ".15s" }}>
        <IconPaperclip width={18} height={18} />
        <span><strong>{over ? tx("Laat los om toe te voegen") : tx("Sleep bestanden hierheen")}</strong> <span className="muted">{tx("of klik om te kiezen")}</span></span>
        <small className="muted" style={{ flexBasis: "100%", textAlign: "center" }}>{tx("Afbeeldingen, video's en PDF's · tot 10 bestanden, max. 100 MB per bestand")}</small>
      </button>
      {(!!files.length || up) && (
        <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>
          {files.map((f) => (
            <span key={f.id} className="badge" style={{ display: "inline-flex", alignItems: "center", gap: ".3rem", padding: ".25rem .6rem", fontSize: ".85rem" }}>{f.type.startsWith("video/") ? <IconVideo width={12} height={12} /> : null}{f.name}
              <button type="button" aria-label={tx("Verwijderen")} title={tx("Verwijderen")} onClick={() => setFiles((x) => x.filter((y) => y.id !== f.id))} style={{ background: "none", border: 0, padding: 0, cursor: "pointer", color: "inherit", display: "inline-flex" }}><IconX width={12} height={12} /></button></span>
          ))}
          {up && <span className="badge">{up.name} · {up.pct}%</span>}
        </div>
      )}
      {err && <small className="err">{err}</small>}
      <div style={{ display: "flex", gap: ".6rem 1.2rem", alignItems: "center", flexWrap: "wrap", paddingTop: ".7rem", borderTop: "1px solid var(--line)" }}>
        {staff ? <>
          <div style={{ display: "inline-flex", alignItems: "center", gap: ".5rem" }}>
            <label htmlFor={`ov-stage-${o.id}`} style={{ display: "inline", fontWeight: 500, whiteSpace: "nowrap" }} className="muted">{tx("Fase van de order")}</label>
            <select id={`ov-stage-${o.id}`} value={stage} onChange={(e) => setStage(e.target.value)} style={{ width: "auto", minWidth: 150, padding: ".5rem .7rem" }}>{st.map((x) => <option key={x.key} value={x.key}>{tx(x.label)}</option>)}</select>
          </div>
          <label className="check" style={{ display: "inline-flex", alignItems: "center", gap: ".5rem", margin: 0, fontWeight: 500, whiteSpace: "nowrap" }}>
            <span className="switch"><input type="checkbox" checked={notify} onChange={(e) => setNotify(e.target.checked)} /><span /></span>
            <span>{tx("Ook mailen naar de klant")}</span>
          </label>
        </> : <small className="muted">{tx("Je reseller krijgt je bericht per e-mail.")}</small>}
        <button type="button" className="btn primary" disabled={busy || !!up || (!text.trim() && !files.length && !moving)} onClick={send} style={{ marginLeft: "auto" }}>
          <IconSend width={15} height={15} /> {busy ? tx("Bezig…") : moving ? tx("Naar fase {0} en versturen", label(stage)) : tx("Versturen")}</button>
      </div>
    </div>
  );
}

// A file in a message: a picture or the first page of a PDF as a preview, a video that plays here; fetched with the login (the files are private).
function TalkFile({ orderId, f }) {
  const [src, setSrc] = useState("");
  const [video, setVideo] = useState("");
  const [loading, setLoading] = useState(false);
  const isVideo = String(f.type).startsWith("video/");
  const isPdf = String(f.type).includes("pdf");
  const url = (thumb) => `${apiBase()}/api/easy2edit/creator/${orderId}/talk/files/${f.id}/${thumb ? "?thumb=1" : ""}`;
  const blob = (u) => { const token = getToken(); return fetch(u, { headers: token ? { Authorization: `Token ${token}` } : {} }).then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status))))); };
  useEffect(() => {
    if (isVideo || (isPdf && !f.thumb)) return undefined;
    let made = "", gone = false;
    blob(url(true)).then((b) => { if (gone) return; made = URL.createObjectURL(b); setSrc(made); }).catch(() => {});
    return () => { gone = true; if (made) URL.revokeObjectURL(made); };
  }, [f.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { if (video) URL.revokeObjectURL(video); }, [video]);
  const play = async () => { setLoading(true); try { setVideo(URL.createObjectURL(await blob(url(false)))); } catch { /* the name stays */ } setLoading(false); };
  const path = `/easy2edit/creator/${orderId}/talk/files/${f.id}/`;
  const [menu, setMenu] = useState(false);
  if (isVideo && video) return <video src={video} controls autoPlay style={{ width: "100%", borderRadius: 10, background: "#000", gridColumn: "1 / -1" }} />;
  return (
    <FileChoice f={f} path={path} open={menu} onClose={() => setMenu(false)} onPlay={isVideo ? play : null}>
    <button type="button" title={f.name} onClick={() => setMenu((m) => !m)} style={{ display: "grid", gap: ".2rem", padding: 0, border: "1px solid var(--border)", borderRadius: 10, overflow: "hidden", background: "var(--card)", cursor: "pointer", textAlign: "left" }}>
      <span style={{ display: "grid", placeItems: "center", aspectRatio: "4 / 3", background: "color-mix(in srgb, var(--blue) 6%, var(--card))", color: "var(--blue)", position: "relative" }}>
        {src ? <img src={src} alt="" style={{ width: "100%", height: "100%", objectFit: isPdf ? "contain" : "cover", objectPosition: "top", background: "#fff" }} />
          : isVideo ? <span style={{ display: "grid", placeItems: "center", gap: ".2rem" }}><IconVideo width={26} height={26} /><small>{loading ? tx("Laden…") : tx("Afspelen")}</small></span>
          : <strong>{isPdf ? "PDF" : "…"}</strong>}
        {isPdf && src && <span className="e2e-badge" style={{ position: "absolute", right: 5, bottom: 5, background: "var(--blue)", color: "#fff", borderColor: "var(--blue)", fontSize: ".65rem" }}>PDF</span>}
      </span>
      <small className="muted" style={{ padding: "0 .45rem .35rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</small>
    </button>
    </FileChoice>
  );
}

// A click on a file: a small choice under it, "Bekijken" (in a pop-up) or "Downloaden". A video can also be played in place.
function FileChoice({ f, path, open, onClose, onPlay, children }) {
  const [view, setView] = useState(false);
  return (
    <div style={{ display: "grid", gap: ".35rem", alignContent: "start", minWidth: 0 }}>
      {children}
      {open && (
        <div style={{ display: "flex", gap: ".3rem", flexWrap: "wrap" }}>
          <button type="button" className="btn" style={{ padding: ".25rem .55rem", fontSize: ".8rem" }} onClick={() => { onClose(); if (onPlay) onPlay(); else setView(true); }}><IconEye width={13} height={13} /> {onPlay ? tx("Afspelen") : tx("Bekijken")}</button>
          <button type="button" className="btn" style={{ padding: ".25rem .55rem", fontSize: ".8rem" }} onClick={() => { onClose(); downloadFile(path, f.name).catch(() => {}); }}><IconDownload width={13} height={13} /> {tx("Downloaden")}</button>
        </div>
      )}
      {view && <FileViewer f={f} path={path} onClose={() => setView(false)} />}
    </div>
  );
}

// The file in a pop-up: a picture, a PDF (in the viewer of the browser) or a video; fetched with the login (the files are private).
function FileViewer({ f, path, onClose }) {
  const [src, setSrc] = useState("");
  const [err, setErr] = useState("");
  const type = String(f.type || "");
  const isPdf = type.includes("pdf") || /\.pdf$/i.test(f.name || "");
  const isVideo = type.startsWith("video/");
  useEffect(() => {
    let made = "", gone = false;
    const token = getToken();
    fetch(`${apiBase()}/api${path}`, { headers: token ? { Authorization: `Token ${token}` } : {} })
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => { if (gone) return; made = URL.createObjectURL(isPdf ? new Blob([b], { type: "application/pdf" }) : b); setSrc(made); })
      .catch(() => { if (!gone) setErr(tx("Het bestand kon niet worden geladen.")); });
    const k = (e) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", k);
    return () => { gone = true; if (made) URL.revokeObjectURL(made); document.removeEventListener("keydown", k); };
  }, [path]); // eslint-disable-line react-hooks/exhaustive-deps
  if (typeof document === "undefined") return null;
  return createPortal(
    <div className="overlay" onClick={onClose} style={{ zIndex: 3000 }}>
      <div className="card modal" role="dialog" aria-label={f.name} onClick={(e) => e.stopPropagation()} style={{ width: "min(1100px, 94vw)", maxWidth: "94vw", display: "grid", gap: ".6rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: ".6rem" }}>
          <strong style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</strong>
          <button type="button" className="btn" onClick={() => downloadFile(path, f.name).catch(() => {})}><IconDownload width={14} height={14} /> {tx("Downloaden")}</button>
          <button type="button" className="icon-btn" onClick={onClose} aria-label={tx("Sluiten")}><IconX /></button>
        </div>
        <div style={{ display: "grid", placeItems: "center", minHeight: 200, maxHeight: "80vh", overflow: "auto", background: "color-mix(in srgb, var(--blue) 4%, var(--bg, #f4f6f8))", borderRadius: 10 }}>
          {err ? <p className="muted">{err}</p> : !src ? <p className="muted">{tx("Laden…")}</p>
            : isPdf ? <iframe src={src} title={f.name} style={{ width: "100%", height: "78vh", border: 0, background: "#fff" }} />
            : isVideo ? <video src={src} controls autoPlay style={{ maxWidth: "100%", maxHeight: "78vh" }} />
            : <img src={src} alt={f.name} style={{ maxWidth: "100%", maxHeight: "78vh", objectFit: "contain" }} />}
        </div>
      </div>
    </div>,
    document.body,
  );
}

// A card with design files (pictures or PDFs the customer uploaded): two columns, the text left and the files right (a click downloads the file).
export function WithDesign({ o, children, staff = false, busy = false, onDesign = null }) {
  const files = o.design?.files || [];
  const tools = staff && onDesign;  // the team: the newest file of the messages, or a picture of the live website, as the design picture
  if (!files.length && !tools) return children;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem 1.4rem", alignItems: "start" }}>
      <div style={{ display: "grid", gap: "1rem", minWidth: 0 }}>{children}</div>
      <div style={{ display: "grid", gap: ".6rem" }}>
        <strong>{tx("Design")}</strong>
        {!files.length && <small className="muted">{tx("Nog geen designbeeld.")}</small>}
        <div style={{ display: "grid", gridTemplateColumns: files.length > 1 ? "repeat(auto-fill, minmax(140px, 1fr))" : "1fr", gap: ".6rem" }}>
          {files.map((x) => (
            <DesignFile key={x.id} x={x} many={files.length > 1} />
          ))}
        </div>
        {tools && <div style={{ display: "flex", gap: ".4rem", flexWrap: "wrap" }}>
          {o.design_latest && <button type="button" className="btn sm" disabled={busy} title={o.design_latest.name} onClick={() => onDesign({ how: "latest", fid: o.design_latest.id })}>{tx("Laatste bestand als design")}</button>}
          {o.frontend_url && <button type="button" className="btn sm" disabled={busy} onClick={() => onDesign({ how: "screenshot" })}>{tx("Schermafbeelding live website")}</button>}
        </div>}
      </div>
    </div>
  );
}

function DesignFile({ x, many }) {
  const [menu, setMenu] = useState(false);
  return (
    <FileChoice f={x} path={`/easy2edit/creator/design/${x.id}/`} open={menu} onClose={() => setMenu(false)}>
            <button type="button" title={x.name} onClick={() => setMenu((m) => !m)}
              style={{ display: "grid", gap: ".3rem", padding: 0, border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden", background: "var(--card)", cursor: "pointer", textAlign: "left" }}>
              <span style={{ display: "grid", placeItems: "center", aspectRatio: many ? "3 / 4" : "4 / 3", background: "color-mix(in srgb, var(--blue) 5%, var(--card))", color: "var(--blue)" }}><DesignThumb x={x} /></span>
              <small className="muted" style={{ padding: "0 .6rem .5rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{x.name}</small>
            </button>
    </FileChoice>
  );
}
