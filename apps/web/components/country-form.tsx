"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import { updateAccount } from "../lib/api/account.ts";
import { browserCountry, countryChoices, isCountry } from "../lib/countries.ts";
import { useApp } from "./app-context.tsx";
import { rememberCountry } from "./shell.tsx";
import { FormError, SelectField, generalError } from "./ui.tsx";

/**
 * The person chooses the country they are in before using the market (phase 4e; Ali, 2026-12-15:
 * the market works in each user's own country). Filled in ahead from the browser's time zone or
 * language; nothing is saved until they press the button.
 */
export function CountryForm({ onChosen }: { onChosen: (country: string) => void }) {
  const { t, locale, api } = useApp();
  const choices = useMemo(() => countryChoices(locale), [locale]);
  const [country, setCountry] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setCountry((given) => given || browserCountry());
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!isCountry(country)) {
      setFieldError(t.market.countryPick);
      document.getElementById("country")?.focus();
      return;
    }
    setFieldError("");
    setError("");
    setBusy(true);
    try {
      const user = await updateAccount(api, { country });
      const saved = user.country ?? country;
      rememberCountry(saved);
      onChosen(saved);
    } catch (e) {
      setError(generalError(t, e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card listing-action" onSubmit={save} noValidate aria-labelledby="country-title">
      <h2 id="country-title" className="subsection-title">{t.market.countryTitle}</h2>
      <p className="muted">{t.market.countryIntro}</p>
      <SelectField id="country" label={t.market.country} value={country} error={fieldError}
        onChange={(e) => setCountry(e.target.value)}>
        <option value="">{t.market.countryPick}</option>
        {choices.map((choice) => <option key={choice.code} value={choice.code}>{choice.name}</option>)}
      </SelectField>
      <FormError message={error} />
      <button type="submit" className="btn btn-primary" disabled={busy}>{t.market.countrySave}</button>
    </form>
  );
}
