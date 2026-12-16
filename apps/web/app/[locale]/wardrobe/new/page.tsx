"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { useApp } from "../../../../components/app-context.tsx";
import { Shell } from "../../../../components/shell.tsx";
import { Field, FileField, FormError, SelectField, generalError, showErrors } from "../../../../components/ui.tsx";
import { TypePicker } from "../../../../components/type-picker.tsx";
import { useRequireSession } from "../../../../components/use-require-session.ts";
import { ApiError } from "../../../../lib/api/errors.ts";
import { createItem } from "../../../../lib/api/items.ts";
import { MAX_PHOTOS_PER_ITEM, PHOTO_TYPES, analyzePhoto } from "../../../../lib/api/photos.ts";
import { CREATABLE_STATUSES, type PhotoAnalysis } from "../../../../lib/api/types.ts";
import { colourFields, colourName, colourToFill, confidenceLevel } from "../../../../lib/colour-suggestion.ts";
import { fill, plural, type Messages } from "../../../../lib/i18n/messages.ts";
import { textDir } from "../../../../lib/i18n/direction.ts";
import { checkPhotos, validateItem, type ItemFieldError, type ItemForm, type PhotoProblem } from "../../../../lib/validation/item.ts";

const EMPTY: ItemForm = { name: "", category: "", primaryColor: "", status: "available", purchaseDate: "", price: "", currency: "" };

function today(): string {
  return new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in the visitor's time zone
}

function fieldMessage(t: Messages, error: ItemFieldError): string {
  switch (error.code) {
    case "required":
      return t.common.required;
    case "tooLong":
      return fill(t.item.tooLong, { max: error.max });
    default:
      return t.item[error.code];
  }
}

function photoMessage(t: Messages, problem: PhotoProblem): string {
  return problem.code === "tooManyPhotos" ? t.item.tooManyPhotos : fill(t.item[problem.code], { name: problem.name });
}

