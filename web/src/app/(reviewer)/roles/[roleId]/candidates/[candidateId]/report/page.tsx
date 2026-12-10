import { Suspense, type ReactNode } from "react";

import { Container } from "@/components/ui/Container";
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
const fixedOne = new Intl.NumberFormat("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const upToOne = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const upToTwo = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });

const dash = "—";
const score = (value: number | null, format: Intl.NumberFormat) => (value === null ? dash : format.format(value));

function BandFigure({ label, value, suffix, strong }: { label: string; value: string; suffix: string; strong?: boolean }) {
  return (
    <div className="flex flex-col gap-1">
      <h2 className="type-ui-label text-ink-muted">{label}</h2>
      <p className="flex items-baseline gap-1.5 text-ink-muted">
        <span className={`type-mono-big ${strong ? "text-ink" : ""}`}>{value}</span>
        <span className="type-mono-data">{suffix}</span>
      </p>
    </div>
  );
}

/** Frame 06 sky band. A null score shows a dash, never a zero. */
function bandNote(report: ReportRead): string | null {
  if (report.interview_id === null) return "No interview yet: combined scores equal screening scores.";
  // The interview ran but left some criteria unscored, so its overall score is empty.
  if (report.interview_score === null) {
    return "The interview did not score every criterion. Those criteria use the screening score alone.";
  }
  return null;
}

function ScoreBand({ report }: { report: ReportRead }) {
  const note = bandNote(report);
  return (
    <section aria-label="Report scores" className="bg-band-sky py-8">
      <Container className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center gap-16">
          <BandFigure
            label="Screening"
            value={score(report.screening_score, fixedOne)}
            suffix={`× ${upToTwo.format(report.screening_weight)}`}
          />
          <BandFigure
            label="Interview"
            value={score(report.interview_score, fixedOne)}
            suffix={`× ${upToTwo.format(report.interview_weight)}`}
          />
          <BandFigure label="Combined" value={score(report.overall_score, fixedOne)} suffix="of 5" strong />
          <div className="flex flex-col gap-2">
            <h2 className="type-ui-label text-ink-muted">Recommendation</h2>
            <Signal kind={report.recommendation ?? "pending"} />
          </div>
        </div>
        {note ? <p className="type-ui-small text-ink-muted">{note}</p> : null}
      </Container>
    </section>
  );
}

// 280 / 90 / 130 / 130 / 130 of 760 px (frame 06).
const columns = [
  { label: "Criterion", width: "w-[36.8421%]" },
  { label: "Weight", width: "w-[11.8421%]" },
  { label: "Screening", width: "w-[17.1053%]" },
  { label: "Interview", width: "w-[17.1053%]" },
  { label: "Combined", width: "w-[17.1053%]" },
];

function CriteriaTable({ report }: { report: ReportRead }) {
  return (
    <section aria-labelledby="by-criterion" className="flex flex-col">
      <h2 id="by-criterion" className="type-display-m text-ink">
        By criterion
      </h2>
      <table className="mt-4 w-full table-fixed text-left">
        <colgroup>
          {columns.map((c) => (
            <col key={c.label} className={c.width} />
          ))}
        </colgroup>
        <thead>
          <tr className="border-b border-line">
            {columns.map((c) => (
              <th key={c.label} scope="col" className="py-2.5 font-normal type-ui-label text-ink-faint">
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {report.criteria.map((c) => (
            <tr key={c.criterion_id} className="border-b border-line">
              <th scope="row" className="py-3.5 pr-4 font-normal type-ui-body-medium text-ink">
                {c.name}
              </th>
              <td className="py-3.5 type-mono-data text-ink-muted">{Math.round(c.weight * 100)}%</td>
              <td className="py-3.5 type-mono-data text-ink">
                {c.screening ?? dash}
                {c.screening_overridden ? (
                  <>
                    <span aria-hidden>*</span>
                    <span className="sr-only"> (reviewer override)</span>
                  </>
                ) : null}
              </td>
              <td className="py-3.5 type-mono-data text-ink">{score(c.interview, upToOne)}</td>
              <td className="py-3.5 type-mono-data text-ink">{score(c.final, fixedOne)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="pt-2 type-ui-small text-ink-faint">
        * Reviewer override. Missing scores leave the combined score empty rather than guessing.
      </p>
    </section>
  );
}

function PointList({ title, mark, points }: { title: string; mark: string; points: ReportPoint[] }) {
  if (points.length === 0) return null;
  return (
    <section className="flex flex-col gap-3.5 pt-4">
      <h3 className="flex items-center gap-2 type-ui-title text-ink">
        <span aria-hidden className={`size-2 shrink-0 ${mark}`} />
        {title}
      </h3>
      <ul className="flex flex-col gap-3.5">
        {points.map((p, i) => (
          <li key={i} className="flex flex-col gap-2">
            <p className="type-ui-body text-ink">{p.text}</p>
            {p.evidence.map((quote) => (
              <Quote key={quote} text={quote} caption="Exact match in evidence" />
            ))}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Assessment({ report }: { report: ReportRead }) {
  const n = report.narrative;
  return (
    <section aria-labelledby="assessment" className="flex flex-col gap-4 pt-12">
      <h2 id="assessment" className="type-display-m text-ink">
        Assessment
      </h2>
      {n ? (
        <>
          <p className="type-ui-body text-ink">{n.summary}</p>
          <PointList title="Strengths" mark="bg-advance" points={n.strengths} />
          <PointList title="Concerns" mark="bg-hold" points={n.concerns} />
          {n.follow_ups.length > 0 ? (
            <section className="flex flex-col gap-2.5 pt-4">
              <h3 className="type-ui-title text-ink">Follow-up questions</h3>
              <ol className="flex flex-col gap-1.5">
                {n.follow_ups.map((q, i) => (
                  <li key={i} className="flex items-start gap-2.5">
                    <span className="pt-0.5 type-mono-data text-ink-muted">{i + 1}.</span>
                    <span className="min-w-0 flex-1 type-ui-body text-ink">{q}</span>
                  </li>
                ))}
              </ol>
            </section>
          ) : null}
        </>
      ) : (
        <p className="type-ui-body text-decline">
          The agent could not write the assessment{report.narrative_error ? `: ${report.narrative_error}` : "."}
        </p>
      )}
    </section>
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

  const lines: ReactNode[] = [
    screened ? `Screening completed ${formatShortDate(screening.created_at)}.` : "Not screened yet. A report needs a finished screening.",
    interview?.status === "completed" && interview.completed_at
      ? `Interview completed ${formatShortDate(interview.completed_at)}.`
      : "No completed interview.",
    screened ? "Writing the report takes about 20 seconds." : null,
  ];

  return (
    <>
      <section aria-labelledby="no-report" className="bg-band-sky py-10">
        <Container className="flex flex-col gap-4">
          <h2 id="no-report" className="type-ui-title text-ink">
            No report yet
          </h2>
          <p className="type-ui-body text-ink-muted">{lines.filter(Boolean).join(" ")}</p>
          <WriteReportButton ids={ids} disabled={!screened} />
        </Container>
      </section>
      <Container className="py-8">
        <p className="type-ui-small text-ink-faint">
          A report can be written without an interview. The interview column then shows a dash and the combined scores
          equal the screening scores.
        </p>
      </Container>
    </>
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
    <>
      <ScoreBand report={report} />
      <Container className="flex flex-col gap-16 py-12 lg:flex-row lg:items-start">
        <div className="w-full lg:w-main lg:shrink-0">
          <CriteriaTable report={report} />
          <Assessment report={report} />
        </div>
        <aside className="w-full lg:w-side lg:shrink-0">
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
    </>
  );
}

export default function ReportPage({ params }: PageProps<"/roles/[roleId]/candidates/[candidateId]/report">) {
  return (
    <Suspense fallback={<Container className="pt-8 type-ui-body text-ink-faint">Loading report…</Container>}>
      <ReportView params={params} />
    </Suspense>
  );
}
