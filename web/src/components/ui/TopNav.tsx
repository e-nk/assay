import Link from "next/link";

import { Wordmark } from "@/components/ui/Wordmark";

type TopNavProps = {
  /** The signed-in reviewer's email. */
  email?: string | null;
  /** A server action that signs the reviewer out. */
  signOutAction?: () => Promise<void>;
};

/** The 64 px reviewer nav with a bottom rule (Figma "TopNav"), held to the content width. */
export function TopNav({ email, signOutAction }: TopNavProps) {
  return (
    <header className="w-full border-b border-line bg-bg">
      <div className="mx-auto flex h-16 w-full max-w-content items-center justify-between gap-6 px-6 whitespace-nowrap lg:px-0">
        <nav aria-label="Main" className="flex items-center gap-8 text-ink">
          <Link href="/roles" aria-label="Assay, roles">
            <Wordmark />
          </Link>
          <Link href="/roles" className="type-ui-body-medium text-ink-muted hover:text-ink">
            Roles
          </Link>
        </nav>
        {signOutAction ? (
          <form action={signOutAction} className="flex min-w-0 items-center gap-4 type-ui-small">
            {email ? (
              <span className="flex min-w-0 items-center gap-2 text-ink-muted">
                <span
                  aria-hidden
                  className="flex size-6 shrink-0 items-center justify-center rounded-full bg-surface-muted type-ui-small font-medium text-ink uppercase"
                >
                  {email[0]}
                </span>
                <span className="hidden truncate sm:inline">{email}</span>
              </span>
            ) : null}
            <button type="submit" className="text-ink-muted hover:text-ink">
              Sign out
            </button>
          </form>
        ) : null}
      </div>
    </header>
  );
}
