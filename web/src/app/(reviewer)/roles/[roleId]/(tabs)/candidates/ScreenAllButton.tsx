"use client";

import { useActionState } from "react";

import { Button } from "@/components/ui/Button";

import { screenAllQueued, type ScreenAllState } from "../../candidates/actions";

/** Secondary "Screen all queued" button with the API's 409 message under it. */
export function ScreenAllButton({ roleId, disabled }: { roleId: string; disabled: boolean }) {
  const [state, action, pending] = useActionState<ScreenAllState>(screenAllQueued.bind(null, roleId), {});
  return (
    <form action={action} className="flex flex-col items-end gap-1.5">
      <Button type="submit" variant="secondary" disabled={disabled} pending={pending} pendingLabel="Queuing…">
        Screen all queued
      </Button>
      {state.message && !pending ? (
        <p role="alert" className="type-ui-small text-decline">
          {state.message}
        </p>
      ) : null}
    </form>
  );
}
