import "server-only";

import { cache } from "react";

import { toApiError, type ApiError } from "@/lib/api/errors";
import { handleReviewerError } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import type { components } from "@/lib/api/schema";

export type RoleSummary = components["schemas"]["RoleSummary"];

export type RolesResult = { roles: RoleSummary[]; error?: never } | { roles?: never; error: ApiError };

/** GET /api/roles, once per request however many components ask. */
export const getRoles = cache(async (): Promise<RolesResult> => {
  const api = await reviewerApi();
  const result = await api.GET("/api/roles").catch(() => null);
  if (!result) {
    return { error: { status: 0, message: "Could not reach the API.", fieldErrors: {} } };
  }
  const { data, error, response } = result;
  if (data === undefined) {
    return { error: handleReviewerError(toApiError(error, response)) };
  }
  return { roles: data };
});
