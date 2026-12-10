import { Suspense } from "react";

import { auth, signOut } from "@/auth";
import { TopNav } from "@/components/ui/TopNav";

async function signOutAction() {
  "use server";
  await signOut({ redirectTo: "/sign-in" });
}

async function NavWithAccount() {
  const session = await auth();
  return <TopNav email={session?.user?.email} signOutAction={signOutAction} />;
}

export default function ReviewerLayout({ children }: LayoutProps<"/">) {
  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <Suspense fallback={<TopNav />}>
        <NavWithAccount />
      </Suspense>
      <main className="flex-1 px-6 pb-24 lg:px-0">
        <div className="mx-auto w-full max-w-content">{children}</div>
      </main>
    </div>
  );
}
