import { AlertTriangle, Inbox, Loader2, RefreshCw } from 'lucide-react';
import './StatePanel.css';

interface StatePanelProps {
  variant: 'loading' | 'empty' | 'error';
  title: string;
  message?: string;
  onRetry?: () => void;
  retryLabel?: string;
}

export default function StatePanel({
  variant,
  title,
  message,
  onRetry,
  retryLabel = 'Retry',
}: StatePanelProps) {
  const isError = variant === 'error';
  const Icon = variant === 'loading' ? Loader2 : isError ? AlertTriangle : Inbox;

  return (
    <div
      className={`state-panel state-panel--${variant}`}
      role={isError ? 'alert' : 'status'}
      aria-live="polite"
    >
      <Icon
        size={18}
        className={variant === 'loading' ? 'state-panel__spin' : 'state-panel__icon'}
        aria-hidden="true"
      />
      <div className="state-panel__body">
        <p className="state-panel__title">{title}</p>
        {message && <p className="state-panel__message">{message}</p>}
      </div>
      {onRetry && (
        <button type="button" className="btn btn-ghost" onClick={onRetry}>
          <RefreshCw size={13} aria-hidden="true" />
          <span>{retryLabel}</span>
        </button>
      )}
    </div>
  );
}
