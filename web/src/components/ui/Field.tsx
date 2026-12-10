"use client";

import { useId, useState, type ChangeEvent, type InputHTMLAttributes, type TextareaHTMLAttributes } from "react";

type BaseProps = {
  label: string;
  /** The error text for this field, such as a 422 message from `toApiError`. */
  error?: string;
  /** Show the counter only once the length reaches this many characters. Defaults to always. */
  counterFrom?: number;
  /** Textarea only: 120 px tall (frame 03b) instead of 260 px (frame 02b). */
  compact?: boolean;
};

type InputFieldProps = BaseProps & { multiline?: false } & InputHTMLAttributes<HTMLInputElement>;
type TextareaFieldProps = BaseProps & { multiline: true } & TextareaHTMLAttributes<HTMLTextAreaElement>;
export type FieldProps = InputFieldProps | TextareaFieldProps;

const numberFormat = new Intl.NumberFormat("en-US");

/** Counts code points, as the API's validation does, not UTF-16 units. */
function charCount(value: unknown) {
  return Array.from(String(value ?? "")).length;
}

const controlClasses = [
  "w-full rounded-md border bg-bg px-3.5 py-3 type-ui-body text-ink placeholder:text-ink-faint",
  "focus-visible:outline-2 focus-visible:-outline-offset-1 focus-visible:outline-accent",
  "disabled:bg-surface-muted disabled:text-ink-faint",
].join(" ");

/**
 * A visible label, an input or textarea, a character counter and error text
 * (frames 02b and 02c). Disabled fields use the 02c drafting style.
 */
export function Field(props: FieldProps) {
  // eslint-disable-next-line @typescript-eslint/no-unused-vars -- `multiline` must not reach the DOM
  const { label, error, counterFrom, compact, id: idProp, className = "", multiline, ...rest } = props;
  const autoId = useId();
  const id = idProp ?? autoId;
  const errorId = `${id}-error`;
  const counterId = `${id}-counter`;

  const [uncontrolledCount, setUncontrolledCount] = useState(() => charCount(rest.defaultValue));
  const count = rest.value !== undefined ? charCount(rest.value) : uncontrolledCount;
  const max = rest.maxLength;
  const showCounter = max !== undefined && (counterFrom === undefined || count >= counterFrom);

  const describedBy = [error ? errorId : null, showCounter ? counterId : null].filter(Boolean).join(" ") || undefined;
  const shared = {
    id,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": describedBy,
    className: `${controlClasses} ${error ? "border-decline" : "border-line"} ${className}`,
  };

  return (
    <div className="flex w-full flex-col gap-1.5">
      <div className="flex items-start justify-between gap-4 whitespace-nowrap">
        <label htmlFor={id} className="type-ui-body-medium text-ink">
          {label}
        </label>
        {showCounter ? (
          <span id={counterId} className="type-mono-small text-ink-faint">
            {numberFormat.format(count)} / {numberFormat.format(max)}
          </span>
        ) : null}
      </div>
      {props.multiline ? (
        <textarea
          {...(rest as TextareaHTMLAttributes<HTMLTextAreaElement>)}
          {...shared}
          className={`${compact ? "h-30" : "h-65"} resize-y ${shared.className}`}
          onChange={(e: ChangeEvent<HTMLTextAreaElement>) => {
            setUncontrolledCount(charCount(e.target.value));
            (rest as TextareaHTMLAttributes<HTMLTextAreaElement>).onChange?.(e);
          }}
        />
      ) : (
        <input
          {...(rest as InputHTMLAttributes<HTMLInputElement>)}
          {...shared}
          onChange={(e: ChangeEvent<HTMLInputElement>) => {
            setUncontrolledCount(charCount(e.target.value));
            (rest as InputHTMLAttributes<HTMLInputElement>).onChange?.(e);
          }}
        />
      )}
      {error ? (
        <p id={errorId} className="type-ui-small text-decline">
          {error}
        </p>
      ) : null}
    </div>
  );
}
