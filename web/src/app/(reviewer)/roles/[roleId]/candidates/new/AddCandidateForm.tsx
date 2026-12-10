"use client";

import Link from "next/link";
import { useActionState, useState } from "react";

import { Button, buttonClasses } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";

import { addCandidate, type CandidateFormState } from "../actions";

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
    <form action={formAction} className="overflow-hidden rounded-lg border border-line" aria-busy={pending}>
      <div className="flex flex-col gap-6 p-6 sm:p-8">
        <div className="grid gap-6 sm:grid-cols-2">
          <Field label="Name" required minLength={2} maxLength={200} autoComplete="off" {...bind("name")} />
          <Field label="Email" hint="For the interview invite" type="email" autoComplete="off" {...bind("email")} />
        </div>
        <Field
          label="CV"
          multiline
          textareaSize="lg"
          required
          minLength={200}
          maxLength={30000}
          help="Paste as plain text, at least 200 characters."
          {...bind("cv_text")}
        />
        {state.message && !pending ? (
          <p role="alert" className="type-ui-small text-decline">
            {state.message}
          </p>
        ) : null}
      </div>
      <div className="flex items-center justify-end gap-3 border-t border-line bg-surface-muted px-6 py-4 sm:px-8">
        {pending ? null : (
          <Link href={`/roles/${roleId}/candidates`} className={buttonClasses("ghost")}>
            Cancel
          </Link>
        )}
        <Button type="submit" pending={pending} pendingLabel="Adding…">
          Add candidate
        </Button>
      </div>
    </form>
  );
}
