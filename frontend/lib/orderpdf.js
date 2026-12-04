// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

// The file name of the order PDF of the easy2edit creator: easy2edit-order-<company>-<website address>-<code>.pdf (the parts that are known).
// The same rule as creator.pdf_name on the server.
export function orderPdfName(code, company, url) {
  const slug = (v, n) => String(v || "").replace(/[^A-Za-z0-9.]+/g, "-").replace(/^[-.]+|[-.]+$/g, "").slice(0, n);
  let host = String(url || "").trim().toLowerCase().replace(/^[a-z]+:\/\//, "").split("/")[0];
  if (host.startsWith("www.")) host = host.slice(4);
  const parts = [slug(company, 40), slug(host, 60), slug(code, 20)].filter(Boolean);
  return parts.length ? `easy2edit-order-${parts.join("-")}.pdf` : "easy2edit-order.pdf";
}
