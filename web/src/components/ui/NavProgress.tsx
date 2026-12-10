"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

/**
 * A 2 px accent bar at the top of the page while an in-app link loads.
 * Starts on a plain left click of a same-origin link to another page, and
 * stops when the pathname changes.
 */
export function NavProgress() {
  const pathname = usePathname();
  const [loadingFrom, setLoadingFrom] = useState<string | null>(null);

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const link = (e.target as Element | null)?.closest?.("a[href]");
      if (!(link instanceof HTMLAnchorElement) || link.target === "_blank" || link.hasAttribute("download")) return;
      const url = new URL(link.href, window.location.href);
      if (url.origin !== window.location.origin || url.pathname === window.location.pathname) return;
      setLoadingFrom(window.location.pathname);
    }
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  // A navigation that never changes the path (a redirect back here, a failed load) must not leave the bar up.
  useEffect(() => {
    if (loadingFrom === null) return;
    const timer = window.setTimeout(() => setLoadingFrom(null), 15_000);
    return () => window.clearTimeout(timer);
  }, [loadingFrom]);

  const loading = loadingFrom !== null && loadingFrom === pathname;
  if (!loading) return null;
  return (
    <div role="progressbar" aria-label="Loading page" className="fixed inset-x-0 top-0 z-50 h-0.5 overflow-hidden">
      <div className="h-full w-1/3 animate-[nav-progress_1.1s_ease-in-out_infinite] bg-accent" />
    </div>
  );
}
