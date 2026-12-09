import { signIn } from "@/auth";

export default function SignInPage() {
  return (
    <main className="mx-auto max-w-sm p-10">
      <h1 className="text-2xl font-semibold">Assay</h1>
      <p className="mt-2 text-sm text-gray-600">Reviewers only.</p>
      <form
        className="mt-6"
        action={async () => {
          "use server";
          await signIn("github", { redirectTo: "/roles" });
        }}
      >
        <button type="submit" className="w-full rounded border px-4 py-2 text-sm">
          Continue with GitHub
        </button>
      </form>
    </main>
  );
}