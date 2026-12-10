import Link from "next/link";
import { Suspense } from "react";

import { RubricStatus } from "@/components/reviewer/RubricStatus";
import { buttonClasses } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatShortDate } from "@/lib/format";

import { getRoles, type RoleSummary } from "./data";

function Stat({ label, value, tone = "text-ink" }: { label: string; value: number; tone?: string }) {
  return (
    <div className="flex flex-col gap-1.5 px-6 py-5">
      <dt className="type-ui-small text-ink-muted">{label}</dt>
      <dd className={`type-mono-big ${tone}`}>{value}</dd>
    </div>
  );
}

const statsGrid = "grid grid-cols-2 rounded-lg border border-line sm:grid-cols-4 sm:divide-x sm:divide-line";

async function Stats() {
  const { roles } = await getRoles();
  if (!roles || roles.length === 0) return null;
  const sum = (pick: (r: RoleSummary) => number) => roles.reduce((n, r) => n + pick(r), 0);
  const awaiting = roles.filter((r) => r.status === "awaiting_review").length;
  return (
    <dl className={statsGrid}>
      <Stat label="Roles" value={roles.length} />
      <Stat label="Awaiting review" value={awaiting} tone={awaiting > 0 ? "text-accent" : "text-ink"} />
      <Stat label="Candidates" value={sum((r) => r.candidate_count)} />
      <Stat label="Screened" value={sum((r) => r.screened_count)} />
    </dl>
  );
}

function StatsSkeleton() {
  return (
    <div className={statsGrid}>
      {Array.from({ length: 4 }, (_, i) => (
        <div key={i} className="flex flex-col gap-3 px-6 py-5">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-10 w-12" />
        </div>
      ))}
    </div>
  );
}

/** "2 of 3 screened" with a thin bar, so progress reads at a glance. */
function Progress({ screened, total }: { screened: number; total: number }) {
  if (total === 0) return <span className="type-ui-small text-ink-faint">No candidates</span>;
  const share = Math.min(1, screened / total);
  return (
    <span className="flex flex-col gap-2">
      <span className="type-ui-small text-ink-muted">
        <span className="type-mono-data text-ink">{screened}</span> of{" "}
        <span className="type-mono-data text-ink">{total}</span> screened
      </span>
      <span aria-hidden className="block h-1 w-28 overflow-hidden rounded-full bg-score-empty">
        <span className="block h-full rounded-full bg-ink" style={{ width: `${share * 100}%` }} />
      </span>
    </span>
  );
}

/** Stacked on small screens; a five-column grid from lg up. */
const rowGrid = "lg:grid lg:grid-cols-[minmax(0,1fr)_180px_160px_72px_12px] lg:items-center lg:gap-6";

async function RolesList() {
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
      <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-line px-6 py-20 text-center">
        <p className="type-ui-title text-ink">No roles yet</p>
        <p className="max-w-sm type-ui-body text-ink-muted">Paste a job description to get a rubric to review.</p>
        <Link href="/roles/new" className={buttonClasses("primary", "mt-2")}>
          New role
        </Link>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-line">
      <div aria-hidden className={`${rowGrid} hidden border-b border-line bg-surface-muted px-6 py-3 type-ui-label text-ink-faint lg:grid`}>
        <span>Role</span>
        <span>Rubric</span>
        <span>Candidates</span>
        <span>Created</span>
        <span />
      </div>
      <ul aria-label="Roles">
        {roles.map((role) => (
          <li key={role.id} className="border-b border-line last:border-b-0">
            <Link
              href={`/roles/${role.id}`}
              className={`${rowGrid} group relative flex flex-col gap-3 px-5 py-5 hover:bg-surface-muted lg:px-6 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-accent`}
            >
              <span className="truncate pr-6 type-ui-title text-ink lg:pr-0">{role.title}</span>
              <RubricStatus status={role.status} version={role.rubric_version} />
              <Progress screened={role.screened_count} total={role.candidate_count} />
              <time dateTime={role.created_at} className="type-ui-small text-ink-muted">
                <span className="lg:hidden">Created </span>
                {formatShortDate(role.created_at)}
              </time>
              <span
                aria-hidden
                className="absolute top-7 right-5 block size-2 -rotate-45 lg:static border-r-[1.5px] border-b-[1.5px] border-ink-faint transition-transform group-hover:translate-x-0.5 group-hover:border-ink"
              />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ListSkeleton() {
  return (
    <SkeletonGroup label="Loading roles" className="overflow-hidden rounded-lg border border-line">
      <div className="border-b border-line bg-surface-muted px-6 py-3.5">
        <Skeleton className="h-3 w-16" />
      </div>
      {Array.from({ length: 5 }, (_, i) => (
        <div key={i} className={`${rowGrid} flex flex-col gap-3 border-b border-line px-5 py-6 last:border-b-0 lg:px-6`}>
          <Skeleton className="h-4 w-2/3" />
          <Skeleton className="h-4 w-28" />
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-12" />
          <span />
        </div>
      ))}
    </SkeletonGroup>
  );
}

export default function RolesPage() {
  return (
    <Container className="flex flex-col gap-8 pt-12">
      <header className="flex items-end justify-between gap-6">
        <div className="flex flex-col gap-1.5">
          <h1 className="type-display-m text-ink">Roles</h1>
          <p className="type-ui-body text-ink-muted">Every opening you’re hiring for.</p>
        </div>
        <Link href="/roles/new" className={buttonClasses("primary", "shrink-0")}>
          New role
        </Link>
      </header>
      <Suspense fallback={<StatsSkeleton />}>
        <Stats />
      </Suspense>
      <Suspense fallback={<ListSkeleton />}>
        <RolesList />
      </Suspense>
    </Container>
  );
}
