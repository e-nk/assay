import Link from "next/link";
import { Suspense } from "react";

import { Container } from "@/components/ui/Container";
import { countWord, formatDateTime } from "@/lib/format";

import { getRole, type RoleRead } from "../../data";
import { CandidateSubtitleAndTabs } from "./CandidateHeader";
import { getCandidate, getLatestReport, getLatestScreening, type ReportRead, type ScreeningRead } from "./data";

type Params = LayoutProps<"/roles/[roleId]/candidates/[candidateId]">["params"];

function Separator() {
  return (
    <span aria-hidden className="px-2">
      /
    </span>
  );
}

function Breadcrumb({ roleId, roleTitle }: { roleId: string; roleTitle?: string }) {
  return (
    <p className="type-ui-small text-ink-muted">
      <Link href="/roles" className="hover:text-accent">
        Roles
      </Link>
      <Separator />
      <Link href={`/roles/${roleId}`} className="hover:text-accent">
        {roleTitle ?? "Role"}
      </Link>
      <Separator />
      <Link href={`/roles/${roleId}/candidates`} className="hover:text-accent">
        Candidates
      </Link>
    </p>
  );
}

/** Frame 05: "Screened 4 Dec, 14:20 against rubric v2 · six criteria · every score backed by a quote from the CV". */
function screeningSubtitle(role: RoleRead | undefined, screening: ScreeningRead | null) {
  if (!screening || (screening.status !== "completed" && screening.status !== "incomplete")) return undefined;
  const rubric = role?.rubrics.find((r) => r.id === screening.rubric_id);
  const allQuoted = screening.scores.every((s) => s.score === null || s.evidence.length > 0);
  return [
    `Screened ${formatDateTime(screening.created_at)}${rubric ? ` against rubric v${rubric.version}` : ""}`,
    `${countWord(screening.scores.length).toLowerCase()} criteria`,
    allQuoted ? "every score backed by a quote from the CV" : null,
  ]
    .filter(Boolean)
    .join(" · ");
}

const percent = (weight: number) => `${Math.round(weight * 100)}%`;

/** Frame 06 once written; frame 06b before. The weights come only with a report, so 06b names no percentages. */
function reportSubtitle(report: ReportRead | null) {
  if (!report) return "Combines the screening and the interview into one recommendation, with checked quotes.";
  return [
    `Written ${formatDateTime(report.created_at)}`,
    `screening ${percent(report.screening_weight)}`,
    `interview ${percent(report.interview_weight)}`,
    report.narrative ? "every quote below is checked against the CV or transcript" : null,
  ]
    .filter(Boolean)
    .join(" · ");
}

async function CandidateHeader({ params }: { params: Params }) {
  const { roleId, candidateId } = await params;
  const [{ role }, candidateResult, screeningResult, reportResult] = await Promise.all([
    getRole(roleId),
    getCandidate(roleId, candidateId),
    getLatestScreening(roleId, candidateId),
    getLatestReport(roleId, candidateId),
  ]);
  const name = "candidate" in candidateResult ? candidateResult.candidate.name : "Candidate";
  return (
    <>
      <Breadcrumb roleId={roleId} roleTitle={role?.title} />
      <h1 className="type-display-l text-ink">{name}</h1>
      {"error" in candidateResult ? (
        <p role="alert" className="type-ui-body text-decline">
          {candidateResult.error.message}
        </p>
      ) : null}
      <CandidateSubtitleAndTabs
        base={`/roles/${roleId}/candidates/${candidateId}`}
        screeningSubtitle={"screening" in screeningResult ? screeningSubtitle(role, screeningResult.screening) : undefined}
        reportSubtitle={"report" in reportResult ? reportSubtitle(reportResult.report) : undefined}
      />
      <div aria-hidden className="h-px bg-line" />
    </>
  );
}

/** Breadcrumb, name, subtitle and the Screening | Report tabs, shared by frames 05, 06 and 06b. */
export default function CandidateLayout({ children, params }: LayoutProps<"/roles/[roleId]/candidates/[candidateId]">) {
  return (
    <>
      <Container className="flex flex-col gap-2 pt-10">
        <Suspense fallback={<p className="type-ui-body text-ink-faint">Loading candidate…</p>}>
          <CandidateHeader params={params} />
        </Suspense>
      </Container>
      {children}
    </>
  );
}
