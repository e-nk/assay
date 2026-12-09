import { Suspense } from "react";

import { reviewerApi } from "@/lib/api/reviewer";

async function RoleList() {
  const api = await reviewerApi();
  const { data, error } = await api.GET("/api/roles");
  if (error || !data) return <p>Could not load roles.</p>;
  return (
    <ul className="mt-4 space-y-2">
      {data.map((role) => (
        <li key={role.id}>
          {role.title} · {role.status}
        </li>
      ))}
    </ul>
  );
}

export default function RolesPage() {
  return (
    <section>
      <h1 className="text-xl font-semibold">Roles</h1>
      <Suspense fallback={<p className="mt-4">Loading…</p>}>
        <RoleList />
      </Suspense>
    </section>
  );
}