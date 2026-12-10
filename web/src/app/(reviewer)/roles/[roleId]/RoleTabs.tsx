"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** Rubric and Candidates tabs under the role title (frame 03). */
export function RoleTabs({ roleId }: { roleId: string }) {
  const pathname = usePathname();
  const base = `/roles/${roleId}`;
  const tabs = [
    { href: base, label: "Rubric", active: pathname === base },
    { href: `${base}/candidates`, label: "Candidates", active: pathname.startsWith(`${base}/candidates`) },
  ];

  return (
    <nav aria-label="Role sections" className="flex gap-8 pt-5">
      {tabs.map((tab) => (
        <Link
          key={tab.href}
          href={tab.href}
          aria-current={tab.active ? "page" : undefined}
          className={`flex flex-col gap-3 type-ui-body-medium ${tab.active ? "text-ink" : "text-ink-muted hover:text-ink"}`}
        >
          {tab.label}
          <span aria-hidden className={`h-0.5 w-full ${tab.active ? "bg-ink" : "bg-transparent"}`} />
        </Link>
      ))}
    </nav>
  );
}
