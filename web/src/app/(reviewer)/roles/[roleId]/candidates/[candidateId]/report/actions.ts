"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";
import type { components } from "@/lib/api/schema";

export type ReportActionState = {
  message?: string;
  fieldErrors?: Record<string, string>;
};

type Ids = { roleId: string; candidateId: string };

/** POST …/reports. Runs the model inside the request; 409 NoScreeningYet without a screening. */
export async function writeReport(ids: Ids): Promise<ReportActionState> {
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/candidates/{candidate_id}/reports", {
      params: { path: { role_id: ids.roleId, candidate_id: ids.candidateId } },
    })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. No report was written." };
  refresh();
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    if (error.status >= 500) return { message: "The agent could not write the report. Try again." };
    return { message: error.message };
  }
  return {};
}

/** POST …/reports/{report_id}/decision with {decision, note}. */
export async function recordDecision(
  ids: Ids & { reportId: string },
  _prev: ReportActionState,
  formData: FormData,
): Promise<ReportActionState> {
  const decision = String(formData.get("decision") ?? "") as components["schemas"]["ReviewerDecision"];
  const note = String(formData.get("note") ?? "");
  const api = await reviewerApi();
  const result = await api
    .POST("/api/roles/{role_id}/candidates/{candidate_id}/reports/{report_id}/decision", {
      params: { path: { role_id: ids.roleId, candidate_id: ids.candidateId, report_id: ids.reportId } },
      body: { decision, note },
    })
    .catch(() => null);
  if (!result) return { message: "Could not reach the API. The decision was not recorded." };
  if (result.data === undefined) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    if (error.status === 409) refresh();
    return { message: error.status === 422 ? undefined : error.message, fieldErrors: error.fieldErrors };
  }
  refresh();
  return {};
}
