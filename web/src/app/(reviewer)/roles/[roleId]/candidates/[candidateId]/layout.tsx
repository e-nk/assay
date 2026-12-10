import Link from "next/link";
import { Suspense } from "react";

import { Container } from "@/components/ui/Container";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatDateTime } from "@/lib/format";

import { getRole } from "../../data";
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

/** "Screened 4 Dec, 14:20" once a screening has scores. */
function screeningSubtitle(screening: ScreeningRead | null) {
  if (!screening || (screening.status !== "completed" && screening.status !== "incomplete")) return undefined;
  return `Screened ${formatDateTime(screening.created_at)}`;
}

const percent = (weight: number) => `${Math.round(weight * 100)}%`;

/** "Written 4 Dec, 14:20 · screening 40% · interview 60%" once a report exists. */
function reportSubtitle(report: ReportRead | null) {
  if (!report) return undefined;
  return [
    `Written ${formatDateTime(report.created_at)}`,
    `screening ${percent(report.screening_weight)}`,
    `interview ${percent(report.interview_weight)}`,
  ].join(" · ");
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
        screeningSubtitle={"screening" in screeningResult ? screeningSubtitle(screeningResult.screening) : undefined}
        reportSubtitle={"report" in reportResult ? reportSubtitle(reportResult.report) : undefined}
      />
      <div aria-hidden className="h-px bg-line" />
    </>
  );
}

function HeaderSkeleton() {
  return (
    <SkeletonGroup label="Loading candidate" className="flex flex-col gap-2">
      <Skeleton className="h-4 w-72" />
      <Skeleton className="mt-1 h-11 w-96" />
      <Skeleton className="h-5 w-56" />
      <div className="flex gap-8 pt-5 pb-3.5">
        <Skeleton className="h-5 w-20" />
        <Skeleton className="h-5 w-14" />
      </div>
      <div aria-hidden className="h-px bg-line" />
    </SkeletonGroup>
  );
}

/** Breadcrumb, name, subtitle and the Screening | Report tabs, shared by frames 05, 06 and 06b. */
export default function CandidateLayout({ children, params }: LayoutProps<"/roles/[roleId]/candidates/[candidateId]">) {
  return (
    <>
      <Container className="flex flex-col gap-2 pt-10">
        <Suspense fallback={<HeaderSkeleton />}>
          <CandidateHeader params={params} />
        </Suspense>
      </Container>
      {children}
    </>
  );
}
