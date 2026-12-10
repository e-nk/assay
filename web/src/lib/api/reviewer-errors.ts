import "server-only";

import { notFound, redirect } from "next/navigation";

import type { ApiError } from "./errors";

/**
 * Where a reviewer goes when the API answers 401. The proxy already sends anyone
 * without a session to plain /sign-in, so a 401 here means the API rejected a
 * signed-in reviewer's token: the sign-in page explains that instead of looping.
 */
export const API_REJECTED_SIGN_IN = "/sign-in?error=ApiRejected";

/**
 * Applies the status code table for reviewer screens.
 * 401: back to sign-in, with the API-rejected message. 404: Next's not-found page. Anything else is returned
 * so the screen can show `message` (403 no-access, 409 inline, 5xx).
 */
export function handleReviewerError(error: ApiError): ApiError {
  if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
  if (error.status === 404) notFound();
  return error;
}
