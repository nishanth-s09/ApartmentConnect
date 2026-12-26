import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import { AlertOctagon, AlertTriangle, CheckCircle2, Info, Loader2 } from "lucide-react";

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  className = "",
  disabled,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "gate";
  loading?: boolean;
}) {
  const base =
    "inline-flex items-center justify-center gap-2 font-medium rounded-control transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-deep-teal/40 disabled:opacity-55 disabled:cursor-not-allowed";
  const variants = {
    primary: "bg-deep-teal text-warm-ivory hover:bg-[#122e2b]",
    secondary: "bg-white text-deep-teal border border-deep-teal/30 hover:bg-soft-grey/60",
    ghost: "bg-transparent text-charcoal hover:bg-soft-grey/70",
    danger: "bg-status-danger-fg text-white hover:bg-[#6e1e1e]",
  };
  const sizes = {
    sm: "px-3 py-2 text-sm min-h-[38px]",
    md: "px-4 py-2.5 text-base min-h-[44px]",
    gate: "px-5 py-3.5 text-base min-h-[52px]",
  };

  return (
    <button
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      disabled={disabled || loading}
      {...rest}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function InputField({
  label,
  error,
  hint,
  id,
  className = "",
  ...rest
}: InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  error?: string;
  hint?: string;
}) {
  const fieldId = id || rest.name || label.toLowerCase().replace(/\s+/g, "-");
  return (
    <div className="space-y-1.5">
      <label htmlFor={fieldId} className="block text-sm font-medium text-deep-teal">
        {label}
      </label>
      <input
        id={fieldId}
        className={`w-full min-h-[44px] px-3.5 py-2.5 text-base bg-white border rounded-control text-charcoal placeholder:text-muted/60 focus:outline-none focus:ring-2 focus:ring-deep-teal/30 focus:border-deep-teal ${
          error ? "border-status-danger-fg" : "border-soft-grey"
        } ${className}`}
        {...rest}
      />
      {hint && !error && <p className="text-sm text-muted">{hint}</p>}
      {error && (
        <p role="alert" className="text-sm text-status-danger-fg flex items-center gap-1.5">
          <AlertOctagon className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </p>
      )}
    </div>
  );
}

export function StatusBadge({
  tone,
  label,
}: {
  tone: "success" | "warning" | "danger" | "info" | "neutral";
  label: string;
}) {
  const styles = {
    success: "bg-status-success-bg text-status-success-fg",
    warning: "bg-status-warning-bg text-status-warning-fg",
    danger: "bg-status-danger-bg text-status-danger-fg",
    info: "bg-status-info-bg text-status-info-fg",
    neutral: "bg-soft-grey text-charcoal",
  };
  const icons = {
    success: <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />,
    warning: <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />,
    danger: <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />,
    info: <Info className="h-3.5 w-3.5" aria-hidden="true" />,
    neutral: <Info className="h-3.5 w-3.5" aria-hidden="true" />,
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-sm font-medium whitespace-nowrap ${styles[tone]}`}
    >
      {icons[tone]}
      <span>{label}</span>
    </span>
  );
}

export function DemoDataBadge() {
  return <StatusBadge tone="info" label="Demo data" />;
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`card-surface p-6 ${className}`}>{children}</div>;
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="card-surface p-8 flex flex-col items-center justify-center gap-3 text-muted" role="status">
      <Loader2 className="h-6 w-6 animate-spin text-deep-teal" aria-hidden="true" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="card-surface p-8 text-center space-y-2">
      <h3 className="text-lg font-display font-semibold text-deep-teal">{title}</h3>
      <p className="text-sm text-muted max-w-md mx-auto">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="card-surface p-6 border-status-danger-fg/30 bg-status-danger-bg/40 space-y-3" role="alert">
      <div className="flex items-start gap-2.5 text-status-danger-fg">
        <AlertOctagon className="h-5 w-5 shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <p className="font-medium text-base">Unable to load this section</p>
          <p className="text-sm mt-0.5">{message}</p>
        </div>
      </div>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
