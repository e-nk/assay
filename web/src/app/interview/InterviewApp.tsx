"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";

import { Skeleton, SkeletonGroup } from "@/components/ui/Skeleton";
import { Button } from "@/components/ui/Button";
import { Wordmark } from "@/components/ui/Wordmark";
import { browserApi, browserApiBaseUrl } from "@/lib/api/client";
import { toApiError } from "@/lib/api/errors";
import type { components } from "@/lib/api/schema";
import { postSse } from "@/lib/sse";

type View = components["schemas"]["CandidateInterviewView"];
type Question = components["schemas"]["CandidateQuestion"];

type Screen =
  | { kind: "loading" }
  | { kind: "invalid" } // 09
  | { kind: "unreachable" }
  | { kind: "start"; view: View } // 07a
  | { kind: "question"; view: View; question: Question } // 07
  | { kind: "waiting"; view: View; question: Question; steps: string[] } // 07b
  // 07b without a question: another tab's answer is mid-run. `at` makes each re-fetch a new state.
  | { kind: "pending"; view: View; at: number }
  | { kind: "complete"; view?: View } // 08; no view when opened from a #complete link
  | { kind: "failed"; view: View }; // 07c

const ANSWER_MAX = 5000;
/** While an in-progress view has no question: re-fetch this often, and give up after this long. */
const PENDING_POLL_MS = 2000;
const PENDING_LIMIT_MS = 30_000;
/** The fragment once the interview is over, so a refresh shows 08 without the spent token. */
const COMPLETE_FRAGMENT = "complete";
const COUNTER_FROM = 4500;

/** The first three `progress` steps, in order, with their 07b labels. */
const STEPS = [
  { step: "Answer received", label: "Answer received" },
  { step: "Answer reviewed", label: "Reading your answer" },
  { step: "Next question chosen", label: "Choosing the next question" },
];

const numberFormat = new Intl.NumberFormat("en-US");
const firstName = (name: string) => name.trim().split(/\s+/)[0] ?? name;
const authHeader = (token: string) => ({ Authorization: `Bearer ${token}` });

function detailOf(error: unknown): string | undefined {
  if (typeof error === "object" && error !== null && "detail" in error && typeof error.detail === "string") {
    return error.detail;
  }
  return undefined;
}

function parseJson<T>(data: string): T | null {
  try {
    return JSON.parse(data) as T;
  } catch {
    return null;
  }
}

/**
 * The candidate interview (frames 07a, 07, 07b, 07c, 08, 09). Runs only in the
 * browser: the invite token comes from the URL fragment and goes in a Bearer
 * header. Nothing here can show a score, signal or note; the candidate API
 * does not return them.
 */
