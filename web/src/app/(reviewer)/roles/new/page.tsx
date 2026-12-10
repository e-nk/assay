import Link from "next/link";

import { Container } from "@/components/ui/Container";

import { NewRoleForm } from "./NewRoleForm";

export default function NewRolePage() {
  return (
    <Container>
      <div className="mx-auto w-full max-w-candidate">
        <header className="flex flex-col gap-2 pt-12 pb-8">
          <Link href="/roles" className="type-ui-small text-ink-muted hover:text-accent">
            Roles
          </Link>
          <h1 className="type-display-m text-ink">New role</h1>
          <p className="type-ui-body text-ink-muted">Paste the job description to draft a rubric.</p>
        </header>
        <NewRoleForm />
      </div>
    </Container>
  );
}
