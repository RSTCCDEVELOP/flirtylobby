# Writes the manual of easy2edit (MANUAL_LANG=en or nl) with the AI (chapter by chapter, from facts of the system) and makes manuals/pdf/manual_en.pdf and manuals/html/en/.
#   cd backend && python manage.py shell -c "exec(open('../manuals/tools/make_manual.py').read())"          (MANUAL_REUSE=1: use the texts of manuals/src/chapters_en.json, no AI)
# The screenshots (manuals/html/en/images, made by manuals/tools/screenshots.mjs from manuals/tools/shots.json) are placed in the chapters, spread over the sections.
import io, json, os, re, sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from apps.core import modules
from apps.integrations import ai

ROOT = Path(settings.BASE_DIR).parent
LANG = os.environ.get("MANUAL_LANG", "en")
OTHER = "nl" if LANG == "en" else "en"
UI = {
    "en": {"manual": "Manual", "title": "easy2edit manual", "contents": "Contents", "version": "Version", "build": "build", "figure": "Figure", "on_page": "On this page", "prev": "Previous", "next": "Next", "search": "Search chapters",
           "chapter": "Chapter", "lang_name": "English", "hero": "Everything you need to build, manage and grow your website, shop or community with easy2edit. Pick a chapter, or use the search above.", "video": "Video",
           "voice": "English voice-over", "also": "also in", "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], "permalink": "Link to this section"},
    "nl": {"manual": "Handleiding", "title": "easy2edit handleiding", "contents": "Inhoud", "version": "Versie", "build": "build", "figure": "Afbeelding", "on_page": "Op deze pagina", "prev": "Vorige", "next": "Volgende", "search": "Zoek in hoofdstukken",
           "chapter": "Hoofdstuk", "lang_name": "Nederlands", "hero": "Alles wat je nodig hebt om je website, webwinkel of community met easy2edit te bouwen, te beheren en te laten groeien. Kies een hoofdstuk, of gebruik de zoekbalk hierboven.", "video": "Video",
           "voice": "Nederlandse voice-over", "also": "ook in", "months": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"], "permalink": "Link naar dit onderdeel"},
}[LANG]
IMG = ROOT / "manuals" / "html" / LANG / "images"
SHOTS = json.loads((ROOT / "manuals" / "tools" / "shots.json").read_text())
CAPN = ROOT / "manuals" / "src" / "captions_nl.json"
CAPS_NL = json.loads(CAPN.read_text()) if CAPN.is_file() else {}


def chapter_shots(n):
    """The screenshots of chapter n that exist, in the order of shots.json: [(file, caption)]."""
    return [(s["file"], (CAPS_NL.get(s["id"]) or s["caption"]) if LANG == "nl" else s["caption"]) for s in SHOTS if s.get("chapter") == n and (IMG / f"{s['file']}.jpg").is_file()]


_UI_EN = ({"videos": "Videos", "vsearch": "Search the manual and the videos", "vhero": "Short instruction videos with voice-over. Search by title or by what is said in the video.", "vnone": "No video found.", "tochapter": "Read chapter"})
_UI_NL = ({"videos": "Video's", "vsearch": "Zoek in handleiding en video's", "vhero": "Korte instructievideo's met voice-over. Zoek op titel of op wat er in de video wordt gezegd.", "vnone": "Geen video gevonden.", "tochapter": "Lees hoofdstuk"})
UI.update(_UI_NL if LANG == "nl" else _UI_EN)
VIDEOS = json.loads((ROOT / "manuals" / "tools" / "video" / "videos.json").read_text()) if (ROOT / "manuals" / "tools" / "video" / "videos.json").is_file() else []
VID = ROOT / "manuals" / "video"


def chapter_videos(n):
    """The instruction videos of chapter n that have been made: [(id, title in English, title in Dutch, has Dutch)]."""
    return [(v["id"], v["title"]["en"], v["title"]["nl"], (VID / "nl" / f"{v['id']}.mp4").is_file()) for v in VIDEOS if v.get("chapter") == n and (VID / "en" / f"{v['id']}.mp4").is_file()]


def split_sections(text):
    """[(heading or "", body)]: the text before the first ## and then every section."""
    parts = re.split(r"(?m)^## (.*)$", text.strip())
    out = [("", parts[0].strip())]
    for i in range(1, len(parts), 2):
        out.append((parts[i].strip(), parts[i + 1].strip()))
    return out


def spread(n_sections, n_images):
    """After which section each image comes (spread over the sections; the rest after the last one)."""
    return [min(i, n_sections - 1) for i in range(n_images)]
BUILD = (ROOT / "backend" / "BUILD").read_text().strip()
VERSION = (ROOT / "backend" / "VERSION").read_text().strip() if (ROOT / "backend" / "VERSION").is_file() else "1.0.0"

mods = [m for m in modules.MODULES]
def mod_lines(keys=None, groups=None):
    return "\n".join(f"- {m['label']} ({m['key']}): {m['desc']}" for m in mods if (not keys or m['key'] in keys) and (not groups or m['group'] in groups))
plug = {}
for p in sorted((ROOT / "plugins").glob("*/plugin.json")):
    d = json.loads(p.read_text())
    plug[d["name"]] = f"- {d.get('title')}: {d.get('description','')}"
def plugs(*names): return "\n".join(plug[n] for n in names if n in plug)

CHAPTERS = [
 ("Introduction", """easy2edit is a simple, modular management system (CMS) for portals, websites, webshops and communities. A Django (REST) backend and a Next.js frontend. You build a website from blocks and switch modules and plugins on or off.
Three kinds of people: users (visitors with an account), admins (manage parts of the site; their rights come from roles), and superadmins (the owner/reseller: everything, including system settings, modules, plugins, prices, licence).
The dashboard has the areas Dashboard (own profile, notifications, own AI credit), Admin (management) and Super admin (system). Modules are parts of the system that can be switched on or off (Super admin > Modules); plugins are signed extension packages (Admin > Plugins) that bring their own pages and modules.
Standard installations (also the test installation 'easy2edit max': everything on, all modules and plugins, with demo data everywhere): one click sets the modules, plugins and theme for a type of website (standard website, web shop, company website, business network, intranet, dating platform, sports club, foundation, marketplace, game hall). Each installation has a small tile with a settings pop-up (visible in the admin, offered at first installation, AI credit settings, modules, demo data). The settings pop-up has the tabs General, AI, Modules, Plugins and Demo data. On the tab Plugins a superadmin has a switch for every plugin and every module of the installation; every change is saved at once as the standard for the next time the installation is set up and is written to the installations file that other sites receive with an update (backend/apps/core/installations.json). An administrator sees the same list read-only. The modules Energy & emissions and Energy: collector module are core modules: they are on at every site and cannot be switched off.
The header shows the language switcher, the edit-mode switch (pencil), light/dark mode and the user menu.
Help: on every page of the Admin and Super admin areas there is a Help button (question mark icon, next to the back button) that opens this manual in a pop-up at the chapter that belongs to the page. On the Admin start page, under About easy2edit, two big buttons give the HTML manual (open it in a pop-up or in a new tab) and the PDF download. The manual is in English."""),
 ("Getting started", f"""First login: log in as superadmin. When the site runs on your own computer (localhost) the very first question is whether to switch the sandbox on (payments, e-mail, sms and the tests of the API links are then only simulated, so nothing real is sent or charged, even with live keys); the answer is remembered and the sandbox can be changed later at Admin > Sandbox. Then, if nothing is installed yet, a pop-up offers a standard installation with two tabs: Installation, and Filling with AI (explains that the website can be filled with AI: import a website, translate, improve with an instruction; shows whether an AI link exists). In the set-up wizard 'Look up company' finds the company in the Chamber of Commerce (KVK) register by name or number and fills in the name and address. E-mails with a code (log in, sign up, reseller) show the code large in the form 000-000 in a clear box. After an installation has been set, the system asks whether you want to use AI to fill the site; choosing yes goes straight to buying AI credit. A welcome pop-up explains the AI credit and lets the superadmin put the credit settings in place (see the AI chapter).
Set the basics at Admin > System (site name, company data, contact data, addresses). Choose a standard installation (Super admin overview or Admin > Standard installations). Choose a theme and logos at Admin > Theme / Logos & images. Choose the languages at Admin > Languages. Create users and roles at Admin > Users and Roles.
Modules (all): 
{mod_lines()}
Onboarding has a new optional step 'Plant trees with easy2edit': 'Yes' switches the standard contributions on in test mode and links the website with the easy2edit server; 'No' does nothing. The price wizard has the question 'Do you want to plant trees with easy2edit?' with a small monthly fee for management and overview; the trees themselves cost about EUR 0.80 each and are billed monthly by Ecologi.
"""),
 ("Pages, menu and edit mode", """Pages and menu (Admin > Pages): system pages (Home, products, ...), own pages (text pages at /p/<key>), links and menu items. Per page: names per language (with AI translation to all languages), address per language, who may see it (everybody, logged-in users, guests, or specific users/groups), show in the header menu, open in new tab, devices (desktop/tablet/mobile), page-specific theme/header/footer, SEO per language and a background (image or video).
Edit mode: switch on the pencil in the header. Pages are built from rows (blocks); each row has cells (1 to 4 columns) with items. Items: heading, text (rich), image, button, spacer, line, system objects, ready-made parts (contact data, social media, map, video, quote, figures, logo, opening hours) and the part 'HTML / CSS code'.
Row settings (the gear in the corner): background colour/image/video, overlay, padding, width (column, wide, full screen), hero height, text colour, rounded corners, space above. Cell settings: width, alignment, card style (background, border, radius, shadow). Texts: style, size, colour, font, padding, background (label/pill). Buttons: label per language, link, style (primary/outline/ghost), colours, size, icon.
The part 'HTML / CSS code': a large pop-up with three tabs (Visual, HTML, CSS). In Visual you click in the text and type (what you see is what you get) with a toolbar (bold, italic, underline, list, link, clear formatting) and a light/dark background switch. The code runs in a sandboxed frame without any rights on the site.
System objects (Admin > System objects, module must be on): donation buttons, subscriptions, media views, plugin parts and (superadmin) AI dashboard blocks; they can be placed in edit mode under + Add > System objects.
Pages that were taken over 1 to 1 from an HTML file (see Site import) show a pencil at every text and button in edit mode: click, then change the text in an editor that shows it as on the page (with bold/italic/underline/link) and the link of a button; Save writes it in the page.
The page editor (edit mode) works like a page builder: a bar on top and a panel at the left, with the page next to it. The top bar has the tabs Elements, Structure, Page and Settings, the name of the page, 'Saved' (every change is saved at once) and the button Done. The panel can be collapsed to a narrow strip (the strip stays visible so you can open it again) and dragged wider or narrower.
Elements: groups Basic (heading, text, image, button, quote), Media (logo, map, video and the Media library as a button that unfolds), About the company, Layout, Components (the ready-made components of the component set, searchable) and System (system objects, grouped per module or plugin). Click an element to add it at the bottom of the chosen column, or drag it onto the page: into a column (before or after another part) or onto the line between two blocks for a new block. While you drag, the lines between the blocks and the columns show where it can go.
Structure: the list of the blocks and columns, with Up and Down. Page: the settings of the whole page (names per language, address, SEO, background, width, items per page). Settings: all settings of what you clicked on the page: a text or heading (style, size, colour, font, space), an image (alignment, size, opacity, rounded corners, zoom, shadow and the mouse-over effect), a button, a part, the header or the footer.
When the mouse is over a part, a pencil (edit in the panel) and a cross (delete) show at its top right. A column has its own pencil and cross at its top right corner (the cross empties the column; an empty column disappears), and a block or hero has them in its top right corner. Between two blocks is a thin line with + (new block: choose the structure, with hero options), pencil (edit the block above) and cross (delete it). The order is always pencil, then cross.
At the foot of the panel is Display: computer, iPad or phone. The page then shows next to the panel in the width of that device and is refreshed after every change. The question mark at the top right switches Help on: point at a control to read what it does. Saved colours: in every colour picker you can save your own colours with + (up to 16, per user, on every computer), change them with the pencil and remove them with the cross. Sliders and tabs follow the theme.
Menu settings (Admin > Pages > Menu): menu items in lower case or capitals, font size, and when the menu becomes a hamburger menu (when it does not fit, below a width, with more than a number of items, or always), with a live example.
Page and container (edit mode > Settings > Global > tabs Page and Container): the background around the website (colour, gradient with an angle, picture with size, place, repeat and scrolling, and a coloured layer) and, for a boxed website, the container (the column, with its own colour, gradient, picture, opacity, radius, shadow, border and space inside and outside). Both are separate and show at once. A block can have a gradient as background (Style of this block > Gradient to). In the page settings tab Background a picture can be selected and given rounded corners per corner, and four places can be put at the sides of the page. There are hero components for many kinds of openings (picture, card, collage, typography, panorama, bento grid, asymmetric with an overlapping card, organic shapes, magazine, vertical, layered, graphic) and a floating header style.
Theme menu (top bar of the page editor > Theme): the theme of THIS page, in tabs Colours, Text, Shape, Layout and Extra. The card on top shows the chosen theme and a button 'Change theme' that opens a pop-up with all themes as pictures, including 'Like the website' (the theme of the website, with its own edit button). The first change to a standard theme makes an own copy for this page (stored with the website); the standard theme stays as it is. Every change is saved and shown on the page at once. Header, menu and footer choices are shown as pictures (only the header bar or only the footer), like Theme > Layout in the admin; 'Choose' opens all options in a pop-up. Colour fields take a theme colour (primary, secondary, card ...), an own colour or none; picture fields have choose, replace and remove. The header and the footer of the page follow this theme (there is no separate header or footer choice any more).
Page > Design (edit mode > Page): one tab with two inner tabs. Set-up: the theme card with 'Change theme' and the space above and below the content. Content block: a panel behind all blocks of the page (the complete content), with a width like the header (content, wide, full), a background colour (a theme colour or an own colour), a background picture, a shade over the picture, space inside and rounded corners; 'Remove background' empties it. Changes show live.
Top block: the block at the top of the page below the header (up to four short texts with an icon, for example 'Free shipping from EUR 75') has its own item in the page pull-down ('Top block'); it is on as soon as it has a text.
Column width: when a block has the width 'column', a slider 'Width of the column' (600 to 1800 pixels) sets how wide that column is; the page follows live while you slide; 'Default' puts it back.
Block background: in the tab Background of a block you can choose a colour (a theme colour or an own colour). Removing the last picture empties the background completely (no picture, gradient or colour); 'Empty background' does the same and 'Restore default background' brings back the background of the theme.
The AI creator knows these tools: when it builds a site from a design, PDF or picture it reads the content block, the column width, the top block, the section backgrounds and the theme from the design and sets them in the page editor.
AI button in the top bar of the page editor ('AI'): it improves the PAGE (space, alignment, sizes, colours, hero height). The changes are shown as css/html changes (old in red, new in green) with a progress bar and a live counter of the AI cost. Tabs: Instruction, Page, Photos and videos (suggestions with search terms) and Stock (free Pexels/Unsplash photos and Pexels videos; 'Use' puts it in the page). Every action is one undo step (arrow at the top right, or Ctrl/Cmd+Z). It needs Claude to be linked; the Stock tab needs Pexels/Unsplash to be linked.
"""),
 ("Importing a website (Site import)", """Admin > Imported (the button is called 'Site import' until a site has been imported, then 'Imported'). Drop one or more HTML files (or give an address, folder or ZIP). The AI reads them and makes a proposal: theme (colours, fonts, radius, content width), pages, content, icons and images (put in the media library with tag 'import') and which modules are needed (for example the FAQ module for question lists). Nothing is created before you approve.
Website design (Admin > Imported > tab AI creator, button New design): a wizard of 7 steps (Start, Style, Colours, Pages, Modules, Photos, Preview). A design is saved while you type. Closing the window of a design that is still a concept asks whether to save it (it stays under My designs) or delete it, or to continue. The first step has a block 'Quick start with an external AI': it explains three steps (choose the modules and plugins, copy the prompt and paste it in an AI such as Claude, ChatGPT or Gemini, then read the ZIP file in here), has the button 'Copy AI prompt' that builds the prompt from all choices and puts it on the clipboard, and a button 'Modules and plugins (n/m)' with a switch per module and plugin. The prompt contains the design guidelines of the page editor (bands, hero, cells, cards, blocks), the rules of the ZIP file and, for every extra language of the website, the format of a translation file. Modules and plugins that are part of the active standard installation are on; one that is not part of it can be switched on by the user, but then a warning says that the price per month goes up and by how much (ex VAT), and the price per month of the installation plus the extras is shown under the list. Only what is switched on is used by the prompt, by the AI and by the import.
The ZIP file made with the prompt (tab ZIP file, or 'Read ZIP file' in the design wizard): at most 12 html pages (every html file becomes a page, also pages that are only linked in the footer), one style.css, and a folder img/ with at most 40 pictures (jpg, png, webp or svg, each at most 5 MB, file names with lowercase letters, digits, - and _ and at most 40 characters). Everything is in the top folder of the ZIP; other folders are skipped with a note. Backgrounds from the css (also through css variables) are taken along; svg files are cleaned. A name that does not follow the rule is renamed and every reference in the html and css is rewritten. Per extra language the ZIP can hold a file vertalingen-<code>.json (format easy2edit-vertalingen/1, with the source language, the target language and per page a list of items with the element, the source text and the translation). When the site is translated the texts from this file are used first; only what is missing is translated by the AI. The notes of the import say what was skipped and how many texts came from the file and how many from the AI.
After approval the theme is installed and put to use. Then 'Apply': a pop-up/panel with tabs Pages, Links, Buttons, Header, Footer, Theme.
Pages: drag and drop two columns (pages from the file on the left, pages of your website on the right) to link a file to an existing page (for example Home) or leave it as own page. Choose the view: 'Exact' (the page looks exactly like the HTML file; texts and buttons can still be edited with the pencil in edit mode) or 'Editable' (the AI rebuilds the page with the blocks of the page builder; cards, label pills, band colours, rows and hero are rebuilt; things the blocks cannot make (progress bar, check lists, preview cards) become an 'HTML / CSS code' block). Give an optional instruction for the AI (for example 'make the headings bigger'). Choose what happens with the content already on the page (clear first, replace the blocks of this import only, or add below) and whether the pages are translated to the other languages.
Links and Buttons: link links and buttons of the file to pages or parts of your website (drag and drop). Header: switch the header of the system to the header of the file (bigger menu with the links and buttons of the file). Footer: show the footer of the system under the pages. Theme: adjust colours, default mode, content width and roundings.
Progress is shown in a pop-up with percentage; when ready a button 'Go to page' appears. The original HTML is kept so you can apply again with a new instruction. Each import shows a status (Pending / Active). The list of pages of an import has per page: name, in menu, visible, view. In Pages > page settings an imported page has a tab 'Import': an instruction for the AI and a button to rebuild only this page from the original.
The creator (Admin > Imported > AI creator) works in a chat: files (PDF, pictures up to 40 MB, several pages of a PDF with a thumbnail per page that you can open large and copy to the clipboard) and the designer asks questions. A '?' in the top right of the creator switches the item help on: point at a button for its explanation. A colour (the dot next to a colour) or a photo from the list can be dragged onto the preview and dropped on 'Background of the page' or 'Background of the content' (a photo only as page background). The designer follows a master prompt: three fundamentally different designs for one customer (full width 100%, boxed 1100 px with a visible page background around a container, and a creative custom layout of 960, 1280 or 1440 px), with different hero concepts, navigation and section order; a library of design models (one JSON per design: layout, width, container, page background, header and menu, sections) that grows from PDFs. A design that says 'boxed' gets a centred column with its own container (radius, shadow, border, space) and a darkened photograph or pictures at the sides as page background. Admin > Designer LLM (superadmin+ only) shows everything the designer knows: the designs, options, components, questions and prompts. The Designer service plugin (a fixed part of every website, superadmin+ only) runs the designer AI requests on the easy2edit server so the AI key stays there; the server analyses PDFs and pictures into concept models that a person checks and approves, with versions that can be put back.
Removing an import puts back the theme and the content that was on the pages (or advises to re-install via the superadmin), and removes what the import made. The standard home page (logo, title, text, photos) is always empty and overwritten by an import so it never shows behind the imported page.
AI prompt (Admin > Imported > tab AI creator > button 'Make AI prompt'): a wizard of 11 steps that asks what a good website needs: the company, goal and visitors, pages and content, contact details, style, theme and colours and components (choose a theme and a component set; the colours of the theme fill the colour fields), imagery, functions (the modules), language and findability, inspiration and extra wishes, and the design files. Every answer goes into the prompt as 'the brief'; 'To the prompt' on every step goes straight to the prompt tab. Without design files the AI designs the whole website from the brief and delivers an import ZIP.
A chosen theme adds its CSS variables (light and dark), fonts and corners to the prompt as mandatory conditions; a chosen component set adds the list of its components with the easy2edit_tag and the set key. The importer recognises data-easy2edit-tag and data-easy2edit-set, makes one component block of each, draws it with the theme and ignores the css of the components in the design. The report of the import says which components were recognised, which set the design used and which tags are unknown.
"""),
 ("Media, theme, languages and branding", f"""{mod_lines(['media','branding','theme','languages'])}
Media library: all images and videos, local or on S3, with tags; pictures can be chosen in every pop-up. Theme (Admin > Theme): colours for light and dark mode, fonts, roundings, content width, header layout (including the editorial layout with side menu), pop-up style, theme packs that you switch with one click, and export/import of themes. Logos & images: logo (light/dark), favicon, app icon and the photos of the home page. Languages: choose the languages the website offers, the default language, and translate texts with the AI. Texts of the system itself exist in 44 languages.
Components (Admin > Components, also a tab of Admin > Theme): ready-made parts in the colours, fonts and corners of the theme. Every component has an easy2edit_tag that exports, imports, designs and AI prompts use. The standard set 'easy2edit UI-kit' has 100 components in groups: Start, Basic, Navigation, Content blocks, Database and lists (data table with search and sorting, table with selection and bulk actions, list of records, grid of cards with search and filters, search page, filter bar, record detail, record form, list with detail), Web shop, Data and feedback, Charts and statistics (bar, horizontal bar, stacked bar, line, area, several lines, pie, gauge, rings, trend figures, heat map, funnel, progress bars, target bar, leaderboard, radar, comparison, chart with period choice), Planning and agenda (calendars, schedule, year, kanban, planning), Business, Media and Footer. The components are built into the page itself, so the theme and the components work together. The tabs of the components follow Theme > Appearance > Tabs.
More component sets: easy2edit Zacht (soft), Strak (sharp), Speels (playful) and Glas (glass) have the same 100 components in another look. A set is a zip (components.json, components.css, components.js) in resource/components; the tab Sets shows the sets on this website and the library, where you install, choose and remove them, and you can upload a zip. In the page editor choose Elements > Components. The tab List for an AI prompt gives the list with the easy2edit_tag of every component to copy into a prompt.
Web templates (Admin > Website > Templates): a complete starting website (pages, pictures and menu, maybe a theme and a component set) as one zip in resource/templates with example pictures. Choose a template, look at the pictures and use it: next to your own pages or in place of the pages with the same address. After that everything is yours to change in the editor. A superadmin adds and removes templates (the tab Templates in Super admin > Library, or on the Templates page).
The standard loader of easy2edit is a green tree in a circle (Admin > Website > Theme > Loading, kind 'Green tree (standard)'). Loading is always an animation, never text.
"""),
 ("Users, roles and security", f"""{mod_lines(['users','roles','dashboard','security_basic','geo','age_gate','gambling','cookies','word_filter'])}
Users: accounts, profile photo, blocking, roles. User groups: groups of users with roles and module access. Roles: sets of rights (for example 'Content manager', 'Moderator', 'View AI use of users'); superadmins have all rights. Rights open parts of the admin area; a module can also be given per user or group (Super admin > Modules, the person icon).
Security: login lock, session time, password rules, security headers, two-step verification, country control (IP), age check and gambling pop-up, cookie banner and policy, forbidden words.
Two-step verification is required by default for admins and superadmins; when someone is blocked because of it, a mail goes to the administrator.
"""),
 ("Shop, orders, payments, subscriptions and donations", f"""{plugs('webshop','orders','finance','subscriptions')}
Webshop: products and groups, variants (colour, size) with own prices, shipping methods, discount codes, layouts (standard, editorial with filter side panel and large product photo, 'shop the look'), styles and presets. Orders: order management, VAT, order status, documents (packing slip, invoice, return slip, credit invoice). Finance: payment methods and terms, links to Stripe and Mollie, company data and document layout. Payments are made through Stripe or Mollie; the sandbox simulates them. Subscriptions give access to parts of the site (pages, content, chat, video, likes, services), once or repeated, with an order per period; donations are gifts with a slider from a minimum to a maximum."""),
 ("Community, marketplace, agenda, documents and games", f"""{plugs('community','profile-themes','marketplace','agenda','documents','games','age-gates','showcase')}
{mod_lines(groups=['Community'])}
Showcase (plugin, Admin > Plugins > Showcase): shows projects. A project has a title, a short text, a description, a goal, a link, a duration, a budget, pictures and videos (YouTube, Vimeo or an mp4/webm link), a status (active, in development, offline), tags and groups. Every field can be switched off in the settings of the plugin (the switches are shown in columns). Tags are shared: the same tag can be on many projects. Groups can have subgroups; choosing a group also shows its subgroups. The admin page has the tabs Projects, Groups, Tags and Presentations; a project is edited in a pop-up with the tabs General, Content, Media and Translations. A presentation decides how a selection of projects is shown: grid, list, table, photo wall (masonry), scroller or slider; a project opens on its own page (/showcase/<name>), in a pop-up or in place; a presentation can have a search field and filters on tags, groups and status, and can show only certain fields, a group, tags, a status or only featured projects. Every active presentation is a system object that can be placed on a page in edit mode, and three standard ones always exist (search, scroller, list). The public pages are /showcase and /showcase/<name>. The demo content (9 projects, groups, tags and 6 presentations) is made and removed with one button on the plugin page.
"""),
 ("SEO, FAQ and statistics", f"""{plugs('seo','faq','statistics')}
SEO: robots.txt, sitemap, llms.txt, page titles, descriptions and structured data, also for AI agents. FAQ: own questions and answers in all languages on /faq; questions found in an imported site are put in this module. Statistics: visitors, SEO, bots, AI calls and per module and plugin a section; widgets with charts."""),
 ("AI and AI credit", """The AI (Claude, Anthropic) is used for translating, writing page texts, importing websites, price research and more. Every call to the AI is monitored: who asked (user, admin, superadmin or the system), from which part of the system, which model, tokens in and out, duration, whether it worked, and what it cost.
The module 'AI' is a core module that is on as soon as an AI link (API key) is installed and enabled. AI links: Admin > API keys. A link can be marked 'Superadmin link': then only superadmins see and change it (for example the easy2edit AI link and Stripe link of the reseller). AI calls of users and admins always run on an easy2edit link of the superadmin when there is one.
Super admin > AI (dashboard) has the tabs Overview (key figures, cost over time per group, share per group, last calls), Where (where AI is used most, what costs most, tasks, models, busy hours and weekdays), Users (heavy users, highest costs, table per user with a PDF button per row), Costs (per month or week, per group and per user), Credit, Blocks and Settings. Filters: period, month (this month and the twelve before) and group; the PDF button makes a summary or, with 'Detailed', a complete list of every call with tokens in and out, duration and costs.
Costs: purchase prices per million tokens per model (tabs Claude, OpenAI, Gemini, with the models that are active in the API; 'Refresh models' also looks up the prices with the AI) in the purchase currency (for example USD); sale prices in the selling currency (for example EUR) with a rate that can be updated with a button using the AI. Three margins (in percent, separately for tokens in and tokens out): users, admins and reseller/superadmin. A switch says whether the use of superadmins and the system is also charged to the customer: then it is booked on a group named after the website, with the reseller margin; otherwise it is a cost of the reseller without margin and shown separately. Prices, rate and margin are stored per call, so changes only count for new calls. Only superadmins change the AI settings of the system.
AI credit: users and admins must buy AI credit before they can use AI (the switch is on by default; superadmins and the system need none). Before every AI call the cost is estimated and checked against the credit; if it is not enough nothing is sent and a message says what is needed. After the call the real amount is deducted. A user with little credit gets a pop-up with a slider (minimum to 25, 50 or 100, based on the use of the last 30 days) and a suggestion. Paying always goes through Stripe with an easy2edit link of the superadmin (never the Stripe of the website's own shop); the credit is added once the payment is paid (confirmed when the customer returns and again when the AI screen opens). The superadmin sets the amounts and can add or deduct credit per user (Super admin > AI > Credit). Every admin sees a welcome pop-up at the first login explaining all this. On a computer where the sandbox is on, AI credit is never paid with a real payment but through the simulated payment page. Each standard installation has an AI tab with: AI belongs to this installation, credit required, and the smallest and biggest top-up amount.
Admins: Admin > AI shows the use of users and admins (no purchase prices, no margin, no costs of the reseller), a block 'AI use' on the Admin start page with own credit, a table per user and a PDF per user (a report without purchase prices). An admin needs the right 'View AI use of users' (Roles). An admin who has his own AI link (Anthropic) and his own Stripe link, both not marked as superadmin links, can switch on his own credit system for his users (Admin > AI > Credit for users): his users then use his AI, pay through his Stripe and the margin is his; he sets the credit rules, the amounts and the margin and can add credit per user.
AI blocks: parts of the AI dashboard (key figures, costs over time, use per group, where AI is used, heavy users, highest costs, models, busy hours) can be switched on as system objects (Super admin > AI > Blocks) and placed on a page in edit mode; only superadmins see the figures."""),
 ("Plugins, backups, licence and deployment", f"""{plugs('seo','siteimport','statistics')}
Plugins (Admin > Plugins): signed packages in /plugins; install from the library (resource/plugins), switch on/off, update. A plugin brings its own pages, modules, translations (44 languages) and admin screens. A plugin that has demo content shows a button 'Make demo content' on its page in Admin > Plugins (tab Overview); when the demo content exists the same button says 'Remove demo content' and takes it away again. Resetting the system removes the demo content too. The module API keys is always on in every standard installation, and the links of the superadmin (AI, Stripe, mail, storage) are switched on when an installation is set, so they keep working; the secret keys themselves are never put in the installations file. A link marked Superadmin link is only seen and changed by superadmins. Resetting the system (Super admin > System > Reset) asks whether the AI data in the database must be removed too (all AI calls with costs, and the credit history and credit of the superadmins; the AI settings stay); the credit of normal users disappears with the users anyway. Backups (Admin > Backups): backups per day, week or month of pages, menus, texts, images, theme and the settings of modules and plugins; restore and download. The standard installations basis (installations.json) is part of the system; secret keys are never put in it.
Licence (Admin > Licence): costs and payment method of the licence (Stripe or invoice); the price follows the modules and plugins that are on. Super admin > Prices: the price list per month, quarter and year, quotations as PDF, marketing tiles, sales calculation. Deployment: Docker (development and production compose files), reverse proxy and certificates; the backend runs migrations on start. Each installation shows 'easy2edit version 1.0.0 build X' from one central place (backend/BUILD).
Planting trees with Ecologi (module 'ecologi', Super admin menu item 'easy2edit'; page Super admin > easy2edit with the tabs Overview, Plant trees, Contributions, Costs, History and Settings; also the block 'easy2edit: trees and contributions' on the Super admin overview with a growing tree, tiles, charts and costs). It needs the Ecologi link in Admin > API keys (Impact API key, optionally a username for the public figures). There are four contribution sources: website visitors (a tree per N page views), machine/energy use (trees to offset the estimated CO2), use of easy2edit by the user (a fixed number of trees per month) and trees planted by easy2edit itself. There is a monthly maximum for the automatic settlement. Test mode is on by default (nothing is bought). The name on the trees is the website name or easy2edit.
Admin > System > 'Trees and gifts' (module 'ecologi_admin'): the administrator sets his own monthly contribution, chooses per easy2edit function (visitors, new users, AI use, energy use) to plant trees with 'one tree per N', sets a maximum amount per month and can give trees now. The tab 'Costs and result' shows the expected costs per part and the costs per month; the tab History lists what was done.
At the bottom of the website, next to 'powered by (c) easy2edit <year>', a leaf opens an energy window with two tabs: 'Plant trees' (a tree that fills up towards the next milestone, the donated amount, this month, sources, a chart and a 'More info' link to https://easy2edit.com/#groen) and 'Energy'.
On the easy2edit server (the Site manager) every website has a tab 'Trees' (status, trees, expected costs per part, costs per month, switches and the monthly maximum). The overview 'Plant trees: all websites' (per company and per website, with totals) is reachable from the Site manager page. The Site manager also has a Websites tab to update websites or force an update.
Shared cache and system cache: the cache is shared (database as standard, redis or memory), with a block in Admin > System and a system cache for speed; an energy advice goes with it. The default reseller tab (phone numbers always with a country code) and the default settings tabs with 'do not overwrite' per tab are standard parts of the settings.
Cache page (Admin > Cache, screenshot 'cache'): choose where the cache is kept (database, memory or Redis), how many seconds the system cache lasts (standard 5 minutes) and restart it with a button. Redis is installed by the deployment script as a service and used as the standard when it answers; when Redis is down the system falls back to the database. Energy page (Admin > Energy, screenshot 'energy-advice'): the energy label of the website, energy advice in two columns with a switch per advice, a run window with progress, cache advice and AI prompt buttons for every open point. The label can be shown on the website.
Trees and gifts (Admin > System > Trees and gifts, screenshot 'trees-gifts'): the tabs My contribution, Costs and result, History; the monthly contribution (trees per month), one tree per N for visitors, new users, AI use and energy, a maximum per month, and 'Give trees now'. Super admin > easy2edit (screenshot 'ecologi') and the Site manager overview 'Plant trees: all websites' (screenshot 'sites-trees') show all trees, contributions per source, costs and history. The installation wizard has a step 'Plant trees' (the Ecologi/easy2edit link is always on).
API keys (Admin > API keys): a super admin has the button Update, which checks the keys against the easy2edit server and updates them when needed. First a code by e-mail or SMS, or an account on easy2edit.com (the master server), is asked. At an installation the keys travel encrypted in an installation file (locked with a password) and are unpacked and installed at the destination.
Website design (Admin > Website > Design) is always in the menu and on the tile; when a part is not installed or switched on, easy2edit asks to install and switch it on, shows the cost and the steps with progress. It cannot be switched off.
Backups (Admin > Backup, screenshot 'backups'): the button Download in the list downloads at once with a progress bar; after Make backup now the question follows whether to download, keep locally or both. After uploading a backup easy2edit asks at once whether to restore it. A restore brings back the logo, the base data, the theme and the licence data exactly and shows them at once. Loaders of the back office stay small; the big loader is its own layer in the middle of the whole window.
Light and dark mode: the screenshots, the videos and the help of easy2edit exist in light and dark mode; the HTML manual and the Help show the one that the reader uses (the PDF is light).
"""),
]

SYS = ("You write chapters of the user manual of easy2edit, a modular CMS/portal system. Write clear, friendly, accurate English for administrators and website owners. "
       "Use ONLY the facts you are given; never invent screens, buttons or features. Use menu paths like 'Admin > Pages'. "
       "Format: plain text. Use '## ' for subheadings, normal paragraphs separated by blank lines, and '- ' for bullet lists, and '1. ' for steps. No markdown bold or tables, no emoji, no arrows (use '>'). Do not repeat the chapter title.")

def write(title, facts, n):
    prompt = f"Chapter {n}: {title}\n\nFacts:\n{facts}\n\nWrite the chapter (about 500 to 900 words), organised with subheadings, short paragraphs and lists, with practical steps where it helps."
    for attempt in range(3):  # a dropped connection is tried again
        try:
            return ai.claude(SYS, prompt, max_tokens=3500, timeout=170)
        except Exception as e:  # noqa: BLE001
            print("  retry", attempt + 1, e, flush=True)
    raise SystemExit(f"writing chapter {n} failed")

def clean(t):
    t = t.replace("→", ">").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("•", "-").replace(" ", " ")
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?m)^# .*[\r\n]+", "", t)  # a chapter title that the AI repeated
    return t.encode("latin-1", "replace").decode("latin-1")

SRC = ROOT / "manuals" / "src" / f"chapters_{LANG}.json"
EN_SRC = ROOT / "manuals" / "src" / "chapters_en.json"

def glossary(text):
    """The names of the screens and buttons in the Dutch interface, for the words that stand in this English text (so the Dutch manual uses the real names)."""
    en = json.loads((ROOT / "frontend" / "public" / "locales" / "en.json").read_text(encoding="utf-8"))
    pairs = {}
    for nl_text, en_text in en.items():
        if 3 <= len(en_text) <= 40 and en_text != nl_text and re.search(r"\b" + re.escape(en_text) + r"\b", text) and not re.search(r"[{}]", nl_text):
            pairs[en_text] = nl_text
    return dict(sorted(pairs.items(), key=lambda kv: -len(kv[0]))[:140])

def translate(title, text, n):
    """A long chapter is translated in blocks of whole sections (about 3000 characters): one long answer of the AI is cut off by the connection too easily."""
    if len(text) <= 3500:
        return _translate(title, text, n)
    parts = re.split(r"(?m)^(?=## )", text)
    blocks, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) > 3000:
            blocks.append(cur); cur = ""
        cur += p
        while len(cur) > 4500:  # one very long section: cut at a blank line
            i = cur.rfind("\n\n", 0, 3500)
            if i < 500:
                break
            blocks.append(cur[:i]); cur = cur[i + 2:]
    if cur.strip():
        blocks.append(cur)
    t1, outs = None, []
    for k, blk in enumerate(blocks):
        t, x = _translate(title, blk.strip(), n)
        t1 = t1 or t
        outs.append(x.strip())
    return t1, "\n\n".join(outs)

