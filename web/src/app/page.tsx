
import { Suspense } from "react";
import { serverApi } from "@/lib/api/client";

async function ApiStatus() {
  const result = await serverApi.GET("/api/health").catch(() => null);
  if (!result) {
    return <p>API unreachable. Is uvicorn running?</p>;
  }

  const { data, error } = result;
  if (error || !data) {
    return <p>API returned an error</p>;
  }

  return (
    <p>
      API {data.status}, environment: {data.environment}
    </p>
  );
}

export default function Home() {
  return (
    <main className="mx-auto max-w-xl p-10">
      <h1 className="text-2xl font-semibold">Assay</h1>

      <Suspense fallback={<p>Checking API...</p>}>
        <ApiStatus />
      </Suspense>
    </main>
  );
}
