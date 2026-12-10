"use client";

import { createContext, useActionState, useContext, useEffect, useId, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/Button";

import { createInvite, overrideScore, rescreen, type ActionState, type InviteState } from "./actions";

type Ids = { roleId: string; candidateId: string };

// --- Interview invite: button in the band, one-time link in the side column ---

type Slot<S> = { state: S; action: () => void; pending: boolean };
type ActionsContextValue = { invite: Slot<InviteState>; rescreen: Slot<ActionState> };
const ActionsContext = createContext<ActionsContextValue | null>(null);

/**
 * Holds the invite and re-screen results above the page, so they survive the
 * refresh that swaps the score band for the status band (and a 409 stays visible).
 */
export function ScreeningActionsProvider({ ids, children }: { ids: Ids; children: ReactNode }) {
  const [inviteState, inviteAction, invitePending] = useActionState<InviteState>(createInvite.bind(null, ids), {});
  const [rescreenState, rescreenAction, rescreenPending] = useActionState<ActionState>(rescreen.bind(null, ids), {});
  return (
    <ActionsContext
      value={{
        invite: { state: inviteState, action: inviteAction, pending: invitePending },
        rescreen: { state: rescreenState, action: rescreenAction, pending: rescreenPending },
      }}
    >
      {children}
    </ActionsContext>
  );
}

function useActions() {
  const value = useContext(ActionsContext);
  if (!value) throw new Error("ScreeningActionsProvider is missing");
  return value;
}

function useInvite() {
  return useActions().invite;
}

/** With a candidate email the invite is also emailed, so the label says "Send". */
export function InviteButton({ disabled, block, email }: { disabled?: boolean; block?: boolean; email?: string | null }) {
  const { action, pending } = useInvite();
  return (
    <form action={action} className={block ? "w-full" : undefined}>
      <Button
        type="submit"
        disabled={disabled}
        pending={pending}
        pendingLabel={email ? "Sending invite…" : "Creating invite…"}
        className={block ? "w-full justify-center" : undefined}
      >
        {email ? "Send interview invite" : "Create interview invite"}
      </Button>
    </form>
  );
}

/** Frame 05 side panel. The token lives only in this component's state, so it is gone after a reload. */
export function InvitePanel() {
  const { state, pending } = useInvite();
  const [copied, setCopied] = useState(false);
  const [origin, setOrigin] = useState("");
  // The page origin is only known in the browser.
  // eslint-disable-next-line react-hooks/set-state-in-effect -- read once after mount
  useEffect(() => setOrigin(window.location.origin), []);

  if (state.message && !pending) {
    return (
      <p role="alert" className="type-ui-small text-decline">
        {state.message}
      </p>
    );
  }
  if (!state.invite || !origin) return null;

  const link = `${origin}/interview#${state.invite.token}`;
  return (
    <section aria-label="Interview invite" className="flex flex-col gap-2.5 rounded-lg bg-band-lavender p-5">
      <h2 className="type-ui-label text-ink-muted">Interview invite</h2>
      {state.emailedTo ? (
        <p role="status" className="type-ui-small text-ink">
          Sent to <span className="font-medium">{state.emailedTo}</span>. The link is also below, shown once.
        </p>
      ) : state.emailFailed ? (
        <p role="alert" className="type-ui-small text-decline">
          The email didn&apos;t send. Copy this link and send it yourself.
        </p>
      ) : (
        <p className="type-ui-small text-ink">Shown once. Copy it now.</p>
      )}
      <input
        readOnly
        aria-label="Invite link"
        value={link}
        onFocus={(e) => e.currentTarget.select()}
        className="w-full truncate rounded-md bg-bg px-3 py-2.5 type-mono-small text-ink focus-visible:outline-2 focus-visible:outline-accent"
      />
      <div className="flex items-center gap-3">
        <Button
          variant="secondary"
          onClick={async () => {
            await navigator.clipboard.writeText(link);
            setCopied(true);
          }}
        >
          {copied ? "Copied" : "Copy link"}
        </Button>
        <span role="status" className="sr-only">
          {copied ? "Link copied" : ""}
        </span>
      </div>
    </section>
  );
}

// --- Re-screen ---

export function RescreenButton({
  label = "Re-screen",
  disabled,
  block,
  primary,
}: {
  label?: string;
  disabled?: boolean;
  block?: boolean;
  primary?: boolean;
}) {
  const { action, pending } = useActions().rescreen;
  return (
    <form action={action} className={block ? "w-full" : undefined}>
      <Button
        type="submit"
        variant={primary ? "primary" : "secondary"}
        disabled={disabled}
        pending={pending}
        pendingLabel="Queuing…"
        className={block ? "w-full justify-center" : undefined}
      >
        {label}
      </Button>
    </form>
  );
}

/** The API's message from the last re-screen, such as a 409 when one is already queued. */
export function RescreenMessage() {
  const { state, pending } = useActions().rescreen;
  if (!state.message || pending) return null;
  return (
    <p role="alert" className="type-ui-small text-decline">
      {state.message}
    </p>
  );
}

// --- Score override ---

const SCORES = [1, 2, 3, 4, 5] as const;

type OverrideProps = {
  ids: Ids & { screeningId: string; criterionId: string };
  criterionName: string;
  /** The score shown now: the reviewer's if set, otherwise the agent's. */
  current: number | null;
  /** Read-only rows (a screening still running) show no link. */
  disabled?: boolean;
};

/** "Override score" link that opens the editor from frame 05. */
export function OverrideControl({ ids, criterionName, current, disabled }: OverrideProps) {
  const [open, setOpen] = useState(false);
  const [state, action, pending] = useActionState<ActionState, FormData>(overrideScore.bind(null, ids), {});
  const [score, setScore] = useState<number | null>(current);
  const [note, setNote] = useState("");
  const [edited, setEdited] = useState(false);
  const noteId = useId();

  // A successful save closes the editor; a new result shows its errors again.
  const [seen, setSeen] = useState(state);
  if (seen !== state) {
    setSeen(state);
    setEdited(false);
    if (state.done) {
      setOpen(false);
      setNote("");
    }
  }

  if (disabled) return null;
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => {
          setScore(current);
          setOpen(true);
        }}
        className="self-start type-ui-small text-accent hover:underline"
      >
        Edit score
      </button>
    );
  }

  const errors = pending || edited ? {} : (state.fieldErrors ?? {});
  return (
    <form
      action={action}
      aria-busy={pending}
      aria-label={`Edit score for ${criterionName}`}
      className="flex flex-col gap-4 rounded-lg border border-ink bg-bg p-5"
    >
      <fieldset className="flex flex-col gap-4" disabled={pending}>
        <legend className="type-ui-title text-ink">Edit score</legend>
        <div role="radiogroup" aria-label="Score" className="flex gap-2">
          {SCORES.map((n) => (
            <label
              key={n}
              className={`cursor-pointer rounded-md px-3.5 py-2 type-mono-data has-focus-visible:outline-2 has-focus-visible:outline-accent ${
                score === n ? "bg-ink text-bg" : "bg-bg text-ink ring-1 ring-line ring-inset"
              }`}
            >
              <input
                type="radio"
                name="score"
                value={n}
                checked={score === n}
                onChange={() => {
                  setScore(n);
                  setEdited(true);
                }}
                required
                className="sr-only"
              />
              {n}
            </label>
          ))}
        </div>
        {errors.score ? <p className="type-ui-small text-decline">{errors.score}</p> : null}
        <div className="flex flex-col gap-1.5">
          <label htmlFor={noteId} className="type-ui-small text-ink-muted">
            Note (required, 3+ characters)
          </label>
          <textarea
            id={noteId}
            name="note"
            required
            minLength={3}
            maxLength={1000}
            value={note}
            onChange={(e) => {
              setNote(e.target.value);
              setEdited(true);
            }}
            aria-invalid={errors.note ? true : undefined}
            className={`h-18 w-full resize-y rounded-md border px-3 py-2.5 type-ui-body text-ink focus-visible:outline-2 focus-visible:-outline-offset-1 focus-visible:outline-accent ${
              errors.note ? "border-decline" : "border-line"
            }`}
          />
          {errors.note ? <p className="type-ui-small text-decline">{errors.note}</p> : null}
        </div>
      </fieldset>
      {state.message && !pending ? (
        <p role="alert" className="type-ui-small text-decline">
          {state.message}
        </p>
      ) : null}
      <div className="flex gap-3">
        <Button type="submit" pending={pending} pendingLabel="Saving…">
          Save override
        </Button>
        {pending ? null : (
          <Button variant="ghost" onClick={() => setOpen(false)}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
