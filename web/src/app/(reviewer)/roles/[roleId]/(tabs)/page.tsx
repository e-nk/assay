import { Suspense } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { Container } from "@/components/ui/Container";
import { countWord, formatDayOrTime } from "@/lib/format";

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

function Lines({ label, items, tone }: { label: string; items: string[]; tone: "ink" | "muted" }) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1.5">
      <h4 className="type-mono-small text-ink-faint uppercase">{label}</h4>
      {items.length === 0 ? (
        <p className="type-ui-small text-ink-faint">None listed</p>
      ) : (
        <ul className="flex flex-col gap-1">
          {items.map((item) => (
            <li key={item} className="flex gap-2 type-ui-small">
              <span aria-hidden className="text-ink-faint">
                –
              </span>
              <span className={`flex-1 ${tone === "ink" ? "text-ink" : "text-ink-muted"}`}>{item}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function CriterionBlock({ criterion }: { criterion: Criterion }) {
  return (
    <li className="flex flex-col gap-2.5 border-b border-line py-6">
      <div className="flex items-start justify-between gap-6">
        <h3 className="type-ui-title text-ink">{criterion.name}</h3>
        <span className="type-mono-data text-ink">
          <span className="sr-only">Weight </span>
          {percent(criterion.weight)}
        </span>
      </div>
      <p className="type-ui-body text-ink-muted">{criterion.description}</p>
      <div className="flex gap-6 pt-1.5">
        <Lines label="Strong evidence" items={criterion.strong_evidence} tone="ink" />
        <Lines label="Does not count" items={criterion.weak_signals ?? []} tone="muted" />
      </div>
    </li>
  );
}

function RubricBody({ rubric }: { rubric: Rubric }) {
  const total = rubric.criteria.reduce((sum, c) => sum + c.weight, 0);
  return (
    <div className="flex flex-col">
      <div className="flex flex-col gap-2 pb-8">
        <p className="flex items-baseline gap-3">
          <span className="type-ui-label text-ink-faint">Seniority</span>
          <span className="type-ui-body-medium text-ink">{seniority[rubric.seniority]}</span>
        </p>
        <p className="type-quote text-ink">{rubric.summary}</p>
      </div>
      <div className="flex justify-between border-b border-line pb-3 type-ui-label text-ink-faint">
        <h2>Criteria</h2>
        <span>Weight</span>
      </div>
      <ul>
        {rubric.criteria.map((c) => (
          <CriterionBlock key={c.id} criterion={c} />
        ))}
      </ul>
      <div className="flex justify-between pt-4 text-ink">
        <span className="type-ui-body-medium">Total</span>
        <span className="type-mono-data">{percent(total)}</span>
      </div>
    </div>
  );
}

function versionLine(rubric: RubricRead): { label: string; detail: string | null } {
  switch (rubric.status) {
    case "proposed":
      return { label: "Awaiting review", detail: `Drafted ${formatDayOrTime(rubric.created_at)}` };
    case "approved":
      return {
        label: "Approved",
        detail: rubric.approved_at ? `Approved ${formatDayOrTime(rubric.approved_at)}` : null,
      };
    case "superseded":
      return { label: "Changes requested", detail: rubric.feedback ? `“${rubric.feedback}”` : null };
  }
}

function Versions({ role, rubrics }: { role: RoleRead; rubrics: RubricRead[] }) {
  const next = (rubrics[0]?.version ?? 0) + 1;
  if (rubrics.length === 0 && role.status !== "drafting_rubric") return null;
  return (
    <section className="flex flex-col gap-3">
      <h2 className="type-ui-label text-ink-faint">Versions</h2>
      <ol className="flex flex-col gap-3">
        {role.status === "drafting_rubric" ? (
          <li className="flex flex-col gap-1 border-b border-line pt-3 pb-3">
            <p className="flex items-baseline gap-3">
              <span className="type-mono-data text-ink-faint">v{next}</span>
              <span className="type-ui-small text-ink-faint">Drafting…</span>
            </p>
          </li>
        ) : null}
        {rubrics.map((rubric) => {
          const { label, detail } = versionLine(rubric);
          return (
            <li key={rubric.id} className="flex flex-col gap-1 border-b border-line pt-3 pb-3">
              <p className="flex items-baseline gap-3">
                <span className="type-mono-data text-ink">v{rubric.version}</span>
                <span className="type-ui-small text-ink-muted">{label}</span>
              </p>
              {detail ? <p className="type-ui-small text-ink-muted">{detail}</p> : null}
            </li>
          );
        })}
      </ol>
    </section>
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
        criteriaWord={shown ? countWord(shown.content.criteria.length).toLowerCase() : ""}
      >
        <Container className="flex flex-col gap-16 py-12 lg:flex-row">
          <div className="w-full lg:w-main lg:shrink-0">
            {shown ? (
              <RubricBody rubric={shown.content} />
            ) : (
              <p className="type-ui-body text-ink-muted">
                {role.status === "drafting_rubric" ? "No rubric yet." : "No rubric was drafted for this role."}
              </p>
            )}
          </div>
          <aside className="flex w-full flex-col gap-8 lg:w-side lg:shrink-0">
            <SpecPanel spec={role.spec} />
            <Versions role={role} rubrics={rubrics} />
          </aside>
        </Container>
      </RubricWorkspace>
      {role.status === "drafting_rubric" ? <AutoRefresh /> : null}
    </>
  );
}

export default function RubricPage({ params }: PageProps<"/roles/[roleId]">) {
  return (
    <Suspense fallback={<Container className="py-12 type-ui-body text-ink-faint">Loading rubric…</Container>}>
      <RubricTab params={params} />
    </Suspense>
  );
}
