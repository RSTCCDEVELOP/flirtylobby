// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

import StickyHeader from "../components/StickyHeader";
import DemoNotice from "../components/DemoNotice";
import AiCreditAsk from "../components/AiCreditAsk";
import SiteCredit from "../components/SiteCredit";
import "./globals.css";
import { BrandingProvider } from "../components/BrandingContext";
import Gates from "../components/Gates";
import { EditTools, LazyLicensePrompt as LicensePrompt, LazyDevicePreview as DevicePreview, LazySpeedTestHost as SpeedTestHost } from "../components/LazyTools";
import { ContentProvider, EditBanner } from "../components/EditMode";
import { SessionProvider } from "../components/Session";
import PrefsSync from "../components/PrefsSync";
import SearchMemory from "../components/SearchMemory";
import RefreshConfig from "../components/RefreshConfig";
import SlugSync from "../components/SlugSync";
import { ModulesProvider } from "../components/Modules";
import { UiProvider } from "../components/Ui";
import { ChatProvider, ChatWidget } from "../components/Chat";
import DialogHost from "../components/DialogHost";
import DomTranslate from "../components/DomTranslate";
import PageLoader, { LazyImages, PageTransition, ScrollFx } from "../components/PageLoader";
import { MenuProvider } from "../components/SiteMenu";
import { getBackgrounds, getEnergyBadge, getMenu } from "../lib/pages-server";
import PageBackdrop from "../components/PageBackdrop";
import UndoButton from "../components/UndoButton";
import PageSettingsButton from "../components/PageSettingsButton";
import { DirectHostProvider } from "../components/DirectHost";
import LangRoot from "../components/LangRoot";
import VersionNotice from "../components/VersionNotice";
import { getSite } from "../lib/site-server";
import SiteCurrency from "../components/SiteCurrency";
import NavProgress from "../components/NavProgress";
import DonateThanks from "../components/DonateThanks";
import MaintenanceGate from "../components/MaintenanceGate";
import MouseEffects from "../components/MouseEffects";
import LicenseNotice from "../components/LicenseNotice";
import { getBuildId } from "../lib/version-server";
import AdminBar from "../components/AdminBar";
import DeviceGate from "../components/DeviceGate";
import SiteGate from "../components/SiteGate";
import ClosedGate from "../components/ClosedGate";
import PaymentRequired from "../components/PaymentRequired";
import { getModules } from "../lib/modules-server";
import { getSecurity } from "../lib/security-server";
import { LOGO_SETS } from "../lib/logos";
import StatBeacon from "../components/StatBeacon";
import EnergyBeacon from "../components/EnergyBeacon";
import ThemeFallback from "../components/ThemeFallback";
import SandboxBadge from "../components/SandboxBadge";
import { absoluteUrl, getSeo } from "../lib/seo";
import { cache } from "react";
import { cachedFetch } from "../lib/render-cache";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const absolute = (p) => (p ? (p.startsWith("http") || p.startsWith("/logos/") ? p : API + p) : undefined);

export const dynamic = "force-dynamic"; // theme comes from the API on every request

export async function generateViewport() {
  const t = await getTheme();
  return { themeColor: t?.values?.device_app === "yes" ? t.values.primary : undefined, width: "device-width", initialScale: 1 };
}

// Runs before first paint: saved choice, else the OS preference (prevents a light flash)
// mode_switch "hide": nobody can choose (website, dashboard and login), everything starts in the default
const themeScript = (mode, forced, fontTool) => `${fontTool ? 'try{var f=+localStorage.getItem("e2e_fontsize");if(f>=12&&f<=22)document.documentElement.style.setProperty("--fs-base",f+"px")}catch(e){}' : ""}try{var t=${forced ? "null" : 'localStorage.getItem("theme")'};if(!t){var d="${mode}";t=d==="light"||d==="dark"?d:matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}document.documentElement.dataset.theme=t}catch(e){}`;

