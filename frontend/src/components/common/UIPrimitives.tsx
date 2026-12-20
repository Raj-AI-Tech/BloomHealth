import React, { useEffect, useRef } from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2, ShieldAlert } from 'lucide-react';

export function StatusPill({
  label,
  tone = 'neutral',
}: {
  label: string;
  tone?: 'positive' | 'warning' | 'negative' | 'info' | 'neutral' | 'lime';
}) {
  const styles: Record<string, string> = {
    positive: 'bg-brand-pale text-semantic-positive-deep border border-brand-neutral',
    lime: 'bg-brand-primary text-ink border border-brand-neutral',
    warning: 'bg-[#fff3bf] text-semantic-warning-content border border-[#f5d547]',
    negative: 'bg-[#fde8e8] text-semantic-negative-darkest border border-[#f5bcbc]',
    info: 'bg-[#e3f6ff] text-[#075985] border border-[#b6e4fc]',
    neutral: 'bg-canvas-soft text-ink-body border border-[#d5dad2]',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1 rounded-full text-xs font-semibold max-w-full whitespace-normal sm:whitespace-nowrap break-words ${
        styles[tone] || styles.neutral
      }`}
    >
      {label}
    </span>
  );
}

export function severityToTone(severity: string): 'positive' | 'warning' | 'negative' | 'info' | 'neutral' {
  const s = severity.toLowerCase();
  if (s === 'critical' || s === 'infeasible' || s === 'rejected') return 'negative';
  if (s === 'warning' || s === 'low' || s.includes('partial')) return 'warning';
  if (s === 'healthy' || s === 'normal' || s === 'optimal' || s === 'feasible' || s === 'approved' || s === 'resolved' || s === 'positive') {
    return 'positive';
  }
  if (s === 'informational' || s === 'reviewed') return 'info';
  return 'neutral';
}

export function KpiCard({
  label,
  value,
  subtext,
  badge,
  badgeTone = 'neutral',
  icon,
  highlightDark = false,
  className = '',
}: {
  label: string;
  value: string | number;
  subtext?: string;
  badge?: string;
  badgeTone?: 'positive' | 'warning' | 'negative' | 'info' | 'neutral' | 'lime';
  icon?: React.ReactNode;
  highlightDark?: boolean;
  className?: string;
}) {
  return (
    <div
      className={`rounded-2xl sm:rounded-3xl p-4 sm:p-5 transition-colors border ${
        highlightDark
          ? 'bg-ink text-white border-ink'
          : 'bg-canvas text-ink border-[#d7dcd4]'
      } ${className}`}
    >
      <div className="flex items-start justify-between gap-2">
        <span className={`text-[11px] sm:text-xs font-semibold uppercase tracking-wide ${highlightDark ? 'text-brand-neutral' : 'text-ink-mute'}`}>
          {label}
        </span>
        {icon && (
          <div
            className={`w-8 h-8 sm:w-9 sm:h-9 rounded-full flex items-center justify-center shrink-0 ${
              highlightDark ? 'bg-white/10 text-brand-primary' : 'bg-canvas-soft text-ink'
            }`}
          >
            {icon}
          </div>
        )}
      </div>
      <div className={`mt-2 text-2xl sm:text-3xl lg:text-4xl display-kpi ${highlightDark ? 'text-brand-primary' : 'text-ink'}`}>
        {value}
      </div>
      <div className="mt-2.5 sm:mt-3 flex items-center justify-between gap-2 flex-wrap">
        {subtext && (
          <span className={`text-xs ${highlightDark ? 'text-canvas-soft/80' : 'text-ink-body'}`}>
            {subtext}
          </span>
        )}
        {badge && <StatusPill label={badge} tone={badgeTone} />}
      </div>
    </div>
  );
}

export function SectionCard({
  title,
  subtitle,
  action,
  children,
  className = '',
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`bg-canvas rounded-2xl sm:rounded-3xl p-4 sm:p-6 border border-[#d7dcd4] min-w-0 ${className}`}>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 sm:mb-5">
        <div className="min-w-0">
          <h2 className="text-base sm:text-lg font-bold tracking-tight text-ink">{title}</h2>
          {subtitle && <p className="text-xs sm:text-sm text-ink-body mt-0.5">{subtitle}</p>}
        </div>
        {action && <div className="shrink-0">{action}</div>}
      </div>
      {children}
    </section>
  );
}

export function SyntheticBanner() {
  return (
    <div className="flex flex-wrap items-start sm:items-center justify-between gap-2 bg-brand-pale border border-brand-neutral rounded-2xl px-3.5 sm:px-4 py-2.5 text-xs text-ink-deep">
      <div className="flex items-start sm:items-center gap-2 font-medium min-w-0">
        <Info className="w-4 h-4 shrink-0 text-semantic-positive-deep mt-0.5 sm:mt-0" />
        <span>
          <strong>Operational Decision Support Only:</strong> All hospital records, ML forecasts, and resource plans use synthetic demonstration data. Recommendations require authorized administrator review.
        </span>
      </div>
      <span className="px-2.5 py-0.5 rounded-full bg-canvas text-ink font-semibold border border-brand-neutral shrink-0">
        Synthetic Demo
      </span>
    </div>
  );
}

export function LoadingState({ message = 'Loading live operational intelligence...' }: { message?: string }) {
  return (
    <div className="bg-canvas rounded-3xl p-12 border border-[#d7dcd4] flex flex-col items-center justify-center text-center">
      <Loader2 className="w-8 h-8 animate-spin text-ink mb-3" />
      <p className="text-sm font-medium text-ink-body">{message}</p>
    </div>
  );
}

export function ErrorState({
  message = 'Failed to retrieve data from the backend service.',
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="bg-[#fde8e8] rounded-3xl p-8 border border-[#f5bcbc] flex flex-col items-center justify-center text-center">
      <ShieldAlert className="w-8 h-8 text-semantic-negative mb-2" />
      <p className="text-sm font-semibold text-semantic-negative-darkest">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 px-5 py-2.5 rounded-3xl bg-ink text-white text-sm font-semibold hover:opacity-90"
        >
          Retry Request
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="bg-canvas-soft rounded-3xl p-10 text-center border border-[#d5dad2]">
      <CheckCircle2 className="w-8 h-8 text-semantic-positive mx-auto mb-2" />
      <p className="text-base font-semibold text-ink">{title}</p>
      <p className="text-sm text-ink-body mt-1">{description}</p>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  tone = 'primary',
  onConfirm,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  tone?: 'primary' | 'danger';
  onConfirm: () => void;
  onClose: () => void;
  children?: React.ReactNode;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  const headingId = 'confirm-dialog-title';

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={headingId}
      onClose={onClose}
      className="rounded-3xl p-0 max-w-lg w-[calc(100%-2rem)] bg-canvas text-ink border border-[#d5dad2] shadow-xl"
    >
      <div className="p-6">
        <div className="flex items-start gap-3">
          <div
            className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${
              tone === 'danger' ? 'bg-[#fde8e8] text-semantic-negative' : 'bg-brand-pale text-ink-deep'
            }`}
          >
            <AlertTriangle className="w-5 h-5" aria-hidden="true" />
          </div>
          <div>
            <h1 id={headingId} className="text-lg font-bold text-ink">
              {title}
            </h1>
            <p className="text-sm text-ink-body mt-1">{description}</p>
          </div>
        </div>
        {children && <div className="mt-4">{children}</div>}
        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            type="button"
            autoFocus
            onClick={onClose}
            className="px-5 py-2.5 rounded-3xl bg-canvas-soft text-ink text-sm font-semibold hover:bg-[#dce1d9]"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`px-6 py-2.5 rounded-3xl text-sm font-semibold ${
              tone === 'danger'
                ? 'bg-semantic-negative text-white hover:bg-semantic-negative-deep'
                : 'bg-brand-primary text-ink hover:bg-brand-active'
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </dialog>
  );
}
