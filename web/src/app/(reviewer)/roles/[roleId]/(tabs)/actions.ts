"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";

export type RubricActionState = {
  message?: string;
  fieldErrors?: Record<string, string>;
  /** Bumped on success so the form can reset. */
  done?: number;
};

const unreachable: RubricActionState = { message: "Could not reach the API. Nothing changed." };

/** POST /api/roles/{role_id}/rubric/approve. 409 when the role is not awaiting review. */
export async function approveRubric(roleId: string): Promise<RubricActionState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/rubric/approve", { params: { path: { role_id: roleId } } })
    .catch(() => null);
  if (!result) return unreachable;

  const { data, error, response } = result;
  if (data === undefined) {
    const apiError = toApiError(error, response);
    if (apiError.status === 401) redirect(API_REJECTED_SIGN_IN);
    refresh();
    return { message: apiError.message };
  }

  refresh();
  return { done: Date.now() };
}

/**
 * POST /api/roles/{role_id}/rubric/revise with the reviewer's feedback.
 * The agent drafts the next version inside the request, often 10 to 30 seconds.
 */
export async function reviseRubric(
  roleId: string,
  _prev: RubricActionState,
  formData: FormData,
): Promise<RubricActionState> {
  const feedback = String(formData.get("feedback") ?? "");
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/rubric/revise", {
      params: { path: { role_id: roleId } },
      body: { feedback },
    })
    .catch(() => null);
  if (!result) return unreachable;

  const { data, error, response } = result;
  if (data === undefined) {
    const apiError = toApiError(error, response);
    if (apiError.status === 401) redirect(API_REJECTED_SIGN_IN);
    refresh();
    if (apiError.status >= 500) {
      return { message: "The agent could not draft a new version. The role now shows as Drafting failed." };
    }
    return {
      message: apiError.status === 422 ? undefined : apiError.message,
      fieldErrors: apiError.fieldErrors,
    };
  }

  refresh();
  return { done: Date.now() };
}
