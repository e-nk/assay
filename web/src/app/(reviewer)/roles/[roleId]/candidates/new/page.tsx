import Link from "next/link";
import { Suspense } from "react";

import { Container } from "@/components/ui/Container";

import { getRole } from "../../data";
import { AddCandidateForm } from "./AddCandidateForm";

function Separator() {
  return (
    <span aria-hidden className="px-2">
      /
    </span>
  );
}

async function Breadcrumb({ params }: { params: PageProps<"/roles/[roleId]/candidates/new">["params"] }) {
  const { roleId } = await params;
  const { role } = await getRole(roleId);
  return (
    <p className="type-ui-small text-ink-muted">
      <Link href="/roles" className="hover:text-accent">
        Roles
      </Link>
      <Separator />
      <Link href={`/roles/${roleId}`} className="hover:text-accent">
        {role?.title ?? "Role"}
      </Link>
      <Separator />
      <Link href={`/roles/${roleId}/candidates`} className="hover:text-accent">
        Candidates
      </Link>
    </p>
  );
}

async function Form({ params }: { params: PageProps<"/roles/[roleId]/candidates/new">["params"] }) {
  const { roleId } = await params;
  return <AddCandidateForm roleId={roleId} />;
}

export default function AddCandidatePage({ params }: PageProps<"/roles/[roleId]/candidates/new">) {
  return (
    <Container>
      <header className="flex flex-col gap-2 pt-10 pb-8">
        <Suspense fallback={<p className="type-ui-small text-ink-muted">Roles</p>}>
          <Breadcrumb params={params} />
        </Suspense>
        <h1 className="type-display-l text-ink">Add candidate</h1>
        <p className="type-ui-body text-ink-muted">
          Paste the CV as plain text. Screening scores it against the approved rubric.
        </p>
      </header>
      <Suspense fallback={null}>
        <Form params={params} />
      </Suspense>
    </Container>
  );
}