def _translate(title, text, n):
    sysmsg = ("You translate a chapter of the user manual of easy2edit from English to Dutch (natural, friendly, clear: je/jij form). Keep the structure EXACTLY: lines that start with '## ' (subheadings), '- ' (bullets), '1. ' (steps), blank lines between paragraphs. "
              "Keep product names (easy2edit, Claude, Stripe, Mollie, Postmark, ElevenLabs, PDF, HTML, CSS, API). Menu paths like 'Admin > Pages' use the names of the DUTCH interface: use the glossary (English name -> Dutch name) for every screen, button and tab it covers. "
              "Answer in plain text, no JSON, no code fences: the first line is 'TITLE: <the Dutch chapter title>', then one blank line, then the translated chapter text.")
    prompt = json.dumps({"chapter": n, "title": title, "text": text, "glossary": glossary(title + "\n" + text)}, ensure_ascii=False)
    for attempt in range(5):
        try:
            r = ai.claude(sysmsg, prompt, max_tokens=4500, timeout=170).strip()
            r = re.sub(r"^```\w*\s*|\s*```$", "", r)
            m = re.match(r"TITLE:\s*(.+?)\s*\n+(.+)$", r, re.S)
            if m and len(m.group(2)) > len(text) * 0.4:
                return m.group(1).strip(), m.group(2).strip()
            print("  unusable answer", attempt + 1, "title found:", bool(m), "length", len(r), "of", len(text), repr(r[:80]), flush=True)
        except Exception as e:
            print("  retry", attempt + 1, e, flush=True)
    raise SystemExit(f"translation of chapter {n} failed")

