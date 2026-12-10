"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { reviewerApi } from "@/lib/api/reviewer";

export type ActionState = {
  message?: string;
  fieldErrors?: Record<string, string>;
  /** Bumped on success so a form can close itself. */
  done?: number;
};

type Ids = { roleId: string; candidateId: string };

const unreachable = { message: "Could not reach the API. Nothing changed." };

/** POST …/candidates/{candidate_id}/screenings. 409 ScreeningInProgress while one is queued or running. */
export async function rescreen({ roleId, candidateId }: Ids): Promise<ActionState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/candidates/{candidate_id}/screenings", {
      params: { path: { role_id: roleId, candidate_id: candidateId } },
    })
    .catch(() => null);
  if (!result) return unreachable;
  refresh();
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect("/sign-in");
    return { message: error.message };
  }
  return { done: Date.now() };
}

/**
 * PATCH …/screenings/{screening_id}/scores/{criterion_id} with {score, note}.
 * The server recomputes the overall score and recommendation, so the page refetches.
 */
export async function overrideScore(
  ids: Ids & { screeningId: string; criterionId: string },
  _prev: ActionState,
  formData: FormData,
): Promise<ActionState> {
  const score = Number(formData.get("score"));
  const note = String(formData.get("note") ?? "");
  const api = await reviewerApi();
  const result = await api
    .PATCH("/api/roles/{role_id}/candidates/{candidate_id}/screenings/{screening_id}/scores/{criterion_id}", {
      params: {
        path: {
          role_id: ids.roleId,
          candidate_id: ids.candidateId,
          screening_id: ids.screeningId,
          criterion_id: ids.criterionId,
        },
      },
      body: { score, note },
    })
    .catch(() => null);
  if (!result) return unreachable;
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect("/sign-in");
    if (error.status === 409) refresh();
    return { message: error.status === 422 ? undefined : error.message, fieldErrors: error.fieldErrors };
  }
  refresh();
  return { done: Date.now() };
}

export type InviteState = {
  message?: string;
  /** Shown once. Never logged and never put in a URL the server sees. */
  invite?: { token: string; expiresAt: string };
};

/** POST …/candidates/{candidate_id}/interviews: a one-time invite token. */
export async function createInvite({ roleId, candidateId }: Ids): Promise<InviteState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/candidates/{candidate_id}/interviews", {
      params: { path: { role_id: roleId, candidate_id: candidateId } },
    })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. No invite was created." };
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect("/sign-in");
    return { message: error.message };
  }
  return { invite: { token: result.data.invite_token, expiresAt: result.data.expires_at } };
}
