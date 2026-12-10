/**
 * Reads a POST text/event-stream with fetch, because EventSource cannot send a
 * body or an Authorization header. From the integration guide, "Interview streaming".
 */
export type SseEvent = { event: string; data: string };

export async function* postSse(
  url: string,
  token: string,
  body: unknown,
  signal?: AbortSignal,
): AsyncGenerator<SseEvent> {
  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) {
    // Keep the body: a 409 or 422 carries `detail` for the page to show.
    const detail: unknown = await res.json().catch(() => null);
    throw Object.assign(new Error(`HTTP ${res.status}`), { status: res.status, detail });
  }

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    // SSE servers may end lines with \r\n; normalise before splitting
    buffer = (buffer + value).replace(/\r\n/g, "\n");
    let end: number;
    while ((end = buffer.indexOf("\n\n")) !== -1) {
      const raw = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      let event = "message";
      const data: string[] = [];
      for (const line of raw.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).trimStart());
      }
      if (data.length) yield { event, data: data.join("\n") };
    }
  }
}
