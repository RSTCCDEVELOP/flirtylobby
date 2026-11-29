// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

// Little drawings (one colour, currentColor) of the choices for the header: they show what a layout, a style or a menu look will be.
const W = 120, H = 44;
const logo = (x, y = 15) => <rect x={x} y={y} width="16" height="9" rx="2" fill="currentColor" />;
const links = (x, y = 19, n = 3) => Array.from({ length: n }, (_, i) => <rect key={i} x={x + i * 14} y={y} width="10" height="3" rx="1.5" fill="currentColor" opacity=".55" />);
const dots = (x, y = 18) => [0, 1, 2].map((i) => <circle key={i} cx={x + i * 9} cy={y + 2} r="3" fill="currentColor" opacity=".8" />);
const burger = (x, y = 16) => [0, 5, 10].map((o) => <rect key={o} x={x} y={y + o - 2} width="12" height="2" rx="1" fill="currentColor" opacity=".8" />);

export const LAYOUT_DRAW = {
  classic: <>{logo(8)}{links(34)}{dots(88)}</>,
  centered: <>{logo(52, 6)}{links(36, 30, 3)}{dots(88, 8)}</>,
  split: <>{links(8)}{logo(52)}{dots(88)}</>,
  minimal: <>{logo(8)}{burger(100)}</>,
  editorial: <>{burger(8)}{logo(52)}{dots(88)}</>,
  shop: <><rect x="0" y="0" width={W} height="9" fill="currentColor" opacity=".35" /><rect x="14" y="3" width="22" height="3" rx="1.5" fill="#fff" opacity=".85" /><rect x="49" y="3" width="22" height="3" rx="1.5" fill="#fff" opacity=".85" /><rect x="84" y="3" width="22" height="3" rx="1.5" fill="#fff" opacity=".85" />{logo(8, 24)}{links(40, 28)}{dots(88, 23)}</>,
};

const bar = (extra) => <><rect x="6" y="6" width="108" height="26" rx="4" fill="currentColor" opacity=".08" />{extra}{logo(12, 14)}{links(40, 17)}{dots(88, 16)}</>;
export const STYLE_DRAW = {
  solid: bar(<rect x="6" y="32" width="108" height="1.5" fill="currentColor" opacity=".7" />),
  shadow: bar(<rect x="8" y="33" width="104" height="4" rx="2" fill="currentColor" opacity=".18" />),
  glass: bar(<><rect x="6" y="6" width="108" height="26" rx="4" fill="none" stroke="currentColor" strokeWidth="1" strokeDasharray="3 2" opacity=".7" /><circle cx="98" cy="10" r="9" fill="currentColor" opacity=".12" /></>),
  plain: <>{logo(12, 14)}{links(40, 17)}{dots(88, 16)}</>,
};

const mrow = (kind) => [0, 1, 2].map((i) => {
  const x = 14 + i * 34, on = i === 0;
  if (kind === "pills") return <g key={i}><rect x={x} y="14" width="28" height="15" rx="7.5" fill="currentColor" opacity={on ? 0.9 : 0.15} /><rect x={x + 6} y="20.5" width="16" height="3" rx="1.5" fill={on ? "#fff" : "currentColor"} opacity={on ? 1 : 0.6} /></g>;
  if (kind === "boxed") return <g key={i}><rect x={x} y="14" width="28" height="15" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" opacity={on ? 0.9 : 0.4} /><rect x={x + 6} y="20.5" width="16" height="3" rx="1.5" fill="currentColor" opacity=".6" /></g>;
  if (kind === "underline") return <g key={i}><rect x={x + 3} y="18" width="22" height="3" rx="1.5" fill="currentColor" opacity=".6" /><rect x={x + 3} y="26" width="22" height="2" fill="currentColor" opacity={on ? 0.9 : 0} /></g>;
  return <rect key={i} x={x + 3} y="20" width="22" height="3" rx="1.5" fill="currentColor" opacity={on ? 0.9 : 0.5} />;
});
export const MENU_DRAW = { text: mrow("text"), underline: mrow("underline"), pills: mrow("pills"), boxed: mrow("boxed") };

export function Preview({ draw }) {
  return <svg viewBox={`0 0 ${W} ${H}`} aria-hidden="true">{draw}</svg>;
}
