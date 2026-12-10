import "server-only";

import { redirect } from "next/navigation";

import { toApiError, type ApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import type { components } from "@/lib/api/schema";

export type ExampleCV = components["schemas"]["ExampleCVRead"];

export type ExampleResult =
  | { kind: "example"; example: ExampleCV }
  /** 404: no example for the approved rubric yet. */
  | { kind: "none" }
  /** 409 NoApprovedRubric. */
  | { kind: "no-rubric" }
  | { kind: "error"; error: ApiError };

/**
 * GET /api/roles/{role_id}/example-cv. A 404 here is a normal state (03d),
 * not a missing page, so it does not go through handleReviewerError.
 */
export async function getExampleCv(roleId: string): Promise<ExampleResult> {
  const api = await reviewerApi();
  const result = await api
    .GET("/api/roles/{role_id}/example-cv", { params: { path: { role_id: roleId } } })
    .catch(() => null);
  if (!result) {
    return { kind: "error", error: { status: 0, message: "Could not reach the API.", fieldErrors: {} } };
  }
  const { data, error, response } = result;
  if (data !== undefined) return { kind: "example", example: data };

  const apiError = toApiError(error, response);
  if (apiError.status === 401) redirect(API_REJECTED_SIGN_IN);
  if (apiError.status === 404) return { kind: "none" };
  if (apiError.status === 409) return { kind: "no-rubric" };
  return { kind: "error", error: apiError };
}
