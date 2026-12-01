// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import I18N from "../lib/help-i18n.json";
import { getLanguage, tx } from "../lib/t";
import { useSession } from "./Session";
import TbSlot from "./TbSlot";

// Help mode in edit mode: a "?" at the top right. When it is on, the page is dimmed and every control that is pointed at tells what it does.
const HELP = [
  ["help", ".edit-help-btn", "Help: zet de uitleg aan of uit. Wijs daarna een icoon aan voor uitleg over wat het doet."],
  // the editor with the panel at the left (like a page builder): the top bar, the panel and the tools that show when the mouse is over a part
  ["tb-tabs", ".pb-tb-left .pb-tb-btn", "Het paneel links heeft vier delen. Elementen: onderdelen toevoegen (kop, tekst, afbeelding, knop, componenten, media, systeemobjecten). Structuur: de blokken en kolommen van de pagina. Pagina: de instellingen van de hele pagina. Instellingen: alles van wat je op de pagina hebt aangeklikt."],
  ["tb-save", ".pb-tb-save", "Opgeslagen: elke wijziging wordt direct bewaard. Je hoeft niets apart op te slaan."],
  ["tb-done", ".pb-tb-right .pb-tb-btn.primary", "Klaar: sluit de bewerkmodus en laat de pagina zien zoals bezoekers hem zien."],
  ["sb-collapse", ".pb-sb-x, .pb-rail-btn", "Klap het paneel in of uit. Ingeklapt blijft er een smalle strook staan, zodat je het weer kunt openen."],
  ["sb-resize", ".pb-sb-resize", "Sleep om het paneel breder of smaller te maken. De pagina past zich aan; je keuze wordt onthouden."],
  ["sb-actions", ".pb-sb-actions", "Wat je met het aangeklikte onderdeel of blok kunt doen: kopiëren, dupliceren, een plek omhoog of omlaag, of verwijderen."],
  ["sb-device", ".pb-sb-foot .device-bar, .pb-sb-foot", "Weergave onderaan het paneel: bekijk de pagina op een computer, iPad of telefoon. De pagina staat dan naast het paneel in de breedte van dat apparaat en wordt ververst na elke wijziging."],
  ["add-tab", ".pb-addtabs button", "Kies een groep onderdelen: Basis (kop, tekst, afbeelding, knop, citaat), Media (logo, kaart, video en de mediabibliotheek), Over het bedrijf, Opmaak, Componenten (kant-en-klare onderdelen uit de componentenset) en Systeem (objecten van de modules en plugins)."],
  ["add-tile", ".pb-addtile", "Een onderdeel om toe te voegen. Klik erop om het onderaan de gekozen kolom te zetten, of sleep het naar de pagina: in een kolom (voor of na een ander onderdeel) of op de lijn tussen twee blokken voor een nieuw blok."],
  ["ins-add", ".pb-insert .pb-inbtn.add", "Een nieuw blok op deze plek: kies de opbouw (1 tot 4 kolommen, of een hero met een achtergrond). Je kunt ook een onderdeel uit het paneel op de lijn slepen."],
  ["ins-del", ".pb-insert .pb-inbtn.del", "Verwijdert het blok boven deze lijn met alles wat erin staat. Je krijgt eerst een vraag om te bevestigen."],
  ["ins-edit", ".pb-insert .pb-inbtn", "Bewerk het blok boven deze lijn: de instellingen staan in het paneel links."],
  ["ins-line", ".pb-insert", "De lijn tussen twee blokken. Sleep hier een onderdeel uit het paneel naartoe voor een nieuw blok op deze plek, of gebruik de knoppen + (nieuw blok), potlood (bewerken) en kruisje (verwijderen)."],
  ["tool-item-del", ".pb-item.edit > .pb-pencil.del", "Verwijdert dit onderdeel van de pagina."],
  ["tool-item-edit", ".pb-item.edit > .pb-pencil", "Bewerk dit onderdeel: alle instellingen staan in het paneel links (tekst, kleur, lettertype, afbeelding, knop, ruimte). Je kunt het onderdeel ook gewoon aanklikken."],
  ["tool-cell-del", ".pb-celltools .pb-pencil.del", "Maakt deze kolom leeg. Is de kolom al leeg, dan verdwijnt de kolom zelf (of het hele blok als het de enige kolom is). Je krijgt eerst een vraag om te bevestigen."],
  ["tool-cell-edit", ".pb-celltools .pb-pencil", "Bewerk deze kolom: de kolomindeling en de instellingen van het blok staan in het paneel links. Nieuwe onderdelen uit het paneel komen in de gekozen kolom."],
  ["tool-row-del", ".pb-rowtools .pb-pencil.del", "Verwijdert dit blok of deze hero met alles wat erin staat. Je krijgt eerst een vraag om te bevestigen."],
  ["tool-row-edit", ".pb-rowtools .pb-pencil", "Bewerk dit blok of deze hero: kolommen, breedte, hoogte, ruimte, achtergrond en kleuren staan in het paneel links."],
  ["row-move", ".pb-rowbar [title='Omhoog'], .pb-rowbar [title='Omlaag']", "Verplaats dit blok of deze hero een plek omhoog of omlaag. Slepen met het icoon linksboven kan ook."],
  ["row-delete", ".pb-rowbar .danger", "Verwijdert dit blok of deze hero met alles wat erin staat. Je krijgt eerst een vraag om te bevestigen."],
  ["bg", ".sec-bg-controls", "Achtergrond van dit blok: kies een afbeelding of video uit de mediabibliotheek en bepaal hoe donker die wordt, zodat de tekst leesbaar blijft."],
  ["colorinput", ".colorinput", "Kleur: een klik opent een popup met de kleuren van het thema, je eigen opgeslagen kleuren en een eigen kleur. Zoals het thema laat het thema bepalen. Een wijziging zie je direct."],
  ["hed-opt", ".hed-opt", "Een keuze: klik op een kaart om die optie te kiezen. De pagina past zich direct aan en de keuze wordt bewaard."],
  ["hed-seg", ".hed-seg button", "Kies tussen de opties, bijvoorbeeld procent van het scherm of pixels."],
  ["hed-range", ".hed-field input[type='range']", "Slider: sleep om de waarde in te stellen. De waarde staat rechtsboven en de pagina volgt direct; na je laatste beweging wordt de instelling bewaard."],
  ["hed-tabs", ".pb-hdock .tabs-pro .tab-pro", "De tabbladen van de header: Uiterlijk, Positie (blijft staan, verschijnt na scrollen, waar de pagina en de hero beginnen), Zijmenu (de header wordt een menu aan de zijkant), Logo en Menu."],
  // the menus of the editor bar (Page and Settings) and the icon of a menu item
  ["pg-new", "[data-hk='pg-new']", "Nieuwe pagina: maak een nieuwe pagina aan en geef hem een naam en een adres."],
  ["pg-settings", "[data-hk='pg-settings']", "Pagina settings: de naam per taal, het adres per taal, SEO en de achtergrond van deze pagina."],
  ["pg-templates", "[data-hk='pg-templates']", "Page templates: kies een kant-en-klare opbouw voor deze pagina."],
  ["pg-header", "[data-hk='pg-header']", "Header bewerken: de indeling, het uiterlijk, de breedte en het menu van de header van de hele website."],
  ["pg-footer", "[data-hk='pg-footer']", "Footer bewerken: de indeling, de kleur, het logo, de teksten en de links van de footer van de hele website."],
  ["pg-topbar", "[data-hk='pg-topbar']", "Topbalk: de smalle strook boven de header met maximaal drie korte teksten met een icoon, en de lijnen erboven en eronder."],
  ["st-settings", "[data-hk='st-settings']", "Instellingen: de instellingen van het blok of het onderdeel dat je hebt aangeklikt."],
  ["st-global", "[data-hk='st-global']", "Global: de instellingen van de hele website: de achtergrond van de pagina en de container (boxed, verloop, afbeelding, ronde hoeken, schaduw) en de muiseffecten."],
  ["pg-corners", ".pgs-corners", "Afgeronde hoeken per afbeelding: klik op een afbeelding in het voorbeeld, kies de hoek of hoeken die rond moeten zijn en stel met de schuif in hoe rond. Elke afbeelding heeft zijn eigen hoeken."],
  ["box-settings", ".fxs-box", "Pagina en container: de achtergrond om de website heen (pagina) en de kolom van een boxed website (container) staan los van elkaar. Kies een kleur, een verloop of een afbeelding; de wijziging zie je direct en blijft bewaard."],
  ["st-ai", "[data-hk='st-ai']", "AI gebruiken: laat de AI deze pagina verbeteren."],
  ["menu-icon", ".mnu-icon", "Icoon: kies een icoon dat in het zijmenu voor de naam van dit menu-item staat."],
  ["side-arrow", ".side-arrow", "De pijl van het zijmenu: een klik opent of sluit het menu. De plek van de pijl stel je in bij Header bewerken, tabblad Zijmenu."],
  ["widget-tile", ".pb-widgettile", "Een widget: klik erop of sleep hem naar de pagina. Klik daarna op het widget op de pagina voor zijn instellingen in het paneel links."],
  ["stylebox", ".pb-stylebox", "Opmaak: kleuren (ook een verloop naar een tweede kleur met een hoek), doorzichtigheid, lettertype en ronde hoeken. Met Terug naar thema zet je alles weer op de standaard van het thema."],
  ["alpha", ".pb-alpha, .pb-stylebox input[type='range']", "Doorzichtigheid: schuif naar links voor meer doorzichtig, naar rechts voor meer zichtbaar."],
  ["col-layout", ".pb-colchooser", "Kolomindeling: kies hoeveel kolommen dit blok of deze hero heeft en hoe breed ze zijn, bijvoorbeeld 50/50, 66/33 of drie gelijke kolommen. De onderdelen blijven staan; je sleept ze naar een andere kolom."],
  ["row-field", ".pb-rowbar label", "Een instelling van dit blok: kolommen, breedte, ruimte, hoogte of uitlijning. Elke wijziging wordt direct opgeslagen."],
  ["empty-image", ".pb-ph", "Een lege afbeelding: klik om een afbeelding of video uit de mediabibliotheek te kiezen of te uploaden."],
  ["device", ".device-bar", "Weergave testen: bekijk de pagina zoals hij eruitziet op een telefoon, tablet (iPad) of computer."],
  ["preview-bar", ".pp-bar", "Bekijken of Bewerken, de breedte van het apparaat (computer, tablet, telefoon), de pagina openen in een eigen venster, of sluiten."],
  ["banner", ".edit-banner", "Bewerkmodus staat aan. Opslaan gebeurt automatisch bij elke wijziging."],
  ["image", ".img-edit", "Een afbeelding die je kunt wijzigen: gebruik Wijzig om te vervangen, het tandwiel voor grootte, uitlijning en doorzichtigheid, en Verwijder om hem weg te halen."],
  ["undo", ".edit-undo-btn", "Ongedaan maken: zet de laatste wijziging terug, tot 10 stappen (teksten, afbeeldingen en blokken). Sneltoets: Ctrl of Cmd + Z."],
  ["row-grip", ".pb-rowgrip", "Sleep dit blok of deze hero naar een andere plek op de pagina, ook naar boven. Een blauwe lijn laat zien waar het landt."],
  ["block-gear", ".pb-corner .pb-gear", "Instellingen van dit blok: kolommen, breedte, hoogte (bij een hero), ruimte, achtergrondkleur met doorzichtigheid, tekstkleur, lettertype, ronde hoeken en een achtergrond van een afbeelding of video."],
  ["page-gear", ".pb-pagegear", "Instellingen van de hele pagina: ruimte (padding), items per pagina, breedte, raster of rijen, hero tonen en de opmaak van de blokken."],
  ["block-nav", ".block-nav-btn", "De lijst met blokken: opent een zwevende lijst met de namen van alle blokken van deze pagina. Een klik op een naam brengt je naar dat blok. De lijst blijft open tot je op het kruisje klikt."],
  ["block-nav-list", ".block-nav-pop", "De blokken van deze pagina. Klik op een naam om naar dat blok te gaan; het blok dat je nu ziet is gemarkeerd. De namen stel je in bij de instellingen van een blok (Titel en adres)."],
  ["row-mobile-radius", ".pb-mobradius", "Ronde hoeken op mobiel: Aan houdt de ronde hoeken van dit blok ook op een telefoon. Uit maakt de hoeken van het blok en zijn achtergrond recht op schermen smaller dan 760 pixels; op een computer of tablet verandert er niets."],
  ["row-anchor", ".pb-anchorbox", "Titel en anker van dit blok: de titel staat in de lijst met blokken en het anker (bijvoorbeeld over-ons) maakt een link naar dit blok: het adres van de pagina met #over-ons erachter. Een hero heet standaard Hero."],
  ["text-gear", ".pb-gear.sm", "Tekstinstellingen: kies een tekststijl van het thema (Kop 1 tot 4, Alinea), een eigen grootte, kleur of lettertype."],
  ["image-gear", ".img-set-btn", "Afbeeldingsinstellingen: uitlijnen links, midden of rechts, grootte in pixels of procenten, doorzichtigheid en ronde hoeken."],
  ["image-delete", ".img-del-btn", "Verwijdert deze afbeelding of video van de pagina. Het onderdeel blijft staan, zodat je een andere kunt kiezen."],
  ["image-change", ".img-edit-btn", "Wijzig: kies een andere afbeelding of video uit de mediabibliotheek, of upload een nieuwe."],
  ["image-place", ".img-place-bar", "Uitlijning en grootte van deze afbeelding: klein, middel, groot, volledige breedte of een eigen formaat."],
  ["item-grip", ".pb-grip", "Sleep dit onderdeel (tekst, afbeelding of object) naar een andere plek, ook naar een andere kolom."],
  ["item-delete", ".pb-x", "Haalt dit onderdeel van de pagina."],
  ["cell-add", ".pb-add", "Voeg in deze kolom een tekst, een afbeelding of een systeemobject toe (of kies Elementen in het paneel links en sleep een onderdeel naar de kolom). Onder Raster in dit blok kies je 1 tot 4 kolommen voor het hele blok, ook in een hero."],
  ["grid-add", ".plain-btn", "Raster: een blok met kolommen (standaard drie) en een eigen hoogte, uitlijning en achtergrond, maar zonder de banner-uitstraling van een hero. Zet er tekst, afbeeldingen of objecten in."],
  ["row-add", ".pb-addrow", "Voeg een nieuw blok met 1 tot 4 kolommen toe, of een hero: een banner met een eigen hoogte en achtergrond."],
  ["cell-align", ".pb-cellbar .pb-seg", "Uitlijnen van de onderdelen in deze kolom: links, midden of rechts, boven, midden of onder."],
  ["rowbar", ".pb-rowbar", "De instellingen van dit blok. Sluit ze met het tandwiel linksboven in het blok."],
  ["text", ".text-edit, .editable-rich, .editable", "Klik op de tekst om hem te wijzigen. Met Uitgebreid open je de volledige tekst-editor met koppen, lijsten en links. Alles wordt direct opgeslagen."],
  ["page-settings", ".page-settings-btn, .pb-sb-page", "Pagina-instellingen: de naam per taal, het adres per taal, SEO en de achtergrond van deze pagina. In de bewerkmodus staan ze in het paneel links onder Pagina."],
  ["edit-switch", ".edit-switch", "Zet de bewerkmodus aan of uit. Als hij uit staat zien bezoekers de pagina zoals hij is."],
  ["layout", ".pb-layout", "Kies de opmaak van de pagina: de blokken blijven staan, alleen het raster verandert. Herstel zet de standaard van het thema terug."],
  ["menu-site", ".hmenu a, .hmenu .hm-label, .hmenu-wrap", "Het menu van de website. Je bewerkt het in Admin → Pagina's → Menu: items maken, slepen naar een submenu, de vorm per apparaat en de header instellen."],
  ["menu-toggle", ".nav-toggle2", "Het hamburger-icoon: opent het menu op een telefoon of tablet. Vorm en positie stel je in bij Admin → Pagina's → Menu → Instellingen."],
  ["menu-bottom", ".f-bottom", "De menubalk onderaan het scherm, zoals een app. Aan te zetten per apparaat bij de menu-instellingen."],
  ["header", ".site-header", "De header van de website: logo, menu en knoppen. Hoogte, achtergrond, doorzichtigheid en gedrag bij scrollen stel je in bij Admin → Pagina's → Menu → Instellingen."],
];
// the changed texts (Admin → Help-teksten) come from the server; a text per language
const SELECTOR = HELP.map(([, s]) => s).join(",");
export const HELP_ENTRIES = HELP.map(([key, sel, text]) => ({ key, sel, text }));

