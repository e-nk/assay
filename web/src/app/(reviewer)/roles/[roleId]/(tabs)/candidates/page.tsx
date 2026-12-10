import Link from "next/link";
import { Suspense } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { buttonClasses } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Signal } from "@/components/ui/Signal";
import type { components } from "@/lib/api/schema";
import { formatShortDate } from "@/lib/format";

import { getCandidates, getRole, type CandidateSummary } from "../../data";
import { ScreenAllButton } from "./ScreenAllButton";

type Params = PageProps<"/roles/[roleId]/candidates">["params"];
type Decision = components["schemas"]["ReviewerDecision"];

/** Stacked on small screens; a six-column grid from lg up. */
const rowGrid = "lg:grid lg:grid-cols-[minmax(0,1fr)_150px_130px_130px_110px_12px] lg:items-center lg:gap-6";

const decisionLabels: Record<Decision, string> = { advance: "Advance", hold: "Hold", reject: "Reject" };

type Cell = { text: string; tone: string; mark: string };

/** The Interview column also carries screening progress until the candidate is screened (frame 04). */
function interviewCell(c: CandidateSummary, now: number = Date.now()): Cell {
  switch (c.status) {
    case "new":
      return { text: "New", tone: "text-ink", mark: "bg-score-empty" };
    case "screening":
      return c.latest_screening?.status === "running"
        ? { text: "Screening…", tone: "text-accent", mark: "bg-accent" }
        : { text: "Queued", tone: "text-ink-muted", mark: "bg-score-empty" };
    case "screening_failed":
      return { text: "Screening failed", tone: "text-decline", mark: "bg-decline" };
    case "screened":
      break;
  }
  const interview = c.latest_interview;
  if (!interview) return { text: "Not invited", tone: "text-ink-muted", mark: "bg-score-empty" };
  switch (interview.status) {
    case "invited":
      return Date.parse(interview.expires_at) < now
        ? { text: "Expired", tone: "text-ink-faint", mark: "bg-score-empty" }
        : { text: "Invited", tone: "text-ink", mark: "bg-accent" };
    case "in_progress":
      return { text: "In progress", tone: "text-ink", mark: "bg-hold" };
    case "completed":
      return { text: "Completed", tone: "text-ink", mark: "bg-advance" };
    case "failed":
      return { text: "Failed", tone: "text-decline", mark: "bg-decline" };
  }
}

function Count({ value, label }: { value: number; label: string }) {
  return (
    <span>
      <span className="type-mono-data text-ink">{value}</span> {label}
    </span>
  );
}

async function Toolbar({ params }: { params: Params }) {
  const { roleId } = await params;
  const [{ role }, { candidates }] = await Promise.all([getRole(roleId), getCandidates(roleId)]);
  const list = candidates ?? [];
  const screened = list.filter((c) => c.status === "screened").length;
  const interviewed = list.filter((c) => c.latest_interview?.status === "completed").length;
  const queued = list.some((c) => c.status === "new" || c.status === "screening_failed");
  const approved = role?.status === "rubric_approved";

  return (
    <div className="flex flex-col gap-4 pt-10 pb-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        {candidates ? (
          <p className="flex items-center gap-3 type-ui-small text-ink-muted">
            <Count value={list.length} label={list.length === 1 ? "candidate" : "candidates"} />
            <span aria-hidden className="text-line">
              |
            </span>
            <Count value={screened} label="screened" />
            <span aria-hidden className="text-line">
              |
            </span>
            <Count value={interviewed} label="interviewed" />
          </p>
        ) : (
          <span />
        )}
        <div className="flex flex-wrap items-start gap-3">
          <ScreenAllButton roleId={roleId} disabled={!approved || !queued} />
          <Link href={`/roles/${roleId}/candidates/new`} className={buttonClasses("primary")}>
            Add candidate
          </Link>
        </div>
      </div>
      {approved ? null : (
        <p className="rounded-md bg-band-lavender px-4 py-3 type-ui-small text-ink">
          Approve the rubric to start screening.
        </p>
      )}
    </div>
  );
}

function Chevron() {
  return (
    <span
      aria-hidden
      className="block size-2 -rotate-45 border-r-[1.5px] border-b-[1.5px] border-ink-faint transition-transform group-hover:translate-x-0.5 group-hover:border-ink"
    />
  );
}