if SRC.is_file() and os.environ.get("MANUAL_REUSE"):  # the texts of an earlier run (no AI call)
    out = [tuple(x) for x in json.loads(SRC.read_text())]
elif LANG == "nl":  # the Dutch manual is the English one, translated by the AI
    out = []
    only = {int(x) for x in os.environ.get("MANUAL_CHAPTERS", "").split(",") if x.strip()}  # only these chapters again (the others keep their Dutch text)
    prev = json.loads(SRC.read_text()) if only and SRC.is_file() else []
    for i, (title, text) in enumerate(json.loads(EN_SRC.read_text()), 1):
        if only and i not in only and i <= len(prev):
            out.append(tuple(prev[i - 1])); continue
        print("translating", i, title, flush=True)
        t, x = translate(title, text, i)
        out.append((clean(t), clean(x)))
    SRC.parent.mkdir(parents=True, exist_ok=True)
    SRC.write_text(json.dumps(out, ensure_ascii=False, indent=1))
else:
    out = []
    only = {int(x) for x in os.environ.get("MANUAL_CHAPTERS", "").split(",") if x.strip()}  # MANUAL_CHAPTERS=1,4: write only these chapters again, the others keep their text
    prev = json.loads(SRC.read_text()) if only and SRC.is_file() else []
    for i, (title, facts) in enumerate(CHAPTERS, 1):
        if only and i not in only and i <= len(prev):
            out.append(tuple(prev[i - 1])); continue
        print("writing", i, title, flush=True)
        out.append((title, clean(write(title, facts, i))))
    SRC.parent.mkdir(parents=True, exist_ok=True)
    SRC.write_text(json.dumps(out, ensure_ascii=False, indent=1))

