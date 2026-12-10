import Link from "next/link";

import { Container } from "@/components/ui/Container";

import { NewRoleForm } from "./NewRoleForm";

export default function NewRolePage() {
  return (
    <Container>
      <header className="flex flex-col gap-2 pt-10 pb-8">
        <Link href="/roles" className="type-ui-small text-ink-muted hover:text-accent">
          Roles
        </Link>
        <h1 className="type-display-l text-ink">New role</h1>
        <p className="type-ui-body text-ink-muted">
          Paste the job description. The agent drafts a rubric from it for you to review.
        </p>
      </header>
      <NewRoleForm />
    </Container>
  );
}
