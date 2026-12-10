"use client";

import { useActionState } from "react";

import { Button } from "@/components/ui/Button";

import { writeExampleCv, type ExampleActionState } from "./actions";

type Props = {
  roleId: string;
  label: string;
  variant?: "primary" | "secondary" | "ghost";
};

/** Write example CV, Try again and Write a new example all send the same POST. */
export function WriteExampleButton({ roleId, label, variant = "primary" }: Props) {
  const [state, action, pending] = useActionState<ExampleActionState>(writeExampleCv.bind(null, roleId), {});
  return (
    <form action={action} className="flex flex-col items-start gap-2">
      <Button type="submit" variant={variant} pending={pending} pendingLabel="Starting…">
        {label}
      </Button>
      {state.message && !pending ? (
        <p role="alert" className="type-ui-small text-decline">
          {state.message}
        </p>
      ) : null}
    </form>
  );
}
