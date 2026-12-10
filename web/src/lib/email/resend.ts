import "server-only";

type Email = {
  to: string;
  subject: string;
  html: string;
  text: string;
  /** Resend drops a repeat send with the same key within 24 hours. */
  idempotencyKey?: string;
};

export type SendResult = { ok: true } | { ok: false; message: string };

/**
 * POST https://api.resend.com/emails. Reads RESEND_API_KEY and RESEND_FROM on the server only.
 * Nothing here logs the message: the body carries the one-time invite link.
 */
export async function sendEmail({ to, subject, html, text, idempotencyKey }: Email): Promise<SendResult> {
  const apiKey = process.env.RESEND_API_KEY;
  const from = process.env.RESEND_FROM;
  if (!apiKey || !from) return { ok: false, message: "Email isn’t set up on the server." };

  const response = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
      ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {}),
    },
    body: JSON.stringify({ from, to: [to], subject, html, text }),
    cache: "no-store",
  }).catch(() => null);

  if (!response) return { ok: false, message: "Couldn’t reach the email service." };
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { message?: unknown } | null;
    const detail = typeof body?.message === "string" ? body.message : `status ${response.status}`;
    return { ok: false, message: `The email didn’t send (${detail}).` };
  }
  return { ok: true };
}
