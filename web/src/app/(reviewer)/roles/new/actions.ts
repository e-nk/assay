"use server";

import { redirect } from "next/navigation";

import { toApiError } from "@/lib/api/errors";
import { API_REJECTED_SIGN_IN } from "@/lib/api/reviewer-errors";
import { reviewerApi } from "@/lib/api/reviewer";

export type CreateRoleState = {
  message?: string;
  fieldErrors?: Record<string, string>;
};

/**
 * POST /api/roles. The request waits while the agent drafts the rubric,
 * often 10 to 30 seconds. On 201 it goes to the new role's Rubric tab.
 */
export async function createRole(_prev: CreateRoleState, formData: FormData): Promise<CreateRoleState> {
  const title = String(formData.get("title") ?? "");
  const spec = String(formData.get("spec") ?? "");

  const api = await reviewerApi();
  const result = await api.POST("/api/roles", { body: { title, spec } }).catch(() => null);

  if (!result) {
    return { message: "Could not reach the API. The role was not created." };
  }

  if (result.error || !result.data) {
    const error = toApiError(result.error, result.response);
    if (error.status === 401) redirect(API_REJECTED_SIGN_IN);
    if (error.status >= 500) {
      return {
        message:
          "The agent could not draft a rubric. The role is saved and shows as Drafting failed in the roles list.",
      };
    }
    return { message: error.status === 422 ? undefined : error.message, fieldErrors: error.fieldErrors };
  }

  redirect(`/roles/${result.data.id}`);
}
