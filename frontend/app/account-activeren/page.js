// Copyright & Ownership Notice
// easy2Edit is the exclusive legal property of RST Coaching & Consultancy B.V. (RSTCC),
// owned by Ronald Stolk. All rights reserved. Any unauthorized use, copying, modification,
// reproduction, distribution, or commercial exploitation of Easy2Edit, including its source code,
// is strictly prohibited without prior written permission from Ronald Stolk or RSTCC.
// website https://rstcc.net

"use client";

// Activate an account that was made for someone (the contact person of an easy2edit order or quote): the link in the e-mail
// brings him here, he chooses a password and is logged in on his dashboard (tile 'Mijn easy2edit-order').
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Logo } from "../../components/BrandingContext";
import LanguageSwitcher from "../../components/LanguageSwitcher";
import SuggestPassword from "../../components/SuggestPassword";
import ThemeToggle from "../../components/ThemeToggle";
import { api, errorText, setToken } from "../../lib/api";
import { tx } from "../../lib/t";

export default function ActivateAccount() {
  const router = useRouter();
  const [t, setT] = useState("");
  const [who, setWho] = useState(null);
  const [error, setError] = useState("");
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const tok = new URLSearchParams(window.location.search).get("t") || "";
    setT(tok);
    api("/auth/activate/check/", { method: "POST", body: { t: tok } }).then(setWho).catch((e) => setError(errorText(e)));
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    if (pw !== pw2) { setError(tx("De wachtwoorden zijn niet gelijk.")); return; }
    setBusy(true); setError("");
    try {
      const r = await api("/auth/activate/", { method: "POST", body: { t, password: pw } });
      setToken(r.token);
      router.push("/dashboard/mijn-order");
    } catch (err) { setError(errorText(err)); setBusy(false); }
  };

  return (
    <main className="login-page">
      <div className="login-theme"><LanguageSwitcher flags /><ThemeToggle /></div>
      <form className="card login-card" onSubmit={submit}>
        <Logo />
        <h1>{tx("Account activeren")}</h1>
        {who ? (
          <>
            <p className="muted" style={{ margin: 0 }}>{tx("Welkom {0}. Kies een wachtwoord voor je account {1}; daarna ben je meteen ingelogd.", who.first_name || "", who.email)}</p>
            <label>{tx("Nieuw wachtwoord")}
              <input type={show ? "text" : "password"} value={pw} onChange={(e) => setPw(e.target.value)} required autoFocus autoComplete="new-password" />
            </label>
            <label>{tx("Herhaal het wachtwoord")}
              <input type={show ? "text" : "password"} value={pw2} onChange={(e) => setPw2(e.target.value)} required autoComplete="new-password" />
            </label>
            <SuggestPassword onPick={(p) => { setPw(p); setPw2(p); setShow(true); }} />
            <label className="check sec-toggle"><span className="switch"><input type="checkbox" checked={show} onChange={(e) => setShow(e.target.checked)} /><span /></span><span>{tx("Toon wachtwoord")}</span></label>
            {error && <div className="alert">{error}</div>}
            <button className="btn primary" disabled={busy || !pw || !pw2}>{busy ? tx("Bezig…") : tx("Activeren en inloggen")}</button>
          </>
        ) : error ? (
          <>
            <div className="alert">{error}</div>
            <Link className="btn primary" href="/login">{tx("Naar inloggen")}</Link>
          </>
        ) : <p className="muted">{tx("Bezig…")}</p>}
      </form>
    </main>
  );
}
