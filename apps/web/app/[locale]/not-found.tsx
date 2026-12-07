"use client";

import Link from "next/link";
import { useApp } from "../../components/app-context.tsx";
import { Shell } from "../../components/shell.tsx";
import { StatusPage } from "../../components/status-page.tsx";

/** 404 under a language (/ar/..., /en/...): in that language, with the site header. */
export default function NotFound() {
  const { t, locale } = useApp();
  return (
    <Shell>
      <StatusPage code={t.errors.notFoundCode} title={t.errors.notFoundTitle} body={t.errors.notFoundBody}>
        <Link className="btn btn-primary" href={`/${locale}/wardrobe`}>{t.errors.home}</Link>
      </StatusPage>
    </Shell>
  );
}