if LANG == "nl" and not CAPN.is_file():
    from apps.core import themeimport
    caps = {x["id"]: x["caption"] for x in SHOTS}
    o = themeimport._parse_json(ai.claude("Translate these captions of screenshots of the easy2edit manual from English to Dutch (je/jij form, short). Use the Dutch names of the interface: Pagina's, Gebruikers, Rollen, Beveiliging, Instellingen, Thema, Talen, Plugins, Back-ups, API keys, Tegoed. Keep the paths like 'Super admin > AI > Overview' but with the Dutch tab names (Overzicht, Waar, Gebruikers, Kosten, Tegoed, Blokken, Instellingen). Answer with ONE JSON object only: {\"captions\": {\"<id>\": \"<dutch caption>\"}}.", json.dumps(caps, ensure_ascii=False), max_tokens=5000, timeout=170), need=("captions",))
    CAPS_NL = {k: clean(v) for k, v in o["captions"].items()}
    CAPN.write_text(json.dumps(CAPS_NL, ensure_ascii=False, indent=1))

# ---- the name of the product is always written in small letters: easy2edit
def lc(o):
    if isinstance(o, str): return re.sub(r"Easy2[Ee]dit", "easy2edit", o)
    if isinstance(o, (list, tuple)): return type(o)(lc(x) for x in o)
    if isinstance(o, dict): return {k: lc(v) for k, v in o.items()}
    return o
