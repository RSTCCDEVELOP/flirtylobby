// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { Busy } from "../../../../components/PageLoader";
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "../../../../components/AuthContext";
import { IconCart, IconGrid, IconInfo, IconRefresh, IconSettings } from "../../../../components/Icons";
import ModuleOffAlert from "../../../../components/ModuleOffAlert";
import { InstalledTiles, ManageModal, PluginLibrary } from "../../../../components/PluginTiles";
import PluginFrame from "../../../../components/PluginFrame";
import SaveStatus from "../../../../components/SaveStatus";
import Tabs from "../../../../components/Tabs";
import { api, apiBase, downloadFile, errorText, getToken } from "../../../../lib/api";
import { useAutoSave } from "../../../../lib/autosave";
import { PluginConfig, PluginTabs, PluginWarnings, SECTION_LABEL } from "../../../../components/PluginParts";
import { confirmDialog } from "../../../../lib/dialog";
import { tx } from "../../../../lib/t";
import InfoTip from "../../../../components/InfoTip";

export default function PluginsPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState("installed");
  const [d, setD] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [manage, setManage] = useState(null);  // the name of the plugin whose settings are open in the pop-up
  const input = useRef(null);
  const load = useCallback(() => api("/plugins/").then(setD).catch((e) => setMsg({ ok: false, text: errorText(e), module: e?.data?.module })), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { const f = () => load(); window.addEventListener("licence-reverted", f); return () => window.removeEventListener("licence-reverted", f); }, [load]);  // "Nu niet" in the licence question undid a switch: read the state again
  const upd = (p) => setD((x) => ({ ...x, plugins: x.plugins.map((o) => (o.name === p.name ? p : o)) }));

  async function upload(file) {
    if (!file) return;
    setBusy(true); setMsg(null);
    try {
      const fd = new FormData(); fd.append("file", file);
      const p = await api("/plugins/upload/", { method: "POST", body: fd });
      await load();
      setMsg({ ok: true, text: tx("Plugin {0} {1} is geïnstalleerd. Zet hem aan bij Geïnstalleerd als je hem wilt gebruiken.", p.title, p.version) });
      setTab("installed");
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setBusy(false);
  }
  async function toggle(p, on) {
    setMsg(null);
    const off = on ? p.requires_off || [] : [];
    if (off.length && !(await confirmDialog(tx("{0} heeft ook {1} nodig. Die staan nog uit. Ook aanzetten?", p.title, off.map((x) => x.title).join(", ")), { title: tx("Plugins aanzetten"), okLabel: tx("Alles aanzetten") }))) return;
    try { const r = await api(`/plugins/${p.name}/`, { method: "PATCH", body: { enabled: on, with_requires: off.length > 0 } }); upd(r); window.dispatchEvent(new Event("plugins-changed")); if (off.length) load(); if (on && r.payments_notice) setMsg({ ok: false, text: tx(r.payments_notice) }); }
    catch (e) { setMsg({ ok: false, text: errorText(e) }); load(); }
  }
  async function remove(p) {
    if (!(await confirmDialog(tx("Plugin {0} verwijderen? De map met bestanden, de instellingen en de gegevens van de plugin worden gewist.", p.title), { title: tx("Plugin verwijderen"), okLabel: tx("Verwijderen"), danger: true }))) return false;
    try { await api(`/plugins/${p.name}/`, { method: "DELETE" }); window.dispatchEvent(new Event("plugins-changed")); load(); return true; } catch (e) { setMsg({ ok: false, text: errorText(e) }); return false; }
  }
  async function scan() {
    setBusy(true); setMsg(null);
    try {
      const r = await api("/plugins/scan/", { method: "POST" });
      setD((x) => ({ ...x, plugins: r.plugins }));
      setMsg(r.problems.length ? { ok: false, text: r.problems.map((x) => `${x.folder}: ${x.problem}`).join(" · ") } : { ok: true, text: tx("Map gescand: {0} plugin(s) gevonden.", r.found.length) });
      setTab("installed");
    } catch (e) { setMsg({ ok: false, text: errorText(e) }); }
    setBusy(false);
  }
  async function example() {
    const res = await fetch(`${apiBase()}/api/plugins/example/`, { headers: { Authorization: `Token ${getToken()}` } });
    if (!res.ok) return setMsg({ ok: false, text: tx("De voorbeeldplugin kon niet worden opgehaald.") });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob()); a.download = "hello-plugin.zip"; a.click();
  }

  const outdated = d?.plugins.filter((p) => ["outdated", "incompatible", "newer"].includes(p.compat)) || [];
  if (!user?.is_staff && !user?.demo_switch) return <p className="muted">{tx("Alleen superadmins beheren plugins.")}</p>;
  if (!d) return msg ? <ModuleOffAlert msg={msg} /> : <Busy />;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{tx("Plugins")}<InfoTip text="Losse programma's die je los van het systeem uploadt en die er wel mee samenwerken: eigen pagina's, routes, instellingen en reacties op gebeurtenissen." /></h1>
        </div>
      </div>
      {msg && <div className={msg.ok ? "alert ok" : "alert"} style={{ marginBottom: "1rem" }}>{msg.text}</div>}

      <Tabs value={tab} onChange={setTab} tabs={[["installed", "Geïnstalleerd", <IconGrid key="i" />, d.plugins.length || undefined], ["library", "Bibliotheek", <IconCart key="l" />], ["upload", "Uploaden", <IconRefresh key="u" />], ["develop", "Ontwikkelen", <IconSettings key="d" />], ["info", "Info", <IconInfo key="n" />, outdated.length || undefined]]} />

      {tab === "installed" && (
        <>
          {!d.plugins.length && <p className="muted" style={{ marginTop: "1rem" }}>{tx("Er zijn nog geen plugins. Upload een zipbestand, of zet een map in")} <code>{d.folder}</code> {tx("en kies Map scannen.")} <button type="button" className="btn sm" onClick={() => setTab("library")}>{tx("Bibliotheek")}</button></p>}
          <InstalledTiles plugins={d.plugins} onToggle={toggle} onManage={(p) => setManage(p.name)} />
        </>
      )}

      {tab === "library" && <PluginLibrary onChanged={() => { load(); window.dispatchEvent(new Event("plugins-changed")); }} />}

      {manage && (() => {
        const p = d.plugins.find((x) => x.name === manage);
        if (!p) return null;
        return (
          <ManageModal p={p} onClose={() => setManage(null)} onToggle={(on) => toggle(p, on)} blocked={(!!p.blocked || (p.requires_missing || []).length > 0) ? tx("Deze plugin kan niet aan: er mist iets of hij is niet geschikt voor dit systeem.") : ""}
            footer={(
              <>
                <button type="button" className="btn danger" onClick={async () => { if (await remove(p)) setManage(null); }}>{tx("Verwijderen")}</button>
                <span className="pl-modal__spacer" />
                {user?.is_staff && <button type="button" className="btn" onClick={() => downloadFile(`/plugins/${p.name}/download/`, `${p.name}-${p.version}.zip`).catch((e) => setMsg({ ok: false, text: errorText(e) }))}>{tx("Downloaden (zip)")}</button>}
                {p.enabled && p.has_web && p.menu && <a className="btn" href={`/dashboard/plugins/${p.name}`}>{tx("Open de pagina van de plugin")}</a>}
                <a className="btn" href={`/dashboard/admin/plugins/${p.name}`}>{tx("Instellingen")}</a>
                <button type="button" className="btn primary" onClick={() => setManage(null)}>{tx("Sluiten")}</button>
              </>
            )}>

            {(p.requires?.length > 0 || p.required_by?.length > 0) && <p className="muted" style={{ margin: 0, fontSize: ".85rem" }}>{p.requires?.length > 0 && <>{tx("Heeft nodig:")} {p.requires.join(", ")}. </>}</p>}
            <PluginTabs p={p} onSaved={upd} extra={p.settings_web && p.enabled ? [["shopsettings", "Instellingen", <IconSettings key="ss" />]] : []}>
              {(tab) => tab === "shopsettings" && p.settings_web && p.enabled && <PluginFrame name={p.name} file={p.settings_web} title={`${p.title} – ${tx("instellingen")}`} bare />}
            </PluginTabs>
          </ManageModal>
        );
      })()}

      {tab === "info" && (
        <div style={{ display: "grid", gap: "1rem", paddingTop: "1rem" }}>
          {outdated.length > 0 ? (
            <div className="alert" style={{ background: "#fef3c7", color: "#78350f", margin: 0 }}><strong>{tx("Plugins bijwerken:")}</strong> {outdated.map((p) => `${p.title} ${p.version}`).join(", ")} {tx("zijn niet meer up-to-date voor systeemversie {0}.", d.system_version)}</div>
          ) : (
            <div className="alert ok" style={{ margin: 0 }}>{tx("Alle plugins zijn up-to-date voor systeemversie {0}.", d.system_version)}</div>
          )}
          <p className="muted" style={{ margin: 0, fontSize: ".85rem" }}>{tx("Een plugin is gemaakt voor één versie van het systeem. Is die ouder, dan werkt hij meestal nog, maar werk hem bij in de Bibliotheek (Updaten) zodra er een nieuwe versie is.")}</p>
        </div>
      )}

      {tab === "upload" && (
        <div className="card" style={{ marginTop: "1rem", display: "flex", flexDirection: "column", gap: ".8rem" }}>
          <p className="muted" style={{ margin: 0 }}>{tx("Alleen plugins die onze ontwikkelaar heeft ondertekend (gebouwd met plugin_build). Kies het zipbestand van de plugin. Het wordt uitgepakt in de map van de plugin. Een plugin met dezelfde naam wordt bijgewerkt (de instellingen blijven). Na het uploaden staat een nieuwe plugin uit.")}</p>
          <div className={`dropzone ${over ? "over" : ""}`} role="button" tabIndex={0} onClick={() => input.current.click()} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files[0]); }}>
            <span>{busy ? tx("Bezig…") : tx("Sleep het zipbestand hierheen of klik om te kiezen")}</span>
            <input ref={input} type="file" accept=".zip,application/zip" hidden onChange={(e) => { upload(e.target.files[0]); e.target.value = ""; }} />
          </div>
          <small className="muted">{tx("Maximaal {0} MB. Het zipbestand moet een plugin.json bevatten.", d.max_zip_mb)}</small>
          <div className="row" style={{ justifyContent: "flex-start", alignItems: "center", gap: ".6rem", borderTop: "1px solid var(--line)", paddingTop: ".8rem" }}>
            <button type="button" className="btn" disabled={busy} onClick={scan}>{busy ? tx("Bezig…") : tx("Map op de server scannen")}</button>
            <small className="muted">{tx("Zoekt plugins in")} <code>{d.folder}</code></small>
          </div>
        </div>
      )}

      {tab === "develop" && (
        <div className="card" style={{ marginTop: "1rem", display: "flex", flexDirection: "column", gap: ".8rem" }}>
          <p style={{ margin: 0 }}>{tx("Een plugin ontwikkel je in een eigen map:")} <code>{d.folder}/<em>naam</em>/</code>. {tx("Die map hoort niet bij de code van het systeem (staat niet in Git) en wordt apart geüpload of op de server gezet. Met plugin_build (alleen de ontwikkelaar) wordt hij ondertekend en voor deze systeemversie gebouwd.")}</p>
          <ul style={{ margin: 0, paddingLeft: "1.2rem", lineHeight: 1.7 }}>
            <li><code>plugin.json</code>: {tx("naam, titel, versie, instellingen, menu en de gebeurtenissen waar de plugin op reageert.")}</li>
            <li><code>plugin.py</code>: {tx("het programma. Met register(system) schrijf je in op gebeurtenissen en voeg je routes toe. Je mag alles van het systeem importeren en gebruiken.")}</li>
            <li><code>web/index.html</code>: {tx("een eigen pagina in het dashboard. Met system.api(...) praat de pagina met het systeem namens de ingelogde gebruiker.")}</li>
          </ul>
          <p className="muted" style={{ margin: 0 }}>{tx("Gebeurtenissen:")} {d.events.join(", ")}.</p>
          <div className="row" style={{ justifyContent: "flex-start" }}>
            <button type="button" className="btn" disabled={busy} onClick={scan}>{tx("Map scannen")}</button>
            <button type="button" className="btn" onClick={example}>{tx("Voorbeeldplugin downloaden (om mee te beginnen)")}</button>
          </div>
        </div>
      )}
    </>
  );
}
