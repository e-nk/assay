import { Suspense, type ReactNode } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { Container } from "@/components/ui/Container";
import { Quote } from "@/components/ui/Quote";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Signal } from "@/components/ui/Signal";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatShortDate } from "@/lib/format";

import { getRole, type RoleRead } from "../../data";
import { getCandidate, getLatestScreening, type CandidateRead, type ScreeningRead, type ScreeningScoreRead } from "./data";
import {
  InviteButton,
  InvitePanel,
  OverrideControl,
  RescreenButton,
  RescreenMessage,
  ScreeningActionsProvider,
} from "./ScreeningControls";

type Params = PageProps<"/roles/[roleId]/candidates/[candidateId]">["params"];
type Ids = { roleId: string; candidateId: string };
type Criterion = RoleRead["rubrics"][number]["content"]["criteria"][number];

const oneDecimal = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });

function Card({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section aria-label={label} className="flex flex-col gap-4 rounded-lg border border-line p-6">
      <h2 className="type-ui-label text-ink-faint">{label}</h2>
      {children}
    </section>
  );
}

/** Score, recommendation and the next actions. Adapts to where the screening stands. */
function ScreeningCard({ screening, email }: { screening: ScreeningRead | null; email: string | null }) {
  const scored = screening?.status === "completed" || screening?.status === "incomplete";

  if (screening && scored) {
    return (
      <Card label="Screening">
        <div className="flex items-end justify-between gap-4">
          <p className="flex items-baseline gap-1.5">
            <span className="type-mono-big text-ink">
              {screening.overall_score === null ? "—" : oneDecimal.format(screening.overall_score)}
            </span>
            <span className="type-mono-data text-ink-muted">/ 5</span>
          </p>
          <Signal kind={screening.recommendation ?? "pending"} />
        </div>
        {screening.status === "incomplete" ? (
          <p className="type-ui-small text-hold">Some criteria couldn’t be scored.</p>
        ) : null}
        <div className="flex flex-col gap-2 border-t border-line pt-4">
          <InviteButton block email={email} />
          <RescreenButton block />
          <RescreenMessage />
        </div>
      </Card>
    );
  }

  let title: string;
  let body: string | null = null;
  let action: ReactNode = null;
  let tone = "text-ink";
  if (!screening) {
    title = "Not screened";
    action = <RescreenButton label="Screen now" block primary />;
  } else if (screening.status === "queued") {
    title = "Queued";
    body = "Usually done within a minute.";
  } else if (screening.status === "running") {
    title = "Screening…";
    tone = "text-accent";
    body = "Usually done within a minute.";
  } else {
    title = "Screening failed";
    tone = "text-decline";
    body = screening.error;
    action = <RescreenButton label="Try again" block />;
  }
  return (
    <Card label="Screening">
      <div className="flex flex-col gap-1">
        <p className={`type-ui-title ${tone}`}>{title}</p>
        {body ? <p className="type-ui-small text-ink-muted">{body}</p> : null}
      </div>
      {action ? (
        <div className="flex flex-col gap-2">
          {action}
          <RescreenMessage />
        </div>
      ) : null}
    </Card>
  );
}

