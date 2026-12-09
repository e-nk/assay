import { Suspense } from "react";

import { auth, signOut } from "@/auth";

async function Account() {
  const session = await auth();
  return (
    <form
      className="flex items-center gap-3 text-sm"
      action={async () => {
        "use server";
        await signOut({ redirectTo: "/sign-in" });
      }}
    >
      <span>{session?.user?.email}</span>
      <button type="submit" className="underline">
        Sign out
      </button>
    </form>
  );
}

export default function ReviewerLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <header className="flex items-center justify-between border-b px-6 py-3">
        <span className="font-semibold">Assay</span>
        <Suspense fallback={null}>
          <Account />
        </Suspense>
      </header>
      <main className="p-6">{children}</main>
    </div>
  );
}