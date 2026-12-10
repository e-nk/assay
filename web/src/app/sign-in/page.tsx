import Image from "next/image";
import { Suspense } from "react";

import { signIn } from "@/auth";
import { Wordmark } from "@/components/ui/Wordmark";

import { AgentJobs, AgentResults, AgentRun } from "./AgentShowcase";
import { SignInButton } from "./SignInButton";

const errorMessages: Record<string, string> = {
  AccessDenied: "This GitHub account isn’t on the reviewer list.",
  Configuration: "Sign-in isn’t set up on the server. Contact your administrator.",
  // Set by the reviewer pages when the API answers 401 for a signed-in reviewer.
  ApiRejected:
    "You’re signed in, but the API didn’t accept your session. Its reviewer settings may not match this app. Contact your administrator.",
};

async function SignInError({ searchParams }: { searchParams: PageProps<"/sign-in">["searchParams"] }) {
  const { error } = await searchParams;
  const code = Array.isArray(error) ? error[0] : error;
  if (!code) return null;
  const message = Object.hasOwn(errorMessages, code) ? errorMessages[code] : "Sign-in didn’t work. Try again.";
  return (
    <p role="alert" className="type-ui-small text-decline">
      {message}
    </p>
  );
}

export default function SignInPage({ searchParams }: PageProps<"/sign-in">) {
  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <header className="mx-auto flex h-16 w-full max-w-content items-center px-6 lg:px-0">
        <Wordmark />
      </header>

      <main className="mx-auto flex w-full max-w-content flex-1 flex-col gap-24 px-6 pt-12 pb-24 lg:px-0 lg:pt-16">
        <div className="grid items-center gap-16 lg:grid-cols-[minmax(0,1fr)_520px]">
          <div className="flex max-w-[480px] flex-col gap-6">
            <p className="flex items-center gap-2 type-ui-label text-accent">
              <span aria-hidden className="size-2 rounded-full bg-accent" />
              AI hiring agent
            </p>
            <h1 className="type-display-xl text-ink">Hire experts on evidence.</h1>
            <p className="type-ui-body text-ink-muted">
              Assay is an agent that vets technical candidates for you. It drafts the rubric from your job description,
              screens every CV with quoted evidence, interviews candidates in writing and writes the report. You approve
              the rubric and make the call.
            </p>
            <div className="flex flex-col items-start gap-3 pt-2">
              <form
                action={async () => {
                  "use server";
                  await signIn("github", { redirectTo: "/roles" });
                }}
              >
                <SignInButton />
              </form>
              <Suspense fallback={null}>
                <SignInError searchParams={searchParams} />
              </Suspense>
            </div>
          </div>

          <figure className="hidden flex-col gap-5 lg:flex">
            <div className="overflow-hidden rounded-lg bg-band-lavender">
              <Image
                src="/interview/interview.jpg"
                alt="A candidate answering a written interview question"
                width={2000}
                height={2000}
                priority
                sizes="520px"
                className="aspect-square h-auto w-full object-cover"
              />
            </div>
            <figcaption className="flex flex-col gap-1">
              <span className="type-ui-body-medium text-ink">Written interviews, at the candidate’s pace</span>
              <span className="type-ui-small text-ink-muted">Every answer is quoted back in the report.</span>
            </figcaption>
          </figure>
        </div>

        <AgentRun />
        <AgentJobs />
        <AgentResults />
      </main>

      <footer className="mx-auto flex w-full max-w-content flex-col gap-1 border-t border-line px-6 py-6 sm:flex-row sm:items-center sm:justify-between sm:gap-6 lg:px-0">
        <p className="type-ui-small text-ink-faint">Reviewer access only.</p>
        <p className="type-ui-small text-ink-faint">Candidate? Open the link in your invite email.</p>
      </footer>
    </div>
  );
}