function CandidateCard({ candidate }: { candidate: CandidateRead }) {
  return (
    <Card label="Candidate">
      <dl className="flex flex-col gap-2 type-ui-small">
        <div className="flex justify-between gap-4">
          <dt className="text-ink-muted">Email</dt>
          <dd className="min-w-0 truncate text-ink">
            {candidate.email ? (
              <a href={`mailto:${candidate.email}`} className="hover:text-accent">
                {candidate.email}
              </a>
            ) : (
              <span className="text-ink-faint">—</span>
            )}
          </dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-ink-muted">Added</dt>
          <dd className="text-ink">{formatShortDate(candidate.created_at)}</dd>
        </div>
      </dl>
      <details className="group border-t border-line pt-4">
        <summary className="flex cursor-pointer list-none items-center justify-between type-ui-body-medium text-ink hover:text-accent [&::-webkit-details-marker]:hidden">
          CV
          <Chevron />
        </summary>
        <p className="mt-3 max-h-96 overflow-y-auto rounded-md bg-surface-muted p-4 whitespace-pre-wrap type-ui-small text-ink">
          {candidate.cv_text}
        </p>
      </details>
    </Card>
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

function CriterionRow({
  ids,
  screening,
  criterion,
  score,
}: {
  ids: Ids;
  screening: ScreeningRead;
  criterion: Criterion | undefined;
  score: ScreeningScoreRead;
}) {
  const name = criterion?.name ?? score.criterion_id;
  const effective = score.reviewer_score ?? score.score;
  const overridden = score.reviewer_score !== null;
  return (
    <li className="border-b border-line">
      <details className="group">
        <summary className="flex cursor-pointer list-none items-center gap-4 py-4 [&::-webkit-details-marker]:hidden">
          <span className="min-w-0 flex-1 type-ui-body-medium text-ink group-hover:text-accent sm:truncate">{name}</span>
          {overridden ? <span className="type-ui-small text-accent">Edited</span> : null}
          {criterion ? (
            <span className="hidden w-10 shrink-0 text-right type-mono-small text-ink-faint sm:inline">
              <span className="sr-only">Weight </span>
              {Math.round(criterion.weight * 100)}%
            </span>
          ) : null}
          <ScoreBar score={effective} className="shrink-0 justify-end sm:w-32" />
          <span className="flex w-4 justify-end text-ink-faint">
            <Chevron />
          </span>
        </summary>
        <div className="flex flex-col gap-4 pb-6">
          {score.score === null && score.error ? (
            <p className="type-ui-body text-decline">Couldn’t score this criterion: {score.error}</p>
          ) : null}
          {score.reasoning ? <p className="type-ui-body text-ink-muted">{score.reasoning}</p> : null}
          {score.evidence.map((quote) => (
            <Quote key={quote} text={quote} caption="From CV" />
          ))}
          {overridden ? (
            <div className="flex flex-col gap-1 rounded-md bg-surface-muted px-4 py-3">
              <p className="type-ui-body-medium text-ink">
                Edited from {score.score === null ? "no score" : score.score} to {score.reviewer_score}
              </p>
              <p className="type-ui-small text-ink-muted">
                {[score.reviewer_note ? `“${score.reviewer_note}”` : null, score.reviewed_by].filter(Boolean).join(" · ")}
              </p>
            </div>
          ) : null}
          <OverrideControl
            ids={{ ...ids, screeningId: screening.id, criterionId: score.criterion_id }}
            criterionName={name}
            current={effective}
          />
        </div>
      </details>
    </li>
  );
}

function CriteriaSkeleton({ rows = 6 }: { rows?: number }) {
  return (
    <SkeletonGroup label="Loading criteria">
      <ul>
        {Array.from({ length: rows }, (_, i) => (
          <li key={i} className="flex items-center gap-4 border-b border-line py-5">
            <Skeleton className="h-4 max-w-64 flex-1" />
            <Skeleton className="ml-auto h-3 w-8" />
            <Skeleton className="h-3.5 w-32" />
          </li>
        ))}
      </ul>
    </SkeletonGroup>
  );
}

async function ScreeningView({ params }: { params: Params }) {
  const ids = await params;
  const [{ role }, candidateResult, screeningResult] = await Promise.all([
    getRole(ids.roleId),
    getCandidate(ids.roleId, ids.candidateId),
    getLatestScreening(ids.roleId, ids.candidateId),
  ]);

  if ("error" in screeningResult) {
    return (
      <Container className="pt-8">
        <p role="alert" className="type-ui-body text-decline">
          {screeningResult.error.message}
        </p>
      </Container>
    );
  }

  const { screening } = screeningResult;
  const scored = screening?.status === "completed" || screening?.status === "incomplete";
  const pending = screening?.status === "queued" || screening?.status === "running";
  const rubric = role?.rubrics.find((r) => r.id === screening?.rubric_id);
  const criteria = new Map(rubric?.content.criteria.map((c) => [c.id, c]));
  // Keep the rubric's order, not the order scores were stored in.
  const order = rubric?.content.criteria.map((c) => c.id) ?? [];
  const scores = [...(screening?.scores ?? [])].sort(
    (a, b) => order.indexOf(a.criterion_id) - order.indexOf(b.criterion_id),
  );

  return (
    <ScreeningActionsProvider ids={ids}>
      <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
        <div className="w-full lg:w-main lg:shrink-0">
          <div className="flex items-baseline justify-between border-b border-line pb-3">
            <h2 className="type-ui-title text-ink">Criteria</h2>
            {rubric ? <p className="type-ui-small text-ink-faint">Rubric v{rubric.version}</p> : null}
          </div>
          {screening && scored ? (
            <ul>
              {scores.map((s) => (
                <CriterionRow
                  key={s.criterion_id}
                  ids={ids}
                  screening={screening}
                  criterion={criteria.get(s.criterion_id)}
                  score={s}
                />
              ))}
            </ul>
          ) : pending ? (
            <CriteriaSkeleton />
          ) : (
            <p className="py-10 text-center type-ui-body text-ink-faint">
              {screening ? "No scores from this screening." : "Scores appear here once the CV is screened."}
            </p>
          )}
        </div>
        <aside className="flex w-full flex-col gap-4 max-lg:order-first lg:sticky lg:top-8 lg:w-side lg:shrink-0">
          <ScreeningCard
            screening={screening}
            email={"candidate" in candidateResult ? candidateResult.candidate.email : null}
          />
          <InvitePanel />
          {"candidate" in candidateResult ? <CandidateCard candidate={candidateResult.candidate} /> : null}
        </aside>
      </Container>
      {pending ? <AutoRefresh /> : null}
    </ScreeningActionsProvider>
  );
}

function ScreeningSkeleton() {
  return (
    <Container className="flex flex-col gap-12 py-10 lg:flex-row lg:items-start lg:gap-16">
      <div className="w-full lg:w-main lg:shrink-0">
        <div className="border-b border-line pb-3">
          <Skeleton className="h-5 w-20" />
        </div>
        <CriteriaSkeleton />
      </div>
      <SkeletonGroup label="Loading screening" className="flex w-full flex-col gap-4 lg:w-side lg:shrink-0">
        <div className="flex flex-col gap-4 rounded-lg border border-line p-6">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-11 w-24" />
          <Skeleton className="h-10 w-full rounded-md" />
          <Skeleton className="h-10 w-full rounded-md" />
        </div>
        <div className="flex flex-col gap-3 rounded-lg border border-line p-6">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-2/3" />
        </div>
      </SkeletonGroup>
    </Container>
  );
}

export default function ScreeningPage({ params }: PageProps<"/roles/[roleId]/candidates/[candidateId]">) {
  return (
    <Suspense fallback={<ScreeningSkeleton />}>
      <ScreeningView params={params} />
    </Suspense>
  );
}
