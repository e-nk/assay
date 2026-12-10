import { Suspense, type ReactNode } from "react";

import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { Quote } from "@/components/ui/Quote";
import { Signal } from "@/components/ui/Signal";
import type { components } from "@/lib/api/schema";
import { formatDateTime, formatShortDate } from "@/lib/format";

import { getCandidates } from "../../../data";
import { getLatestReport, getLatestScreening, type ReportRead } from "../data";
import { DecisionPanel, WriteReportButton } from "./ReportControls";

type Params = PageProps<"/roles/[roleId]/candidates/[candidateId]/report">["params"];
type Ids = { roleId: string; candidateId: string };
type ReportPoint = components["schemas"]["ReportPoint"];

/** Scores in the band and the Combined column always show one decimal ("4.0"). */
const fixedOne = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const upToOne = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const upToTwo = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });

const dash = "—";
const score = (value: number | null, format: Intl.NumberFormat) => (value === null ? dash : format.format(value));

function Section({
  id,
  title,
  aside,
  children,
}: {
  id: string;
  title: string;
  aside?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section aria-labelledby={id} className="flex flex-col">
      <div className="flex items-baseline justify-between border-b border-line pb-3">
        <h2 id={id} className="type-ui-title text-ink">
          {title}
        </h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

/** Why the combined score leans on screening alone, if it does. */
function coverageNote(report: ReportRead): string | null {
  if (report.interview_id === null) return "No interview yet: combined scores equal screening scores.";
  // The interview ran but left some criteria unscored, so its overall score is empty.
  if (report.interview_score === null) {
    return "The interview did not score every criterion. Those criteria use the screening score alone.";
  }
  return null;
}

function ScoreCard({ report }: { report: ReportRead }) {
  const note = coverageNote(report);
  const parts = [
    {
      label: "Screening",
      value: report.screening_score,
      weight: report.screening_weight,
    },
    {
      label: "Interview",
      value: report.interview_score,
      weight: report.interview_weight,
    },
  ];
  return (
    <section aria-label="Report score" className="flex flex-col gap-4 rounded-lg border border-line p-6">
      <h2 className="type-ui-label text-ink-faint">Combined</h2>
      <div className="flex items-end justify-between gap-4">
        <p className="flex items-baseline gap-1.5">
          <span className="type-mono-big text-ink">{score(report.overall_score, fixedOne)}</span>
          <span className="type-mono-data text-ink-muted">/ 5</span>
        </p>
        <Signal kind={report.recommendation ?? "pending"} />
      </div>
      <dl className="flex flex-col gap-2 border-t border-line pt-4">
        {parts.map((p) => (
          <div key={p.label} className="flex items-baseline justify-between gap-4">
            <dt className="type-ui-small text-ink-muted">{p.label}</dt>
            <dd className="flex items-baseline gap-2">
              <span className="type-mono-data text-ink">{score(p.value, fixedOne)}</span>
              <span className="w-12 text-right type-mono-small text-ink-faint">× {upToTwo.format(p.weight)}</span>
            </dd>
          </div>
        ))}
      </dl>
      {note ? <p className="type-ui-small text-ink-muted">{note}</p> : null}
    </section>
  );
}

function CriteriaTable({ report }: { report: ReportRead }) {
  const edited = report.criteria.some((c) => c.screening_overridden);
  return (
    <Section id="by-criterion" title="By criterion">
      {/* Scrolls sideways on narrow screens rather than squeezing the criterion names. */}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] table-fixed text-left">
          <colgroup>
            <col />
            <col className="w-20" />
            <col className="w-24" />
            <col className="w-24" />
            <col className="w-24" />
          </colgroup>
          <thead>
            <tr className="border-b border-line">
              {["Criterion", "Weight", "Screening", "Interview", "Combined"].map((label, i) => (
                <th
                  key={label}
                  scope="col"
                  className={`py-2.5 font-normal type-ui-label text-ink-faint ${i > 0 ? "text-right" : ""}`}
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {report.criteria.map((c) => (
              <tr key={c.criterion_id} className="border-b border-line">
                <th scope="row" className="truncate py-4 pr-4 font-normal type-ui-body-medium text-ink">
                  {c.name}
                </th>
                <td className="py-4 text-right type-mono-small text-ink-faint">{Math.round(c.weight * 100)}%</td>
                <td className="py-4 text-right type-mono-data text-ink-muted">
                  {c.screening ?? dash}
                  {c.screening_overridden ? (
                    <>
                      <span aria-hidden className="text-accent">
                        *
                      </span>
                      <span className="sr-only"> (edited by a reviewer)</span>
                    </>
                  ) : null}
                </td>
                <td className="py-4 text-right type-mono-data text-ink-muted">{score(c.interview, upToOne)}</td>
                <td className="py-4 text-right type-mono-data text-ink">{score(c.final, fixedOne)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {edited ? <p className="pt-3 type-ui-small text-ink-faint">* Edited by a reviewer</p> : null}
    </Section>
  );
}

function PointList({ id, title, mark, points }: { id: string; title: string; mark: string; points: ReportPoint[] }) {
  if (points.length === 0) return null;
  return (
    <Section
      id={id}
      title={title}
      aside={
        <span className="flex items-center gap-2 type-mono-small text-ink-faint">
          <span aria-hidden className={`size-2 ${mark}`} />
          {points.length}
        </span>
      }
    >
      <ul>
        {points.map((p, i) => (
          <li key={i} className="flex flex-col gap-3 border-b border-line py-5 last:border-b-0">
            <p className="type-ui-body text-ink">{p.text}</p>
            {p.evidence.map((quote) => (
              <Quote key={quote} text={quote} caption="Quoted" />
            ))}
          </li>
        ))}
      </ul>
    </Section>
  );
}

function Assessment({ report }: { report: ReportRead }) {
  const n = report.narrative;
  if (!n) {
    return (
      <p role="alert" className="rounded-lg border border-line p-6 type-ui-body text-decline">
        Couldn’t write the assessment
        {report.narrative_error ? `: ${report.narrative_error}` : "."}
      </p>
    );
  }
  return (
    <>
      <Section id="summary" title="Summary">
        <p className="pt-5 type-ui-body text-ink">{n.summary}</p>
      </Section>
      <PointList id="strengths" title="Strengths" mark="bg-advance" points={n.strengths} />
      <PointList id="concerns" title="Concerns" mark="bg-hold" points={n.concerns} />
      {n.follow_ups.length > 0 ? (
        <Section id="follow-ups" title="Follow-up questions">
          <ol>
            {n.follow_ups.map((q, i) => (
              <li key={i} className="flex items-start gap-4 border-b border-line py-4 last:border-b-0">
                <span className="w-5 shrink-0 pt-0.5 type-mono-small text-ink-faint">{i + 1}</span>
                <span className="min-w-0 flex-1 type-ui-body text-ink">{q}</span>
              </li>
            ))}
          </ol>
        </Section>
      ) : null}
    </>
  );
}

/** Frame 06b: no report yet. */
async function NotWritten({ ids }: { ids: Ids }) {
  const [screeningResult, { candidates }] = await Promise.all([
    getLatestScreening(ids.roleId, ids.candidateId),
    getCandidates(ids.roleId),
  ]);
  const screening = "screening" in screeningResult ? screeningResult.screening : null;
  const screened = screening?.status === "completed" || screening?.status === "incomplete";
  const interview = candidates?.find((c) => c.id === ids.candidateId)?.latest_interview ?? null;

  const interviewedAt = interview?.status === "completed" ? interview.completed_at : null;
  const steps = [
    {
      label: "Screening",
      done: screened,
      value: screened ? formatShortDate(screening.created_at) : "Not done",
    },
    {
      label: "Interview",
      done: interviewedAt !== null,
      value: interviewedAt ? formatShortDate(interviewedAt) : "Optional",
    },
  ];

  return (
    <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
      <div className="w-full lg:w-main lg:shrink-0">
        <Section id="no-report" title="Report">
          <div className="flex flex-col items-center gap-2 py-16 text-center">
            <p className="type-ui-title text-ink">No report yet</p>
            <p className="max-w-sm type-ui-body text-ink-muted">
              Combines the screening and interview into one score, with strengths, concerns and follow-ups.
            </p>
          </div>
        </Section>
      </div>
      <aside className="flex w-full flex-col gap-4 lg:w-side lg:shrink-0">
        <section aria-label="Write report" className="flex flex-col gap-4 rounded-lg border border-line p-6">
          <h2 className="type-ui-label text-ink-faint">Report</h2>
          <ul className="flex flex-col gap-2 type-ui-small">
            {steps.map((step) => (
              <li key={step.label} className="flex items-center justify-between gap-4">
                <span className="text-ink-muted">{step.label}</span>
                <span className={step.done ? "text-ink" : "text-ink-faint"}>{step.value}</span>
              </li>
            ))}
          </ul>
          <div className="border-t border-line pt-4">
            <WriteReportButton ids={ids} disabled={!screened} block />
          </div>
          {screened ? <p className="type-ui-small text-ink-faint">Takes about 20 seconds.</p> : null}
        </section>
      </aside>
    </Container>
  );
}

async function ReportView({ params }: { params: Params }) {
  const ids = await params;
  const result = await getLatestReport(ids.roleId, ids.candidateId);
  if ("error" in result) {
    return (
      <Container className="pt-8">
        <p role="alert" className="type-ui-body text-decline">
          {result.error.message}
        </p>
      </Container>
    );
  }
  const { report } = result;
  if (!report) return <NotWritten ids={ids} />;

  return (
    <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
      <div className="flex w-full flex-col gap-12 lg:w-main lg:shrink-0">
        <Assessment report={report} />
        <CriteriaTable report={report} />
      </div>
      <aside className="flex w-full flex-col gap-4 max-lg:order-first lg:sticky lg:top-8 lg:w-side lg:shrink-0">
        <ScoreCard report={report} />
        <DecisionPanel
          ids={ids}
          reportId={report.id}
          recorded={
            report.decision
              ? {
                  decision: report.decision,
                  note: report.decision_note,
                  decidedBy: report.decided_by,
                  decidedAt: report.decided_at,
                }
              : null
          }
          decidedAtLabel={report.decided_at ? formatDateTime(report.decided_at) : undefined}
        />
      </aside>
    </Container>
  );
}

function ReportSkeleton() {
  return (
    <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
      <SkeletonGroup label="Loading report" className="flex w-full flex-col gap-12 lg:w-main lg:shrink-0">
        {[3, 2, 2].map((lines, i) => (
          <div key={i} className="flex flex-col gap-3">
            <div className="border-b border-line pb-3">
              <Skeleton className="h-5 w-24" />
            </div>
            {Array.from({ length: lines }, (_, j) => (
              <Skeleton key={j} className={`h-4 ${j === lines - 1 ? "w-2/3" : "w-full"}`} />
            ))}
          </div>
        ))}
      </SkeletonGroup>
      <div className="flex w-full flex-col gap-4 lg:w-side lg:shrink-0">
        <div className="flex flex-col gap-4 rounded-lg border border-line p-6">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-11 w-24" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-full" />
        </div>
        <div className="flex flex-col gap-3 rounded-lg border border-line p-6">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-11 w-full rounded-md" />
          <Skeleton className="h-11 w-full rounded-md" />
          <Skeleton className="h-11 w-full rounded-md" />
        </div>
      </div>
    </Container>
  );
}

export default function ReportPage({ params }: PageProps<"/roles/[roleId]/candidates/[candidateId]/report">) {
  return (
    <Suspense fallback={<ReportSkeleton />}>
      <ReportView params={params} />
    </Suspense>
  );
}
