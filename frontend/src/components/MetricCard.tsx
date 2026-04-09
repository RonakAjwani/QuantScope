'use client';

interface MetricCardProps {
  label: string;
  value: string | number;
  change?: number | null;
  mono?: boolean;
}

export default function MetricCard({ label, value, change, mono = true }: MetricCardProps) {
  const changeClass = change !== undefined && change !== null
    ? change > 0 ? 'text-success' : change < 0 ? 'text-error' : ''
    : '';

  const changeText = change !== undefined && change !== null
    ? `${change > 0 ? '+' : ''}${typeof change === 'number' ? change.toFixed(2) : change}%`
    : null;

  return (
    <div className="card" style={{ padding: 'var(--space-5) var(--space-6)' }}>
      <div className="label-md" style={{ color: 'var(--text-tertiary)', marginBottom: 'var(--space-2)' }}>
        {label}
      </div>
      <div
        className={mono ? 'display-sm' : 'display-sm'}
        style={mono ? { fontFamily: 'var(--font-mono)' } : {}}
      >
        {typeof value === 'number' ? value.toLocaleString() : value}
      </div>
      {changeText && (
        <div className={`body-sm ${changeClass}`} style={{ marginTop: 'var(--space-1)' }}>
          {changeText}
        </div>
      )}
    </div>
  );
}
