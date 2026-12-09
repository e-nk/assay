import NextAuth from "next-auth";
import GitHub from "next-auth/providers/github";

const reviewers = (process.env.REVIEWER_EMAILS ?? "")
  .split(",")
  .map((e) => e.trim().toLowerCase())
  .filter(Boolean);

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: [GitHub],
  pages: { signIn: "/sign-in", error: "/sign-in" },
  callbacks: {
    signIn({ user }) {
      return Boolean(user.email && reviewers.includes(user.email.toLowerCase()));
    },
  },
});