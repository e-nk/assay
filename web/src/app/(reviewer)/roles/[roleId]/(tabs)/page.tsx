import { Suspense, type ReactNode } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatDayOrTime } from "@/lib/format";

import { getRole, rubricsNewestFirst, type RoleRead, type RubricRead } from "../data";
import { RubricWorkspace } from "./RubricWorkspace";
import { SpecPanel } from "./SpecPanel";

type Rubric = RubricRead["content"];
type Criterion = Rubric["criteria"][number];

const seniority: Record<Rubric["seniority"], string> = {
  junior: "Junior",
  mid: "Mid",
  senior: "Senior",
  lead: "Lead",
};

function percent(weight: number) {
  return `${Math.round(weight * 100)}%`;
}

function Card({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section aria-label={label} className="flex flex-col gap-4 rounded-lg border border-line p-6">
      <h2 className="type-ui-label text-ink-faint">{label}</h2>
      {children}
    </section>
  );
}

function Lines({ label, items, mark }: { label: string; items: string[]; mark: string }) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-2.5">
      <h4 className="flex items-center gap-2 type-ui-small font-medium text-ink">
        <span aria-hidden className={`size-2 shrink-0 ${mark}`} />
        {label}
      </h4>
      {items.length === 0 ? (
        <p className="type-ui-small text-ink-faint">None listed</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {items.map((item) => (
            <li key={item} className="type-ui-small text-ink-muted">
              {item}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Chevron() {
  return (
    <span
      aria-hidden
      className="size-2 shrink-0 rotate-45 border-r-[1.5px] border-b-[1.5px] border-current transition-transform group-open:-rotate-135"
    />
  );
}

function CriterionRow({ criterion, maxWeight }: { criterion: Criterion; maxWeight: number }) {
  return (
    <li className="border-b border-line">
      <details className="group">
        <summary className="flex cursor-pointer list-none items-center gap-6 py-4 [&::-webkit-details-marker]:hidden">
          <span className="flex min-w-0 flex-1 flex-col gap-0.5">
            <span className="type-ui-body-medium text-ink group-hover:text-accent sm:truncate">{criterion.name}</span>
            <span className="line-clamp-1 type-ui-small text-ink-muted group-open:hidden">{criterion.description}</span>
          </span>
          <span aria-hidden className="hidden h-1 w-24 shrink-0 overflow-hidden rounded-full bg-score-empty sm:block">
            <span
              className="block h-full rounded-full bg-ink"
              style={{ width: `${maxWeight > 0 ? (criterion.weight / maxWeight) * 100 : 0}%` }}
            />
          </span>
          <span className="w-10 shrink-0 text-right type-mono-data text-ink">
            <span className="sr-only">Weight </span>
            {percent(criterion.weight)}
          </span>
          <span className="flex w-4 justify-end text-ink-faint">
            <Chevron />
          </span>
        </summary>
        <div className="flex flex-col gap-5 pb-6">
          <p className="type-ui-body text-ink-muted">{criterion.description}</p>
          <div className="grid gap-6 rounded-md bg-surface-muted p-5 sm:grid-cols-2">
            <Lines label="Strong evidence" items={criterion.strong_evidence} mark="bg-advance" />
            <Lines label="Doesn’t count" items={criterion.weak_signals ?? []} mark="bg-score-empty" />
          </div>
        </div>
      </details>
    </li>
  );
}

function RubricBody({ rubric }: { rubric: Rubric }) {
  const total = rubric.criteria.reduce((sum, c) => sum + c.weight, 0);
  const maxWeight = Math.max(0, ...rubric.criteria.map((c) => c.weight));
  return (
    <div className="flex flex-col gap-12">
      <section aria-labelledby="rubric-summary" className="flex flex-col">
        <div className="border-b border-line pb-3">
          <h2 id="rubric-summary" className="type-ui-title text-ink">
            Summary
          </h2>
        </div>
        <p className="pt-5 type-ui-body text-ink">{rubric.summary}</p>
      </section>
      <section aria-labelledby="rubric-criteria" className="flex flex-col">
        <div className="flex items-baseline justify-between border-b border-line pb-3">
          <h2 id="rubric-criteria" className="type-ui-title text-ink">
            Criteria
          </h2>
          <span className="type-ui-small text-ink-faint">Weight</span>
        </div>
        <ul>
          {rubric.criteria.map((c) => (
            <CriterionRow key={c.id} criterion={c} maxWeight={maxWeight} />
          ))}
        </ul>
        <div className="flex justify-between pt-4">
          <span className="type-ui-small text-ink-muted">Total</span>
          <span className="type-mono-data text-ink">{percent(total)}</span>
        </div>
      </section>
    </div>
  );
}

function RubricFacts({ rubric, version }: { rubric: Rubric; version: number }) {
  const facts = [
    { label: "Version", value: `v${version}` },
    { label: "Seniority", value: seniority[rubric.seniority] },
    { label: "Criteria", value: String(rubric.criteria.length) },
  ];
  return (
    <Card label="Rubric">
      <dl className="flex flex-col gap-2 type-ui-small">
        {facts.map((f) => (
          <div key={f.label} className="flex justify-between gap-4">
            <dt className="text-ink-muted">{f.label}</dt>
            <dd className="text-ink">{f.value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

function versionLine(rubric: RubricRead): { label: string; detail: string | null; mark: string } {
  switch (rubric.status) {
    case "proposed":
      return { label: "Awaiting review", detail: `Drafted ${formatDayOrTime(rubric.created_at)}`, mark: "bg-accent" };
    case "approved":
      return {
        label: "Approved",
        detail: rubric.approved_at ? formatDayOrTime(rubric.approved_at) : null,
        mark: "bg-advance",
      };
    case "superseded":
      return {
        label: "Changes requested",
        detail: rubric.feedback ? `“${rubric.feedback}”` : null,
        mark: "bg-score-empty",
      };
  }
}

function Versions({ role, rubrics }: { role: RoleRead; rubrics: RubricRead[] }) {
  const next = (rubrics[0]?.version ?? 0) + 1;
  if (rubrics.length === 0 && role.status !== "drafting_rubric") return null;
  return (
    <Card label="History">
      <ol className="flex flex-col">
        {role.status === "drafting_rubric" ? (
          <li className="flex gap-3 border-b border-line pb-3 last:border-b-0 last:pb-0">
            <span className="w-6 type-mono-small text-ink-faint">v{next}</span>
            <span className="type-ui-small text-ink-faint">Drafting…</span>
          </li>
        ) : null}
        {rubrics.map((rubric) => {
          const { label, detail, mark } = versionLine(rubric);
          return (
            <li key={rubric.id} className="flex gap-3 border-b border-line py-3 first:pt-0 last:border-b-0 last:pb-0">
              <span className="w-6 pt-px type-mono-small text-ink">v{rubric.version}</span>
              <span className="flex min-w-0 flex-1 flex-col gap-1">
                <span className="flex items-center gap-2 type-ui-small font-medium text-ink">
                  <span aria-hidden className={`size-2 shrink-0 ${mark}`} />
                  {label}
                </span>
                {detail ? <span className="type-ui-small text-ink-muted">{detail}</span> : null}
              </span>
            </li>
          );
        })}
      </ol>
    </Card>
  );
}

async function RubricTab({ params }: { params: PageProps<"/roles/[roleId]">["params"] }) {
  const { roleId } = await params;
  const { role, error } = await getRole(roleId);
  if (error) {
    return null; // The layout header already shows the error.
  }

  const rubrics = rubricsNewestFirst(role);
  // The rubric on screen is the proposed or approved one; while a new version
  // drafts, or after a failed redraft, the newest earlier version stays visible.
  const shown = rubrics.find((r) => r.status === "proposed" || r.status === "approved") ?? rubrics[0] ?? null;

  return (
    <>
      <RubricWorkspace
        roleId={role.id}
        status={role.status}
        version={shown?.version ?? null}
      >
        <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
          <div className="w-full lg:w-main lg:shrink-0">
            {shown ? (
              <RubricBody rubric={shown.content} />
            ) : (
              <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-line px-6 py-20 text-center">
                <p className="type-ui-title text-ink">
                  {role.status === "drafting_rubric" ? "Drafting the rubric…" : "No rubric"}
                </p>
                <p className="type-ui-body text-ink-muted">
                  {role.status === "drafting_rubric" ? "About 30 seconds." : "Drafting failed for this role."}
                </p>
              </div>
            )}
          </div>
          <aside className="flex w-full flex-col gap-4 lg:w-side lg:shrink-0">
            {shown ? <RubricFacts rubric={shown.content} version={shown.version} /> : null}
            <SpecPanel spec={role.spec} />
            <Versions role={role} rubrics={rubrics} />
          </aside>
        </Container>
      </RubricWorkspace>
      {role.status === "drafting_rubric" ? <AutoRefresh /> : null}
    </>
  );
}

function RubricSkeleton() {
  return (
    <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
      <SkeletonGroup label="Loading rubric" className="flex w-full flex-col gap-3 lg:w-main lg:shrink-0">
        <div className="border-b border-line pb-3">
          <Skeleton className="h-5 w-24" />
        </div>
        <Skeleton className="mt-2 h-4 w-full" />
        <Skeleton className="h-4 w-2/3" />
        <div className="mt-9 border-b border-line pb-3">
          <Skeleton className="h-5 w-20" />
        </div>
        {Array.from({ length: 6 }, (_, i) => (
          <div key={i} className="flex items-center gap-6 border-b border-line py-4">
            <div className="flex flex-1 flex-col gap-2">
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-3.5 w-4/5" />
            </div>
            <Skeleton className="h-1 w-24" />
            <Skeleton className="h-4 w-10" />
          </div>
        ))}
      </SkeletonGroup>
      <div className="flex w-full flex-col gap-4 lg:w-side lg:shrink-0">
        {[3, 4, 2].map((n, i) => (
          <div key={i} className="flex flex-col gap-3 rounded-lg border border-line p-6">
            <Skeleton className="h-3 w-20" />
            {Array.from({ length: n }, (_, j) => (
              <Skeleton key={j} className="h-4 w-full" />
            ))}
          </div>
        ))}
      </div>
    </Container>
  );
}

export default function RubricPage({ params }: PageProps<"/roles/[roleId]">) {
  return (
    <Suspense fallback={<RubricSkeleton />}>
      <RubricTab params={params} />
    </Suspense>
  );
}
