"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { api } from "../api";

export default function AuthForm({register}: {register: boolean}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = new FormData(event.currentTarget);
    try {
      await api(register ? "/auth/register" : "/auth/login", "POST",
                { email: data.get("email"), password: data.get("password") });
      router.replace("/atelier");
    } catch (problem) {
      setError((problem as Error).message);
      setBusy(false);
    }
  }

  return <main className="auth"><Link href="/" className="wordmark">STYLE<span>OS</span></Link>
    <div className="auth-card">
      <p className="eyebrow">LOCAL ATELIER</p>
      <h1>{register ? "Make it yours." : "Welcome back."}</h1>
      <form onSubmit={submit} className="stack">
        <label>Email<input name="email" type="email" autoComplete="email" required maxLength={254}/></label>
        <label>Password<input name="password" type="password" autoComplete={register ? "new-password" : "current-password"}
          minLength={10} maxLength={128} required /></label>
        {error && <p role="alert" className="error">{error}</p>}
        <button disabled={busy} className="button primary">{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>
      </form>
      <p>{register ? "Already have an account? " : "New to STYLEOS? "}<Link href={register ? "/login" : "/register"}>{register ? "Sign in" : "Create an account"}</Link></p>
    </div>
  </main>;
}
