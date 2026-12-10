import Link from "next/link";

type TopNavProps = {
  /** The signed-in reviewer's email. */
  email?: string | null;
  /** A server action that signs the reviewer out. */
  signOutAction?: () => Promise<void>;
};

/** The 64 px reviewer nav with a bottom rule (Figma "TopNav"). */
export function TopNav({ email, signOutAction }: TopNavProps) {
  return (
    <header className="flex h-16 w-full items-center justify-between border-b border-line bg-bg px-16 whitespace-nowrap">
      <nav aria-label="Main" className="flex items-center gap-10 text-ink">
        <Link href="/roles" className="type-wordmark">
          Assay
        </Link>
        <Link href="/roles" className="type-ui-body-medium hover:text-accent">
          Roles
        </Link>
      </nav>
      {signOutAction ? (
        <form action={signOutAction} className="flex items-center gap-3 type-ui-small">
          {email ? <span className="text-ink-muted">{email}</span> : null}
          <button type="submit" className="text-ink hover:text-accent">
            Sign out
          </button>
        </form>
      ) : null}
    </header>
  );
}
