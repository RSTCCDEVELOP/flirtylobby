// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { getSiteCurrency } from "../lib/format";
import LanguageSwitcher from "./LanguageSwitcher";

// The language and the currency at the right of the top bar (theme: Topbalk -> taal en valuta). The language is the real switcher of the website; the currency is the one of the website.
export default function TopbarTools() {
  const cur = getSiteCurrency();
  const sym = (() => { try { return new Intl.NumberFormat("nl-NL", { style: "currency", currency: cur, currencyDisplay: "narrowSymbol" }).format(0).replace(/[\d.,\s\u00a0]/g, ""); } catch { return ""; } })();
  return <span className="topbar-tools"><LanguageSwitcher /><span className="topbar-cur" title={cur}>{cur}{sym && sym !== cur ? ` (${sym})` : ""}</span></span>;
}