out = lc(out); UI = lc(UI); SHOTS = lc(SHOTS); VIDEOS = lc(VIDEOS)
try: CAPS_NL = lc(CAPS_NL)
except NameError: pass

# ---- the PDF
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, Frame, Image, PageBreak, PageTemplate, Paragraph, Spacer, ListFlowable, ListItem, Table, TableStyle
from reportlab.platypus.tableofcontents import TableOfContents

ORANGE, GREY, DARK = "#f2823f", "#939497", "#2b2b2d"
st = lambda **k: ParagraphStyle("x", fontName=k.pop("font", "Helvetica"), **k)
H1 = st(fontSize=22, leading=26, textColor=colors.HexColor(DARK), font="Helvetica-Bold", spaceAfter=10, spaceBefore=4)
H2 = st(fontSize=13, leading=17, textColor=colors.HexColor(ORANGE), font="Helvetica-Bold", spaceBefore=12, spaceAfter=4)
BODY = st(fontSize=10, leading=14.5, textColor=colors.HexColor(DARK), spaceAfter=6)
SMALL = st(fontSize=8.5, leading=11, textColor=colors.HexColor(GREY))
TITLE = st(fontSize=34, leading=40, textColor=colors.HexColor(DARK), font="Helvetica-Bold")

class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "chapter":
            self.notify("TOCEntry", (0, f.getPlainText(), self.page))

