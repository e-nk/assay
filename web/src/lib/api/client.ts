import createClient from "openapi-fetch";

import type { paths } from "./schema";

/** For server components and server actions: runs on the Next.js server. */
export const serverApi = createClient<paths>({
  baseUrl: process.env.API_URL ?? "http://localhost:8000",
});

/** For the browser: only the candidate interview page uses this. */
export const browserApi = createClient<paths>({
  baseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
});