async function CandidatesList({ params }: { params: Params }) {
  const { roleId } = await params;
  const { candidates, error } = await getCandidates(roleId);

  if (error) {
    return (
      <p role="alert" className="type-ui-body text-decline">
        {error.message}
      </p>
    );
  }

  if (candidates.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-line px-6 py-20 text-center">
        <p className="type-ui-title text-ink">No candidates yet</p>
        <p className="max-w-sm type-ui-body text-ink-muted">Add a CV to screen it against the rubric.</p>
        <Link href={`/roles/${roleId}/candidates/new`} className={buttonClasses("primary", "mt-2")}>
          Add candidate
        </Link>
      </div>
    );
  }

  const pending = candidates.some((c) => c.status === "screening");

  return (
    <>
      <div className="overflow-hidden rounded-lg border border-line">
        <div
          aria-hidden
          className={`${rowGrid} hidden border-b border-line bg-surface-muted px-6 py-3 type-ui-label text-ink-faint lg:grid`}
        >
          <span>Candidate</span>
          <span>Screening</span>
          <span>Recommendation</span>
          <span>Interview</span>
          <span>Report</span>
          <span />
        </div>
        <ul aria-label="Candidates">
          {candidates.map((c) => {
            const screening = c.latest_screening;
            const interview = interviewCell(c);
            const report = c.latest_report;
            return (
              <li
                key={c.id}
                className={`${rowGrid} group relative flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-line px-5 py-4.5 last:border-b-0 hover:bg-surface-muted lg:px-6`}
              >
                <span className="flex w-full min-w-0 flex-col gap-1 pr-6 lg:w-auto lg:pr-0">
                  {/* Stretched over the row; the report link sits above it. */}
                  <Link
                    href={`/roles/${roleId}/candidates/${c.id}`}
                    className="truncate type-ui-title text-ink after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:-outline-offset-2 focus-visible:after:outline-accent"
                  >
                    {c.name}
                  </Link>
                  <span className="truncate type-ui-small text-ink-muted">
                    {c.email ? `${c.email} · ` : ""}Added <time dateTime={c.created_at}>{formatShortDate(c.created_at)}</time>
                  </span>
                </span>
                <ScoreBar score={screening?.overall_score} />
                <Signal kind={screening?.recommendation ?? "pending"} />
                <span className={`flex items-center gap-2 type-ui-small ${interview.tone}`}>
                  <span aria-hidden className={`size-2 shrink-0 ${interview.mark}`} />
                  {interview.text}
                </span>
                <span className="type-ui-small">
                  {report ? (
                    <span className="flex flex-col gap-0.5">
                      <Link
                        href={`/roles/${roleId}/candidates/${c.id}/report`}
                        className="relative z-10 self-start font-medium text-accent hover:underline"
                      >
                        View report
                      </Link>
                      {report.decision ? (
                        <span className="text-ink-muted">Decided: {decisionLabels[report.decision]}</span>
                      ) : (
                        <span className="text-ink-faint">No decision</span>
                      )}
                    </span>
                  ) : (
                    <span className="text-ink-faint">—</span>
                  )}
                </span>
                <span className="absolute top-7 right-5 lg:static">
                  <Chevron />
                </span>
              </li>
            );
          })}
        </ul>
      </div>
      {pending ? <AutoRefresh /> : null}
    </>
  );
}

function ListSkeleton() {
  return (
    <SkeletonGroup label="Loading candidates" className="overflow-hidden rounded-lg border border-line">
      <div className="border-b border-line bg-surface-muted px-6 py-3.5">
        <Skeleton className="h-3 w-20" />
      </div>
      {Array.from({ length: 4 }, (_, i) => (
        <div key={i} className={`${rowGrid} flex flex-col gap-3 border-b border-line px-5 py-5 last:border-b-0 lg:px-6`}>
          <span className="flex flex-col gap-2">
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-3.5 w-1/3" />
          </span>
          <Skeleton className="h-3.5 w-28" />
          <Skeleton className="h-4 w-20" />
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-20" />
          <span />
        </div>
      ))}
    </SkeletonGroup>
  );
}

export default function CandidatesPage({ params }: PageProps<"/roles/[roleId]/candidates">) {
  return (
    <Container>
      <Suspense
        fallback={
          <div className="flex items-center justify-between pt-10 pb-6">
            <Skeleton className="h-5 w-64" />
            <Skeleton className="h-11 w-72 rounded-md" />
          </div>
        }
      >
        <Toolbar params={params} />
      </Suspense>
      <Suspense fallback={<ListSkeleton />}>
        <CandidatesList params={params} />
      </Suspense>
    </Container>
  );
}
