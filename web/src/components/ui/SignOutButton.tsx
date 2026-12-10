"use client";

import { useFormStatus } from "react-dom";

import { Spinner } from "@/components/ui/Button";

/** Sign out in the top nav, with a pending state while the session is cleared. */
export function SignOutButton() {
  const { pending } = useFormStatus();
  return (
    <button
      type="submit"
      disabled={pending}
      aria-busy={pending || undefined}
      className="inline-flex items-center gap-2 text-ink-muted hover:text-ink disabled:cursor-progress"
    >
      {pending ? <Spinner className="size-3" /> : null}
      {pending ? "Signing out…" : "Sign out"}
    </button>
  );
}
