import type { components } from "./schema";

type ValidationError = components["schemas"]["ValidationError"];

export type ApiError = {
  status: number;
  /** `detail` as the API wrote it, for showing to the user. */
  message: string;
  /** For a 422: field name to message. Nested fields join with dots, e.g. `criteria.0.weight`. */
  fieldErrors: Record<string, string>;
};

/** Where a FastAPI validation error points that is not a field name. */
const LOCATION_ROOTS = new Set(["body", "query", "path", "header", "cookie"]);

function isValidationList(detail: unknown): detail is ValidationError[] {
  return (
    Array.isArray(detail) &&
    detail.every((d) => typeof d === "object" && d !== null && Array.isArray(d.loc) && typeof d.msg === "string")
  );
}

function fieldName(loc: ValidationError["loc"]): string {
  const parts = loc[0] !== undefined && LOCATION_ROOTS.has(String(loc[0])) ? loc.slice(1) : loc;
  return parts.join(".");
}

/**
 * Turns a failed openapi-fetch result into `{ status, message, fieldErrors }`.
 *
 * Pass the `error` and `response` from the call:
 *   const { data, error, response } = await api.POST(...);
 *   if (error) return toApiError(error, response);
 *
 * 401, 403, 404 and 409 bodies are `{"detail": "<message>"}`, shown as written.
 * A 422 body lists `{loc, msg, type}`; each maps to its form field. An error
 * that names no field (a whole-body error) goes into `message`.
 */
export function toApiError(error: unknown, response: Response): ApiError {
  const status = response.status;
  const detail = typeof error === "object" && error !== null && "detail" in error ? error.detail : undefined;

  if (typeof detail === "string" && detail) {
    return { status, message: detail, fieldErrors: {} };
  }

  if (isValidationList(detail)) {
    const fieldErrors: Record<string, string> = {};
    const unplaced: string[] = [];
    for (const item of detail) {
      const name = fieldName(item.loc);
      if (!name) unplaced.push(item.msg);
      else fieldErrors[name] ??= item.msg;
    }
    const message = unplaced.length ? unplaced.join(" ") : "Some fields are not valid.";
    return { status, message, fieldErrors };
  }

  return { status, message: `The request failed (HTTP ${status}).`, fieldErrors: {} };
}
