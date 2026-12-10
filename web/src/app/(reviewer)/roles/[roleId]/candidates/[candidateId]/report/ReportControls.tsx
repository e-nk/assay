"use client";

import { useActionState, useState } from "react";

import { Button } from "@/components/ui/Button";
import type { components } from "@/lib/api/schema";

import { recordDecision, writeReport, type ReportActionState } from "./actions";

type Ids = { roleId: string; candidateId: string };
type Decision = components["schemas"]["ReviewerDecision"];

/** Frame 06b. POST …/reports runs the model inside the request, so the button stays disabled until it returns. */
export function WriteReportButton({ ids, disabled, block }: { ids: Ids; disabled?: boolean; block?: boolean }) {
  const [state, action, pending] = useActionState<ReportActionState>(writeReport.bind(null, ids), {});
  return (
    <form action={action} className={`flex flex-col gap-3 ${block ? "items-stretch" : "items-start"}`}>
      <Button
        type="submit"
        pending={pending}
        pendingLabel="Writing report…"
        disabled={disabled}
        className={block ? "w-full justify-center" : undefined}
      >
        Write report
      </Button>
      {state.message ? (
        <p role="alert" className="type-ui-small text-decline">
          {state.message}
        </p>
      ) : null}
    </form>
  );
}

const decisions: { value: Decision; label: string; mark: string; text: string }[] = [
  { value: "advance", label: "Advance", mark: "bg-advance", text: "text-advance" },
  { value: "hold", label: "Hold", mark: "bg-hold", text: "text-hold" },
  { value: "reject", label: "Reject", mark: "bg-decline", text: "text-decline" },
];

type Recorded = { decision: Decision; note: string | null; decidedBy: string | null; decidedAt: string | null };

/**
 * Frame 06 decision panel. It stays mounted across the refresh after a 409,
 * so the message survives when the recorded decision replaces the form.
 */
export function DecisionPanel({
  ids,
  reportId,
  recorded,
  decidedAtLabel,
}: {
  ids: Ids;
  reportId: string;
  recorded: Recorded | null;
  /** `decided_at` formatted on the server. */
  decidedAtLabel?: string;
}) {
  const [state, action, pending] = useActionState<ReportActionState, FormData>(
    recordDecision.bind(null, { ...ids, reportId }),
    {},
  );
  // Controlled, so a 422 does not clear what the reviewer chose and wrote.
  const [decision, setDecision] = useState<Decision | "">("");
  const [note, setNote] = useState("");
  const noteError = state.fieldErrors?.note;
  const decisionError = state.fieldErrors?.decision;

  return (
    <section aria-labelledby="decision-heading" className="flex flex-col gap-4 rounded-lg bg-band-lavender p-6">
      <h2 id="decision-heading" className="type-ui-label text-ink-muted">
        Decision
      </h2>
      {state.message ? (
        <p role="alert" className="type-ui-small text-decline">
          {state.message}
        </p>
      ) : null}
      {recorded ? (
        <RecordedDecision recorded={recorded} decidedAtLabel={decidedAtLabel} />
      ) : (
        <form action={action} className="flex flex-col gap-4">
          <fieldset
            className="grid grid-cols-3 gap-2"
            aria-describedby={decisionError ? "decision-error" : undefined}
            aria-invalid={decisionError ? true : undefined}
          >
            <legend className="sr-only">Decision</legend>
            {decisions.map((d) => (
              <label
                key={d.value}
                className="flex cursor-pointer flex-col items-center gap-2 rounded-md border border-line bg-bg px-2 py-3 type-ui-small font-medium text-ink-muted hover:text-ink has-checked:border-ink has-checked:text-ink has-checked:shadow-[inset_0_0_0_0.5px_var(--color-ink)] has-focus-visible:outline-2 has-focus-visible:outline-accent"
              >
                <input
                  type="radio"
                  name="decision"
                  value={d.value}
                  required
                  checked={decision === d.value}
                  onChange={() => setDecision(d.value)}
                  className="peer sr-only"
                />
                <span aria-hidden className={`size-2 shrink-0 opacity-40 peer-checked:opacity-100 ${d.mark}`} />
                {d.label}
              </label>
            ))}
            {decisionError ? (
              <p id="decision-error" className="col-span-3 type-ui-small text-decline">
                {decisionError}
              </p>
            ) : null}
          </fieldset>
          <div className="flex flex-col gap-1.5">
            <label htmlFor="decision-note" className="type-ui-small text-ink-muted">
              Note
            </label>
            <textarea
              id="decision-note"
              name="note"
              required
              minLength={3}
              maxLength={2000}
              value={note}
              placeholder="Why this decision?"
              onChange={(e) => setNote(e.target.value)}
              aria-invalid={noteError ? true : undefined}
              aria-describedby={noteError ? "decision-note-error" : undefined}
              className={`h-20 w-full resize-y rounded-md border bg-bg px-3 py-2.5 type-ui-body text-ink focus-visible:outline-2 focus-visible:-outline-offset-1 focus-visible:outline-accent ${noteError ? "border-decline" : "border-line"}`}
            />
            {noteError ? (
              <p id="decision-note-error" className="type-ui-small text-decline">
                {noteError}
              </p>
            ) : null}
          </div>
          <div>
            <Button
              type="submit"
              pending={pending}
              pendingLabel="Recording…"
              disabled={decision === ""}
              className="w-full justify-center"
            >
              Record decision
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}

function RecordedDecision({ recorded, decidedAtLabel }: { recorded: Recorded; decidedAtLabel?: string }) {
  const d = decisions.find((x) => x.value === recorded.decision) ?? decisions[0];
  return (
    <div className="flex flex-col gap-3">
      <p className={`inline-flex items-center gap-2 type-ui-body-medium ${d.text}`}>
        <span aria-hidden className={`size-2 shrink-0 ${d.mark}`} />
        {d.label}
      </p>
      {recorded.note ? <p className="type-ui-body text-ink">“{recorded.note}”</p> : null}
      <p className="type-ui-small text-ink-muted">
        {["Recorded", recorded.decidedBy ? `by ${recorded.decidedBy}` : null, decidedAtLabel ? `· ${decidedAtLabel}` : null]
          .filter(Boolean)
          .join(" ")}
      </p>
    </div>
  );
}
