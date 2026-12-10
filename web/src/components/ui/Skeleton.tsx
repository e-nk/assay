type SkeletonProps = { className?: string };

/** A muted block that pulses while content loads. Size it with `className`. */
export function Skeleton({ className = "" }: SkeletonProps) {
  return <span aria-hidden className={`block animate-pulse rounded-sm bg-score-empty ${className}`} />;
}

/** Wraps a skeleton so screen readers hear one "Loading" instead of empty blocks. */
export function SkeletonGroup({ label, className = "", children }: { label: string; className?: string; children: React.ReactNode }) {
  return (
    <div role="status" aria-label={label} aria-busy className={className}>
      {children}
    </div>
  );
}

/** A table placeholder: a header rule, then `rows` rows of blocks sized by `columns` (Tailwind widths). */
export function TableSkeleton({ label, columns, rows = 5 }: { label: string; columns: string[]; rows?: number }) {
  return (
    <SkeletonGroup label={label}>
      <div className="flex gap-6 border-b border-line py-3.5">
        {columns.map((_, i) => (
          <div key={i} className="flex-1">
            <Skeleton className="h-3 w-16" />
          </div>
        ))}
      </div>
      {Array.from({ length: rows }, (_, r) => (
        <div key={r} className="flex items-center gap-6 border-b border-line py-6">
          {columns.map((w, i) => (
            <div key={i} className="flex-1">
              <Skeleton className={`h-4 ${w}`} />
            </div>
          ))}
        </div>
      ))}
    </SkeletonGroup>
  );
}
