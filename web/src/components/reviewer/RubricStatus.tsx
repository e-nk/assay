import type { components } from "@/lib/api/schema";

type RoleStatus = components["schemas"]["RoleStatus"];

const statuses: Record<RoleStatus, { label: string; className: string; mark: string }> = {
  drafting_rubric: { label: "Drafting…", className: "text-ink-faint", mark: "bg-score-empty" },
  awaiting_review: { label: "Awaiting review", className: "text-accent", mark: "bg-accent" },
  rubric_approved: { label: "Approved", className: "text-ink", mark: "bg-advance" },
  rubric_failed: { label: "Drafting failed", className: "text-decline", mark: "bg-decline" },
};

/** The rubric label for a role, such as "Approved · v3" (integration guide, screen 02). */
export function RubricStatus({ status, version }: { status: RoleStatus; version: number | null }) {
  const s = statuses[status];
  return (
    <span className={`inline-flex items-center gap-2 type-ui-small font-medium ${s.className}`}>
      <span aria-hidden className={`size-2 shrink-0 ${s.mark}`} />
      {s.label}
      {version !== null ? ` · v${version}` : null}
    </span>
  );
}
