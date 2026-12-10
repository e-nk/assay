/**
 * The landing page sections that show Assay is an agent: an example run log,
 * the four jobs it does with the reviewer's part in each, and the eval results
 * from the README.
 */

type RunStep = {
  time: string;
  actor: string;
  text: string;
  state: "done" | "you" | "active" | "next";
};

const run: RunStep[] = [
  {
    time: "00:00",
    actor: "Rubric builder",
    text: "Read the job description. Drafted 5 weighted criteria.",
    state: "done",
  },
  { time: "00:41", actor: "You", text: "Approved rubric v1.", state: "you" },
  { time: "02:10", actor: "Screener", text: "Scored 12 CVs. Every score quotes the CV word for word.", state: "done" },
  {
    time: "02:11",
    actor: "Screener",
    text: "Rejected 2 quotes that weren’t in the CV and re-scored those criteria.",
    state: "done",
  },
  { time: "09:26", actor: "You", text: "Sent interview invites to the top 4.", state: "you" },
  {
    time: "now",
    actor: "Interviewer",
    text: "Asking Amara question 3 of 5, on the criterion her CV showed least about.",
    state: "active",
  },
  { time: "", actor: "Report writer", text: "Combine screening and interview, quote both, recommend.", state: "next" },
];

const jobs = [
  {
    step: "01",
    title: "Rubric",
    agent: "Drafts 3 to 7 weighted criteria from your job description, with what counts as evidence.",
    you: "Approve it, or ask for changes and it redrafts.",
  },
  {
    step: "02",
    title: "Screening",
    agent: "Scores every CV against each criterion. A score without a real quote is rejected.",
    you: "Check the quotes. Override any score with a note.",
  },
  {
    step: "03",
    title: "Interview",
    agent: "Interviews candidates in writing, one question at a time, where the CV was thinnest.",
    you: "Send the invite. Candidates never see a score.",
  },
  {
    step: "04",
    title: "Report",
    agent: "Combines screening and interview and writes strengths, concerns and follow-ups.",
    you: "Make the decision. The recommendation is advice only.",
  },
];

const results = [
  { value: "0.80", label: "Agreement with 150 blind expert labels (QWK)" },
  { value: "85%", label: "Scores within one point of the expert" },
  { value: "0", label: "Decisions changed by prompt injection or a name swap" },
];

function Marker({ state }: { state: RunStep["state"] }) {
  if (state === "active") {
    return (
      <span aria-hidden className="relative flex size-2.5 shrink-0">
        <span className="absolute inset-0 rounded-full bg-accent opacity-60 motion-safe:animate-ping" />
        <span className="relative size-2.5 rounded-full bg-accent" />
      </span>
    );
  }
  const tone = state === "done" ? "bg-ink" : state === "you" ? "bg-advance" : "border border-ink-faint";
  return <span aria-hidden className={`block size-2.5 shrink-0 rounded-full ${tone}`} />;
}

export function AgentRun() {
  return (
    <section aria-labelledby="run-heading" className="flex flex-col gap-4">
      <div className="flex items-baseline justify-between gap-6">
        <h2 id="run-heading" className="type-ui-label text-ink-faint">
          Example run · Senior backend engineer
        </h2>
        <span className="flex shrink-0 items-center gap-2 type-ui-small whitespace-nowrap text-ink-muted">
          <Marker state="active" />
          Agent working
        </span>
      </div>
      <ol className="flex flex-col rounded-lg border border-line bg-bg">
        {run.map((s, i) => (
          <li
            key={i}
            style={{ animationDelay: `${i * 120}ms` }}
            className={`grid grid-cols-[10px_minmax(0,1fr)] items-baseline gap-x-4 gap-y-1 px-5 py-3.5 motion-safe:animate-[run-in_400ms_ease-out_both] sm:grid-cols-[48px_10px_128px_minmax(0,1fr)] ${
              i > 0 ? "border-t border-line" : ""
            } ${s.state === "active" ? "bg-band-lavender/50" : ""}`}
          >
            <span className="hidden type-mono-small text-ink-faint sm:block">{s.time}</span>
            <span className="self-center">
              <Marker state={s.state} />
            </span>
            <span
              className={`type-ui-small font-medium ${
                s.state === "you" ? "text-advance" : s.state === "next" ? "text-ink-faint" : "text-ink"
              }`}
            >
              {s.actor}
            </span>
            <span
              className={`col-start-2 type-ui-small sm:col-start-auto ${
                s.state === "next" ? "text-ink-faint" : s.state === "active" ? "text-ink" : "text-ink-muted"
              }`}
            >
              {s.text}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

export function AgentJobs() {
  return (
    <section aria-labelledby="jobs-heading" className="flex flex-col gap-8">
      <div className="flex flex-col gap-3 border-b border-line pb-6 sm:flex-row sm:items-end sm:justify-between sm:gap-12">
        <h2 id="jobs-heading" className="type-display-m text-ink">
          One agent, four jobs. You sign off on each.
        </h2>
        <p className="max-w-[360px] type-ui-small text-ink-muted">
          The agent drafts, scores, interviews and writes. Weighting and recommendations are computed in code, and a
          person makes every decision.
        </p>
      </div>
      <ol className="grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
        {jobs.map((j) => (
          <li key={j.step} className="flex flex-col gap-4 bg-bg p-6">
            <div className="flex items-baseline gap-3">
              <span className="type-mono-small text-accent">{j.step}</span>
              <h3 className="type-ui-title text-ink">{j.title}</h3>
            </div>
            <p className="type-ui-small text-ink-muted">
              <span className="font-medium text-ink">Agent. </span>
              {j.agent}
            </p>
            <p className="mt-auto border-t border-line pt-4 type-ui-small text-ink-muted">
              <span className="font-medium text-advance">You. </span>
              {j.you}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}

export function AgentResults() {
  return (
    <section aria-labelledby="results-heading" className="flex flex-col gap-6 rounded-lg bg-band-sky p-8">
      <h2 id="results-heading" className="type-ui-label text-ink-muted">
        Measured against human graders
      </h2>
      <dl className="grid gap-8 sm:grid-cols-3">
        {results.map((r) => (
          <div key={r.label} className="flex flex-col gap-2">
            <dt className="order-2 type-ui-small text-ink-muted">{r.label}</dt>
            <dd className="order-1 type-mono-big text-ink">{r.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
