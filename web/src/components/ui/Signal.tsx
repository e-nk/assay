import type { components } from "@/lib/api/schema";

export type SignalKind = components["schemas"]["Recommendation"] | "pending";

const signals: Record<SignalKind, { label: string; text: string; mark: string }> = {
  advance: { label: "Advance", text: "text-advance", mark: "bg-advance" },
  review: { label: "Review", text: "text-hold", mark: "bg-hold" },
  decline: { label: "Decline", text: "text-decline", mark: "bg-decline" },
  pending: { label: "Pending", text: "text-ink-faint", mark: "bg-ink-faint" },
};

/** An 8 px square plus a word (Figma "Signal"). The word means colour is never the only signal. */
export function Signal({ kind, className = "" }: { kind: SignalKind; className?: string }) {
  const s = signals[kind];
  return (
    <span className={`inline-flex items-center gap-2 type-ui-body-medium ${s.text} ${className}`}>
      <span aria-hidden className={`size-2 shrink-0 ${s.mark}`} />
      {s.label}
    </span>
  );
}
