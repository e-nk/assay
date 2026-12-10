"use client";

import { useFormStatus } from "react-dom";

import { Button } from "@/components/ui/Button";

/** Stays disabled with a label from submit until the browser leaves for GitHub. */
export function SignInButton() {
  const { pending } = useFormStatus();
  return (
    <Button type="submit" pending={pending} pendingLabel="Redirecting to GitHub…">
      Continue with GitHub
    </Button>
  );
}
