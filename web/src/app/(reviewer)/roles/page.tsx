import Link from "next/link";
import { Suspense } from "react";

import { RubricStatus } from "@/components/reviewer/RubricStatus";
import { buttonClasses } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { countWord, formatShortDate } from "@/lib/format";

import { getRoles } from "./data";

async function Summary() {
  const { roles } = await getRoles();
  if (!roles || roles.length === 0) return null;

  const awaiting = roles.filter((r) => r.status === "awaiting_review").length;
  const parts = [`${countWord(roles.length)} open ${roles.length === 1 ? "role" : "roles"}.`];
  if (awaiting === 1) parts.push("One rubric is waiting for your review.");
  else if (awaiting > 1) parts.push(`${countWord(awaiting)} rubrics are waiting for your review.`);

  return <p className="type-ui-body text-ink-muted">{parts.join(" ")}</p>;
}

const columns = [
  { label: "Role", width: "w-[39.2857%]" },
  { label: "Rubric", width: "w-[19.6429%]" },
  { label: "Candidates", width: "w-[12.5%]" },
  { label: "Screened", width: "w-[12.5%]" },
  { label: "Created", width: "w-[16.0714%]" },
];

async function RolesTable() {
  const { roles, error } = await getRoles();

  if (error) {
    return (
      <p role="alert" className="type-ui-body text-decline">
        {error.message}
      </p>
    );
  }

  if (roles.length === 0) {
    return (
      <p className="border-t border-line pt-6 type-ui-body text-ink-muted">
        No roles yet. Create one and the agent drafts its rubric.
      </p>
    );
  }

  return (
    <table className="w-full table-fixed border-collapse text-left">
      <colgroup>
        {columns.map((c) => (
          <col key={c.label} className={c.width} />
        ))}
      </colgroup>
      <thead>
        <tr className="border-b border-line">
          {columns.map((c) => (
            <th key={c.label} scope="col" className="py-3 font-normal type-ui-label text-ink-faint">
              {c.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {roles.map((role) => (
          <tr key={role.id} className="relative border-b border-line hover:bg-surface-muted">
            <th scope="row" className="py-5 pr-6 text-left font-normal">
              <Link
                href={`/roles/${role.id}`}
                className="type-ui-title text-ink after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-accent"
              >
                {role.title}
              </Link>
            </th>
            <td className="py-5 pr-6">
              <RubricStatus status={role.status} version={role.rubric_version} />
            </td>
            <td className="py-5 type-mono-data text-ink">{role.candidate_count}</td>
            <td className="py-5 type-mono-data text-ink">{role.screened_count}</td>
            <td className="py-5 type-ui-small text-ink-muted">
              <time dateTime={role.created_at}>{formatShortDate(role.created_at)}</time>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function RolesPage() {
  return (
    <Container>
      <header className="flex items-end justify-between gap-6 py-14">
        <div className="flex flex-col gap-2">
          <h1 className="type-display-l text-ink">Roles</h1>
          <Suspense fallback={<p className="type-ui-body text-ink-faint">Loading roles…</p>}>
            <Summary />
          </Suspense>
        </div>
        <Link href="/roles/new" className={buttonClasses("primary", "shrink-0")}>
          New role
        </Link>
      </header>
      <div className="py-2">
        <Suspense fallback={null}>
          <RolesTable />
        </Suspense>
      </div>
    </Container>
  );
}
