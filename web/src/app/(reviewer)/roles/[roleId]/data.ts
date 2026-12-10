import "server-only";

import { cache } from "react";

import { toApiError, type ApiError } from "@/lib/api/errors";
import { handleReviewerError } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import type { components } from "@/lib/api/schema";

export type RoleRead = components["schemas"]["RoleRead"];
export type RubricRead = components["schemas"]["RubricRead"];

export type RoleResult = { role: RoleRead; error?: never } | { role?: never; error: ApiError };

/** GET /api/roles/{role_id}, once per request. 401 goes to sign-in and 404 to not-found. */
export const getRole = cache(async (roleId: string): Promise<RoleResult> => {
  const api = await reviewerApi();
  const result = await api.GET("/api/roles/{role_id}", { params: { path: { role_id: roleId } } }).catch(() => null);
  if (!result) {
    return { error: { status: 0, message: "Could not reach the API.", fieldErrors: {} } };
  }
  const { data, error, response } = result;
  if (data === undefined) {
    return { error: handleReviewerError(toApiError(error, response)) };
  }
  return { role: data };
});

/** Rubrics newest first. */
export function rubricsNewestFirst(role: RoleRead): RubricRead[] {
  return [...role.rubrics].sort((a, b) => b.version - a.version);
}

export type CandidateSummary = components["schemas"]["CandidateSummary"];

export type CandidatesResult =
  | { candidates: CandidateSummary[]; error?: never }
  | { candidates?: never; error: ApiError };

/** GET /api/roles/{role_id}/candidates, once per request, oldest first as the API returns them. */
export const getCandidates = cache(async (roleId: string): Promise<CandidatesResult> => {
  const api = await reviewerApi();
  const result = await api
    .GET("/api/roles/{role_id}/candidates", { params: { path: { role_id: roleId } } })
    .catch(() => null);
  if (!result) {
    return { error: { status: 0, message: "Could not reach the API.", fieldErrors: {} } };
  }
  const { data, error, response } = result;
  if (data === undefined) {
    return { error: handleReviewerError(toApiError(error, response)) };
  }
  return { candidates: data };
});
