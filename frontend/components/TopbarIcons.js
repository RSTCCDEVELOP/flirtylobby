// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

// The little one-colour icons of the top bar and of the top block of a page.
export const ICON_PATHS = {
  truck: <><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7" /><circle cx="7.5" cy="17.5" r="1.6" /><circle cx="17" cy="17.5" r="1.6" /></>,
  calendar: <><rect x="4" y="5" width="16" height="15" rx="2" /><path d="M4 10h16M9 3v4M15 3v4" /></>,
  leaf: <path d="M5 19c0-8 5-13 15-14 0 10-5 15-13 15M5 19c3-4 6-7 10-9" />,
  heart: <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" />,
  star: <path d="M12 4l2.4 5 5.6.7-4.1 3.9 1 5.6L12 16.4 7.1 19.2l1-5.6L4 9.7 9.6 9z" />,
  shield: <path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z" />,
  return: <path d="M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3" />,
  lock: <><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></>,
  phone: <path d="M6 4h4l2 5-2.5 1.5a11 11 0 0 0 4.5 4.5L15 12l5 2v4a2 2 0 0 1-2 2A14 14 0 0 1 4 6a2 2 0 0 1 2-2z" />,
  pin: <><path d="M12 21s-6-5.6-6-11a6 6 0 0112 0c0 5.4-6 11-6 11z" /><circle cx="12" cy="10" r="2.2" /></>,
  tools: <><path d="M4 20l8-8M14 4l6 6M15 9l-6 6" /><path d="M18 3l3 3-3 3M3 6l3-3 3 3" /></>,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  gift: <><rect x="4" y="9" width="16" height="11" rx="1" /><path d="M3 9h18M12 9v11M12 9c-3 0-4-4-1.5-4C12 5 12 9 12 9zm0 0c3 0 4-4 1.5-4C12 5 12 9 12 9z" /></>,
};

export function TopIcon({ name, size = 18 }) {
  const d = ICON_PATHS[name];
  return d ? <svg className={`ti ti-${name}`} viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d}</svg> : null;
}
