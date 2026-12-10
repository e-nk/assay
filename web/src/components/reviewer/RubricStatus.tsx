import type { components } from "@/lib/api/schema";

type RoleStatus = components["schemas"]["RoleStatus"];

const statuses: Record<RoleStatus, { label: string; className: string }> = {
  drafting_rubric: { label: "Drafting…", className: "text-ink-faint" },
  awaiting_review: { label: "Awaiting review", className: "text-accent" },
  rubric_approved: { label: "Approved", className: "text-ink" },
  rubric_failed: { label: "Drafting failed", className: "text-decline" },
};

/** The rubric label for a role, such as "Approved · v3" (integration guide, screen 02). */
export function RubricStatus({ status, version }: { status: RoleStatus; version: number | null }) {
  const s = statuses[status];
  return (
    <span className={`type-ui-body-medium ${s.className}`}>
      {s.label}
      {version !== null ? ` · v${version}` : null}
    </span>
  );
}
