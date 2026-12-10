import Image from "next/image";

/** The Assay mark and wordmark, used in every header. */
export function Wordmark() {
  return (
    <span className="flex items-center gap-2.5 text-ink">
      <Image src="/assay-icon-black.svg" alt="" width={28} height={28} priority className="size-7 shrink-0" />
      <span className="type-wordmark">Assay</span>
    </span>
  );
}
