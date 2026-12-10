"use server";

import { refresh } from "next/cache";
import { headers } from "next/headers";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import { inviteEmail } from "@/lib/email/invite";
import { sendEmail } from "@/lib/email/resend";

import { getRole } from "../../data";
import { getCandidate } from "./data";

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
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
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
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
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
  /** Where the invite was emailed, when it was. */
  emailedTo?: string;
  /** The email didn't go out, so the reviewer sends the link themselves. */
  emailFailed?: boolean;
};

/** The app's public origin for links that leave the app. */
async function appOrigin() {
  if (process.env.APP_URL) return process.env.APP_URL.replace(/\/$/, "");
  const h = await headers();
  const origin = h.get("origin");
  if (origin) return origin;
  const host = h.get("x-forwarded-host") ?? h.get("host");
  const proto = h.get("x-forwarded-proto") ?? "https";
  return `${proto}://${host}`;
}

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
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    return { message: error.message };
  }
  const invite = { token: result.data.invite_token, expiresAt: result.data.expires_at };

  const [candidateResult, roleResult] = await Promise.all([getCandidate(roleId, candidateId), getRole(roleId)]);
  const candidate = "candidate" in candidateResult ? candidateResult.candidate : null;
  if (!candidate?.email) return { invite };

  const email = inviteEmail({
    candidateName: candidate.name,
    roleTitle: roleResult.role?.title ?? "the role",
    // The token stays in the fragment, so no server logs the link's token.
    link: `${await appOrigin()}/interview#${invite.token}`,
    expiresAt: invite.expiresAt,
  });
  const sent = await sendEmail({ to: candidate.email, ...email, idempotencyKey: `interview-invite/${result.data.id}` });
  // The reason stays server-side and unlogged; the reviewer only needs to know to send the link.
  return sent.ok ? { invite, emailedTo: candidate.email } : { invite, emailFailed: true };
}
