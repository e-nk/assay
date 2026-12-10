const CELLS = [1, 2, 3, 4, 5] as const;
const oneDecimal = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });

type ScoreBarProps = {
  /** A score from 1 to 5, or null when there is none. */
  score: number | null | undefined;
  className?: string;
};

/**
 * Five 14 px cells plus `n/5` in mono (Figma "ScoreBar").
 * With no score, every cell is empty and the label is a dash.
 */
export function ScoreBar({ score, className = "" }: ScoreBarProps) {
  const hasScore = typeof score === "number" && Number.isFinite(score);
  const filled = hasScore ? Math.round(score) : 0;
  const label = hasScore ? `${oneDecimal.format(score)} out of 5` : "No score";

  return (
    <span role="img" aria-label={label} className={`inline-flex items-center gap-2.5 ${className}`}>
      <span aria-hidden className="flex gap-0.75">
        {CELLS.map((cell) => (
          <span
            key={cell}
            className={`size-3.5 rounded-[2px] ${cell <= filled ? "bg-ink" : "bg-score-empty"}`}
          />
        ))}
      </span>
      <span aria-hidden className={`type-mono-data ${hasScore ? "text-ink" : "text-ink-faint"}`}>
        {hasScore ? `${oneDecimal.format(score)}/5` : "—"}
      </span>
    </span>
  );
}
