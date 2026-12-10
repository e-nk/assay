"use client";

import { useActionState, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { Field } from "@/components/ui/Field";
import type { components } from "@/lib/api/schema";

import { approveRubric, reviseRubric, type RubricActionState } from "./actions";

type RoleStatus = components["schemas"]["RoleStatus"];

type Props = {
  roleId: string;
  status: RoleStatus;
  /** Version of the rubric on screen, or null before the first draft. */
  version: number | null;
  /** "six", for "The agent drafted six criteria…". */
  criteriaWord: string;
  children: ReactNode;
};

/**
 * The lavender band above the rubric: review (frame 03), request changes (03b),
 * and the drafting and failed states. Dims the rubric while a new version drafts.
 */
export function RubricWorkspace({ roleId, status, version, criteriaWord, children }: Props) {
  const [approveState, approveAction, approving] = useActionState<RubricActionState>(
    approveRubric.bind(null, roleId),
    {},
  );
  const [reviseState, reviseAction, revising] = useActionState<RubricActionState, FormData>(
    reviseRubric.bind(null, roleId),
    {},
  );
  const [mode, setMode] = useState<"review" | "changes">("review");
  const [feedback, setFeedback] = useState("");
  const [feedbackEdited, setFeedbackEdited] = useState(false);

  // A new version or a successful revise closes the form; a new result shows its errors again.
  const [seen, setSeen] = useState({ version, reviseState });
  if (seen.version !== version || seen.reviseState !== reviseState) {
    setSeen({ version, reviseState });
    setFeedbackEdited(false);
    if (reviseState.done || seen.version !== version) {
      setMode("review");
      setFeedback("");
    }
  }

  const drafting = status === "drafting_rubric" || revising;
  const nextVersion = (version ?? 0) + 1;

  let band: ReactNode = null;
  if (status === "drafting_rubric" && !revising) {
    band = (
      <div className="flex flex-col gap-1">
        <p className="type-ui-title text-ink">The agent is drafting rubric v{nextVersion}</p>
        <p className="type-ui-body text-ink-muted">This takes about 30 seconds. The page updates when it is ready.</p>
      </div>
    );
  } else if (status === "rubric_failed") {
    band = (
      <div className="flex flex-col gap-1">
        <p className="type-ui-title text-decline">The agent could not draft a rubric</p>
        <p className="type-ui-body text-ink-muted">
          {reviseState.message ?? "This role has no rubric to review. Create the role again to retry."}
        </p>
      </div>
    );
  } else if (status === "awaiting_review" && (mode === "changes" || revising)) {
    const feedbackError = revising || feedbackEdited ? undefined : reviseState.fieldErrors?.feedback;
    band = (
      <div className="flex flex-col gap-4">
        <h2 className="type-ui-title text-ink">Request changes to rubric v{version}</h2>
        <p className="type-ui-body text-ink-muted">
          Say what to change. The agent drafts v{nextVersion} from your note and the job description.
        </p>
        <form action={reviseAction} className="flex w-full max-w-main flex-col gap-4" aria-busy={revising}>
          <Field
            label="What should change?"
            name="feedback"
            multiline
            textareaSize="sm"
            required
            minLength={5}
            maxLength={2000}
            value={feedback}
            onChange={(e) => {
              setFeedback(e.target.value);
              setFeedbackEdited(true);
            }}
            disabled={revising}
            error={feedbackError}
            autoFocus
          />
          {reviseState.message && !revising ? (
            <p role="alert" className="type-ui-small text-decline">
              {reviseState.message}
            </p>
          ) : null}
          <div className="flex items-center gap-3">
            <Button type="submit" pending={revising} pendingLabel="Redrafting…">
              Send and redraft
            </Button>
            {revising ? (
              <p className="type-ui-small text-ink-muted">This takes about 30 seconds. Keep this tab open.</p>
            ) : (
              <Button variant="ghost" onClick={() => setMode("review")}>
                Cancel
              </Button>
            )}
          </div>
        </form>
      </div>
    );
  } else if (status === "awaiting_review") {
    band = (
      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div className="flex flex-col gap-1">
            <h2 className="type-ui-title text-ink">Rubric v{version} is waiting for your review</h2>
            <p className="type-ui-body text-ink-muted">
              The agent drafted {criteriaWord} criteria from the job description. Screening starts once you approve.
            </p>
          </div>
          <div className="flex gap-3">
            <Button variant="secondary" disabled={approving} onClick={() => setMode("changes")}>
              Request changes
            </Button>
            <form action={approveAction}>
              <Button type="submit" pending={approving} pendingLabel="Approving…">
                Approve rubric
              </Button>
            </form>
          </div>
        </div>
        {approveState.message && !approving ? (
          <p role="alert" className="type-ui-small text-decline">
            {approveState.message}
          </p>
        ) : null}
      </div>
    );
  }

  // A 409 refreshes the page into the role's real state, which may have no band.
  // Keep the API's message visible so the reviewer knows why nothing changed.
  const staleMessage = band || approving || revising ? undefined : (approveState.message ?? reviseState.message);
  if (staleMessage) {
    band = (
      <p role="alert" className="type-ui-body text-ink">
        {staleMessage}
      </p>
    );
  }

  const bandPadding =mode === "changes" || revising ? "py-7" : "py-6";

  return (
    <>
      {band ? (
        <section aria-label="Rubric review" className={`bg-band-lavender ${bandPadding}`}>
          <Container>{band}</Container>
        </section>
      ) : null}
      <div aria-busy={drafting} className={drafting ? "pointer-events-none opacity-45" : undefined}>
        {children}
      </div>
    </>
  );
}