export function InterviewApp() {
  const [screen, setScreen] = useState<Screen>({ kind: "loading" });
  const [answer, setAnswer] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const tokenRef = useRef<string>("");
  const abortRef = useRef<AbortController | null>(null);
  const pendingSinceRef = useRef<number | null>(null);

  const route = useCallback((view: View) => {
    if (view.status !== "in_progress" || view.question) pendingSinceRef.current = null;
    switch (view.status) {
      case "invited":
        setScreen({ kind: "start", view });
        break;
      case "in_progress": {
        if (view.question) {
          setScreen({ kind: "question", view, question: view.question });
          break;
        }
        // No question yet: usually another tab's answer is still streaming. Wait, then give up.
        const now = Date.now();
        pendingSinceRef.current ??= now;
        if (now - pendingSinceRef.current >= PENDING_LIMIT_MS) {
          pendingSinceRef.current = null;
          setScreen({ kind: "failed", view });
        } else {
          setScreen({ kind: "pending", view, at: now });
        }
        break;
      }
      case "completed":
        // The token is spent. Swap it for #complete so a refresh still shows 08.
        window.history.replaceState(null, "", `${window.location.pathname}#${COMPLETE_FRAGMENT}`);
        setScreen({ kind: "complete", view });
        break;
      case "failed":
        setScreen({ kind: "failed", view });
        break;
    }
  }, []);

  const load = useCallback(async () => {
    const result = await browserApi
      .GET("/api/candidate/interview", { headers: authHeader(tokenRef.current) })
      .catch(() => null);
    if (!result) return setScreen({ kind: "unreachable" });
    if (result.data === undefined) {
      return setScreen(result.response.status === 401 ? { kind: "invalid" } : { kind: "unreachable" });
    }
    route(result.data);
  }, [route]);

  useEffect(() => {
    const fragment = window.location.hash.slice(1);
    if (fragment === COMPLETE_FRAGMENT) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- the fragment is only readable after mount
      setScreen({ kind: "complete" });
      return;
    }
    tokenRef.current = fragment;
    if (!tokenRef.current) {
      setScreen({ kind: "invalid" });
      return;
    }
    void load();
    return () => abortRef.current?.abort();
  }, [load]);

  // Re-fetch while waiting for another tab's answer to produce the next question.
  useEffect(() => {
    if (screen.kind !== "pending") return;
    const timer = setTimeout(() => void load(), PENDING_POLL_MS);
    return () => clearTimeout(timer);
  }, [screen, load]);

  async function start() {
    setStarting(true);
    setNotice(null);
    const result = await browserApi
      .POST("/api/candidate/interview/start", { headers: authHeader(tokenRef.current) })
      .catch(() => null);
    setStarting(false);
    if (!result) return setNotice("Could not reach the interview service. Check your connection and try again.");
    if (result.data === undefined) {
      if (result.response.status === 401) return setScreen({ kind: "invalid" });
      // 409: it was already started, perhaps in another tab. Show where it is now.
      setNotice(toApiError(result.error, result.response).message);
      return load();
    }
    route(result.data);
  }

  async function submit(view: View, question: Question) {
    setNotice(null);
    setScreen({ kind: "waiting", view, question, steps: [] });
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const stream = postSse(
        `${browserApiBaseUrl}/api/candidate/interview/answer`,
        tokenRef.current,
        { question_number: question.number, answer },
        controller.signal,
      );
      for await (const { event, data } of stream) {
        if (event === "progress") {
          const step = parseJson<{ step: string }>(data)?.step;
          if (step) setScreen((s) => (s.kind === "waiting" ? { ...s, steps: [...s.steps, step] } : s));
        } else if (event === "question") {
          const next = parseJson<Question>(data);
          if (next) {
            setAnswer("");
            setScreen({ kind: "question", view, question: next });
            return;
          }
        } else if (event === "completed") {
          route({ ...view, status: "completed", question: null });
          return;
        } else if (event === "error") {
          setScreen({ kind: "failed", view });
          return;
        }
      }
      // The stream ended without a final event: ask the API where the interview stands.
      await load();
    } catch (error) {
      if (controller.signal.aborted) return;
      const status = (error as { status?: number }).status;
      if (status === 401) return setScreen({ kind: "invalid" });
      if (status === 409 || status === 422) {
        // 409: the answer was already taken or the interview closed. 422: the answer failed validation.
        setNotice(detailOf((error as { detail?: unknown }).detail) ?? "Your answer could not be accepted.");
        if (status === 409) {
          // The text was written for a question that has moved on, so it does not carry over.
          setAnswer("");
          return load();
        }
        return setScreen({ kind: "question", view, question });
      }
      if (status === undefined) {
        // The connection dropped: the answer may or may not have arrived.
        return load();
      }
      setNotice("Your answer could not be sent. Try again.");
      setScreen({ kind: "question", view, question });
    }
  }

  const view = "view" in screen ? (screen.view ?? null) : null;
  return (
    <>
      <header className="w-full border-b border-line bg-bg">
        <div className="mx-auto flex h-16 w-full max-w-content items-center justify-between gap-6 px-6 whitespace-nowrap lg:px-0">
          <Wordmark />
          {view ? <p className="truncate type-ui-small text-ink-muted">Interview for {view.role_title}</p> : null}
        </div>
      </header>
      <main className="flex flex-1 flex-col">
        <Body
          screen={screen}
          answer={answer}
          setAnswer={setAnswer}
          notice={notice}
          starting={starting}
          onStart={start}
          onSubmit={submit}
        />
      </main>
    </>
  );
}

