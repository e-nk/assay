"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";

export type CandidateFormState = {
  message?: string;
  fieldErrors?: Record<string, string>;
};

/** POST /api/roles/{role_id}/candidates. On 201 it goes back to the candidates table. */
export async function addCandidate(
  roleId: string,
  _prev: CandidateFormState,
  formData: FormData,
): Promise<CandidateFormState> {
  const name = String(formData.get("name") ?? "");
  const email = String(formData.get("email") ?? "").trim();
  const cv_text = String(formData.get("cv_text") ?? "");

  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/candidates", {
      params: { path: { role_id: roleId } },
      body: { name, email: email === "" ? null : email, cv_text },
    })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. The candidate was not added." };

  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    return { message: error.status === 422 ? undefined : error.message, fieldErrors: error.fieldErrors };
  }

  redirect(`/roles/${roleId}/candidates`);
}

export type ScreenAllState = { message?: string };

/**
 * POST /api/roles/{role_id}/screenings: queues every New or failed candidate.
 * 409 NoApprovedRubric until the rubric is approved.
 */
export async function screenAllQueued(roleId: string): Promise<ScreenAllState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/screenings", { params: { path: { role_id: roleId } } })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. Nothing was queued." };

  refresh();
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    return { message: error.message };
  }
  return {};
}
