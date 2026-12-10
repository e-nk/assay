import { redirect } from "next/navigation";

/** The app starts at Roles. Signed-out visitors are sent on to sign-in by the proxy. */
export default function Home() {
  redirect("/roles");
}
