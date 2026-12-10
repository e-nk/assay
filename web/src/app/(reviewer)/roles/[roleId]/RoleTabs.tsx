import { SectionTabs } from "@/components/ui/SectionTabs";

/** Rubric and Candidates tabs under the role title (frame 03). */
export function RoleTabs({ roleId }: { roleId: string }) {
  const base = `/roles/${roleId}`;
  return (
    <SectionTabs
      label="Role sections"
      tabs={[
        { href: base, label: "Rubric" },
        { href: `${base}/candidates`, label: "Candidates", match: "prefix" },
      ]}
    />
  );
}
