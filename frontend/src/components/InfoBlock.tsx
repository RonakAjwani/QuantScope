'use client';

import { useState } from 'react';

interface InfoBlockProps {
  /** Title shown in the header (e.g., "How to read backtest results"). */
  title: string;
  /** Body text — 2-4 sentences of interpretation guidance. */
  children: React.ReactNode;
  /** Start expanded (default: false). */
  defaultOpen?: boolean;
}

/**
 * Collapsible educational info block.
 * Collapsed by default, expands on click with smooth height transition.
 * Uses QuantCodex tokens: border-left accent, body-sm text, --text-secondary color.
 */
export default function InfoBlock({ title, children, defaultOpen = false }: InfoBlockProps) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div
      className="qs-infoblock"
      style={{
        borderLeft: '2px solid var(--border-default)',
        marginTop: 'var(--space-3)',
      }}
    >
      <button
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-2)',
          width: '100%',
          padding: '6px 10px',
          background: 'none',
          border: 'none',
          cursor: 'pointer',
          color: 'var(--text-tertiary)',
          fontSize: '0.75rem',
          fontWeight: 500,
          fontFamily: 'var(--font-sans)',
          transition: 'color var(--transition-fast)',
          textAlign: 'left',
        }}
      >
        <svg
          width="10"
          height="10"
          viewBox="0 0 10 10"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          style={{
            transform: open ? 'rotate(90deg)' : 'rotate(0deg)',
            transition: 'transform var(--transition-base)',
            flexShrink: 0,
          }}
        >
          <path d="M3 1.5L7 5L3 8.5" />
        </svg>
        {title}
      </button>

      <div
        style={{
          overflow: 'hidden',
          maxHeight: open ? '400px' : '0',
          opacity: open ? 1 : 0,
          transition: 'max-height var(--transition-slow), opacity var(--transition-base)',
        }}
      >
        <div
          style={{
            padding: '4px 10px 10px 22px',
            fontSize: '0.8125rem',
            lineHeight: 1.5,
            color: 'var(--text-secondary)',
          }}
        >
          {children}
        </div>
      </div>
    </div>
  );
}
