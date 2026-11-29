// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { lvl } from "../lib/perms";
import { tx } from "../lib/t";
import { useModules } from "./Modules";
import { createPortal } from "react-dom";
import PageSettingsModal from "./PageSettingsModal";
import PageTemplatesTab from "./PageTemplatesTab";
import { IconX } from "./Icons";
import { useSession } from "./Session";

// The settings of the page that you are editing (name, address, menu, page layout, security, SEO, background ...), in the panel at the left of the editor:
// the same screen as Admin > Pagina's, without the window.
export default function PageSettingsPanel({ lead = null }) {
  const { user, editing } = useSession();
  const mods = useModules();
  const path = usePathname() || "/";
  const router = useRouter();
  const [data, setData] = useState(null); // {page, langs}
  const [msg, setMsg] = useState("");
  const [tpl, setTpl] = useState(false);  // the pop-up Page templates (Page menu of the editor)
  const [changed, setChanged] = useState(false);
  useEffect(() => { const on = () => setTpl(true); window.addEventListener("pb-page-templates", on); return () => window.removeEventListener("pb-page-templates", on); }, []);
  const allowed = editing && user && !path.startsWith("/dashboard") && mods?.pages !== false && lvl(user, "pages") >= 2;
  useEffect(() => {
    if (!allowed) return;
    let live = true;
    Promise.all([api("/pages/"), api("/languages/")]).then(([{ pages }, langs]) => {
      if (!live) return;
      const clean = path.length > 1 ? path.replace(/\/$/, "") : path;
      const page = pages.find((p) => p.path === clean);
      if (page) setData({ page, langs }); else setMsg(tx("Deze pagina staat niet in Admin → Pagina's, dus er zijn geen pagina-instellingen."));
    }).catch((e) => live && setMsg(errorText(e)));
    return () => { live = false; };
  }, [allowed, path]);
  if (!allowed) return lead;  // (no rights for the page settings: only the layout settings)
  return (
    <div className="pgs-panel">
      {msg && <p className="muted">{msg}</p>}
      {!data && lead}
      {data && <PageSettingsModal docked lead={lead} key={data.page.key} page={data.page} languages={data.langs.languages} defaultLang={data.langs.default} canSeo={mods?.seo !== false && lvl(user, "seo") >= 1} onClose={() => {}} onSaved={() => router.refresh()} />}
      {tpl && data && typeof document !== "undefined" && createPortal(
        <div className="overlay" style={{ zIndex: 3000 }} role="dialog" aria-modal="true" aria-label={tx("Page templates")} onClick={() => { setTpl(false); if (changed) window.location.reload(); }}>
          <div className="card modal form pgs" onClick={(e) => e.stopPropagation()} data-easy2edit-tag="ui-page-templates-popup">
            <div className="row between"><h2 style={{ margin: 0 }}>{tx("Page templates")}</h2><button type="button" className="btn sm" onClick={() => { setTpl(false); if (changed) window.location.reload(); }} aria-label={tx("Sluiten")}><IconX /></button></div>
            <PageTemplatesTab page={data.page} lang={data.langs.default} onLoaded={() => setChanged(true)} />
          </div>
        </div>, document.body)}
    </div>
  );
}
