import "server-only";

import { cache } from "react";

import { toApiError, type ApiError } from "@/lib/api/errors";
import { handleReviewerError } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import type { components } from "@/lib/api/schema";

export type CandidateRead = components["schemas"]["CandidateRead"];
export type ScreeningRead = components["schemas"]["ScreeningRead"];
export type ScreeningScoreRead = components["schemas"]["ScreeningScoreRead"];

const unreachable: ApiError = { status: 0, message: "Could not reach the API.", fieldErrors: {} };

/** GET /api/roles/{role_id}/candidates/{candidate_id}, once per request. */
export const getCandidate = cache(
  async (roleId: string, candidateId: string): Promise<{ candidate: CandidateRead } | { error: ApiError }> => {
    const api = await reviewerApi();
    const result = await api
      .GET("/api/roles/{role_id}/candidates/{candidate_id}", {
        params: { path: { role_id: roleId, candidate_id: candidateId } },
      })
      .catch(() => null);
    if (!result) return { error: unreachable };
    const { data, error, response } = result;
    if (data === undefined) return { error: handleReviewerError(toApiError(error, response)) };
    return { candidate: data };
  },
);

/** The candidate's newest screening by created_at, or null when there is none. */
export const getLatestScreening = cache(
  async (roleId: string, candidateId: string): Promise<{ screening: ScreeningRead | null } | { error: ApiError }> => {
    const api = await reviewerApi();
    const result = await api
      .GET("/api/roles/{role_id}/candidates/{candidate_id}/screenings", {
        params: { path: { role_id: roleId, candidate_id: candidateId } },
      })
      .catch(() => null);
    if (!result) return { error: unreachable };
    const { data, error, response } = result;
    if (data === undefined) return { error: handleReviewerError(toApiError(error, response)) };
    const newest = [...data].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))[0] ?? null;
    return { screening: newest };
  },
);

export type ReportRead = components["schemas"]["ReportRead"];

/** The candidate's newest report by created_at, or null when none is written. */
export const getLatestReport = cache(
  async (roleId: string, candidateId: string): Promise<{ report: ReportRead | null } | { error: ApiError }> => {
    const api = await reviewerApi();
    const result = await api
      .GET("/api/roles/{role_id}/candidates/{candidate_id}/reports", {
        params: { path: { role_id: roleId, candidate_id: candidateId } },
      })
      .catch(() => null);
    if (!result) return { error: unreachable };
    const { data, error, response } = result;
    if (data === undefined) return { error: handleReviewerError(toApiError(error, response)) };
    const newest = [...data].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))[0] ?? null;
    return { report: newest };
  },
);