export default function NewItemPage() {
  const { t, locale, api, photos } = useApp();
  const router = useRouter();
  const ready = useRequireSession();
  const form = useRef<HTMLFormElement>(null);
  const [values, setValues] = useState<ItemForm>(EMPTY);
  const [files, setFiles] = useState<File[]>([]);
  const [errors, setErrors] = useState<Partial<Record<keyof ItemForm | "photos", string>>>({});
  const [formError, setFormError] = useState("");
  const [savedWithProblems, setSavedWithProblems] = useState("");
  const [busy, setBusy] = useState(false);
  // A ref, not only state: two quick presses must not create the item twice.
  const sending = useRef(false);
  // The colour reading of the first photo (phase 2): a suggestion the user keeps or corrects.
  const [analysis, setAnalysis] = useState<PhotoAnalysis | null>(null);
  const [reading, setReading] = useState<"idle" | "reading" | "failed">("idle");
  const readCount = useRef(0); // only the newest reading counts when photos change quickly
  const filledColour = useRef(""); // the colour the reading put in the field, which a newer reading may replace

  async function readPhoto(file: File | undefined) {
    const mine = ++readCount.current;
    setAnalysis(null);
    if (!file || checkPhotos([file]).length) {
      setReading("idle");
      return;
    }
    setReading("reading");
    try {
      const result = await analyzePhoto(api, file, file.name);
      if (mine !== readCount.current) return;
      setAnalysis(result);
      setReading("idle");
      const colour = colourToFill(result, locale);
      if (!colour) return;
      setValues((v) => {
        // Never over what the user typed: only an empty field, or one this reading filled before.
        if (v.primaryColor.trim() !== "" && v.primaryColor !== filledColour.current) return v;
        filledColour.current = colour;
        return { ...v, primaryColor: colour };
      });
    } catch (error) {
      if (mine !== readCount.current) return;
      if (error instanceof ApiError && error.status === 401) router.replace(`/${locale}/sign-in`);
      else setReading("failed");
    }
  }

  function chooseColour(colour: string) {
    setValues((v) => ({ ...v, primaryColor: colour }));
    setErrors((e) => ({ ...e, primaryColor: undefined }));
  }

  // Editing a field clears its error at once (Gemini's review of part 1).
  const set = (key: keyof ItemForm) => (event: { target: { value: string } }) => {
    setValues((v) => ({ ...v, [key]: event.target.value }));
    setErrors((e) => ({ ...e, [key]: undefined }));
  };

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (sending.current) return; // already sending
    setFormError("");
    const { errors: itemErrors, input } = validateItem(values, today());
    const photoProblems = checkPhotos(files);
    const found: typeof errors = {};
    for (const e of itemErrors) found[e.field] ??= fieldMessage(t, e);
    if (photoProblems.length) found.photos = photoProblems.map((p) => photoMessage(t, p)).join(" ");
    showErrors(form.current, () => setErrors(found));
    if (!input || photoProblems.length) return;

    sending.current = true;
    setBusy(true);
    try {
      const item = await createItem(api, { ...input, ...colourFields(input.primary_color ?? null, analysis, locale) });
      let failed = 0;
      for (const file of files) {
        try {
          await photos.upload(item.id, file, file.name);
        } catch {
          failed += 1;
        }
      }
      if (failed === 0) {
        router.push(`/${locale}/wardrobe`);
        return;
      }
      setSavedWithProblems(fill(t.item.photosFailed, { count: failed }));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) router.replace(`/${locale}/sign-in`);
      else setFormError(generalError(t, error));
    }
    sending.current = false;
    setBusy(false);
  }

  if (!ready) {
    return (
      <Shell signedIn>
        <p className="muted">{t.common.loading}</p>
      </Shell>
    );
  }

  return (
    <Shell signedIn>
      <div className="wide-form">
        <h1 className="page-title">{t.item.addTitle}</h1>
        <FormError message={formError} />
        <p className="form-status" role="status">{savedWithProblems}</p>
        {savedWithProblems ? (
          <Link className="btn btn-primary" href={`/${locale}/wardrobe`}>
            {t.wardrobe.title}
          </Link>
        ) : (
          <form ref={form} className="form-stack" method="post" onSubmit={submit} noValidate>
            <div className="form-grid">
              <Field id="name" label={t.item.name} placeholder={t.item.namePlaceholder} maxLength={120}
                dir={textDir(values.name)} value={values.name} onChange={set("name")} error={errors.name} required />
              {/* The type field and its quick list share one cell, so the other fields keep their rows. */}
              <div className="type-field">
                <Field id="category" label={t.item.category} placeholder={t.item.categoryPlaceholder} maxLength={60}
                  dir={textDir(values.category)} value={values.category} onChange={set("category")} error={errors.category} required />
                <TypePicker value={values.category} onPick={(name) => set("category")({ target: { value: name } })} />
              </div>
              <Field id="primaryColor" label={t.item.color} optional={t.item.optional} placeholder={t.item.colorPlaceholder}
                maxLength={40} dir={textDir(values.primaryColor)} value={values.primaryColor} onChange={set("primaryColor")} error={errors.primaryColor} />
              <SelectField id="status" label={t.item.status} value={values.status} onChange={set("status")} error={errors.status}>
                {CREATABLE_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {t.status[s]}
                  </option>
                ))}
              </SelectField>
              <Field id="purchaseDate" label={t.item.purchaseDate} optional={t.item.optional} type="date" max={today()}
                value={values.purchaseDate} onChange={set("purchaseDate")} error={errors.purchaseDate} />
              <div className="field-pair">
                <Field id="price" label={t.item.price} optional={t.item.optional} inputMode="decimal" dir="ltr"
                  value={values.price} onChange={set("price")} error={errors.price} />
                <Field id="currency" label={t.item.currency} optional={t.item.optional} placeholder={t.item.currencyPlaceholder}
                  maxLength={3} autoCapitalize="characters" value={values.currency} onChange={set("currency")}
                  error={errors.currency} />
              </div>
            </div>
            <FileField id="photos" label={t.item.photos} optional={t.item.optional} hint={t.item.photosHint}
              buttonLabel={t.item.choosePhotos}
              summary={files.length
                ? fill(t.item.photosChosen, { count: plural(t.item.photoCount, files.length, locale), names: files.map((f) => f.name).join(locale === "ar" ? "، " : ", ") })
                : t.item.noPhotosChosen}
              accept={PHOTO_TYPES.join(",")} multiple error={errors.photos}
              onChange={(e) => {
                const chosen = Array.from(e.target.files ?? []).slice(0, MAX_PHOTOS_PER_ITEM + 1);
                setFiles(chosen);
                setErrors((x) => ({ ...x, photos: undefined }));
                void readPhoto(chosen[0]);
              }} />
            <p className="form-hint" role="status">
              {reading === "reading" ? t.item.photoReading : reading === "failed" ? t.item.photoReadFailed : ""}
            </p>
            {analysis && analysis.colors.length ? (
              <section className="colour-suggest" aria-labelledby="colour-suggest-title">
                <h2 id="colour-suggest-title" className="form-label">{t.item.suggestedColours}</h2>
                <p className="form-hint">
                  {confidenceLevel(analysis.color_confidence) === "low"
                    ? t.item.unsureHint
                    : fill(t.item.suggestedHint, { level: t.item.confidence[confidenceLevel(analysis.color_confidence)] })}
                </p>
                <div className="filter-group">
                  {analysis.colors.map((c) => {
                    const name = colourName(c, locale);
                    return (
                      <button key={c.key} type="button" className="filter-btn" aria-pressed={values.primaryColor.trim() === name}
                        aria-label={fill(t.item.useColour, { colour: name })} onClick={() => chooseColour(name)}>
                        {name}
                      </button>
                    );
                  })}
                </div>
                {analysis.quality.length ? (
                  <ul className="form-hint quality-list">
                    {analysis.quality.map((q) => <li key={q}>{t.item.quality[q]}</li>)}
                  </ul>
                ) : null}
              </section>
            ) : null}
            <div className="form-actions">
              <button className="btn btn-primary" type="submit" aria-busy={busy}>
                {busy ? t.item.saving : t.item.save}
              </button>
              <Link className="btn btn-secondary" href={`/${locale}/wardrobe`}>
                {t.item.cancel}
              </Link>
            </div>
          </form>
        )}
      </div>
    </Shell>
  );
}
