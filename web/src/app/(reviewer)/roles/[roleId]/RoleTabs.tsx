import { SectionTabs } from "@/components/ui/SectionTabs";

/** Rubric, Candidates and Example CV tabs under the role title (frames 03, 03c, 04). */
export function RoleTabs({ roleId }: { roleId: string }) {
  const base = `/roles/${roleId}`;
  return (
    <SectionTabs
      label="Role sections"
      tabs={[
        { href: base, label: "Rubric" },
        { href: `${base}/candidates`, label: "Candidates", match: "prefix" },
        { href: `${base}/example-cv`, label: "Example CV" },
      ]}
    />
  );
}
