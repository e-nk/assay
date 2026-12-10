import Link from "next/link";
import { Suspense } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { buttonClasses } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Signal } from "@/components/ui/Signal";
import type { components } from "@/lib/api/schema";
import { formatShortDate } from "@/lib/format";

import { getCandidates, getRole, type CandidateSummary } from "../../data";
import { ScreenAllButton } from "./ScreenAllButton";

type Params = PageProps<"/roles/[roleId]/candidates">["params"];
type Decision = components["schemas"]["ReviewerDecision"];

// 330 / 190 / 180 / 210 / 210 of 1120 px (frame 04).
const columns = [
  { label: "Candidate", width: "w-[29.4643%]" },
  { label: "Screening", width: "w-[16.9643%]" },
  { label: "Recommendation", width: "w-[16.0714%]" },
  { label: "Interview", width: "w-[18.75%]" },
  { label: "Report", width: "w-[18.75%]" },
];

const decisionLabels: Record<Decision, string> = { advance: "Advance", hold: "Hold", reject: "Reject" };

/** The Interview column also carries screening progress until the candidate is screened (frame 04). */
function interviewCell(c: CandidateSummary, now: number = Date.now()): { text: string; tone: string } {
  switch (c.status) {
    case "new":
      return { text: "New", tone: "text-ink" };
    case "screening":
      return c.latest_screening?.status === "running"
        ? { text: "Screening…", tone: "text-accent" }
        : { text: "Queued", tone: "text-ink" };
    case "screening_failed":
      return { text: "Screening failed", tone: "text-decline" };
    case "screened":
      break;
  }
  const interview = c.latest_interview;
  if (!interview) return { text: "Not invited", tone: "text-ink" };
  switch (interview.status) {
    case "invited":
      return Date.parse(interview.expires_at) < now
        ? { text: "Expired", tone: "text-ink-faint" }
        : { text: "Invited", tone: "text-ink" };
    case "in_progress":
      return { text: "In progress", tone: "text-ink" };
    case "completed":
      return { text: "Completed", tone: "text-ink" };
    case "failed":
      return { text: "Failed", tone: "text-decline" };
  }
}

function plural(n: number, word: string) {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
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
    <div className="flex flex-wrap items-start justify-between gap-6 pt-8 pb-2">
      <p className="self-center type-ui-body text-ink-muted">
        {candidates
          ? `${plural(list.length, "candidate")} · ${screened} screened · ${interviewed} interviewed`
          : null}
        {approved ? null : <span className="block type-ui-small">Screening starts once the rubric is approved.</span>}
      </p>
      <div className="flex items-start gap-3">
        <ScreenAllButton roleId={roleId} disabled={!approved || !queued} />
        <Link href={`/roles/${roleId}/candidates/new`} className={buttonClasses("primary")}>
          Add candidate
        </Link>
      </div>
    </div>
  );
}

async function CandidatesTable({ params }: { params: Params }) {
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
      <p className="border-t border-line pt-6 type-ui-body text-ink-muted">
        No candidates yet. Add one, then screen them against the approved rubric.
      </p>
    );
  }

  const pending = candidates.some((c) => c.status === "screening");

  return (
    <>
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
          {candidates.map((c) => {
            const screening = c.latest_screening;
            const interview = interviewCell(c);
            const report = c.latest_report;
            return (
              <tr key={c.id} className="relative border-b border-line hover:bg-surface-muted">
                <th scope="row" className="py-4.5 pr-6 text-left font-normal">
                  <span className="flex flex-col gap-1">
                    <Link
                      href={`/roles/${roleId}/candidates/${c.id}`}
                      className="truncate type-ui-title text-ink after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-accent"
                    >
                      {c.name}
                    </Link>
                    <span className="type-ui-small text-ink-muted">
                      Added <time dateTime={c.created_at}>{formatShortDate(c.created_at)}</time>
                    </span>
                  </span>
                </th>
                <td className="py-4.5">
                  <ScoreBar score={screening?.overall_score} />
                </td>
                <td className="py-4.5">
                  <Signal kind={screening?.recommendation ?? "pending"} />
                </td>
                <td className={`py-4.5 type-ui-small ${interview.tone}`}>{interview.text}</td>
                <td className="py-4.5 type-ui-small">
                  {report ? (
                    <span className="flex flex-col gap-1">
                      {/* Sits above the row's stretched name link so it gets its own clicks. */}
                      <Link
                        href={`/roles/${roleId}/candidates/${c.id}/report`}
                        className="relative z-10 self-start text-accent hover:underline"
                      >
                        View report
                      </Link>
                      {report.decision ? (
                        <span className="text-ink-muted">Decided: {decisionLabels[report.decision]}</span>
                      ) : null}
                    </span>
                  ) : (
                    <span className="text-ink-faint">—</span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {pending ? <AutoRefresh /> : null}
    </>
  );
}

export default function CandidatesPage({ params }: PageProps<"/roles/[roleId]/candidates">) {
  return (
    <Container>
      <Suspense fallback={<div className="h-24" />}>
        <Toolbar params={params} />
      </Suspense>
      <div className="py-2">
        <Suspense fallback={<p className="py-3 type-ui-body text-ink-faint">Loading candidates…</p>}>
          <CandidatesTable params={params} />
        </Suspense>
      </div>
    </Container>
  );
}
