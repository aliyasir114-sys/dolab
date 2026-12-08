"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { startTransition } from "react";
import { useApp } from "../../components/app-context.tsx";
import { Shell } from "../../components/shell.tsx";
import { StatusPage } from "../../components/status-page.tsx";

/**
 * 500 for a page that failed, in the visitor's language. The error itself is not shown (in
 * production Next.js passes only a digest anyway); the server log has it.
 */
export default function ErrorPage({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const { t, locale } = useApp();
  const router = useRouter();

  function retry() {
    // A server error needs the page rendered again on the server, not only on the client.
    startTransition(() => {
      router.refresh();
      reset();
    });
  }

  return (
    <Shell>
      <StatusPage code={t.errors.serverCode} title={t.errors.serverTitle} body={t.errors.serverBody}>
        <button className="btn btn-primary" type="button" onClick={retry}>{t.errors.retry}</button>
        <Link className="btn btn-secondary" href={`/${locale}/wardrobe`}>{t.errors.home}</Link>
      </StatusPage>
    </Shell>
  );
}
