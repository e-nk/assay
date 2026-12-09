import "server-only";

import { SignJWT } from "jose";
import createClient from "openapi-fetch";

import { auth } from "@/auth";

import type { paths } from "./schema";

const secret = new TextEncoder().encode(process.env.REVIEWER_TOKEN_SECRET);

export async function reviewerApi() {
  const session = await auth();
  const email = session?.user?.email;
  if (!email) throw new Error("Not signed in");

  const token = await new SignJWT({ email })
    .setProtectedHeader({ alg: "HS256" })
    .setIssuer("assay-web")
    .setAudience("assay-api")
    .setIssuedAt()
    .setExpirationTime("5m")
    .sign(secret);

  return createClient<paths>({
    baseUrl: process.env.API_URL ?? "http://localhost:8000",
    headers: { Authorization: `Bearer ${token}` },
  });
}