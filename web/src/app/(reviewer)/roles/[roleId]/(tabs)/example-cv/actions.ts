"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";

export type ExampleActionState = { message?: string };

/**
 * POST /api/roles/{role_id}/example-cv. Returns 202 with status `queued`; the page then polls.
 * A 409 means one is already running (ExampleCVInProgress) or the rubric is not approved
 * (NoApprovedRubric). Either way the refreshed page shows the real state.
 */
export async function writeExampleCv(roleId: string): Promise<ExampleActionState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/example-cv", { params: { path: { role_id: roleId } } })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. Nothing changed." };

  const { data, error, response } = result;
  if (data === undefined) {
    const apiError = toApiError(error, response);
    if (apiError.status === 401) redirect(API_REJECTED_SIGN_IN);
    refresh();
    return apiError.status === 409 ? {} : { message: apiError.message };
  }

  refresh();
  return {};
}
