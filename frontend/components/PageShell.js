// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

import FloatingUser from "./FloatingUser";
import SiteFooter from "./SiteFooter";
import PageContentBlock from "./PageContentBlock";
import PageSpace from "./PageSpace";
import SiteHeader from "./SiteHeader";
import TopBlock from "./TopBlock";
import Topbar from "./Topbar";

// The frame of a public page: header, the page and footer, as the setup of the page says (header or footer off, its own theme limited to this page, space above the header and below the footer, the content block behind all the blocks: tab Design).
export default function PageShell({ setup, children }) {
  return (
    <div className={`site${setup?.theme ? " page-scope" : ""}`}>
      {setup?.fonts_url && <link rel="stylesheet" href={setup.fonts_url} />}
      {setup?.css && <style dangerouslySetInnerHTML={{ __html: setup.css }} />}
      <Topbar />  {/* the top bar is always against the top: the space above the header comes under it */}
      <PageSpace which="header" initial={setup?.header_space} />
      {setup?.header !== false ? <SiteHeader noTopbar /> : <FloatingUser />}
      <TopBlock data={setup?.topblock} />
      <PageContentBlock initial={setup?.content}>{children}</PageContentBlock>
      {setup?.footer !== false && <SiteFooter />}
      <PageSpace which="footer" initial={setup?.footer_space} />
    </div>
  );
}
