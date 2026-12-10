"use client";

import { useState } from "react";

/** The Source panel: the job description, clipped until the reviewer opens it (frame 03). */
export function SpecPanel({ spec }: { spec: string }) {
  const [open, setOpen] = useState(false);
  return (
    <section aria-label="Job description" className="flex flex-col gap-3 rounded-lg border border-line p-6">
      <h2 className="type-ui-label text-ink-faint">Job description</h2>
      <p id="role-spec" className={`whitespace-pre-line type-ui-small text-ink-muted ${open ? "" : "line-clamp-5"}`}>
        {spec}
      </p>
      <button
        type="button"
        aria-expanded={open}
        aria-controls="role-spec"
        onClick={() => setOpen((o) => !o)}
        className="self-start type-ui-small font-medium text-ink hover:text-accent"
      >
        {open ? "Show less" : "Show all"}
      </button>
    </section>
  );
}
