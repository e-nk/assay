"use client";

import { usePathname } from "next/navigation";

import { SectionTabs } from "@/components/ui/SectionTabs";

/**
 * The subtitle and the Screening | Report tabs (frames 05, 06, 06b).
 * The layout works out both subtitles on the server; the path picks one.
 */
export function CandidateSubtitleAndTabs({
  base,
  screeningSubtitle,
  reportSubtitle,
}: {
  base: string;
  screeningSubtitle?: string;
  reportSubtitle?: string;
}) {
  const pathname = usePathname();
  const subtitle = pathname === `${base}/report` ? reportSubtitle : screeningSubtitle;
  return (
    <>
      {subtitle ? <p className="type-ui-body text-ink-muted">{subtitle}</p> : null}
      <SectionTabs
        label="Candidate sections"
        tabs={[
          { href: base, label: "Screening" },
          { href: `${base}/report`, label: "Report" },
        ]}
      />
    </>
  );
}
