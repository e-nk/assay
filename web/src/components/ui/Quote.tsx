type QuoteProps = {
  /** The quoted text, without quotation marks. */
  text: string;
  /** The caption under the quote, such as "Exact match in CV". */
  caption?: string;
  className?: string;
};

/** A 2 px accent rule, an italic quote and a mono caption (frame 05, evidence quote). */
export function Quote({ text, caption, className = "" }: QuoteProps) {
  return (
    <figure className={`flex gap-3.5 ${className}`}>
      <span aria-hidden className="w-0.5 shrink-0 self-stretch bg-accent" />
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <blockquote className="type-quote text-ink">
          <p>“{text}”</p>
        </blockquote>
        {caption ? <figcaption className="type-mono-small text-ink-faint">{caption}</figcaption> : null}
      </div>
    </figure>
  );
}
