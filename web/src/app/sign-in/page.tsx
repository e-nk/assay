import { Suspense } from "react";

import { signIn } from "@/auth";
import { Button } from "@/components/ui/Button";
import { Quote } from "@/components/ui/Quote";
import { ScoreBar } from "@/components/ui/ScoreBar";

const errorMessages: Record<string, string> = {
  AccessDenied: "This GitHub account is not on the reviewer list.",
  Configuration: "Sign-in is not set up correctly on the server. Contact the administrator.",
};

async function SignInError({ searchParams }: { searchParams: PageProps<"/sign-in">["searchParams"] }) {
  const { error } = await searchParams;
  const code = Array.isArray(error) ? error[0] : error;
  if (!code) return null;
  const message = Object.hasOwn(errorMessages, code) ? errorMessages[code] : "Sign-in did not work. Try again.";
  return (
    <p role="alert" className="type-ui-small text-decline">
      {message}
    </p>
  );
}

export default function SignInPage({ searchParams }: PageProps<"/sign-in">) {
  return (
    <main className="flex min-h-screen bg-bg">
      <div className="flex flex-1 flex-col justify-between gap-12 px-6 py-18 lg:pr-24 lg:pl-30">
        <p className="font-sans text-[28px] leading-none text-ink">Assay</p>

        <div className="flex max-w-[604px] flex-col gap-6">
          <p className="type-ui-label text-ink-muted">Reviewer access</p>
          <h1 className="type-display-xl text-ink">Every score comes with the sentence that earned it.</h1>
          <p className="type-ui-body text-ink-muted">
            Assay drafts a rubric from your role, screens CVs against it with quoted evidence, interviews
            candidates, and writes a report you can check line by line.
          </p>
          <div className="flex flex-col items-start gap-3 pt-4">
            <form
              action={async () => {
                "use server";
                await signIn("github", { redirectTo: "/roles" });
              }}
            >
              <Button type="submit">Continue with GitHub</Button>
            </form>
            <Suspense fallback={null}>
              <SignInError searchParams={searchParams} />
            </Suspense>
            <p className="type-ui-small text-ink-faint">Access is limited to approved reviewer emails.</p>
          </div>
        </div>

        <p className="type-ui-small text-ink-faint">Candidates sign in with their invite link, not here.</p>
      </div>

      <aside
        aria-label="Example of quoted evidence"
        className="hidden w-[620px] shrink-0 flex-col justify-center gap-5 bg-band-lavender p-18 lg:flex"
      >
        <div className="flex flex-col gap-4 rounded-lg bg-bg p-7">
          <div className="flex items-center justify-between">
            <p className="type-ui-title text-ink">Payments domain depth</p>
            <ScoreBar score={4} />
          </div>
          <Quote text="Led the migration of card settlement from nightly batch to event-driven reconciliation, cutting disputes by 31%." />
          <p className="type-mono-small text-ink-muted">Quoted from CV · line 14 · verified exact match</p>
        </div>
        <p className="type-ui-small text-ink-muted">
          Quotes are checked against the source. A score with no matching quote is rejected and regenerated.
        </p>
      </aside>
    </main>
  );
}
