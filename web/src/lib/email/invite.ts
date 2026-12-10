import "server-only";

type InviteEmail = { candidateName: string; roleTitle: string; link: string; expiresAt: string };

const escape = (value: string) =>
  value.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

const expiry = (iso: string) =>
  new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", timeZone: "UTC" }).format(
    new Date(iso),
  ) + " UTC";

/** The candidate's interview invite. Plain layout, one link, no scores or reviewer notes. */
export function inviteEmail({ candidateName, roleTitle, link, expiresAt }: InviteEmail) {
  const first = candidateName.trim().split(/\s+/)[0] || "there";
  const subject = `Your written interview for ${roleTitle}`;
  const until = expiry(expiresAt);

  const text = [
    `Hi ${first},`,
    "",
    `Thanks for applying for ${roleTitle}. The next step is a short written interview.`,
    "Answer in your own words, at your own pace. Your progress is saved as you go.",
    "",
    `Start the interview: ${link}`,
    "",
    `The link works once, for you only, until ${until}.`,
  ].join("\n");

  const html = `<!doctype html>
<html>
  <body style="margin:0;padding:0;background:#ffffff;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;">
      <tr>
        <td align="center" style="padding:48px 24px;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;color:#14161F;">
            <tr><td style="font-size:20px;letter-spacing:-0.3px;padding-bottom:40px;">Assay</td></tr>
            <tr><td style="font-size:15px;line-height:1.55;padding-bottom:16px;">Hi ${escape(first)},</td></tr>
            <tr><td style="font-size:15px;line-height:1.55;padding-bottom:16px;">Thanks for applying for <strong>${escape(roleTitle)}</strong>. The next step is a short written interview.</td></tr>
            <tr><td style="font-size:15px;line-height:1.55;color:#5B6070;padding-bottom:32px;">Answer in your own words, at your own pace. Your progress is saved as you go.</td></tr>
            <tr>
              <td style="padding-bottom:32px;">
                <a href="${escape(link)}" style="display:inline-block;background:#14161F;color:#ffffff;text-decoration:none;font-size:15px;font-weight:500;padding:12px 20px;border-radius:6px;">Start the interview</a>
              </td>
            </tr>
            <tr><td style="font-size:13px;line-height:1.5;color:#8C91A1;border-top:1px solid #E4E6EC;padding-top:24px;">The link works once, for you only, until ${escape(until)}. If the button doesn’t work, copy this address into your browser:<br><span style="color:#5B6070;word-break:break-all;">${escape(link)}</span></td></tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>`;

  return { subject, html, text };
}
