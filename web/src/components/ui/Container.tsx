import type { ReactNode } from "react";

/** The 1120 px content column (160 px side padding at 1440). Bands sit outside it, full width. */
export function Container({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-content px-6 lg:px-0 ${className}`}>{children}</div>;
}
