import { notFound } from "next/navigation";

// A page that fails on purpose, so the e2e tests can see the 500 page (e2e/error-pages.test.ts).
// It exists only when the test server sets DOLAB_E2E_ERROR_PAGE=1; everywhere else it is a 404.
export const dynamic = "force-dynamic";

export default function DeliberateError(): never {
  if (process.env.DOLAB_E2E_ERROR_PAGE !== "1") notFound();
  throw new Error("e2e: a deliberate server error, never shown to the visitor");
}
