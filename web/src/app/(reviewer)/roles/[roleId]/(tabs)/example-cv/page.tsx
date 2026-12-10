import Link from "next/link";
import { Suspense, type ReactNode } from "react";

import { AutoRefresh } from "@/components/ui/AutoRefresh";
import { buttonClasses, Spinner } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { Quote } from "@/components/ui/Quote";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { formatDateTime } from "@/lib/format";

import { getRole, type RubricRead } from "../../data";
import { getExampleCv, type ExampleCV } from "./data";
import { WriteExampleButton } from "./WriteExampleButton";

type Params = PageProps<"/roles/[roleId]/example-cv">["params"];
type Criterion = RubricRead["content"]["criteria"][number];
type Score = ExampleCV["scores"][number];

const overallFormat = new Intl.NumberFormat("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** 03d: one 720 px column under the tabs. */
function StateColumn({ children }: { children: ReactNode }) {
  return (
    <Container className="py-16">
      <div className="flex max-w-candidate flex-col items-start gap-5">{children}</div>
    </Container>
  );
}

function Intro() {
  return (
    <>
      <h2 className="type-display-m text-ink">No example CV yet</h2>
      <p className="type-ui-body text-ink-muted">
        Assay can write a fictional CV built to score top marks on this rubric, then screen it like a real candidate.
        You see what strong evidence looks like for each criterion, and any criterion that still scores low is flagged
        as too vague.
      </p>
    </>
  );
}

function NoRubric({ roleId }: { roleId: string }) {
  return (
    <StateColumn>
      <h2 className="type-display-m text-ink">No example CV yet</h2>
      <p className="type-ui-body text-ink-muted">
        Approve the rubric first. The example is written from the approved version.
      </p>
      <Link href={`/roles/${roleId}`} className={buttonClasses("secondary")}>
        Go to the rubric
      </Link>
    </StateColumn>
  );
}

/** 03d pending: the disabled button look, polled every 3 seconds until completed or failed. */
function Pending({ example }: { example: ExampleCV }) {
  return (
    <StateColumn>
      <AutoRefresh />
      <h2 className="type-display-m text-ink">Writing the example CV</h2>
      <p className="type-ui-body text-ink-muted">
        Assay is writing a fictional CV for this rubric, then screening it like a real candidate.
      </p>
      <div role="status" className="flex flex-wrap items-center gap-4">
        <span aria-hidden className={buttonClasses("primary", "cursor-progress opacity-45")}>
          <Spinner />
          {example.status === "queued" ? "Queued…" : "Writing and screening…"}
        </span>
        <span className="sr-only">{example.status === "queued" ? "Queued" : "Writing and screening"}.</span>
        <p className="type-ui-small text-ink-muted">Takes about a minute. You can leave this page.</p>
      </div>
    </StateColumn>
  );
}

function Failed({ roleId, example }: { roleId: string; example: ExampleCV }) {
  return (
    <StateColumn>
      <h2 className="type-display-m text-ink">The example CV couldn’t be written</h2>
      <p role="alert" className="type-ui-small text-decline">
        {example.error ?? "The agent stopped without a reason."} Try again.
      </p>
      <WriteExampleButton roleId={roleId} label="Try again" variant="secondary" />
    </StateColumn>
  );
}

/** The lavender rubric-check band when criteria scored below 4, or one line when none did. */
function RubricCheck({ roleId, weak, total }: { roleId: string; weak: number; total: number }) {
  if (weak === 0) {
    return (
      <Container className="pt-10">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-line pb-6">
          <p className="flex items-center gap-2.5 type-ui-body text-ink">
            <span aria-hidden className="size-2 shrink-0 bg-advance" />
            Every criterion scored 4 or more. The rubric’s wording works for the screener.
          </p>
          <WriteExampleButton roleId={roleId} label="Write a new example" variant="ghost" />
        </div>
      </Container>
    );
  }
  return (
    <section aria-label="Rubric check" className="bg-band-lavender py-7">
      <Container className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between lg:gap-12">
        <div className="flex max-w-[640px] flex-col gap-1.5">
          <h2 className="type-ui-title text-ink">
            Rubric check: {weak} of {total} criteria scored below 4 on this example
          </h2>
          <p className="type-ui-body text-ink-muted">
            This CV was written to score top marks. When a criterion still scores low, its wording is probably too vague
            for the screener to recognise strong evidence. Consider asking for changes to the rubric.
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap items-start gap-3">
          <Link href={`/roles/${roleId}`} className={buttonClasses("secondary")}>
            Request rubric changes
          </Link>
          <WriteExampleButton roleId={roleId} label="Write a new example" variant="ghost" />
        </div>
      </Container>
    </section>
  );
}

function Chevron() {
  return (
    <span
      aria-hidden
      className="block size-2 shrink-0 rotate-45 border-r-[1.5px] border-b-[1.5px] border-current text-ink-faint transition-transform group-open:-rotate-135"
    />
  );
}

/** One criterion: name, ScoreBar and the weak mark; quotes and reasoning on expand. */
function ScoreRow({
  criterion,
  score,
  weak,
}: {
  criterion: Pick<Criterion, "name">;
  score: Score | undefined;
  weak: boolean;
}) {
  return (
    <li className="border-b border-line">
      <details className="group">
        <summary className="flex cursor-pointer list-none flex-col gap-1.5 py-3.5 [&::-webkit-details-marker]:hidden">
          <span className="flex items-center justify-between gap-4">
            <span className="min-w-0 type-ui-body-medium text-ink">{criterion.name}</span>
            <span className="flex shrink-0 items-center gap-3">
              <ScoreBar score={score?.score} />
              <Chevron />
            </span>
          </span>
          {weak ? (
            <span className="flex items-center gap-2 type-ui-small text-hold">
              <span aria-hidden className="size-2 shrink-0 bg-hold" />
              Below 4 on a top-scoring CV
            </span>
          ) : null}
        </summary>
        <div className="flex flex-col gap-4 pb-5">
          {score?.error ? <p className="type-ui-small text-decline">{score.error}</p> : null}
          {score?.reasoning ? <p className="type-ui-small text-ink-muted">{score.reasoning}</p> : null}
          {score && score.evidence.length > 0 ? (
            score.evidence.map((quote, i) => <Quote key={i} text={quote} caption="Exact match in CV" />)
          ) : (
            <p className="type-ui-small text-ink-faint">No quotes for this criterion.</p>
          )}
        </div>
      </details>
    </li>
  );
}

function Completed({ roleId, example, rubric }: { roleId: string; example: ExampleCV; rubric: RubricRead | null }) {
  // Without the rubric, fall back to the ids so the scores still show.
  const criteria: Pick<Criterion, "id" | "name">[] =
    rubric?.content.criteria ?? example.scores.map((s) => ({ id: s.criterion_id, name: s.criterion_id }));
  const scores = new Map(example.scores.map((s) => [s.criterion_id, s]));
  const weak = new Set(example.weak_criteria);

  return (
    <>
      <RubricCheck roleId={roleId} weak={weak.size} total={criteria.length} />
      <Container className="flex flex-col gap-12 py-12 lg:grid lg:grid-cols-[minmax(0,1fr)_336px] lg:items-start lg:gap-16">
        <section aria-labelledby="example-cv-label" className="flex min-w-0 flex-col gap-3">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
            <h2 id="example-cv-label" className="type-ui-label text-ink-faint">
              Illustrative CV · not a real person
            </h2>
            <p className="type-ui-small text-ink-faint">
              Written {formatDateTime(example.created_at)}
              {rubric ? ` · rubric v${rubric.version}` : ""}
            </p>
          </div>
          <div className="rounded-lg border border-line bg-bg px-6 py-7 sm:px-10 sm:py-9">
            <p className="type-ui-body break-words whitespace-pre-wrap text-ink">{example.cv_text}</p>
          </div>
          <p className="type-ui-small text-ink-faint">
            Fictional by design: no real employers, schools or personal details.
          </p>
        </section>

        <section aria-labelledby="screener-label" className="flex flex-col lg:sticky lg:top-8">
          <h2 id="screener-label" className="type-ui-label text-ink-faint">
            How the screener scored it
          </h2>
          <p className="flex items-baseline gap-1.5 border-b border-line pt-3 pb-4">
            <span className="type-mono-big text-ink">
              {example.overall_score === null ? "—" : overallFormat.format(example.overall_score)}
            </span>
            <span className="type-mono-data text-ink-muted">/ 5 weighted</span>
          </p>
          <ul className="flex flex-col">
            {criteria.map((c) => (
              <ScoreRow key={c.id} criterion={c} score={scores.get(c.id)} weak={weak.has(c.id)} />
            ))}
          </ul>
          <p className="pt-3.5 type-ui-small text-ink-faint">Open a criterion to see the quotes the screener used.</p>
        </section>
      </Container>
    </>
  );
}

async function ExampleBody({ params }: { params: Params }) {
  const { roleId } = await params;
  const [{ role }, result] = await Promise.all([getRole(roleId), getExampleCv(roleId)]);

  if (result.kind === "no-rubric") return <NoRubric roleId={roleId} />;
  if (result.kind === "error") {
    return (
      <StateColumn>
        <p role="alert" className="type-ui-body text-decline">
          {result.error.message}
        </p>
      </StateColumn>
    );
  }
  if (result.kind === "none") {
    return (
      <StateColumn>
        <Intro />
        <WriteExampleButton roleId={roleId} label="Write example CV" />
      </StateColumn>
    );
  }

  const { example } = result;
  switch (example.status) {
    case "queued":
    case "running":
      return <Pending example={example} />;
    case "failed":
      return <Failed roleId={roleId} example={example} />;
    case "completed": {
      // Scores map to names through the rubric the example was written for.
      const rubric =
        role?.rubrics.find((r) => r.id === example.rubric_id) ??
        role?.rubrics.find((r) => r.status === "approved") ??
        null;
      return <Completed roleId={roleId} example={example} rubric={rubric} />;
    }
  }
}

function ExampleSkeleton() {
  return (
    <Container className="py-12">
      <SkeletonGroup
        label="Loading example CV"
        className="flex flex-col gap-12 lg:grid lg:grid-cols-[minmax(0,1fr)_336px] lg:gap-16"
      >
        <div className="flex flex-col gap-3">
          <Skeleton className="h-4 w-56" />
          <Skeleton className="h-96 w-full rounded-lg" />
        </div>
        <div className="flex flex-col gap-4">
          <Skeleton className="h-4 w-48" />
          <Skeleton className="h-11 w-28" />
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-6 w-full" />
          ))}
        </div>
      </SkeletonGroup>
    </Container>
  );
}

export default function ExampleCvPage({ params }: PageProps<"/roles/[roleId]/example-cv">) {
  return (
    <Suspense fallback={<ExampleSkeleton />}>
      <ExampleBody params={params} />
    </Suspense>
  );
}
