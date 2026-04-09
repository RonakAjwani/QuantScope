'use client';

import { useEffect, useState, useCallback } from 'react';
import PlotlyChart from '@/components/PlotlyChart';
import { fetchOHLCV, fetchMarketInfo } from '@/lib/api';
import type { PanelState } from '@/components/WorkspaceContext';

interface TickerPanelProps {
  panel: PanelState;
  isActive: boolean;
  onSelect: () => void;
  onRemove: () => void;
  onUpdate: (updates: Partial<PanelState>) => void;
  showRemove: boolean;
}

const SHORT_PERIODS = [
  { label: '1D', value: '1d' }, { label: '5D', value: '5d' },
  { label: '1M', value: '1mo' }, { label: '6M', value: '6mo' },
  { label: '1Y', value: '1y' }, { label: '5Y', value: '5y' },
];

export default function TickerPanel({ panel, isActive, onSelect, onRemove, onUpdate, showRemove }: TickerPanelProps) {
  const [data, setData] = useState<{
    dates: string[]; close: number[]; open: number[]; high: number[];
    low: number[]; volume: number[];
  } | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [marketInfo, setMarketInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [marketTime, setMarketTime] = useState('');
  const [dragOver, setDragOver] = useState(false);

  useEffect(() => {
    if (!panel.ticker) return;
    setLoading(true);
    fetchOHLCV(panel.ticker, panel.period)
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, [panel.ticker, panel.period]);

  useEffect(() => {
    if (!panel.ticker) return;
    fetchMarketInfo(panel.ticker).then(setMarketInfo).catch(() => setMarketInfo(null));
  }, [panel.ticker]);

  useEffect(() => {
    if (!marketInfo?.timezone) return;
    const update = () => {
      try {
        setMarketTime(new Date().toLocaleTimeString('en-US', {
          timeZone: marketInfo.timezone, hour: '2-digit', minute: '2-digit', hour12: false,
        }));
      } catch { /* ignore */ }
    };
    update();
    const id = setInterval(update, 1000);
    return () => clearInterval(id);
  }, [marketInfo?.timezone]);

  const chartData = useCallback(() => {
    if (!data) return [];
    if (panel.chartView === 'candle') {
      return [{
        type: 'candlestick' as const,
        x: data.dates, open: data.open, high: data.high, low: data.low, close: data.close,
        increasing: { line: { color: 'var(--chart-bull, #16a34a)' } },
        decreasing: { line: { color: 'var(--chart-bear, #dc2626)' } },
      }];
    }
    return [{
      type: 'scatter' as const,
      x: data.dates, y: data.close, mode: 'lines' as const,
      fill: panel.chartView === 'area' ? 'tozeroy' as const : undefined,
      line: { color: 'var(--chart-equity, #0a0a0a)', width: 1.5 },
      fillcolor: 'rgba(10,10,10,0.06)',
    }];
  }, [data, panel.chartView]);

  const lastPrice = data ? data.close[data.close.length - 1] : null;
  const prevPrice = data && data.close.length > 1 ? data.close[data.close.length - 2] : null;
  const dailyChange = lastPrice && prevPrice ? ((lastPrice - prevPrice) / prevPrice) * 100 : 0;

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; setDragOver(true);
  };
  const handleDragLeave = () => setDragOver(false);
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault(); setDragOver(false);
    const symbol = e.dataTransfer.getData('application/x-ticker');
    if (symbol) onUpdate({ ticker: symbol });
  };

  return (
    <div
      className={`ticker-panel ${isActive ? 'ticker-panel--active' : ''} ${dragOver ? 'ticker-panel--drag-over' : ''}`}
      onClick={onSelect}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      {/* Header */}
      <div className="ticker-panel__header">
        <div className="ticker-panel__info">
          {marketInfo && (
            <span className="ticker-panel__exchange">
              <span>{marketInfo.flag}</span>
              <span className="label-sm" style={{ letterSpacing: '0.04em' }}>{marketInfo.exchange}</span>
              <span style={{
                width: 5, height: 5, borderRadius: '50%', flexShrink: 0,
                background: marketInfo.is_open ? 'var(--status-success)' : 'var(--status-error)',
              }} />
            </span>
          )}
          <span className="mono-md" style={{ fontWeight: 600 }}>{panel.ticker}</span>
          {lastPrice && (
            <>
              <span className="mono-md">{lastPrice.toFixed(2)}</span>
              <span className={`mono-sm ${dailyChange >= 0 ? 'text-positive' : 'text-negative'}`} style={{ fontWeight: 500 }}>
                {dailyChange >= 0 ? '+' : ''}{dailyChange.toFixed(2)}%
              </span>
            </>
          )}
        </div>
        <div className="ticker-panel__actions">
          {marketInfo && (
            <span className="mono-sm" style={{ color: 'var(--text-tertiary)' }}>{marketTime}</span>
          )}
          {showRemove && (
            <button className="ticker-panel__close" onClick={(e) => { e.stopPropagation(); onRemove(); }} title="Remove">
              <svg width="10" height="10" viewBox="0 0 10 10" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
                <line x1="2" y1="2" x2="8" y2="8" /><line x1="8" y1="2" x2="2" y2="8" />
              </svg>
            </button>
          )}
        </div>
      </div>

      {/* Chart */}
      <div className="ticker-panel__chart">
        {loading ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-tertiary)' }}>
            <div className="spinner" style={{ width: 14, height: 14, borderWidth: 1.5 }} />
          </div>
        ) : data ? (
          <PlotlyChart
            data={chartData()}
            layout={{
              margin: { t: 2, b: 22, l: 40, r: 8 },
              xaxis: { showgrid: false, rangeslider: { visible: false } },
              yaxis: { showgrid: true, gridcolor: 'var(--chart-grid, rgba(0,0,0,0.05))', side: 'right' },
              plot_bgcolor: 'transparent', paper_bgcolor: 'transparent',
              showlegend: false, autosize: true,
            }}
            style={{ width: '100%', height: '100%' }}
          />
        ) : (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-tertiary)', fontSize: '0.8125rem' }}>No data</div>
        )}
      </div>

      {/* Footer controls */}
      <div className="ticker-panel__footer">
        {SHORT_PERIODS.map(p => (
          <button
            key={p.value}
            className={`segment-btn ${panel.period === p.value ? 'active' : ''}`}
            onClick={(e) => { e.stopPropagation(); onUpdate({ period: p.value }); }}
            style={{ padding: '1px 6px', fontSize: '0.625rem' }}
          >
            {p.label}
          </button>
        ))}
        <span className="tp-divider" />
        {(['candle', 'line', 'area'] as const).map(v => (
          <button
            key={v}
            className={`segment-btn ${panel.chartView === v ? 'active' : ''}`}
            onClick={(e) => { e.stopPropagation(); onUpdate({ chartView: v }); }}
            style={{ padding: '1px 6px', fontSize: '0.625rem' }}
            title={v}
          >
            {v === 'candle' ? 'C' : v === 'line' ? 'L' : 'A'}
          </button>
        ))}
      </div>
    </div>
  );
}
