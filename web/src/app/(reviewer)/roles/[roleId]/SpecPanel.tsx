"use client";

import { useState } from "react";

/** The Source panel: the job description, clipped until the reviewer opens it (frame 03). */
export function SpecPanel({ spec }: { spec: string }) {
  const [open, setOpen] = useState(false);
  return (
    <section className="flex flex-col gap-2.5 rounded-lg bg-surface-muted p-5">
      <h2 className="type-ui-label text-ink-faint">Source</h2>
      <p className="type-ui-title text-ink">Job description</p>
      <p id="role-spec" className={`whitespace-pre-line type-ui-small text-ink-muted ${open ? "" : "line-clamp-4"}`}>
        {spec}
      </p>
      <button
        type="button"
        aria-expanded={open}
        aria-controls="role-spec"
        onClick={() => setOpen((o) => !o)}
        className="self-start type-ui-small text-accent hover:underline"
      >
        {open ? "Show less" : "Read full description"}
      </button>
    </section>
  );
}