CH = ParagraphStyle("chapter", parent=H1)
buf = io.BytesIO()
doc = Doc(buf, pagesize=A4, leftMargin=22*mm, rightMargin=22*mm, topMargin=20*mm, bottomMargin=22*mm, title=UI["title"], author="easy2edit")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
def foot(canvas, d):
    canvas.saveState(); canvas.setFillColor(colors.HexColor(ORANGE)); canvas.rect(0, 0, A4[0], 4*mm, stroke=0, fill=1)
    canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor(GREY))
    canvas.drawString(22*mm, 10*mm, f"{UI['title']} - {UI['version'].lower()} {VERSION} {UI['build']} {BUILD}"); canvas.drawRightString(A4[0]-22*mm, 10*mm, str(d.page)); canvas.restoreState()
doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=foot)])

story = []
logo = ROOT / "frontend" / "public" / "logos" / "easy2edit" / "logo.png"
if logo.is_file(): story.append(Image(str(logo), width=70*mm, height=70*mm*162/461))
story += [Spacer(1, 50*mm), Paragraph("easy2edit", TITLE), Paragraph(UI["manual"], st(fontSize=26, leading=32, textColor=colors.HexColor(ORANGE), font="Helvetica-Bold")), Spacer(1, 8*mm),
          Paragraph(f"{UI['version']} {VERSION}, {UI['build']} {BUILD}<br/>{date.today().day} {UI['months'][date.today().month - 1]} {date.today().year}", st(fontSize=12, leading=18, textColor=colors.HexColor(GREY))), PageBreak()]
toc = TableOfContents(); toc.levelStyles = [st(fontSize=11, leading=18, textColor=colors.HexColor(DARK))]
story += [Paragraph(UI["contents"], H1), toc, PageBreak()]

def flow(text):
    items, bullets, steps = [], [], []
    first_no = [1]
    def flush():
        nonlocal bullets, steps
        if bullets: items.append(ListFlowable([ListItem(Paragraph(escape(b), BODY), leftIndent=14) for b in bullets], bulletType="bullet", start="-", leftIndent=14, bulletFontSize=9)); bullets = []
        if steps: items.append(ListFlowable([ListItem(Paragraph(escape(b), BODY), leftIndent=16) for b in steps], bulletType="1", start=first_no[0], leftIndent=16)); steps = []
    for blk in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in blk.split("\n") if l.strip()]  # (the AI indents nested lists: they become one flat list)
        para = []
        for l in lines:
            if l.startswith("## "): flush(); items.append(Paragraph(escape(l[3:].strip()), H2))
            elif re.match(r"^[-*] ", l): (flush() if steps else None); bullets.append(l[2:].strip())
            elif re.match(r"^\d+[.)] ", l):
                (flush() if bullets else None)
                if not steps: first_no[0] = int(re.match(r"^(\d+)", l).group(1))
                steps.append(re.sub(r"^\d+[.)] ", "", l).strip())
            else: flush(); para.append(l)
        flush()
        if para: items.append(Paragraph(escape(" ".join(para)), BODY))
    flush()
    return items

from PIL import Image as PILImage
from reportlab.platypus import KeepTogether

figno = [0]
def figure(file, caption):
    path = IMG / f"{file}.jpg"
    figno[0] += 1
    iw, ih = PILImage.open(path).size
    w = doc.width
    return KeepTogether([Spacer(1, 3 * mm), Image(str(path), width=w, height=w * ih / iw), Spacer(1, 1.5 * mm), Paragraph(f"<i>{UI['figure']} {figno[0]}. {escape(caption)}</i>", SMALL), Spacer(1, 4 * mm)])

for n, (title, text) in enumerate(out, 1):
    story.append(Paragraph(f"{n}. {escape(title)}", CH))
    secs, imgs = split_sections(text), chapter_shots(n)
    where = spread(len(secs), len(imgs))
    for k, (head, body) in enumerate(secs):
        if head: story.append(Paragraph(escape(head), H2))
        story += flow(body)
        story += [figure(f, c) for (f, c), w in zip(imgs, where) if w == k]
    if n < len(out): story.append(PageBreak())

doc.multiBuild(story)
dest = ROOT / "manuals" / "pdf" / f"manual_{LANG}.pdf"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_bytes(buf.getvalue())
print("manual written", dest, len(buf.getvalue()), "bytes")


# ---- the HTML manual: manuals/html/en/ (one page per chapter; menu, search, "on this page", no external files)
import html as _h
HD = ROOT / "manuals" / "html" / LANG
HD.mkdir(parents=True, exist_ok=True)
for old in HD.glob("*.html"):
    old.unlink()

