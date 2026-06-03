'use client';

/**
 * Reusable UI state components.
 *
 * All states use QuantCodex tokens — functionally monochrome,
 * serious and calm, never visually louder than the data views.
 */

// ── Empty Ticker (no ticker selected) ──
export function EmptyTicker({ message }: { message?: string }) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: 'calc(100vh - 200px)',
        gap: 'var(--space-4)',
      }}
    >
      <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="var(--text-disabled)" strokeWidth="1" strokeLinecap="round">
        <path d="M3 3v18h18" />
        <path d="M7 16l4-6 4 4 4-8" />
      </svg>
      <div style={{ fontSize: '0.9375rem', fontWeight: 500, color: 'var(--text-secondary)' }}>
        No ticker selected
      </div>
      <div style={{ fontSize: '0.8125rem', color: 'var(--text-tertiary)', maxWidth: 300, textAlign: 'center' }}>
        {message || 'Search for a stock in the sidebar to begin analysis.'}
      </div>
    </div>
  );
}


// ── Loading State ──
export function LoadingState({ message }: { message?: string }) {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--space-3)',
        padding: 'var(--space-10) 0',
      }}
    >
      <div className="spinner" />
      <span style={{ fontSize: '0.8125rem', color: 'var(--text-tertiary)' }}>
        {message || 'Loading…'}
      </span>
    </div>
  );
}


// ── Error State ──
export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--space-3)',
        padding: 'var(--space-8)',
        background: 'var(--surface-raised)',
        border: '1px solid var(--border-default)',
        borderRadius: 'var(--radius-sm)',
        margin: 'var(--space-4) 0',
      }}
    >
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--text-tertiary)" strokeWidth="1.5" strokeLinecap="round">
        <circle cx="12" cy="12" r="10" />
        <path d="M12 8v4M12 16h.01" />
      </svg>
      <div style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)', textAlign: 'center', maxWidth: 400, lineHeight: 1.5 }}>
        {message}
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            padding: '4px 14px',
            fontSize: '0.75rem',
            fontFamily: 'var(--font-sans)',
            fontWeight: 500,
            color: 'var(--text-secondary)',
            background: 'transparent',
            border: '1px solid var(--border-default)',
            borderRadius: 'var(--radius-sm)',
            cursor: 'pointer',
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}


// ── Empty Result (data fetched but nothing to show) ──
export function EmptyResult({ message }: { message?: string }) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--space-3)',
        padding: 'var(--space-8)',
      }}
    >
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--text-disabled)" strokeWidth="1" strokeLinecap="round">
        <rect x="3" y="3" width="18" height="18" rx="2" />
        <path d="M9 9l6 6M15 9l-6 6" />
      </svg>
      <div style={{ fontSize: '0.8125rem', color: 'var(--text-tertiary)', maxWidth: 320, textAlign: 'center', lineHeight: 1.5 }}>
        {message || 'No data available for this ticker.'}
      </div>
    </div>
  );
}
