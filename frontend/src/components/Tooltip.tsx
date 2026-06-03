'use client';

import { useState, useRef, useEffect, useCallback } from 'react';

interface TooltipProps {
  /** Short label displayed as the trigger alongside the info icon. */
  label: string;
  /** One-sentence definition. */
  definition: string;
  /** Plain-English example. */
  example: string;
}

/**
 * Educational tooltip triggered by a small info icon next to a metric label.
 * Shows a popover with a definition and example on hover/click.
 */
export default function Tooltip({ label, definition, example }: TooltipProps) {
  const [open, setOpen] = useState(false);
  const [above, setAbove] = useState(true);
  const triggerRef = useRef<HTMLSpanElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);

  // Auto-flip if near viewport top
  useEffect(() => {
    if (open && triggerRef.current) {
      const rect = triggerRef.current.getBoundingClientRect();
      setAbove(rect.top > 120);
    }
  }, [open]);

  // Close on outside click
  const handleClickOutside = useCallback((e: MouseEvent) => {
    if (
      tooltipRef.current &&
      !tooltipRef.current.contains(e.target as Node) &&
      triggerRef.current &&
      !triggerRef.current.contains(e.target as Node)
    ) {
      setOpen(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [open, handleClickOutside]);

  return (
    <span className="qs-tooltip-wrapper" style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
      <span>{label}</span>
      <span
        ref={triggerRef}
        className="qs-tooltip-trigger"
        role="button"
        tabIndex={0}
        aria-label={`Info: ${label}`}
        onClick={() => setOpen(!open)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onKeyDown={(e) => e.key === 'Enter' && setOpen(!open)}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          width: 15,
          height: 15,
          borderRadius: 'var(--radius-sm)',
          border: '1px solid var(--border-default)',
          fontSize: '0.5625rem',
          lineHeight: 1,
          color: 'var(--text-tertiary)',
          cursor: 'pointer',
          transition: 'color var(--transition-fast), border-color var(--transition-fast)',
          flexShrink: 0,
          userSelect: 'none',
        }}
      >
        i
      </span>

      {open && (
        <div
          ref={tooltipRef}
          className="qs-tooltip-popover"
          role="tooltip"
          style={{
            position: 'absolute',
            left: '50%',
            transform: 'translateX(-50%)',
            ...(above
              ? { bottom: 'calc(100% + 6px)' }
              : { top: 'calc(100% + 6px)' }),
            zIndex: 'var(--z-dropdown)' as unknown as number,
            minWidth: 200,
            maxWidth: 280,
            padding: '10px 12px',
            background: 'var(--surface-inverse)',
            color: 'var(--text-inverse)',
            borderRadius: 'var(--radius-sm)',
            boxShadow: 'var(--shadow-md)',
            animation: 'qs-tooltip-fade 100ms ease',
            pointerEvents: 'none',
          }}
        >
          <div style={{ fontSize: '0.75rem', lineHeight: 1.45, fontWeight: 500, marginBottom: 4 }}>
            {definition}
          </div>
          <div style={{ fontSize: '0.6875rem', lineHeight: 1.4, opacity: 0.75 }}>
            {example}
          </div>
        </div>
      )}

      <style>{`
        @keyframes qs-tooltip-fade {
          from { opacity: 0; transform: translateX(-50%) translateY(${above ? '4px' : '-4px'}); }
          to   { opacity: 1; transform: translateX(-50%) translateY(0); }
        }
        .qs-tooltip-trigger:hover,
        .qs-tooltip-trigger:focus-visible {
          color: var(--text-primary) !important;
          border-color: var(--border-strong) !important;
        }
      `}</style>
    </span>
  );
}


/**
 * Static map of metric tooltips.
 * Import and look up by metric key when rendering metric labels.
 */
export const METRIC_TOOLTIPS: Record<string, { definition: string; example: string }> = {
  total_return: {
    definition: 'Total percentage gain or loss of the strategy over the full backtest period.',
    example: 'A 42% total return means your initial capital grew by 42%.',
  },
  excess_return: {
    definition: 'How much the strategy outperformed (or underperformed) buy-and-hold.',
    example: 'An excess return of +8% means the strategy beat holding the stock by 8 percentage points.',
  },
  sharpe_ratio: {
    definition: 'Measures return earned per unit of risk taken.',
    example: 'A Sharpe of 1.5 means you earned 1.5% extra return for every 1% of volatility.',
  },
  max_drawdown: {
    definition: 'The largest peak-to-trough decline in your strategy equity.',
    example: 'A -20% drawdown means at the worst point, your 1,00,000 was worth 80,000.',
  },
  calmar_ratio: {
    definition: 'Annual return divided by maximum drawdown — rewards consistent returns.',
    example: 'A Calmar of 2.0 means your annual return was 2x your worst drawdown.',
  },
  hit_rate: {
    definition: 'Percentage of trades that ended with a profit.',
    example: 'A 55% hit rate means roughly 55 out of 100 trades were winners.',
  },
  total_trades: {
    definition: 'Number of round-trip trades (entry + exit) executed by the strategy.',
    example: '208 trades over 5 years is roughly one trade every 6 trading days.',
  },
  profit_factor: {
    definition: 'Ratio of gross profits to gross losses. Above 1.0 means net profitable.',
    example: 'A profit factor of 1.8 means every 1 unit lost was recovered by 1.8 units gained.',
  },
  avg_win: {
    definition: 'Average return on winning trades.',
    example: 'An avg win of 1.2% means profitable trades gained 1.2% on average.',
  },
  avg_loss: {
    definition: 'Average return on losing trades.',
    example: 'An avg loss of -0.8% means losing trades dropped 0.8% on average.',
  },
  cost_drag: {
    definition: 'Proportion of your gross return consumed by transaction costs.',
    example: 'A 15% cost drag means 15% of your profits went to brokerage and fees.',
  },
  annualized_return: {
    definition: 'Compound annual growth rate (CAGR) of the strategy.',
    example: 'An annualized return of 12% means the strategy grew at ~12% per year on average.',
  },
};
