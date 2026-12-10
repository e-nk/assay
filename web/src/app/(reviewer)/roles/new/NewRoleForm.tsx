"use client";

import Link from "next/link";
import { useActionState, useState } from "react";

import { Button, buttonClasses } from "@/components/ui/Button";
import { Field } from "@/components/ui/Field";

import { createRole, type CreateRoleState } from "./actions";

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
    <form action={formAction} className="overflow-hidden rounded-lg border border-line" aria-busy={pending}>
      <div className="flex flex-col gap-6 p-6 sm:p-8">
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
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4 border-t border-line bg-surface-muted px-6 py-4 sm:px-8">
        {pending ? (
          <p role="status" className="flex items-center gap-2.5 type-ui-small text-accent">
            <span aria-hidden className="size-2 animate-pulse bg-accent" />
            Drafting rubric… about 30 seconds. Keep this tab open.
          </p>
        ) : (
          <span />
        )}
        <div className="flex items-center gap-3">
          {pending ? null : (
            <Link href="/roles" className={buttonClasses("ghost")}>
              Cancel
            </Link>
          )}
          <Button type="submit" pending={pending} pendingLabel="Drafting…">
            Draft rubric
          </Button>
        </div>
      </div>
    </form>
  );
}
