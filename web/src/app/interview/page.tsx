import type { Metadata } from "next";

import { InterviewApp } from "./InterviewApp";

export const metadata: Metadata = {
  title: "Interview · Assay",
  // The invite link is private to one candidate.
  robots: { index: false, follow: false },
};

/** Public: no sign-in. The token in the URL fragment never reaches this server. */
export default function InterviewPage() {
  return <InterviewApp />;
}
