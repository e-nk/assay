"use client";

import Link from "next/link";
import { useActionState, useState } from "react";

import { Button, buttonClasses } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";

import { createRole, type CreateRoleState } from "./actions";

const steps = [
  "The agent drafts 3 to 7 weighted criteria.",
  "You approve the rubric or ask for changes.",
  "Screening starts once it is approved.",
];

/** Frames 02b (form) and 02c (drafting rubric). */
export function NewRoleForm() {
  const [state, formAction, pending] = useActionState<CreateRoleState, FormData>(createRole, {});
  // Controlled, so a failed submit keeps what the reviewer typed.
  const [title, setTitle] = useState("");
  const [spec, setSpec] = useState("");

  // A field's error clears once the reviewer edits it, and comes back with the next result.
  const [edited, setEdited] = useState<Record<string, boolean>>({});
  const [lastState, setLastState] = useState(state);
  if (state !== lastState) {
    setLastState(state);
    setEdited({});
  }
  const fieldError = (name: string) => (pending || edited[name] ? undefined : state.fieldErrors?.[name]);

  return (
    <div className="flex flex-col gap-16 py-2 lg:flex-row">
      <form action={formAction} className="flex w-full max-w-candidate flex-col gap-6" aria-busy={pending}>
        <Field
          label="Title"
          name="title"
          required
          minLength={3}
          maxLength={200}
          value={title}
          onChange={(e) => {
            setTitle(e.target.value);
            setEdited((prev) => ({ ...prev, title: true }));
          }}
          disabled={pending}
          error={fieldError("title")}
        />
        <Field
          label="Job description"
          name="spec"
          multiline
          required
          minLength={50}
          maxLength={10000}
          value={spec}
          onChange={(e) => {
            setSpec(e.target.value);
            setEdited((prev) => ({ ...prev, spec: true }));
          }}
          disabled={pending}
          error={fieldError("spec")}
        />
        {state.message && !pending ? (
          <p role="alert" className="type-ui-small text-decline">
            {state.message}
          </p>
        ) : null}
        <div className="flex items-center gap-4">
          <Button type="submit" pending={pending} pendingLabel="Drafting rubric…">
            Draft rubric
          </Button>
          {pending ? (
            <p className="type-ui-small text-ink-muted">This takes about 30 seconds. Keep this tab open.</p>
          ) : (
            <Link href="/roles" className={buttonClasses("ghost")}>
              Cancel
            </Link>
          )}
        </div>
      </form>

      <aside className="flex w-full flex-col gap-3 lg:w-side lg:shrink-0">
        <div className="flex flex-col gap-2.5 rounded-lg bg-band-lavender p-5">
          <h2 className="type-ui-label text-ink-muted">What happens next</h2>
          <ul className="flex flex-col gap-2.5">
            {steps.map((step) => (
              <li key={step} className="flex gap-2 type-ui-small">
                <span aria-hidden className="text-ink-faint">
                  –
                </span>
                <span className="flex-1 text-ink">{step}</span>
              </li>
            ))}
          </ul>
        </div>
        {pending ? (
          <p role="status" className="flex items-center gap-2.5 pt-2 type-ui-body-medium text-accent">
            <span aria-hidden className="size-2.5 rounded-full bg-accent" />
            Drafting rubric v1
          </p>
        ) : null}
      </aside>
    </div>
  );
}
