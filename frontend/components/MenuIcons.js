// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

// The one-colour icons that a menu item can have before its name (shown in the side menu): the key is stored with the item (`icon`), the name is the Dutch label of the picker.
export const MENU_ICONS = {
  home: ["Home", <path key="a" d="M4 11l8-7 8 7v9a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z" />],
  hanger: ["Kleding", <path key="a" d="M12 8a2.2 2.2 0 1 0-2.2-2.2M12 8v2l8 5.5a1 1 0 0 1-.6 1.8H4.6A1 1 0 0 1 4 15.5L12 10" />],
  layers: ["Collectie", <g key="a"><path d="M12 3l9 5-9 5-9-5z" /><path d="M3 13l9 5 9-5" /></g>],
  grid: ["Shop", <g key="a"><rect x="4" y="4" width="6.5" height="6.5" rx="1" /><rect x="13.5" y="4" width="6.5" height="6.5" rx="1" /><rect x="4" y="13.5" width="6.5" height="6.5" rx="1" /><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1" /></g>],
  book: ["Boek", <path key="a" d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19a2 2 0 0 1 2-2h13" />],
  heart: ["Hart", <path key="a" d="M12 20s-7-4.4-9-9a4.6 4.6 0 0 1 8-3.4A4.6 4.6 0 0 1 21 11c-2 4.6-9 9-9 9z" />],
  user: ["Account", <g key="a"><circle cx="12" cy="8" r="4" /><path d="M4 20a8 8 0 0 1 16 0" /></g>],
  search: ["Zoeken", <g key="a"><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5" /></g>],
  bag: ["Winkelwagen", <g key="a"><path d="M5 8h14l-1 12H6z" /><path d="M9 8V6a3 3 0 0 1 6 0v2" /></g>],
  star: ["Ster", <path key="a" d="M12 4l2.4 5 5.6.7-4.1 3.9 1 5.6L12 16.4 7.1 19.2l1-5.6L4 9.7 9.6 9z" />],
  tag: ["Aanbieding", <g key="a"><path d="M3 12V4h8l10 10-8 8z" /><circle cx="7.5" cy="8.5" r="1.2" /></g>],
  gift: ["Cadeau", <g key="a"><rect x="4" y="9" width="16" height="11" rx="1" /><path d="M3 9h18M12 9v11M12 9c-3 0-4-4-1.5-4C12 5 12 9 12 9zm0 0c3 0 4-4 1.5-4C12 5 12 9 12 9z" /></g>],
  info: ["Over ons", <g key="a"><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h0" /></g>],
  mail: ["Contact", <g key="a"><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 7l9 6 9-6" /></g>],
  calendar: ["Agenda", <g key="a"><rect x="4" y="5" width="16" height="15" rx="2" /><path d="M4 10h16M9 3v4M15 3v4" /></g>],
  leaf: ["Duurzaam", <path key="a" d="M5 19c0-8 5-13 15-14 0 10-5 15-13 15M5 19c3-4 6-7 10-9" />],
};

export function MenuIcon({ name, size = 18 }) {
  const d = MENU_ICONS[name];
  return d ? <svg className="hm-ico" viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d[1]}</svg> : null;
}