function Column({ top, children }: { top: "pt-18" | "pt-30" | "pt-40"; children: ReactNode }) {
  return (
    <div className={`mx-auto flex w-full max-w-candidate flex-col items-start gap-7 px-6 pb-24 lg:px-0 ${top}`}>{children}</div>
  );
}

function Notice({ text }: { text: string | null }) {
  if (!text) return null;
  return (
    <p role="alert" className="type-ui-small text-decline">
      {text}
    </p>
  );
}

function Body({
  screen,
  answer,
  setAnswer,
  notice,
  starting,
  onStart,
  onSubmit,
}: {
  screen: Screen;
  answer: string;
  setAnswer: (value: string) => void;
  notice: string | null;
  starting: boolean;
  onStart: () => void;
  onSubmit: (view: View, question: Question) => void;
}) {
  switch (screen.kind) {
    case "loading":
      return (
        <Column top="pt-40">
          <SkeletonGroup label="Loading your interview" className="flex flex-col gap-4">
            <Skeleton className="h-3 w-40" />
            <Skeleton className="h-9 w-4/5" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="mt-4 h-48 w-full rounded-md" />
          </SkeletonGroup>
        </Column>
      );

    case "invalid":
      return (
        <Column top="pt-40">
          <h1 className="type-display-l text-ink">This invite link isn’t valid</h1>
          <p className="type-ui-body text-ink-muted">
            It may have been used already, or the interview has closed. Ask the person who sent it for a new link.
          </p>
        </Column>
      );

    case "unreachable":
      return (
        <Column top="pt-40">
          <h1 className="type-display-l text-ink">We couldn’t load your interview</h1>
          <p className="type-ui-body text-ink-muted">
            Reload the page to try again. If it keeps happening, contact the person who sent you the invite.
          </p>
        </Column>
      );

    case "start": {
      const { view } = screen;
      const rows = [
        { term: "Questions", text: "Each one follows from your earlier answers." },
        { term: "Time", text: "No timer. Take the time you need." },
        { term: "Answers", text: "Write in your own words. You can’t go back once you submit." },
      ];
      return (
        <Column top="pt-30">
          <p className="type-ui-label text-ink-muted">Interview</p>
          <h1 className="type-display-xl text-ink">Hi {firstName(view.candidate_name)}.</h1>
          <p className="type-ui-body text-ink-muted">
            This is a written interview for {view.role_title}. You will answer a short set of questions, one at a time.
          </p>
          <dl className="w-full border-t border-line">
            {rows.map((r) => (
              <div key={r.term} className="flex gap-6 border-b border-line py-3.5">
                <dt className="w-35 shrink-0 type-ui-body-medium text-ink">{r.term}</dt>
                <dd className="min-w-0 flex-1 type-ui-body text-ink-muted">{r.text}</dd>
              </div>
            ))}
          </dl>
          <Notice text={notice} />
          <Button onClick={onStart} pending={starting} pendingLabel="Starting…">
            Start interview
          </Button>
        </Column>
      );
    }

    case "question":
    case "waiting": {
      const { view, question } = screen;
      const waiting = screen.kind === "waiting";
      return (
        <Column top="pt-18">
          <Progress question={question} />
          <h1 id="question" className={`type-display-l ${waiting ? "text-ink-faint" : "text-ink"}`}>
            {question.question}
          </h1>
          {waiting ? (
            <Waiting steps={screen.steps} />
          ) : (
            <AnswerForm
              answer={answer}
              setAnswer={setAnswer}
              notice={notice}
              onSubmit={() => onSubmit(view, question)}
            />
          )}
        </Column>
      );
    }

    case "pending":
      return (
        <Column top="pt-18">
          <Waiting steps={[]} />
        </Column>
      );

    case "complete":
      return (
        <Column top="pt-40">
          <p className="type-ui-label text-ink-muted">Interview complete</p>
          <h1 className="type-display-xl text-ink">
            {screen.view ? `Thank you, ${firstName(screen.view.candidate_name)}.` : "Thank you."}
          </h1>
          <p className="type-ui-body text-ink-muted">
            Your answers are with the hiring team. They review every interview themselves and will contact you directly
            about next steps.
          </p>
          <div aria-hidden className="h-px w-full bg-line" />
          <p className="type-ui-small text-ink-faint">You can close this tab. This invite link no longer works.</p>
        </Column>
      );

    case "failed":
      return (
        <Column top="pt-40">
          <h1 className="type-display-l text-ink">Something went wrong with this interview</h1>
          <p className="type-ui-body text-ink-muted">
            We couldn’t continue from your last answer. Please contact the person who sent you the invite. They can see
            where the interview stopped.
          </p>
        </Column>
      );
  }
}

