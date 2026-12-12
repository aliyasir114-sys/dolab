import { notFound } from "next/navigation";

// Any address under a language that no page answers, e.g. /ar/no-such-page: the 404 of that
// language (../not-found.tsx), rather than the bilingual one for addresses with no language.
export const dynamicParams = true;

export default function Missing(): never {
  notFound();
}
