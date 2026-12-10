import { Suspense, type ReactNode } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { Container } from "@/components/ui/Container";
import { Quote } from "@/components/ui/Quote";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Signal } from "@/components/ui/Signal";

import { getRole, type RoleRead } from "../../data";
import { getLatestScreening, type ScreeningRead, type ScreeningScoreRead } from "./data";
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

/** Frame 05 sky band: weighted score, recommendation and the two actions. */
function ScoreBand({ screening }: { screening: ScreeningRead }) {
  return (
    <section aria-label="Screening result" className="bg-band-sky py-8">
      <Container className="flex flex-wrap items-center gap-12">
        <div className="flex flex-col gap-1">
          <h2 className="type-ui-label text-ink-muted">Weighted score</h2>
          <p className="flex items-baseline gap-1.5">
            <span className="type-mono-big text-ink">
              {screening.overall_score === null ? "—" : oneDecimal.format(screening.overall_score)}
            </span>
            <span className="type-mono-data text-ink-muted">/ 5</span>
          </p>
        </div>
        <div className="flex flex-col gap-2">
          <h2 className="type-ui-label text-ink-muted">Recommendation</h2>
          <Signal kind={screening.recommendation ?? "pending"} />
        </div>
        <p className="min-w-60 flex-1 type-ui-small text-ink-muted">
          Computed in code from the criterion scores and weights. The model scores each criterion; it never picks the
          outcome.
        </p>
        <div className="flex items-start gap-3">
          <RescreenButton />
          <InviteButton />
        </div>
        <div className="basis-full empty:hidden">
          <RescreenMessage />
        </div>
      </Container>
    </section>
  );
}

/** Shown in place of the band when there is no finished screening to score. */
function StatusBand({ screening }: { screening: ScreeningRead | null }) {
  let title: string;
  let body: string;
  let action: ReactNode = null;
  if (!screening) {
    title = "Not screened yet";
    body = "Screening scores the CV against the approved rubric, criterion by criterion.";
    action = <RescreenButton label="Screen now" />;
  } else if (screening.status === "queued" || screening.status === "running") {
    title = screening.status === "queued" ? "Screening is queued" : "Screening…";
    body = "This usually takes under a minute. The page updates when it is done.";
  } else {
    title = "Screening failed";
    body = screening.error ?? "The screening did not finish.";
    action = <RescreenButton />;
  }
  return (
    <section aria-label="Screening status" className="border-b border-line py-6">
      <Container className="flex flex-wrap items-center justify-between gap-6">
        <div className="flex flex-col gap-1">
          <h2 className={`type-ui-title ${screening?.status === "failed" ? "text-decline" : "text-ink"}`}>{title}</h2>
          <p className="type-ui-body text-ink-muted">{body}</p>
          <RescreenMessage />
        </div>
        {action}
      </Container>
    </section>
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
    <li className="flex flex-col gap-3 border-b border-line py-7">
      <div className="flex items-center justify-between gap-6">
        <p className="flex items-baseline gap-3">
          <span className="type-ui-title text-ink">{name}</span>
          {criterion ? (
            <span className="type-mono-small text-ink-faint">
              <span className="sr-only">Weight </span>
              {Math.round(criterion.weight * 100)}%
            </span>
          ) : null}
        </p>
        <ScoreBar score={effective} className="shrink-0" />
      </div>
      {score.score === null && score.error ? (
        <p className="type-ui-body text-decline">The agent could not score this criterion: {score.error}</p>
      ) : null}
      {score.reasoning ? <p className="type-ui-body text-ink-muted">{score.reasoning}</p> : null}
      {score.evidence.map((quote) => (
        <Quote key={quote} text={quote} caption="Exact match in CV" />
      ))}
      {overridden ? (
        <div className="flex flex-col gap-1 rounded-md bg-surface-muted px-4 py-3">
          <p className="type-ui-body-medium text-ink">
            Reviewer override ·{" "}
            {score.score === null ? "the agent gave no score" : `agent scored ${score.score}`}, you scored{" "}
            {score.reviewer_score}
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
    </li>
  );
}

async function ScreeningView({ params }: { params: Params }) {
  const ids = await params;
  const [{ role }, screeningResult] = await Promise.all([
    getRole(ids.roleId),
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
      {screening && scored ? <ScoreBand screening={screening} /> : <StatusBand screening={screening} />}
      <Container className="flex flex-col gap-16 py-12 lg:flex-row">
        <div className="w-full lg:w-main lg:shrink-0">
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
          ) : null}
        </div>
        <aside className="flex w-full flex-col gap-8 lg:w-side lg:shrink-0">
          <InvitePanel />
        </aside>
      </Container>
      {pending ? <AutoRefresh /> : null}
    </ScreeningActionsProvider>
  );
}

export default function ScreeningPage({ params }: PageProps<"/roles/[roleId]/candidates/[candidateId]">) {
  return (
    <Suspense fallback={<Container className="pt-8 type-ui-body text-ink-faint">Loading screening…</Container>}>
      <ScreeningView params={params} />
    </Suspense>
  );
}
