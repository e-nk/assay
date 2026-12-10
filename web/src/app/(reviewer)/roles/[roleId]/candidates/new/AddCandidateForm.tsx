"use client";

import Link from "next/link";
import { useActionState, useState } from "react";

import { Button, buttonClasses } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";

import { addCandidate, type CandidateFormState } from "../actions";

const notes = [
  "The candidate joins the table as New.",
  "Screen all queued scores every new candidate.",
  "Screening needs an approved rubric.",
];

/** Frame 04b. */
export function AddCandidateForm({ roleId }: { roleId: string }) {
  const [state, formAction, pending] = useActionState<CandidateFormState, FormData>(
    addCandidate.bind(null, roleId),
    {},
  );
  // Controlled, so a failed submit keeps what the reviewer typed.
  const [values, setValues] = useState({ name: "", email: "", cv_text: "" });

  // A field's error clears once the reviewer edits it, and comes back with the next result.
  const [edited, setEdited] = useState<Record<string, boolean>>({});
  const [lastState, setLastState] = useState(state);
  if (state !== lastState) {
    setLastState(state);
    setEdited({});
  }
  const fieldError = (name: string) => (pending || edited[name] ? undefined : state.fieldErrors?.[name]);
  const bind = (name: keyof typeof values) => ({
    name,
    value: values[name],
    disabled: pending,
    error: fieldError(name),
    onChange: (e: { target: { value: string } }) => {
      setValues((prev) => ({ ...prev, [name]: e.target.value }));
      setEdited((prev) => ({ ...prev, [name]: true }));
    },
  });

  return (
    <div className="flex flex-col gap-16 py-2 lg:flex-row">
      <form action={formAction} className="flex w-full max-w-candidate flex-col gap-6" aria-busy={pending}>
        <Field label="Name" required minLength={2} maxLength={200} autoComplete="off" {...bind("name")} />
        <Field label="Email" hint="Optional" type="email" autoComplete="off" {...bind("email")} />
        <Field
          label="CV text"
          multiline
          textareaSize="lg"
          required
          minLength={200}
          maxLength={30000}
          help="At least 200 characters. Remove anything you would not want scored, such as a photo description or date of birth."
          {...bind("cv_text")}
        />
        {state.message && !pending ? (
          <p role="alert" className="type-ui-small text-decline">
            {state.message}
          </p>
        ) : null}
        <div className="flex items-center gap-4">
          <Button type="submit" pending={pending} pendingLabel="Adding…">
            Add candidate
          </Button>
          {pending ? null : (
            <Link href={`/roles/${roleId}/candidates`} className={buttonClasses("ghost")}>
              Cancel
            </Link>
          )}
        </div>
      </form>

      <aside className="w-full lg:w-side lg:shrink-0">
        <div className="flex flex-col gap-2.5 rounded-lg bg-band-lavender p-5">
          <h2 className="type-ui-label text-ink-muted">After adding</h2>
          <ul className="flex flex-col gap-2.5">
            {notes.map((note) => (
              <li key={note} className="flex gap-2 type-ui-small">
                <span aria-hidden className="text-ink-faint">
                  –
                </span>
                <span className="flex-1 text-ink">{note}</span>
              </li>
            ))}
          </ul>
        </div>
      </aside>
    </div>
  );
}
