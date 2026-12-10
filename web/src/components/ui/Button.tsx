import type { ButtonHTMLAttributes } from "react";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

const variantClasses: Record<ButtonVariant, string> = {
  primary: "bg-ink text-bg",
  secondary: "ring-1 ring-line ring-inset bg-bg text-ink",
  ghost: "text-ink",
  danger: "ring-1 ring-line ring-inset bg-bg text-decline",
};

/**
 * Button classes, for links that must look like a button (Figma "Button").
 * Disabled and pending buttons use the 45% opacity from frame 02c.
 */
export function buttonClasses(variant: ButtonVariant = "primary", className = "") {
  return [
    "inline-flex items-center gap-2 rounded-md px-4.5 py-2.5 whitespace-nowrap type-ui-body-medium",
    "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent",
    "disabled:cursor-not-allowed disabled:opacity-45 aria-disabled:cursor-not-allowed aria-disabled:opacity-45",
    // A pending button is working, not unavailable: keep it readable and show the spinner.
    "aria-busy:disabled:cursor-progress aria-busy:disabled:opacity-80",
    variantClasses[variant],
    className,
  ]
    .filter(Boolean)
    .join(" ");
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  /** True while a long request runs. Disables the button and shows `pendingLabel`. */
  pending?: boolean;
  /** The in-progress label from the design, such as "Drafting rubric…". */
  pendingLabel?: string;
};

export function Button({
  variant = "primary",
  pending = false,
  pendingLabel,
  disabled,
  type = "button",
  className,
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || pending}
      aria-busy={pending || undefined}
      className={buttonClasses(variant, className)}
      {...rest}
    >
      {pending ? <Spinner /> : null}
      {pending && pendingLabel ? pendingLabel : children}
    </button>
  );
}

/** A 14 px ring in the text colour, shown while a button's request runs. */
export function Spinner({ className = "" }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={`inline-block size-3.5 shrink-0 animate-spin rounded-full border-2 border-current border-r-transparent ${className}`}
    />
  );
}
