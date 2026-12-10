"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export type SectionTab = {
  href: string;
  label: string;
  /** "exact" matches only `href`; "prefix" also matches paths under it. */
  match?: "exact" | "prefix";
};

/** Underlined text tabs under a page title (frames 03, 04, 05, 06). The active tab follows the path. */
export function SectionTabs({ label, tabs }: { label: string; tabs: SectionTab[] }) {
  const pathname = usePathname();

  return (
    <nav aria-label={label} className="flex gap-8 pt-5">
      {tabs.map((tab) => {
        const active =
          tab.match === "prefix" ? pathname === tab.href || pathname.startsWith(`${tab.href}/`) : pathname === tab.href;
        return (
          <Link
            key={tab.href}
            href={tab.href}
            aria-current={active ? "page" : undefined}
            className={`flex flex-col gap-3 type-ui-body-medium ${active ? "text-ink" : "text-ink-muted hover:text-ink"}`}
          >
            {tab.label}
            <span aria-hidden className={`h-0.5 w-full ${active ? "bg-ink" : "bg-transparent"}`} />
          </Link>
        );
      })}
    </nav>
  );
}