CSS = """
:root{--bg:#fff;--fg:#1f1f24;--mut:#6b6b76;--acc:#d9631a;--acc2:#fff3ea;--line:#e6e6ea;--side:#f7f7f9;--card:#fff;--shadow:0 1px 2px rgba(20,20,30,.06),0 8px 24px rgba(20,20,30,.06)}
@media (prefers-color-scheme:dark){:root{--bg:#14111a;--fg:#eceaf2;--mut:#a09cad;--acc:#ff9a55;--acc2:#2a1f1a;--line:#2b2635;--side:#1a1621;--card:#1c1823;--shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35)}}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;font:16px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--fg);-webkit-font-smoothing:antialiased}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:3px}
.top{position:sticky;top:0;z-index:20;height:60px;display:flex;align-items:center;gap:1rem;padding:0 1.25rem;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top .brand{font-weight:800;font-size:1.2rem;letter-spacing:-.01em;color:var(--fg)}.top .brand b{color:var(--acc)}
.top .ver{color:var(--mut);font-size:.85rem;border-left:1px solid var(--line);padding-left:1rem}
.top .sp{flex:1}.top input{width:min(280px,34vw);padding:.5rem .8rem;border:1px solid var(--line);border-radius:999px;background:var(--side);color:var(--fg);font:inherit;font-size:.9rem}
.top input:focus{outline:2px solid var(--acc);outline-offset:1px}
.btn{display:inline-flex;align-items:center;gap:.4rem;padding:.5rem .95rem;border-radius:999px;background:var(--acc);color:#fff;font-weight:600;font-size:.88rem;text-decoration:none!important}
.btn:hover{filter:brightness(1.07)}.menu{display:none;background:none;border:1px solid var(--line);border-radius:8px;color:var(--fg);padding:.4rem .6rem;font-size:1rem;cursor:pointer}
.wrap{display:grid;grid-template-columns:272px minmax(0,1fr) 220px;max-width:1380px;margin:0 auto}
nav.side{position:sticky;top:60px;height:calc(100vh - 60px);overflow:auto;padding:1.25rem .9rem 2rem;border-right:1px solid var(--line)}
nav.side h4{margin:.4rem .6rem .5rem;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
nav.side a{display:flex;gap:.6rem;align-items:baseline;padding:.5rem .65rem;border-radius:9px;color:var(--fg);font-size:.93rem;line-height:1.35}
nav.side a span{color:var(--mut);font-variant-numeric:tabular-nums;min-width:1.4em}nav.side a:hover{background:var(--side);text-decoration:none}
nav.side a.on{background:var(--acc2);color:var(--acc);font-weight:600}nav.side a.on span{color:var(--acc)}nav.side a.hide{display:none}
main{padding:2.4rem clamp(1.2rem,4vw,3.2rem) 4rem;min-width:0}article{max-width:760px}
.crumb{color:var(--mut);font-size:.85rem;margin-bottom:.6rem}.crumb a{color:var(--mut)}
h1{font-size:clamp(1.9rem,3.2vw,2.5rem);line-height:1.15;letter-spacing:-.02em;margin:0 0 1.2rem}
h2{font-size:1.35rem;line-height:1.3;margin:2.4rem 0 .7rem;padding-top:1.2rem;border-top:1px solid var(--line);letter-spacing:-.01em}h2 a{color:inherit}h2 a:hover{text-decoration:none}h2 .anc{opacity:0;margin-left:.4rem;color:var(--acc);font-weight:400}h2:hover .anc{opacity:1}
p{margin:.8rem 0}p.lead{font-size:1.15rem;line-height:1.65;color:var(--mut)}ul,ol{padding-left:1.5rem;margin:.8rem 0}li{margin:.4rem 0}li::marker{color:var(--acc)}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:3.5rem}.pager a{display:block;padding:1rem 1.1rem;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--fg)}
.pager a:hover{border-color:var(--acc);text-decoration:none}.pager small{display:block;color:var(--mut);font-size:.78rem;text-transform:uppercase;letter-spacing:.06em}.pager .nx{text-align:right}.pager strong{color:var(--acc)}
aside.toc{position:sticky;top:60px;height:calc(100vh - 60px);overflow:auto;padding:2.6rem 1rem 2rem 0;font-size:.85rem}aside.toc h4{margin:0 0 .6rem;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
aside.toc a{display:block;padding:.28rem 0 .28rem .8rem;border-left:2px solid var(--line);color:var(--mut);line-height:1.35}aside.toc a:hover{color:var(--acc);border-color:var(--acc);text-decoration:none}
.hero{padding:1rem 0 2rem}.hero p{font-size:1.2rem;color:var(--mut);max-width:620px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem;margin-top:1.6rem}
.card{display:block;padding:1.2rem 1.25rem;border:1px solid var(--line);border-radius:14px;background:var(--card);box-shadow:var(--shadow);color:var(--fg);transition:transform .15s,border-color .15s}
.card:hover{transform:translateY(-2px);border-color:var(--acc);text-decoration:none}.card .n{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:9px;background:var(--acc2);color:var(--acc);font-weight:700;font-size:.9rem;margin-bottom:.6rem}
.card h3{margin:0 0 .35rem;font-size:1.05rem}.card p{margin:0;color:var(--mut);font-size:.9rem;line-height:1.5}
.video{margin:1.6rem 0}.video video{display:block;width:100%;height:auto;border-radius:12px;border:1px solid var(--line);background:#000;box-shadow:var(--shadow)}.video p{margin:.55rem 0 0;color:var(--mut);font-size:.88rem;text-align:center}.video p span{opacity:.85}.langsw{display:inline-flex;gap:.1rem;border:1px solid var(--line);border-radius:999px;padding:.15rem;font-size:.78rem;font-weight:700}.langsw b,.langsw a{padding:.28rem .6rem;border-radius:999px}.langsw b{background:var(--acc);color:#fff}.langsw a{color:var(--mut)}.langsw a:hover{text-decoration:none;color:var(--fg)}
.tabs{display:flex;gap:.25rem;margin-left:.5rem}.tabs a{padding:.4rem .9rem;border-radius:999px;color:var(--mut);font-weight:600;font-size:.92rem;text-decoration:none}.tabs a:hover{color:var(--fg)}.tabs a.on{background:var(--acc);color:#fff}
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:1.4rem;margin-top:1.4rem}.vcard{border:1px solid var(--line);border-radius:14px;padding:.9rem;background:var(--side)}.vcard.hide{display:none}.vcard .video{margin:0}.vcard h3{margin:.8rem 0 .2rem;font-size:1.05rem}.vcard .go{font-size:.88rem}.vnone{display:none;color:var(--mut);margin-top:1.4rem}.vnone.show{display:block}
figure{margin:1.6rem 0;padding:0}figure img{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);background:var(--side)}figcaption{margin-top:.55rem;color:var(--mut);font-size:.85rem;text-align:center}
footer{margin-top:3rem;padding-top:1.2rem;border-top:1px solid var(--line);color:var(--mut);font-size:.82rem}
@media(max-width:1180px){.wrap{grid-template-columns:272px minmax(0,1fr)}aside.toc{display:none}}
@media(max-width:820px){.wrap{display:block}.menu{display:inline-block}nav.side{display:none;position:fixed;inset:60px 0 0 0;z-index:15;height:auto;background:var(--bg);border-right:0}body.open nav.side{display:block}.top .ver{display:none}.top input{width:100%;flex:1}.pager{grid-template-columns:1fr}}
@media print{.top,nav.side,aside.toc,.pager{display:none}.wrap{display:block}main{padding:0}}
"""

JS = """
document.querySelectorAll("video[data-dark]").forEach(function(v){var q=window.matchMedia("(prefers-color-scheme: dark)");function pick(){var d=q.matches;var u=d?v.dataset.dark:v.querySelector("source").getAttribute("src");if(d){var t=v.currentTime,p=v.paused;v.poster=v.dataset.darkPoster;v.src=u;v.currentTime=t||0;if(!p)v.play()}}pick();q.addEventListener&&q.addEventListener("change",pick)});
(function(){var q=document.getElementById('q'),links=[].slice.call(document.querySelectorAll('nav.side a[data-t]'));
var cards=[].slice.call(document.querySelectorAll('.vcard[data-t]')),none=document.getElementById('vnone');
if(q)q.addEventListener('input',function(){var v=q.value.toLowerCase().trim(),n=0;links.forEach(function(a){a.classList.toggle('hide',!!v&&a.getAttribute('data-t').indexOf(v)<0)});cards.forEach(function(c){var h=!!v&&c.getAttribute('data-t').indexOf(v)<0;c.classList.toggle('hide',h);if(!h)n++});if(none)none.classList.toggle('show',cards.length>0&&n===0)});
var m=document.getElementById('menu');if(m)m.addEventListener('click',function(){document.body.classList.toggle('open')});
try{if(window.self!==window.top){var ls=document.querySelector('.langsw');if(ls)ls.style.display='none';}}catch(e){}
var pdf=document.getElementById('pdf');if(pdf)pdf.setAttribute('href',location.pathname.indexOf('/api/manual/')>=0?'/api/manual/pdf/__LANG__/':'../../pdf/manual___LANG__.pdf');
[].slice.call(document.querySelectorAll('.video video')).forEach(function(v){v.addEventListener('click',function(e){var r=v.getBoundingClientRect();if(e.clientY>r.bottom-48)return;e.preventDefault();if(v.paused){v.muted=false;v.volume=1;[].slice.call(document.querySelectorAll('.video video')).forEach(function(o){if(o!==v)o.pause()});v.play()}else v.pause()});v.style.cursor='pointer'});
var on=document.querySelector('nav.side a.on');if(on&&on.scrollIntoView)on.scrollIntoView({block:'nearest'});})();
"""

JS = JS.replace("__LANG__", LANG)


def slug(t): return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "section"

def body_html(text):
    out, heads, mode, first = [], [], None, True
    def close():
        nonlocal mode
        if mode: out.append(f"</{mode}>"); mode = None
    for blk in re.split(r"\n\s*\n", text.strip()):
        para = []
        for l in [x.strip() for x in blk.split("\n") if x.strip()]:
            if l.startswith("## "):
                close(); t = l[3:].strip(); sid = slug(t); heads.append((sid, t))
                out.append(f'<h2 id="{sid}">{_h.escape(t)}<a class="anc" href="#{sid}" aria-label="Link to this section">#</a></h2>')
            elif re.match(r"^[-*] ", l):
                if mode != "ul": close(); out.append("<ul>"); mode = "ul"
                out.append(f"<li>{_h.escape(l[2:].strip())}</li>")
            elif re.match(r"^\d+[.)] ", l):
                if mode != "ol": close(); out.append(f'<ol start="{int(re.match(r"^(\d+)", l).group(1))}">'); mode = "ol"
                out.append("<li>" + _h.escape(re.sub(r"^\d+[.)] ", "", l).strip()) + "</li>")
            else: close(); para.append(l)
        close()
        if para:
            out.append(f'<p class="{"lead" if first and not heads else ""}">{_h.escape(" ".join(para))}</p>'.replace(' class=""', "")); first = False
    close()
    return "\n".join(out), heads

