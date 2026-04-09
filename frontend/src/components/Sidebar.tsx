'use client';

import { useState, useCallback, useRef, useEffect } from 'react';
import { searchTicker } from '@/lib/api';
import { useWorkspace, LAYOUTS } from './WorkspaceContext';
import LayoutIcon from './LayoutIcon';

interface SidebarProps {
  ticker: string;
  onTickerChange: (t: string) => void;
  period: string;
  onPeriodChange: (p: string) => void;
}

const PERIODS = [
  { label: '1D',  value: '1d',  title: 'Today — intraday bars' },
  { label: '5D',  value: '5d',  title: 'Last 5 trading days — intraday bars' },
  { label: '1M',  value: '1mo', title: 'Last 30 days' },
  { label: '6M',  value: '6mo', title: 'Last 6 months' },
  { label: 'YTD', value: 'ytd', title: 'Year to date (Jan 1 → today)' },
  { label: '1Y',  value: '1y',  title: 'Trailing 12 months' },
  { label: '5Y',  value: '5y',  title: 'Last 5 years' },
  { label: 'Max', value: 'max', title: 'All available history' },
];

export default function Sidebar({ ticker, onTickerChange, period, onPeriodChange }: SidebarProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Array<{ symbol: string; name: string }>>([]);
  const [searching, setSearching] = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const workspace = useWorkspace();

  const isMultiPane = workspace.layout.maxPanels > 1;

  // Debounced auto-suggest
  const handleInputChange = useCallback((value: string) => {
    setQuery(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (value.trim().length < 2) { setResults([]); return; }

    debounceRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const data = await searchTicker(value.trim());
        setResults(data || []);
      } catch { setResults([]); }
      setSearching(false);
    }, 300);
  }, []);

  useEffect(() => {
    return () => { if (debounceRef.current) clearTimeout(debounceRef.current); };
  }, []);

  const selectTicker = (symbol: string) => {
    if (isMultiPane) {
      // In multi-pane: update active panel's ticker
      const activeP = workspace.panels.find(p => p.id === workspace.activePanel);
      if (activeP) {
        workspace.updatePanel(activeP.id, { ticker: symbol });
      }
    } else {
      onTickerChange(symbol);
    }
    setResults([]);
    setQuery(symbol);
  };

  // Drag start handler for multi-pane
  const handleDragStart = (e: React.DragEvent, symbol: string) => {
    e.dataTransfer.setData('application/x-ticker', symbol);
    e.dataTransfer.effectAllowed = 'copy';
    const dragEl = document.createElement('div');
    dragEl.textContent = symbol;
    dragEl.style.cssText = 'position:fixed;top:-100px;padding:4px 10px;background:var(--action-primary);color:var(--action-primary-text);border-radius:2px;font:500 12px/1 var(--font-mono);';
    document.body.appendChild(dragEl);
    e.dataTransfer.setDragImage(dragEl, 0, 0);
    setTimeout(() => document.body.removeChild(dragEl), 0);
  };

  return (
    <aside className="sidebar">
      {/* ─── Layout ─── */}
      <div className="sidebar-group">
        <div className="sidebar-section-title">View</div>
        <div className="layout-selector">
          {LAYOUTS.map(l => (
            <button
              key={l.id}
              className={`layout-btn ${workspace.layout.id === l.id ? 'active' : ''}`}
              onClick={() => workspace.setLayout(l.id)}
              title={l.label}
            >
              <LayoutIcon layout={l.id} size={26} active={workspace.layout.id === l.id} />
            </button>
          ))}
        </div>
      </div>

      {/* ─── Ticker ─── */}
      <div className="sidebar-group">
        <div className="sidebar-section-title">
          Ticker
          {isMultiPane && (
            <span className="label-sm" style={{ fontWeight: 400, color: 'var(--text-disabled)', marginLeft: '6px', textTransform: 'none', letterSpacing: 0 }}>
              drag to grid
            </span>
          )}
        </div>
        <input
          className="input-field"
          placeholder="Search (e.g. AAPL, BTC-USD)"
          value={query}
          onChange={e => handleInputChange(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Enter' && results.length > 0) selectTicker(results[0].symbol);
          }}
        />
        {searching && <span className="text-tertiary body-sm" style={{ marginTop: '4px' }}>Searching…</span>}
        {results.length > 0 && (
          <div className="search-results-dropdown">
            {results.slice(0, 8).map(r => (
              <div
                key={r.symbol}
                className="search-result-item"
                draggable={isMultiPane}
                onDragStart={(e) => handleDragStart(e, r.symbol)}
                onClick={() => selectTicker(r.symbol)}
              >
                <span className="mono-md" style={{ fontWeight: 500, flex: 1 }}>{r.symbol}</span>
                <span className="text-tertiary" style={{ fontSize: '0.625rem', maxWidth: '90px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {r.name?.slice(0, 24)}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Active ticker display (single-pane) */}
        {!isMultiPane && ticker && (
          <div className="metadata-row" style={{ marginTop: 'var(--space-3)', borderTop: 'none' }}>
            <div className="meta-item">
              <span className="meta-key label-sm">Active</span>
              <span className="meta-value mono-md">{ticker}</span>
            </div>
          </div>
        )}
      </div>

      {/* ─── Panels list (multi-pane) ─── */}
      {isMultiPane && workspace.panels.length > 0 && (
        <div className="sidebar-group">
          <div className="sidebar-section-title">
            Panels
            <span style={{ fontWeight: 400, color: 'var(--text-disabled)', marginLeft: '4px', textTransform: 'none', letterSpacing: 0 }}>
              {workspace.panels.length}/{workspace.layout.maxPanels}
            </span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
            {workspace.panels.map(p => (
              <button
                key={p.id}
                className={`panel-list-item ${p.id === workspace.activePanel ? 'active' : ''}`}
                onClick={() => workspace.setActivePanel(p.id)}
              >
                <span className="mono-md" style={{ fontWeight: 500 }}>{p.ticker}</span>
                <span className="mono-sm" style={{ color: 'var(--text-tertiary)' }}>{p.period}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* ─── Period ─── */}
      <div className="sidebar-group">
        <div className="sidebar-section-title">Period</div>
        <div className="segment-group" style={{ flexWrap: 'wrap' }}>
          {PERIODS.map(p => (
            <button
              key={p.value}
              title={p.title}
              className={`segment-btn ${period === p.value ? 'active' : ''}`}
              onClick={() => {
                onPeriodChange(p.value);
                if (isMultiPane && workspace.activePanel) {
                  workspace.updatePanel(workspace.activePanel, { period: p.value });
                }
              }}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="sidebar-group" style={{ marginTop: 'auto' }}>
        <div className="body-sm text-tertiary">QuantScope v0.1</div>
      </div>
    </aside>
  );
}
