'use client';

import { useEffect, useState, useCallback } from 'react';
import { useApp } from '@/components/AppShell';
import MetricCard from '@/components/MetricCard';
import PlotlyChart from '@/components/PlotlyChart';
import { fetchOHLCV, fetchEDA, fetchQuality, fetchMarketInfo } from '@/lib/api';
import { useWorkspace } from '@/components/WorkspaceContext';
import TickerPanel from '@/components/TickerPanel';

type ChartView = 'candle' | 'line' | 'area';

const CHART_PERIODS = [
  { label: '1D',  value: '1d',  title: 'Today (intraday bars)' },
  { label: '5D',  value: '5d',  title: 'Last 5 trading days (intraday bars)' },
  { label: '1M',  value: '1mo', title: 'Last 30 days' },
  { label: '6M',  value: '6mo', title: 'Last 6 months' },
  { label: 'YTD', value: 'ytd', title: 'Year to date (Jan 1 → today)' },
  { label: '1Y',  value: '1y',  title: 'Trailing 12 months' },
  { label: '5Y',  value: '5y',  title: 'Last 5 years' },
  { label: 'Max', value: 'max', title: 'All available history' },
];

const CHART_VIEWS: { label: string; value: ChartView; icon: string }[] = [
  { label: 'Candle',   value: 'candle', icon: '🕯' },
  { label: 'Line',     value: 'line',   icon: '📈' },
  { label: 'Mountain', value: 'area',   icon: '⛰' },
];