def first_sentence(text, n=150):
    t = re.sub(r"(?m)^## .*$", "", text).strip()
    t = re.sub(r"\s+", " ", t)
    m = re.match(r"(.{40,%d}?[.!?])\s" % n, t + " ")
    return (m.group(1) if m else t[:n].rstrip() + "...")

def vlist():
    """The videos that have been made, with the words that are said in them (for the search)."""
    res = []
    for v in VIDEOS:
        if not (VID / "en" / f"{v['id']}.mp4").is_file(): continue
        said = " ".join(st["say"].get(LANG, st["say"].get("en", "")) for st in v.get("steps", []))
        res.append((v, said))
    return res

def page(idx, title, inner, heads, prev, nxt):
    if idx == -1:  # the page with the videos
        nav = f'<h4>{UI["videos"]}</h4>' + "".join(
            f'<a href="#v-{v["id"]}" data-t="{_h.escape((v["title"][LANG] + " " + said).lower(), quote=True)}"><span>&#9654;</span>{_h.escape(v["title"][LANG])}</a>' for v, said in vlist())
    else:
      nav = f'<h4>{UI["manual"]}</h4><a href="index.html" data-t="{UI["contents"].lower()}" class="{"on" if idx == 0 else ""}"><span>&#9776;</span>{UI["contents"]}</a>' + "".join(
        f'<a href="chapter-{n}.html" data-t="{_h.escape((t + " " + txt[:400]).lower(), quote=True)}" class="{"on" if n == idx else ""}"><span>{n}</span>{_h.escape(t)}</a>' for n, (t, txt) in enumerate(out, 1))
    toc = ('<aside class="toc"><h4>' + UI["on_page"] + '</h4>' + "".join(f'<a href="#{i}">{_h.escape(t)}</a>' for i, t in heads) + "</aside>") if heads else '<aside class="toc"></aside>'
    pager = '<div class="pager">' + (f'<a href="chapter-{prev}.html"><small>{UI["prev"]}</small><strong>&larr; {_h.escape(out[prev-1][0])}</strong></a>' if prev else "<span></span>") + \
            (f'<a class="nx" href="chapter-{nxt}.html"><small>{UI["next"]}</small><strong>{_h.escape(out[nxt-1][0])} &rarr;</strong></a>' if nxt else "<span></span>") + "</div>"
    crumb = f'<div class="crumb"><a href="index.html">{UI["manual"]}</a>' + (f' / {UI["videos"]}' if idx == -1 else f' / {UI["chapter"]} {idx}' if idx else "") + "</div>"
    return (f'<!doctype html><html lang="{LANG}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark">'
            f'<title>{_h.escape(title)} - {UI["title"]}</title><style>{CSS}</style></head><body>'
            f'<header class="top"><button class="menu" id="menu" aria-label="Menu">&#9776;</button><a class="brand" href="index.html">easy2<b>edit</b></a><nav class="tabs"><a href="index.html" class="{"on" if idx >= 0 else ""}">{UI["manual"]}</a><a href="videos.html" class="{"on" if idx == -1 else ""}">{UI["videos"]}</a></nav><span class="ver">{UI["manual"]} &middot; {UI["version"].lower()} {VERSION} {UI["build"]} {BUILD}</span><span class="sp"></span>'
            f'<input id="q" type="search" placeholder="{UI["vsearch"] if idx == -1 else UI["search"]}" aria-label="{UI["search"]}"><span class="langsw"><b>{LANG.upper()}</b><a href="../{OTHER}/{"videos" if idx == -1 else "index" if idx == 0 else f"chapter-{idx}"}.html" hreflang="{OTHER}" title="{"Nederlands" if OTHER == "nl" else "English"}">{OTHER.upper()}</a></span><a class="btn" id="pdf" href="../../pdf/manual_{LANG}.pdf" download>PDF</a></header>'
            f'<div class="wrap"><nav class="side">{nav}</nav><main><article>{crumb}{inner}{pager}<footer>{UI["title"]} &middot; {UI["version"].lower()} {VERSION} {UI["build"]} {BUILD} &middot; {UI["lang_name"]}</footer></article></main>{toc}</div><script>{JS}</script></body></html>')

cards = "".join(f'<a class="card" href="chapter-{n}.html"><span class="n">{n}</span><h3>{_h.escape(t)}</h3><p>{_h.escape(first_sentence(txt))}</p></a>' for n, (t, txt) in enumerate(out, 1))
home = (f'<div class="hero"><h1>{UI["title"]}</h1><p>{UI["hero"]}</p></div><div class="cards">{cards}</div>')
(HD / "index.html").write_text(page(0, UI["contents"], home, [], 0, 1 if out else 0), encoding="utf-8")
def fig_html(file, caption, no):
    c = _h.escape(caption, quote=True)
    dark = (IMG / f"{file}-dark.jpg").is_file()  # a picture in dark mode too: shown when the reader has dark mode on (the manual follows the colour scheme of the reader)
    pic = (f'<picture><source srcset="images/{file}-dark.jpg" media="(prefers-color-scheme: dark)"><img src="images/{file}.jpg" alt="{c}" width="1440" height="900" loading="lazy"></picture>' if dark
           else f'<img src="images/{file}.jpg" alt="{c}" width="1440" height="900" loading="lazy">')
    return f'<figure><a href="images/{file}.jpg" target="_blank" rel="noopener">{pic}</a><figcaption>{UI["figure"]} {no}. {_h.escape(caption)}</figcaption></figure>'

def video_html(vid, title_en, title_nl, has_nl):
    """The video in the language of this manual (English or Dutch voice-over); a link to the other language when that one exists."""
    mine = LANG if (LANG == "en" or has_nl) else "en"
    other = "nl" if mine == "en" else "en"
    title = title_nl if mine == "nl" else title_en
    olink = f' {UI["also"]} <a href="../../video/{other}/{vid}.mp4" target="_blank" rel="noopener">{"Nederlands" if other == "nl" else "English"}</a>' if (other == "en" or has_nl) else ""
    voice = "Nederlandse voice-over" if mine == "nl" else "English voice-over"
    return (f'<div class="video"><video controls preload="metadata" poster="../../video/{mine}/{vid}.jpg" width="1280" height="800" data-dark="../../video/{mine}/{vid}-dark.mp4" data-dark-poster="../../video/{mine}/{vid}-dark.jpg"><source src="../../video/{mine}/{vid}.mp4" type="video/mp4"></video>'
            f'<p>{UI["video"]}: {_h.escape(title)} <span>({voice}{olink})</span></p></div>')


def chapter_html(n, txt):
    secs, imgs = split_sections(txt), chapter_shots(n)
    where = spread(len(secs), len(imgs))
    parts, heads, no = [], [], 0
    for k, (head, body) in enumerate(secs):
        h, hs = body_html((f"## {head}\n\n" if head else "") + body)
        parts.append(h); heads += hs
        if k == 0:
            parts += [video_html(*v) for v in chapter_videos(n)]
        for (f, c), w in zip(imgs, where):
            if w == k:
                no += 1; parts.append(fig_html(f, c, no))
    return "\n".join(parts), heads

for n, (t, txt) in enumerate(out, 1):
    inner, heads = chapter_html(n, txt)
    (HD / f"chapter-{n}.html").write_text(page(n, t, f"<h1>{n}. {_h.escape(t)}</h1>\n" + inner, heads, n - 1, n + 1 if n < len(out) else 0), encoding="utf-8")
def videos_page():
    cs = []
    for v, said in vlist():
        n = v.get("chapter")
        mine = LANG if (LANG == "en" or (VID / "nl" / f"{v['id']}.mp4").is_file()) else "en"
        link = f'<a class="go" href="chapter-{n}.html">{UI["tochapter"]} {n}: {_h.escape(out[n-1][0])} &rarr;</a>' if n and n <= len(out) else ""
        blk = video_html(v["id"], v["title"]["en"], v["title"]["nl"], (VID / "nl" / f"{v['id']}.mp4").is_file())
        cs.append(f'<section class="vcard" id="v-{v["id"]}" data-t="{_h.escape((v["title"][LANG] + " " + said).lower(), quote=True)}"><h3>{_h.escape(v["title"][mine if mine in v["title"] else "en"])}</h3>{blk}{link}</section>')
    inner = f'<h1>{UI["videos"]}</h1><p class="lead">{UI["vhero"]}</p><div class="vgrid">{"".join(cs)}</div><p class="vnone" id="vnone">{UI["vnone"]}</p>'
    (HD / "videos.html").write_text(page(-1, UI["videos"], inner, [], 0, 0), encoding="utf-8")
videos_page()
print("html manual written", HD, len(out) + 1, "pages")
