// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { tx } from "../../../lib/t";
import { useEffect, useState } from "react";
import { useAuth } from "../../../components/AuthContext";
import { api } from "../../../lib/api";
import { lvl } from "../../../lib/perms";
import AdminTiles from "../../../components/AdminTiles";
import TileSearch from "../../../components/TileSearch";
import Collapsible from "../../../components/Collapsible";
import PresetPicker, { usePresets } from "../../../components/PresetPicker";
import AdminAiBlock from "../../../components/AdminAiBlock";
import SettingsBackup from "../../../components/SettingsBackup";
import ManualButtons from "../../../components/ManualButtons";
import { useModules } from "../../../components/Modules";
import { can } from "../../../lib/perms";
import { useAdminSetup } from "../../../lib/adminsetup";
import InfoTip from "../../../components/InfoTip";

// Admin dashboard: only the modules this user has access to (with their access level)
export default function AdminHome() {
  const { user } = useAuth();
  const canSet = lvl(user, "system") >= 3;
  const mods = useModules();
  const aiOn = mods.ai !== false && !!user && (user.is_staff || can(user, "ai.manage"));
  const setup = useAdminSetup();  // easy2edit admin setup: which blocks the dashboard shows
  const presets = usePresets(true);  // only the installations the superadmin released
  const [credit, setCredit] = useState(null); // show "© easy2edit <year>" at the bottom of every page
  useEffect(() => { if (canSet) api("/system/").then((d) => setCredit(d.settings.show_credit !== false)).catch(() => {}); }, [canSet]);
  async function toggle(on) {
    setCredit(on);
    try { await api("/system/", { method: "PUT", body: { show_credit: on } }); window.location.reload(); } catch { setCredit(!on); }
  }
  return (
    <>
      <h1>{tx("Admin")}<InfoTip text="Alleen de onderdelen waar jij toegang toe hebt. Het niveau (gebruik, bewerken of beheer) staat op de tegel." /></h1>
      <TileSearch />
      <Collapsible id="admin-overview" title={tx("Mijn beheeronderdelen")}>
        <AdminTiles />
      </Collapsible>

      {aiOn && setup.blocks.ai && (
        <Collapsible id="admin-ai" title={tx("AI-gebruik")}>
          <AdminAiBlock />
        </Collapsible>
      )}

      {canSet && setup.blocks.presets && presets && presets.length > 0 && (
        <Collapsible id="admin-presets" title={tx("Standaard installaties")}>
          <PresetPicker adminOnly demo={!!user?.is_staff} />
        </Collapsible>
      )}

      {user?.is_staff && setup.blocks.backup && (
        <Collapsible id="admin-settings-backup" title={tx("Instellingen back-up")}>
          <SettingsBackup />
        </Collapsible>
      )}

      {setup.blocks.about && (
      <Collapsible id="admin-about" title={tx("Over easy2edit")}>
        <div className="about-logo">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logos/easy2edit/logo.png" alt="easy2edit" className="logo-light has-dark" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logos/easy2edit/logo_dark.png" alt="easy2edit" className="logo-dark" />
        </div>
        <ManualButtons />
        <div className="stack-sm" style={{ maxWidth: 760 }}>
          <p style={{ margin: 0 }}><strong>{tx("easy2edit is een eenvoudig, modulair beheersysteem voor portals en data.")}</strong></p>
          <p style={{ margin: 0 }}>{tx("Je bouwt je website of portal uit blokken die je zelf aan- en uitzet: gebruikers en rollen, pagina's en menu, community, abonnementen, SEO en meer. Wat je niet nodig hebt, staat uit en komt niet in beeld.")}</p>
          <ul style={{ margin: 0, paddingLeft: "1.2rem", display: "grid", gap: ".3rem" }}>
            <li>{tx("Modulair: zet onderdelen aan of uit en geef elk onderdeel zijn eigen rechten.")}</li>
            <li>{tx("Thema's: de hele uitstraling, met logo's en e-mails, wissel je met één klik via themapakketten.")}</li>
            <li>{tx("Plugins: breid het systeem uit met ondertekende plugins, zoals de webshop of de marktplaats.")}</li>
            <li>{tx("Eenvoudig bewerken: pas teksten, afbeeldingen en pagina's direct op de website aan.")}</li>
            <li>{tx("Alles in een back-up: instellingen, thema's en plugins exporteer en importeer je in één bestand.")}</li>
          </ul>
          {credit !== null && (
            <label className="check sec-toggle" style={{ marginTop: ".6rem" }}>
              <span className="switch"><input type="checkbox" checked={credit} onChange={(e) => toggle(e.target.checked)} /><span /></span>
              <span>{tx("easy2edit-vermelding onderaan elke pagina tonen")}<InfoTip text={tx("© easy2edit {0} met een link naar easy2edit.com.", new Date().getFullYear())} raw /></span>
            </label>
          )}
          <p style={{ margin: 0 }}>{tx("Meer informatie:")} <a href="https://easy2edit.com" target="_blank" rel="noopener noreferrer" style={{ color: "var(--blue)", fontWeight: 600 }}>easy2edit.com</a></p>
        </div>
      </Collapsible>
      )}
    </>
  );
}
