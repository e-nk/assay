import "server-only";

import { notFound, redirect } from "next/navigation";

import type { ApiError } from "./errors";

/**
 * Applies the status code table for reviewer screens.
 * 401: back to sign-in. 404: Next's not-found page. Anything else is returned
 * so the screen can show `message` (403 no-access, 409 inline, 5xx).
 */
export function handleReviewerError(error: ApiError): ApiError {
  if (error.status === 401) redirect("/sign-in");
  if (error.status === 404) notFound();
  return error;
}
