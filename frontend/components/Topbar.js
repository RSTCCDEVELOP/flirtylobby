// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

import { EditableText } from "./EditMode";
import { ICON_PATHS as PATHS } from "./TopbarIcons";
import TopbarEdit from "./TopbarEditLazy";
import TopbarTools from "./TopbarTools";


// The strip above the header (a shop menu: free shipping, return period ...): up to three short texts with an icon. The texts are edited on the page itself (edit mode) and have a translation per language.
// Whether it shows, its alignment and the icons are attributes on <html> (set in layout.js, changed live by the header editor), so this works in server and client pages alike.
export default function Topbar() {
  return (
    <div className="site-topbar" data-easy2edit-tag="ui-topbar">
      {[1, 2, 3, 4, 5].map((n) => (
        <span key={n} className={`topbar-item n${n}`}>
          {Object.entries(PATHS).map(([k, d]) => <svg key={k} className={`ti ti-${k}`} viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d}</svg>)}
          <EditableText id={`header.topbar.${n}`} as="span" fallback={["Gratis verzending", "14 dagen bedenktijd", "Met zorg geselecteerd", "30 dagen retour", "Klantbeoordeling 4,8 / 5"][n - 1]} />
        </span>
      ))}
      <TopbarTools />
      <TopbarEdit />
    </div>
  );
}
