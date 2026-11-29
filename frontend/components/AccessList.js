// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useState } from "react";
import { tx } from "../lib/t";
import { IconPlus, IconX } from "./Icons";

const LEVELS = [[1, "Gebruik"], [2, "Bewerken"], [3, "Beheer"]];

// Module access as a list. The "+" opens a picker: search a module, choose the right it gets (Gebruik / Bewerken / Beheer) and add it with the "+" of that row; several can be added after each other.
// The added modules are rows with their right (changeable) and a remove button.
// modules: [{key, label, group}]; value: { moduleKey: level } (0 or missing = no access); onChange(moduleKey, level).
export default function AccessList({ modules, value, onChange }) {
  const [open, setOpen] = useState(false);
  const [level, setLevel] = useState(1);   // the right that a module gets when it is added
  const [find, setFind] = useState("");
  const given = modules.filter((m) => (value[m.key] || 0) > 0);
  const free = modules.filter((m) => !(value[m.key] > 0) && `${tx(m.label)} ${tx(m.group || "")}`.toLowerCase().includes(find.trim().toLowerCase()));
  const groups = free.reduce((a, m) => { (a[m.group || ""] = a[m.group || ""] || []).push(m); return a; }, {});
  const Seg = ({ cur, on, label }) => (
    <div className="inv-seg" role="radiogroup" aria-label={label}>
      {LEVELS.map(([v, l]) => <button key={v} type="button" role="radio" aria-checked={cur === v} className={cur === v ? "on" : ""} onClick={() => on(v)}>{tx(l)}</button>)}
    </div>
  );
  return (
    <div className="acl">
      <div className="acl-head">
        <div><strong>{tx("Toegang per module")}</strong><small className="muted" style={{ display: "block" }}>{given.length ? `${given.length} ${tx("modules")}` : tx("Nog geen modules toegevoegd.")}</small></div>
        <button type="button" className={`acl-plus${open ? " on" : ""}`} onClick={() => setOpen(!open)} aria-expanded={open} title={tx("Module toevoegen")} aria-label={tx("Module toevoegen")}>{open ? <IconX /> : <IconPlus />}<span>{open ? tx("Sluiten") : tx("Module toevoegen")}</span></button>
      </div>
      {open && (
        <div className="acl-picker">
          <div className="acl-picker-top">
            <input type="search" autoFocus value={find} onChange={(e) => setFind(e.target.value)} placeholder={tx("Zoek een module…")} aria-label={tx("Zoek een module…")} />
            <div className="acl-level"><small className="muted">{tx("Recht bij toevoegen")}</small><Seg cur={level} on={setLevel} label={tx("Recht bij toevoegen")} /></div>
          </div>
          <div className="acl-pick-list">
            {!free.length && <p className="muted" style={{ margin: 0, padding: ".5rem" }}>{find ? tx("Niets gevonden.") : tx("Alle modules zijn toegevoegd.")}</p>}
            {Object.entries(groups).map(([g, list]) => (
              <div key={g} className="acl-pick-group">
                <small className="muted acl-pick-title">{tx(g || "Overig")}</small>
                {list.map((m) => (
                  <button key={m.key} type="button" className="acl-pick-row" onClick={() => onChange(m.key, level)} aria-label={`${tx("Toevoegen")}: ${tx(m.label)}`}>
                    <span>{tx(m.label)}</span><span className="acl-pick-add"><IconPlus /></span>
                  </button>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}
      {given.length === 0 ? (
        !open && <p className="acl-empty muted">{tx("Geen aparte toegang per module. Voeg een module toe met de +.")}</p>
      ) : (
        <ul className="acl-list">
          {given.map((m) => (
            <li key={m.key}>
              <span className="acl-name"><strong>{tx(m.label)}</strong>{m.group && <small className="muted">{tx(m.group)}</small>}</span>
              <Seg cur={value[m.key]} on={(v) => onChange(m.key, v)} label={tx(m.label)} />
              <button type="button" className="acl-x" title={tx("Verwijderen")} aria-label={tx("Verwijderen")} onClick={() => onChange(m.key, 0)}><IconX /></button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