/** "Question 4 of 8" and one 4 px segment per planned question; the current one is accent. */
function Progress({ question }: { question: Question }) {
  const planned = Math.max(question.planned, question.number);
  return (
    <div className="flex w-full flex-col gap-2.5">
      <p className="type-mono-small text-ink-muted uppercase">
        Question {question.number} of {planned}
      </p>
      <div aria-hidden className="flex w-full gap-1">
        {Array.from({ length: planned }, (_, i) => (
          <span
            key={i}
            className={`h-1 min-w-px flex-1 rounded-[2px] ${
              i < question.number - 1 ? "bg-ink" : i === question.number - 1 ? "bg-accent" : "bg-score-empty"
            }`}
          />
        ))}
      </div>
    </div>
  );
}

function AnswerForm({
  answer,
  setAnswer,
  notice,
  onSubmit,
}: {
  answer: string;
  setAnswer: (value: string) => void;
  notice: string | null;
  onSubmit: () => void;
}) {
  // Count code points, as the API's validation does.
  const count = Array.from(answer).length;
  const showCounter = count >= COUNTER_FROM;

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (answer.trim()) onSubmit();
  }

  return (
    <form onSubmit={handleSubmit} className="flex w-full flex-col gap-7">
      <p id="answer-help" className="type-ui-body text-ink-muted">
        Answer in your own words. Specifics help: what you built, what broke, what you’d do differently.
      </p>
      <div className="flex w-full flex-col gap-2">
        <textarea
          name="answer"
          aria-labelledby="question"
          aria-describedby={showCounter ? "answer-help answer-counter" : "answer-help"}
          required
          maxLength={ANSWER_MAX}
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          className="h-60 w-full resize-y rounded-lg border border-ink bg-bg px-4 py-3.5 type-ui-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
        />
        {showCounter ? (
          <p id="answer-counter" className="self-end type-ui-small text-ink-faint" aria-live="polite">
            {numberFormat.format(count)} / {numberFormat.format(ANSWER_MAX)}
          </p>
        ) : null}
      </div>
      <Notice text={notice} />
      <div className="flex w-full flex-wrap items-center justify-between gap-4">
        <p className="type-ui-small text-ink-faint">You can’t return to earlier questions once you submit.</p>
        <Button type="submit" disabled={!answer.trim()}>
          Submit answer
        </Button>
      </div>
    </form>
  );
}

const markers = {
  done: "/interview/step-done.svg",
  active: "/interview/step-active.svg",
  pending: "/interview/step-pending.svg",
} as const;

/** Frame 07b: one row per graph step, ticked as `progress` events arrive. */
function Waiting({ steps }: { steps: string[] }) {
  const firstOpen = STEPS.findIndex((s) => !steps.includes(s.step));
  return (
    <>
      <ol role="status" aria-live="polite" className="flex w-full flex-col rounded-lg bg-band-lavender px-6 py-2">
        {STEPS.map((s, i) => {
          const state = steps.includes(s.step) ? "done" : i === firstOpen ? "active" : "pending";
          return (
            <li key={s.step} className="flex items-center gap-3.5 py-3.5">
              <Image src={markers[state]} alt="" width={10} height={10} unoptimized className="shrink-0" />
              <span
                className={
                  state === "done"
                    ? "type-ui-body text-ink"
                    : state === "active"
                      ? "type-ui-body-medium text-accent"
                      : "type-ui-body text-ink-faint"
                }
              >
                {s.label}
              </span>
              {state === "done" ? (
                <span className="type-ui-small text-ink-muted">
                  <span aria-hidden>✓</span>
                  <span className="sr-only">done</span>
                </span>
              ) : null}
            </li>
          );
        })}
      </ol>
      <p className="type-ui-small text-ink-faint">This usually takes a few seconds. Keep this tab open.</p>
    </>
  );
}
