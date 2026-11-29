// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

import dynamic from "next/dynamic";
import { useSession } from "./Session";

const TopbarEdit = dynamic(() => import("./TopbarEdit"), { ssr: false });

// The edit panel of the top bar is only loaded in edit mode.
export default function TopbarEditLazy() {
  const { editing } = useSession();
  return editing ? <TopbarEdit /> : null;
}