export default function DashboardPage() {
  const { ticker, period, setPeriod } = useApp();
  const workspace = useWorkspace();
  const isMultiPane = workspace.layout.maxPanels > 1;

  // ─── All hooks must be declared before any conditional return ───
  const [ohlcv, setOhlcv] = useState<Record<string, unknown> | null>(null);
  const [eda, setEda] = useState<Record<string, unknown> | null>(null);
  const [quality, setQuality] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [chartPeriod, setChartPeriod] = useState(period);
  const [chartView, setChartView] = useState<ChartView>('candle');
  const [chartLoading, setChartLoading] = useState(false);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [marketInfo, setMarketInfo] = useState<any>(null);
  const [marketTime, setMarketTime] = useState('');

  // ─── MA Overlay State ───
  type MAOverlay = { id: number; type: 'SMA' | 'EMA'; period: number };
  const MA_COLORS = ['#f59e0b', '#3b82f6', '#a855f7', '#ec4899', '#06b6d4'];
  const [maOverlays, setMaOverlays] = useState<MAOverlay[]>([]);
  const [maInput, setMaInput] = useState({ type: 'SMA' as 'SMA' | 'EMA', period: 20 });
  const [nextMaId, setNextMaId] = useState(0);

  const addOverlay = () => {
    if (maOverlays.length >= 5) return;
    setMaOverlays(prev => [...prev, { id: nextMaId, type: maInput.type, period: maInput.period }]);
    setNextMaId(n => n + 1);
  };
  const removeOverlay = (id: number) => setMaOverlays(prev => prev.filter(m => m.id !== id));

  // Compute MA series from close prices
  const computeMA = (closes: number[], type: 'SMA' | 'EMA', period: number): (number | null)[] => {
    if (type === 'SMA') {
      return closes.map((_, i) => {
        if (i < period - 1) return null;
        const slice = closes.slice(i - period + 1, i + 1);
        return slice.reduce((a, b) => a + b, 0) / period;
      });
    }
    // EMA
    const k = 2 / (period + 1);
    const result: (number | null)[] = Array(period - 1).fill(null);
    let ema = closes.slice(0, period).reduce((a, b) => a + b, 0) / period;
    result.push(ema);
    for (let i = period; i < closes.length; i++) {
      ema = closes[i] * k + ema * (1 - k);
      result.push(ema);
    }
    return result;
  };

  // Initial data load (single-pane only, but hook must always be called)
  // chartPeriod is in the dependency array so switching periods triggers a refetch.
  useEffect(() => {
    if (isMultiPane || !ticker) {
      setLoading(false);
      return;
    }
    setLoading(true);
    Promise.all([
      fetchOHLCV(ticker, chartPeriod).catch(() => null),
      fetchEDA(ticker).catch(() => null),
      fetchQuality(ticker).catch(() => null),
    ]).then(([o, e, q]) => {
      setOhlcv(o);
      setEda(e);
      setQuality(q);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [ticker, isMultiPane, chartPeriod]); // eslint-disable-line react-hooks/exhaustive-deps

  // Sync local chartPeriod when sidebar period changes.
  // The refetch is handled by the main data load effect via chartPeriod dependency.
  useEffect(() => {
    if (isMultiPane) return;
    setChartPeriod(period);
  }, [period, isMultiPane]);

  // Fetch market info on ticker change
  useEffect(() => {
    if (isMultiPane || !ticker) return;
    fetchMarketInfo(ticker).then(setMarketInfo).catch(() => setMarketInfo(null));
  }, [ticker, isMultiPane]);

  // Auto-refresh market local time every second
  useEffect(() => {
    if (isMultiPane || !marketInfo?.timezone) return;
    const update = () => {
      try {
        const now = new Date();
        setMarketTime(now.toLocaleTimeString('en-US', {
          timeZone: marketInfo.timezone,
          hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
        }));
      } catch { /* ignore tz errors */ }
    };
    update();
    const id = setInterval(update, 1000);
    return () => clearInterval(id);
  }, [marketInfo?.timezone, isMultiPane]);

  // Chart period change — only re-fetch OHLCV
  const handleChartPeriod = useCallback(async (p: string) => {
    setChartPeriod(p);
    setPeriod(p);
    setChartLoading(true);
    try {
      const o = await fetchOHLCV(ticker, p);
      setOhlcv(o);
    } catch { /* keep existing data */ }
    setChartLoading(false);
  }, [ticker, setPeriod]);

  // ─── Multi-Pane Mode: render workspace grid ───
  if (isMultiPane) {
    return renderWorkspaceGrid();
  }

  // ─── Single-Pane Mode below ───
  if (!ticker) {
    return (
      <div className="empty-state" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: 'calc(100vh - 120px)', gap: 'var(--space-4)' }}>
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-disabled)" strokeWidth="1" strokeLinecap="round">
          <path d="M3 3v18h18" />
          <path d="M7 16l4-6 4 4 4-8" />
        </svg>
        <div className="title-md" style={{ color: 'var(--text-secondary)' }}>No ticker selected</div>
        <div className="body-sm" style={{ color: 'var(--text-tertiary)' }}>Search for a stock or crypto in the sidebar to begin analysis.</div>
      </div>
    );
  }
  if (loading) return <div className="loading"><div className="spinner" />Loading dashboard...</div>;
  if (!ohlcv) return <div className="empty-state">Failed to load data for {ticker}. Try a different ticker.</div>;

  const data = ohlcv as { dates: string[]; close: number[]; open: number[]; high: number[]; low: number[]; volume: number[] };
  const dist = eda ? (eda as { distribution: Record<string, number> }).distribution : null;
  const q = quality as { quality_score: number; total_rows: number; completeness_pct: number } | null;

  const lastPrice = data.close[data.close.length - 1];
  const firstPrice = data.close[0];
  const prevPrice = data.close[data.close.length - 2];
  const dailyChange = prevPrice ? ((lastPrice - prevPrice) / prevPrice) * 100 : 0;
  const periodChange = firstPrice ? ((lastPrice - firstPrice) / firstPrice) * 100 : 0;
  const periodChangeLabel = CHART_PERIODS.find(p => p.value === chartPeriod)?.label || chartPeriod;

  // Build chart traces — price + MA overlays
  const chartData = (): Plotly.Data[] => {
    const traces: Plotly.Data[] = [];

    // Base price trace
    if (chartView === 'candle') {
      traces.push({
        x: data.dates,
        open: data.open,
        high: data.high,
        low: data.low,
        close: data.close,
        type: 'candlestick' as Plotly.PlotType,
        increasing: { line: { color: '#16a34a' } },
        decreasing: { line: { color: '#dc2626' } },
        name: ticker,
      });
    } else if (chartView === 'area') {
      traces.push({
        x: data.dates,
        y: data.close,
        type: 'scatter' as Plotly.PlotType,
        mode: 'lines' as Plotly.ScatterData['mode'],
        fill: 'tozeroy',
        fillcolor: periodChange >= 0 ? 'rgba(22,163,74,0.08)' : 'rgba(220,38,38,0.08)',
        line: { color: periodChange >= 0 ? '#16a34a' : '#dc2626', width: 1.8 },
        name: ticker,
      });
    } else {
      traces.push({
        x: data.dates,
        y: data.close,
        type: 'scatter' as Plotly.PlotType,
        mode: 'lines' as Plotly.ScatterData['mode'],
        line: { color: periodChange >= 0 ? '#16a34a' : '#dc2626', width: 2 },
        name: ticker,
      });
    }

    // MA overlay traces
    maOverlays.forEach((ma, idx) => {
      const values = computeMA(data.close, ma.type, ma.period);
      traces.push({
        x: data.dates,
        y: values,
        type: 'scatter' as Plotly.PlotType,
        mode: 'lines' as Plotly.ScatterData['mode'],
        line: { color: MA_COLORS[idx % MA_COLORS.length], width: 1.5, dash: 'solid' },
        name: `${ma.type}(${ma.period})`,
        hovertemplate: `${ma.type}(${ma.period}): %{y:.2f}<extra></extra>`,
        connectgaps: false,
      });
    });

    return traces;
  };

  // Volume bar colors — green for up days, red for down
  const volColors = data.close.map((c, i) =>
    i === 0 ? 'rgba(156,163,175,0.35)' :
    c >= data.close[i - 1] ? 'rgba(22,163,74,0.25)' : 'rgba(220,38,38,0.25)'
  );

  return (
    <>
      {/* Header with big price display */}
      <div style={{ marginBottom: 'var(--space-4)' }}>
        <div className="page-header" style={{ marginBottom: 'var(--space-1)' }}>
          <h1 className="page-title">{ticker}</h1>
          <span className="body-sm text-tertiary">{q ? `${data.dates.length} data points` : ''}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 'var(--space-3)' }}>
          <span style={{ fontSize: '2rem', fontWeight: 600, fontFamily: 'var(--font-mono)', color: 'var(--text-primary)', lineHeight: 1 }}>
            {lastPrice?.toFixed(2)}
          </span>
          <span style={{
            fontSize: '0.9375rem',
            fontWeight: 500,
            fontFamily: 'var(--font-mono)',
            color: dailyChange >= 0 ? 'var(--status-success)' : 'var(--status-error)',
          }}>
            {dailyChange >= 0 ? '+' : ''}{dailyChange.toFixed(2)}%
          </span>
        </div>

        {/* ─── Market Status Bar ─── */}
        {marketInfo && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 'var(--space-4)',
            marginTop: 'var(--space-3)',
            padding: 'var(--space-2) var(--space-4)',
            background: 'var(--surface-sunken)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.8125rem',
            flexWrap: 'wrap',
          }}>
            {/* Exchange flag + name */}
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 500, color: 'var(--text-primary)' }}>
              <span style={{ fontSize: '1.1rem' }}>{marketInfo.flag}</span>
              {marketInfo.exchange}
            </span>

            {/* Separator */}
            <span style={{ width: 1, height: 16, background: 'var(--border-default)' }} />

            {/* Status pill */}
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '5px',
              padding: '2px 10px',
              borderRadius: '10px',
              fontSize: '0.6875rem',
              fontWeight: 600,
              letterSpacing: '0.04em',
              textTransform: 'uppercase' as const,
              color: marketInfo.is_open ? '#16a34a' : marketInfo.status === 'pre-market' ? '#d97706' : '#dc2626',
              background: marketInfo.is_open ? 'rgba(22,163,74,0.1)' : marketInfo.status === 'pre-market' ? 'rgba(217,119,6,0.1)' : 'rgba(220,38,38,0.1)',
            }}>
              <span style={{
                width: 6, height: 6, borderRadius: '50%',
                background: marketInfo.is_open ? '#16a34a' : marketInfo.status === 'pre-market' ? '#d97706' : '#dc2626',
                animation: marketInfo.is_open ? 'pulse 2s infinite' : 'none',
              }} />
              {marketInfo.status === 'pre-market' ? 'Pre-Market' : marketInfo.is_open ? 'Open' : 'Closed'}
            </span>

            {/* Separator */}
            <span style={{ width: 1, height: 16, background: 'var(--border-default)' }} />

            {/* Market local time */}
            <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', fontSize: '0.75rem' }}>
              🕐 {marketTime || marketInfo.local_time_formatted} {marketInfo.tz_abbr}
            </span>

            {/* Separator */}
            <span style={{ width: 1, height: 16, background: 'var(--border-default)' }} />

            {/* Trading hours */}
            <span style={{ color: 'var(--text-tertiary)', fontSize: '0.75rem' }}>
              {marketInfo.trading_hours}
            </span>

            {/* Status detail */}
            <span style={{ color: 'var(--text-tertiary)', fontSize: '0.6875rem', fontStyle: 'italic', marginLeft: 'auto' }}>
              {marketInfo.status_detail}
            </span>
          </div>
        )}
      </div>

      {/* ─── Price Chart Card ─── */}
      <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 'var(--space-4)' }}>
        {/* Chart toolbar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: 'var(--space-3) var(--space-4)',
          borderBottom: '1px solid var(--border-subtle)',
          flexWrap: 'wrap',
          gap: 'var(--space-2)',
        }}>
          {/* Period pills */}
          <div style={{ display: 'flex', gap: '2px', background: 'var(--surface-raised)', borderRadius: 'var(--radius-sm)', padding: '2px' }}>
            {CHART_PERIODS.map(p => (
              <button
                key={p.value}
                onClick={() => handleChartPeriod(p.value)}
                style={{
                  padding: '4px 10px',
                  fontSize: '0.75rem',
                  fontWeight: chartPeriod === p.value ? 600 : 400,
                  fontFamily: 'var(--font-sans)',
                  color: chartPeriod === p.value ? 'var(--action-primary-text)' : 'var(--text-secondary)',
                  background: chartPeriod === p.value ? 'var(--action-primary)' : 'transparent',
                  border: 'none',
                  borderRadius: 'var(--radius-sm)',
                  cursor: 'pointer',
                  transition: 'all 120ms ease',
                  letterSpacing: '0.02em',
                }}
              >
                {p.label}
              </button>
            ))}
          </div>

          {/* Right side: period return badge + chart type toggle */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            {/* Period return badge */}
            <span style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '3px 10px',
              borderRadius: '12px',
              fontSize: '0.8125rem',
              fontWeight: 600,
              fontFamily: 'var(--font-mono)',
              color: periodChange >= 0 ? '#16a34a' : '#dc2626',
              background: periodChange >= 0 ? 'rgba(22,163,74,0.1)' : 'rgba(220,38,38,0.1)',
            }}>
              {periodChange >= 0 ? '↑' : '↓'} {Math.abs(periodChange).toFixed(2)}%
              <span style={{ fontWeight: 400, fontSize: '0.6875rem', opacity: 0.7 }}>{periodChangeLabel}</span>
            </span>

            {/* Separator */}
            <span style={{ width: 1, height: 20, background: 'var(--border-subtle)' }} />

            {/* Chart view toggle */}
            <div style={{ display: 'flex', gap: '2px', background: 'var(--surface-raised)', borderRadius: 'var(--radius-sm)', padding: '2px' }}>
              {CHART_VIEWS.map(v => (
                <button
                  key={v.value}
                  onClick={() => setChartView(v.value)}
                  title={v.label}
                  style={{
                    padding: '4px 8px',
                    fontSize: '0.75rem',
                    fontFamily: 'var(--font-sans)',
                    color: chartView === v.value ? 'var(--action-primary-text)' : 'var(--text-secondary)',
                    background: chartView === v.value ? 'var(--action-primary)' : 'transparent',
                    border: 'none',
                    borderRadius: 'var(--radius-sm)',
                    cursor: 'pointer',
                    transition: 'all 120ms ease',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                  }}
                >
                  <span style={{ fontSize: '0.8125rem' }}>{v.icon}</span>
                  <span>{v.label}</span>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* ─── MA Overlay Controls ─── */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-2)',
          padding: 'var(--space-2) var(--space-4)',
          borderBottom: '1px solid var(--border-subtle)',
          background: 'var(--surface-sunken)',
          flexWrap: 'wrap',
        }}>
          <span style={{ fontSize: '0.6875rem', fontWeight: 600, letterSpacing: '0.06em', color: 'var(--text-tertiary)', textTransform: 'uppercase' as const }}>
            Overlays
          </span>

          {/* SMA / EMA toggle */}
          <div style={{ display: 'flex', gap: '2px', background: 'var(--surface-raised)', borderRadius: 'var(--radius-sm)', padding: '2px' }}>
            {(['SMA', 'EMA'] as const).map(t => (
              <button key={t} onClick={() => setMaInput(prev => ({ ...prev, type: t }))} style={{
                padding: '3px 8px', fontSize: '0.7rem', fontWeight: maInput.type === t ? 600 : 400,
                color: maInput.type === t ? 'var(--action-primary-text)' : 'var(--text-secondary)',
                background: maInput.type === t ? 'var(--action-primary)' : 'transparent',
                border: 'none', borderRadius: 'var(--radius-xs)', cursor: 'pointer', fontFamily: 'var(--font-mono)',
              }}>{t}</button>
            ))}
          </div>

          {/* Period input */}
          <input
            type="number"
            min={2} max={500}
            value={maInput.period}
            onChange={e => setMaInput(prev => ({ ...prev, period: Math.max(2, Math.min(500, parseInt(e.target.value) || 20)) }))}
            style={{
              width: 56, padding: '3px 6px', fontSize: '0.75rem', fontFamily: 'var(--font-mono)',
              background: 'var(--surface-raised)', border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-xs)', color: 'var(--text-primary)', textAlign: 'center',
            }}
          />

          {/* Quick presets */}
          {[15, 20, 50, 100, 200].map(p => (
            <button key={p} onClick={() => {
              if (maOverlays.length >= 5) return;
              setMaOverlays(prev => [...prev, { id: nextMaId, type: maInput.type, period: p }]);
              setNextMaId(n => n + 1);
            }} style={{
              padding: '3px 7px', fontSize: '0.6875rem', fontFamily: 'var(--font-mono)',
              color: 'var(--text-secondary)', background: 'var(--surface-raised)',
              border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-xs)',
              cursor: maOverlays.length >= 5 ? 'not-allowed' : 'pointer',
              opacity: maOverlays.length >= 5 ? 0.4 : 1,
            }}>{p}</button>
          ))}

          {/* Add button */}
          <button onClick={addOverlay} disabled={maOverlays.length >= 5} style={{
            padding: '3px 10px', fontSize: '0.75rem', fontWeight: 600,
            color: 'var(--action-primary-text)', background: 'var(--action-primary)',
            border: 'none', borderRadius: 'var(--radius-xs)', cursor: 'pointer',
            opacity: maOverlays.length >= 5 ? 0.4 : 1,
          }}>+ Add</button>

          {/* Active overlay tags */}
          <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', marginLeft: 'var(--space-1)' }}>
            {maOverlays.map((ma, idx) => (
              <span key={ma.id} style={{
                display: 'inline-flex', alignItems: 'center', gap: '4px',
                padding: '2px 8px', borderRadius: '10px', fontSize: '0.6875rem',
                fontFamily: 'var(--font-mono)', fontWeight: 600,
                color: MA_COLORS[idx % MA_COLORS.length],
                background: `${MA_COLORS[idx % MA_COLORS.length]}18`,
                border: `1px solid ${MA_COLORS[idx % MA_COLORS.length]}40`,
              }}>
                {ma.type}({ma.period})
                <button onClick={() => removeOverlay(ma.id)} style={{
                  background: 'none', border: 'none', cursor: 'pointer', padding: 0,
                  color: MA_COLORS[idx % MA_COLORS.length], fontSize: '0.875rem', lineHeight: 1,
                }}>×</button>
              </span>
            ))}
            {maOverlays.length === 0 && (
              <span style={{ fontSize: '0.6875rem', color: 'var(--text-disabled)', fontStyle: 'italic' }}>
                No overlays — add an MA above or click a preset
              </span>
            )}
          </div>
        </div>

        {/* Chart area */}
        <div style={{ position: 'relative' }}>
          {chartLoading && (
            <div style={{
              position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: 'rgba(255,255,255,0.7)', zIndex: 2, backdropFilter: 'blur(2px)',
            }}>
              <div className="spinner" />
            </div>
          )}
          <PlotlyChart
            title="Price History"
            data={chartData()}
            layout={{
              margin: { t: 8, b: 30, l: 55, r: 10 },
              xaxis: {
                rangeslider: { visible: false },
                type: 'date',
                showgrid: false,
                linecolor: 'var(--border-subtle)',
              },
              yaxis: {
                side: 'right',
                showgrid: true,
                gridcolor: 'rgba(0,0,0,0.04)',
                linecolor: 'var(--border-subtle)',
              },
              showlegend: maOverlays.length > 0,
              legend: { x: 1, xanchor: 'right', y: 0.99, font: { size: 10 }, bgcolor: 'rgba(255,255,255,0.85)', bordercolor: 'rgba(0,0,0,0.08)', borderwidth: 1 },
              hovermode: 'x unified',
            }}
            style={{ height: '380px' }}
          />
        </div>

        {/* Volume subplot */}
        <div style={{ borderTop: '1px solid var(--border-subtle)' }}>
          <PlotlyChart
            title="Volume"
            data={[{
              x: data.dates,
              y: data.volume,
              type: 'bar' as Plotly.PlotType,
              marker: { color: volColors },
              hovertemplate: 'Vol: %{y:,.0f}<extra></extra>',
            }]}
            layout={{
              margin: { t: 2, b: 20, l: 55, r: 10 },
              yaxis: { showticklabels: false, showgrid: false },
              xaxis: { showticklabels: false, showgrid: false },
              showlegend: false,
              hovermode: 'x',
            }}
            style={{ height: '80px' }}
          />
        </div>
      </div>

      {/* ─── Metrics Grid ─── */}
      <div className="metric-grid">
        <MetricCard label="Last Close" value={lastPrice?.toFixed(2)} change={dailyChange} />
        <MetricCard label="Data Points" value={data.dates?.length || 0} />
        <MetricCard label="Quality Score" value={q ? `${q.quality_score}%` : '—'} />
        <MetricCard label="Ann. Volatility" value={dist ? `${(dist.annualized_volatility * 100).toFixed(1)}%` : '—'} />
        <MetricCard label="Ann. Return" value={dist ? `${(dist.annualized_return * 100).toFixed(1)}%` : '—'} />
        <MetricCard label="Skewness" value={dist?.skewness?.toFixed(3) ?? '—'} />
      </div>
    </>
  );

  // ─── Multi-Pane Workspace ───
  function renderWorkspaceGrid() {
    const { layout, panels, activePanel, setActivePanel, removePanel, updatePanel, addPanel } = workspace;
    const slots = Array.from({ length: layout.maxPanels }, (_, i) => panels[i] || null);

    return (
      <div
        className="workspace-grid"
        style={{
          display: 'grid',
          gridTemplateColumns: layout.gridCols,
          gridTemplateRows: layout.gridRows,
          gap: 'var(--space-3)',
          height: 'calc(100vh - 60px)',
          padding: 'var(--space-3)',
        }}
      >
        {slots.map((panel, idx) => {
          if (panel) {
            return (
              <div key={panel.id}>
                <TickerPanel
                  panel={panel}
                  isActive={panel.id === activePanel}
                  onSelect={() => setActivePanel(panel.id)}
                  onRemove={() => removePanel(panel.id)}
                  onUpdate={(u) => updatePanel(panel.id, u)}
                  showRemove={panels.length > 1}
                />
              </div>
            );
          }
          return <EmptySlot key={`empty-${idx}`} onAddTicker={addPanel} />;
        })}
      </div>
    );
  }
}

// ─── Empty Slot Component with Drag & Drop ───
function EmptySlot({ onAddTicker }: { onAddTicker: (ticker: string) => void }) {
  const [dragOver, setDragOver] = useState(false);

  return (
    <div
      className={`workspace-empty-slot ${dragOver ? 'workspace-empty-slot--drag-over' : ''}`}
      onDragOver={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; setDragOver(true); }}
      onDragLeave={() => setDragOver(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragOver(false);
        const symbol = e.dataTransfer.getData('application/x-ticker');
        if (symbol) onAddTicker(symbol);
      }}
    >
      <div className="empty-slot-content">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" opacity="0.25">
          <path d="M3 3v18h18" />
          <path d="M7 16l4-6 4 4 4-8" />
        </svg>
        <span className="body-sm" style={{ marginTop: 'var(--space-2)', color: 'var(--text-disabled)' }}>
          Drag a ticker here
        </span>
      </div>
    </div>
  );
}
