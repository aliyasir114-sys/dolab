"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useApp } from "./app-context.tsx";

/**
 * The admin panel's sections (design/Admin.dc.html; phase 4f). Product review and reports are the
 * market's own reviewer pages, which an admin may use too.
 */
export function AdminNav() {
  const { t, locale } = useApp();
  const pathname = usePathname() ?? "";
  const links: Array<[string, string]> = [
    [`/${locale}/admin`, t.admin.overview],
    [`/${locale}/admin/users`, t.admin.users],
    [`/${locale}/admin/team`, t.admin.team],
    [`/${locale}/market/review`, t.admin.review],
    [`/${locale}/market/reports`, t.admin.reports],
  ];
  return (
    <nav className="admin-nav" aria-label={t.admin.sections}>
      {links.map(([href, label]) => (
        <Link key={href} href={href} aria-current={pathname === href ? "page" : undefined}>{label}</Link>
      ))}
    </nav>
  );
}