export default function EditHelp() {
  const { editing } = useSession();
  const [on, setOn] = useState(false);
  const [hint, setHint] = useState(false);
  const [noHint, setNoHint] = useState(() => { try { return localStorage.getItem("e2e_help_esc_off") === "1"; } catch { return false; } }); // "do not show this notice again" // the first 10 seconds: a clear notice in the middle of the screen that ESC stops the help
  const [tip, setTip] = useState(null); // the text of the control that is pointed at
  const tipEl = useRef(null);
  const custom = useRef({}); // texts that an administrator changed: {key: {lang: text}}
  const pos = useRef({ x: 0, y: 0 });
  const place = () => { const el = tipEl.current; if (!el) return; const x = Math.min(pos.current.x + 16, window.innerWidth - el.offsetWidth - 12), y = Math.min(pos.current.y + 18, window.innerHeight - el.offsetHeight - 12); el.style.transform = `translate(${Math.max(8, x)}px, ${Math.max(8, y)}px)`; };
  useEffect(() => { if (!editing) setOn(false); }, [editing]);
  useEffect(() => {  // help on: for 10 seconds the overlay says that ESC (or the button) stops it
    if (!on || noHint) { setHint(false); return undefined; }
    setHint(true);
    const t = setTimeout(() => setHint(false), 10000);
    return () => clearTimeout(t);
  }, [on, noHint]);
  useEffect(() => { if (on) api("/help/tips/").then((d) => { custom.current = d || {}; }).catch(() => {}); }, [on]);
  useEffect(() => {
    if (!on) { setTip(null); document.querySelectorAll(".help-target").forEach((e) => e.classList.remove("help-target")); return undefined; }
    let last = null, raf = 0;
    const over = (e) => {
      pos.current = { x: e.clientX, y: e.clientY };
      if (!raf) raf = requestAnimationFrame(() => { raf = 0; place(); });
      const t = e.target.closest?.(SELECTOR);
      if (t === last) return;
      last?.classList.remove("help-target");
      last = t || null;
      if (!t) { setTip(null); return; }
      t.classList.add("help-target");
      const hit = HELP.find(([, s]) => t.matches(s)) || HELP.find(([, s]) => t.closest(s));
      setTip(hit ? (custom.current[hit[0]]?.[getLanguage()] || custom.current[hit[0]]?.nl || I18N[hit[0]]?.[getLanguage()] || tx(hit[2])) : null);
    };
    const key = (e) => { if (e.key === "Escape") setOn(false); };
    const click = (e) => {  // a click on a part only explains it (nothing happens); the help button itself and the notice stay as they are
      if (e.target.closest?.(".edit-help-btn, .edit-help-esc")) return;
      const t = e.target.closest?.(SELECTOR);
      if (!t) return;
      e.preventDefault(); e.stopPropagation();
      over(e);
    };
    document.addEventListener("click", click, true);
    document.addEventListener("mousemove", over);
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("mousemove", over); document.removeEventListener("click", click, true); document.removeEventListener("keydown", key); last?.classList.remove("help-target"); };
  }, [on]);
  if (!editing) return null;
  return (
    <>
      <TbSlot><button type="button" className={`edit-help-btn${on ? " on" : ""}`} onClick={() => setOn(!on)} aria-pressed={on} title={on ? (I18N._on?.[getLanguage()] || tx("Help uit")) : (I18N._off?.[getLanguage()] || tx("Help aan: wijs een icoon aan voor uitleg"))} aria-label={tx("Help")}>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M9.5 9.5a2.5 2.5 0 114 2c-.9.6-1.5 1.1-1.5 2.2M12 17h.01" /></svg>
      </button></TbSlot>
      {on && <div className="edit-help-dim" aria-hidden="true"><span>{I18N._dim?.[getLanguage()] || tx("Help: wijs een icoon of onderdeel aan voor uitleg. Druk op Esc of op ? om te sluiten.")}</span></div>}
      {on && hint && (
        <div className="edit-help-esc" role="status" aria-live="polite">
          <kbd>ESC</kbd>
          <span>{I18N._esc?.[getLanguage()] || tx("Druk op ESC om de help te stoppen")}</span>
          <small>{I18N._esc2?.[getLanguage()] || tx("Wijs een knop of onderdeel aan, of klik erop: je ziet wat het doet zonder dat er iets verandert.")}</small>
          <label className="edit-help-esc-no"><input type="checkbox" onChange={(e) => { if (!e.target.checked) return; try { localStorage.setItem("e2e_help_esc_off", "1"); } catch {} setNoHint(true); }} />{I18N._escno?.[getLanguage()] || tx("Deze melding niet meer tonen")}</label>
          <i className="edit-help-esc-bar" aria-hidden="true" />
        </div>
      )}
      {on && tip && <div className="edit-help-tip" role="tooltip" ref={(el) => { tipEl.current = el; if (el) requestAnimationFrame(place); }}>{tip}</div>}
    </>
  );
}