// Design settings ("Vormgeving") are validated server-side, so the CSS is safe to inline
async function getThemeRaw() {
  try {
    const base = process.env.API_URL_INTERNAL || "http://localhost:8000";
    const res = await cachedFetch(`${base}/api/theme/`);
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

async function getBrandingRaw() {
  try {
    const base = process.env.API_URL_INTERNAL || "http://localhost:8000";
    const res = await cachedFetch(`${base}/api/branding/`);
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

export async function generateMetadata() {
  const [branding, theme, seo, siteInfo] = await Promise.all([getBranding(), getTheme(), getSeo(), getSite()]);
  const set = LOGO_SETS[theme?.values?.brand_logo];
  const a = { ...(set?.assets || {}), ...(branding?.assets || {}) }; // an uploaded favicon or icon wins over the logo set of the theme
  // without the plugin SEO there are no SEO settings: the titles come from the name of the website
  const site = seo?.site || (siteInfo?.site_name ? { default_title: siteInfo.site_name, title_template: `%s | ${siteInfo.site_name}`, name: siteInfo.site_name } : {});
  const name = site.default_title || set?.alt || "easy2edit";
  const verify = seo?.verification || {};
  const og = absolute(site.default_og_image || branding?.assets?.og_image);
  return {
    ...(site.site_url ? { metadataBase: new URL(site.site_url) } : {}),
    title: { default: name, template: site.title_template || "%s" },
    description: site.default_description || undefined,
    icons: { icon: absolute(a.favicon) || undefined, apple: absolute(a.icon) || undefined },
    ...(theme?.values?.device_app === "yes" ? { manifest: "/manifest.webmanifest", appleWebApp: { capable: true, title: site.name || name, statusBarStyle: "default" } } : {}),
    robots: site.allow_indexing === false ? "noindex, nofollow" : site.ai_meta === "noai" ? "index, follow, noai, noimageai" : undefined,
    verification: {
      google: verify.google || undefined, yandex: verify.yandex || undefined,
      other: { ...(verify.bing ? { "msvalidate.01": verify.bing } : {}), ...(verify.pinterest ? { "p:domain_verify": verify.pinterest } : {}) },
    },
    openGraph: { siteName: site.name || name, type: "website", ...(og ? { images: [og] } : {}) },
    twitter: { card: og ? "summary_large_image" : "summary", ...(site.twitter ? { site: site.twitter } : {}) },
  };
}

async function getSandboxRaw() {
  try {
    const base = process.env.API_URL_INTERNAL || "http://localhost:8000";
    const res = await cachedFetch(`${base}/api/sandbox/status/`);
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

async function getContentRaw() {
  try {
    const base = process.env.API_URL_INTERNAL || "http://localhost:8000";
    const res = await cachedFetch(`${base}/api/content/`);
    return res.ok ? await res.json() : {};
  } catch {
    return {};
  }
}

async function getLanguagesRaw() {
  try {
    const base = process.env.API_URL_INTERNAL || "http://localhost:8000";
    const res = await cachedFetch(`${base}/api/languages/`);
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

export default async function RootLayout({ children }) {
  const [theme, langs, branding, security, content, modules, seo, sandbox, menu, backgrounds, site, energyBadge] = await Promise.all([getTheme(), getLanguages(), getBranding(), getSecurity(), getContent(), getModules(), getSeo(), getSandbox(), getMenu(), getBackgrounds(), getSite(), getEnergyBadge()]);
  const jsonld = (seo?.jsonld || []).map((o) => ({ ...o, logo: o.logo ? absoluteUrl(o.logo) : undefined }));
  const def = langs?.languages?.find((l) => l.code === langs.default);
  return (
    <html lang={def?.code || "nl"} data-tbar={theme?.values?.topbar || "hide"} data-tbp={theme?.values?.topbar_pos || "top"} data-tbw={theme?.values?.topbar_width || "content"} data-tbal={theme?.values?.topbar_align || "between"} data-tbi1={theme?.values?.topbar_icon_1 || "truck"} data-tbi2={theme?.values?.topbar_icon_2 || "calendar"} data-tbi3={theme?.values?.topbar_icon_3 || "leaf"} data-tbi4={theme?.values?.topbar_icon_4 || "return"} data-tbi5={theme?.values?.topbar_icon_5 || "star"} data-tbn={theme?.values?.topbar_items || "3"} data-tbt={theme?.values?.topbar_tools || "no"} data-fxc={theme?.values?.fx_cursor || "off"} data-fxm={theme?.values?.fx_magnetic || "no"} data-fxt={theme?.values?.fx_tilt || "no"} data-fxg={theme?.values?.fx_glow || "no"} data-fxr={theme?.values?.fx_ripple || "no"} data-fxp={theme?.values?.fx_parallax || "no"} data-fxcfg={JSON.stringify(Object.fromEntries(Object.entries(theme?.values || {}).filter(([k]) => k.startsWith("fx_") && (typeof theme.values[k] === "number" || k === "fx_cursor_color" || k === "fx_cursor_native"))))} dir={def?.rtl ? "rtl" : "ltr"} data-mcase={theme?.values?.menu_case || "normal"} data-tabs={theme?.values?.tab_style || "pills"} data-popup={theme?.values?.system_popup || "clean"} data-hl={theme?.values?.header_layout || "classic"} data-hstyle={theme?.values?.header_style || "solid"} data-hsticky={theme?.values?.header_sticky || "yes"} data-hside={theme?.values?.header_side || "off"} data-hsideanchor={theme?.values?.header_side_anchor || "browser"} data-hsidediv={theme?.values?.header_side_div || "no"} data-mnum={theme?.values?.menu_numbers || "no"} data-hsidev={theme?.values?.header_side_v || "top"} data-hsideunit={theme?.values?.header_side_unit || "pct"} data-hsideat={(theme?.values?.header_side_unit || "pct") === "px" ? (theme?.values?.header_side_px ?? 300) : (theme?.values?.header_side_pct ?? 15)} data-hstickyunit={theme?.values?.header_sticky_unit || "pct"} data-hstickyat={(theme?.values?.header_sticky_unit || "pct") === "px" ? (theme?.values?.header_sticky_px ?? 200) : (theme?.values?.header_sticky_pct ?? 25)} data-hwidth={theme?.values?.header_width || "content"} data-fwidth={theme?.values?.footer_width || "content"} data-menu={theme?.values?.menu_style || "text"} data-modesw={theme?.values?.mode_switch === "hide" ? "hide" : "show"} data-fl={theme?.values?.footer_layout || "brand"} data-ft={theme?.values?.footer_tone || "card"} data-fbrand={theme?.values?.footer_brand || "logo"} data-fsocial={theme?.values?.footer_social || "show"} data-fmeta={theme?.values?.footer_meta || "show"} data-fsize={theme?.values?.footer_size || "normal"} data-blocks={theme?.values?.block_style || "card"} data-box={theme?.values?.layout_box || "full"} data-pgfx={theme?.values?.page_bg_to || theme?.values?.page_bg_image ? "1" : "0"} data-boxfx={theme?.values?.box_bg || theme?.values?.box_bg_to || theme?.values?.box_bg_image ? "1" : "0"} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript(theme?.values?.default_mode, theme?.values?.mode_switch === "hide", theme?.values?.font_tool !== "no") }} />
        {theme?.fonts_url && <link rel="stylesheet" href={theme.fonts_url} />}
        {theme?.css && <style id="theme-live" dangerouslySetInnerHTML={{ __html: theme.css }} />}
      </head>
      <body>
        <StickyHeader />
        <SiteCurrency currency={site?.currency} />
        <ModulesProvider value={modules}>
        <UiProvider value={theme?.values}>
        <SessionProvider editClosed={(site?.license_phase?.phase || 0) >= 2}>
        <RefreshConfig seconds={site?.refresh_seconds} signals={site?.signal_seconds} />
        <PrefsSync />
        <SearchMemory />
        <SlugSync />
        <ChatProvider>
        <MenuProvider value={menu}>
        <LangRoot languages={langs?.languages || []} defaultLanguage={langs?.default || "nl"}>
          <BrandingProvider value={branding} logoSet={theme?.values?.brand_logo} siteName={site?.site_name}>
            <ContentProvider initial={content} defaultLang={langs?.default || "nl"} languages={(langs?.languages || []).map((l) => l.code)}>
              <DirectHostProvider>
              <PageBackdrop map={backgrounds} />
              <PageTransition>{children}</PageTransition>
              <SiteCredit show={site?.show_credit !== false} url={site?.easy2edit?.site_url} badge={energyBadge} />
              <EditBanner />
              <PageSettingsButton />
              <EditTools />
              <UndoButton />
              </DirectHostProvider>
            </ContentProvider>
            <Gates cfg={security} />
            <SiteGate />
            <ClosedGate closed={security?.basic?.closed_site} />
            <MaintenanceGate site={site} />
            <MouseEffects />
            <LicenseNotice site={site} />
            <LicensePrompt site={site} />
            <DonateThanks />
            <NavProgress />
            <StatBeacon />
            <EnergyBeacon />
            <ThemeFallback has={!!theme?.css} stamp={Date.now()} />
            <PageLoader />
            <LazyImages />
            <ScrollFx />
            <DevicePreview />
            <PaymentRequired />
        <SandboxBadge status={sandbox} />
        {/* one script per object: tools that read the block expect an object with "@context", not an array */}
        {jsonld.map((o, i) => <script key={i} type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(o).replace(/</g, "\\u003c") }} />)}
          </BrandingProvider>
        <ChatWidget />
        <DialogHost />
        <VersionNotice current={getBuildId()} />
        <DomTranslate />
        <AdminBar />
        <SpeedTestHost />
        <DemoNotice />
        <AiCreditAsk />
        <DeviceGate devices={{ mobile: theme?.values?.device_mobile !== "no", tablet: theme?.values?.device_tablet !== "no", desktop: theme?.values?.device_desktop !== "no", app: theme?.values?.device_app === "yes" }} />
        </LangRoot>
        </MenuProvider>
        </ChatProvider>
        </SessionProvider>
        </UiProvider>
        </ModulesProvider>
      </body>
    </html>
  );
}

const getTheme = cache(getThemeRaw);  // one answer per page view: the same call in generateMetadata and in the layout is made once
const getBranding = cache(getBrandingRaw);  // one answer per page view: the same call in generateMetadata and in the layout is made once
const getSandbox = cache(getSandboxRaw);  // one answer per page view: the same call in generateMetadata and in the layout is made once
const getContent = cache(getContentRaw);  // one answer per page view: the same call in generateMetadata and in the layout is made once
const getLanguages = cache(getLanguagesRaw);  // one answer per page view: the same call in generateMetadata and in the layout is made once
