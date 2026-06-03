'use client';

import { useEffect, useState } from 'react';
import { useApp } from '@/components/AppShell';
import MetricCard from '@/components/MetricCard';
import PlotlyChart from '@/components/PlotlyChart';
import { EmptyTicker, LoadingState, ErrorState } from '@/components/StatusStates';
import { fetchOHLCV, fetchEDA, fetchACF, fetchQuality, fetchDistribution, getErrorMessage } from '@/lib/api';

type TabType = 'eda' | 'table';

export default function DataPage() {
  const { ticker, period } = useApp();
  const [tab, setTab] = useState<TabType>('eda');
  const [ohlcv, setOhlcv] = useState<Record<string, unknown> | null>(null);
  const [eda, setEda] = useState<Record<string, unknown> | null>(null);
  const [acf, setAcf] = useState<Record<string, unknown> | null>(null);
  const [quality, setQuality] = useState<Record<string, unknown> | null>(null);
  const [dist, setDist] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!ticker) return;
    setLoading(true);
    setError('');
    Promise.all([
      fetchOHLCV(ticker, period).catch(() => null),
      fetchEDA(ticker).catch(() => null),
      fetchACF(ticker).catch(() => null),
      fetchQuality(ticker).catch(() => null),
      fetchDistribution(ticker).catch(() => null),
    ]).then(([o, e, a, q, d]) => {
      setOhlcv(o); setEda(e); setAcf(a); setQuality(q); setDist(d);
      if (!o && !e) setError('Failed to load data for this ticker.');
      setLoading(false);
    }).catch((err) => { setError(getErrorMessage(err)); setLoading(false); });
  }, [ticker, period]);

  if (!ticker) return <EmptyTicker message="Search for a stock in the sidebar to view data analysis." />;
  if (loading) return <LoadingState message="Loading EDA…" />;
  if (error) return <ErrorState message={error} onRetry={() => window.location.reload()} />;

  const d = (eda as { distribution: Record<string, number> })?.distribution;
  const q = quality as { quality_score: number; total_rows: number; completeness_pct: number; trading_days_gaps: unknown[] } | null;
  const acfData = acf as { lags: number[]; acf_values: number[]; pacf_values: number[]; confidence_interval: number } | null;
  const distData = dist as { histogram_bins: number[]; histogram_counts: number[] } | null;
  const volCluster = (eda as { volatility_clustering: Record<string, unknown> })?.volatility_clustering as Record<string, unknown> | null;
  const ohlcvData = ohlcv as { dates: string[]; open: number[]; high: number[]; low: number[]; close: number[]; volume: number[] } | null;

  return (
    <>
      <div className="page-header">
        <h1 className="page-title">Data Pipeline & EDA</h1>
        <span className="mono-md text-tertiary">{ticker} · {period}</span>
      </div>

      {/* Tab bar */}
      <div style={{ display: 'flex', gap: 0, borderBottom: '1px solid var(--border-subtle)', marginBottom: 'var(--space-4)' }}>
        {(['eda', 'table'] as TabType[]).map(t => (
          <button
            key={t}
            onClick={() => setTab(t)}
            style={{
              background: 'transparent',
              border: 'none',
              borderBottom: tab === t ? '2px solid var(--action-primary)' : '2px solid transparent',
              padding: 'var(--space-2) var(--space-4)',
              color: tab === t ? 'var(--text-primary)' : 'var(--text-secondary)',
              fontWeight: tab === t ? 600 : 400,
              fontSize: '0.875rem',
              cursor: 'pointer',
              fontFamily: 'var(--font-sans)',
              transition: 'color 100ms ease, border-color 100ms ease',
            }}
          >
            {t === 'eda' ? 'EDA Analysis' : 'OHLCV Data'}
          </button>
        ))}
      </div>

      {tab === 'table' && ohlcvData && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div style={{ padding: 'var(--space-4) var(--space-4) var(--space-2)' }}>
            <div className="title-md">
              Raw OHLCV Data — {ohlcvData.dates.length} rows
            </div>
          </div>
          <div style={{ maxHeight: '550px', overflowY: 'auto' }}>
            <table className="data-table" style={{ width: '100%' }}>
              <thead>
                <tr>
                  <th style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Date</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Open</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>High</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Low</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Close</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Volume</th>
                  <th className="num" style={{ position: 'sticky', top: 0, background: 'var(--surface-default)', zIndex: 1 }}>Change %</th>
                </tr>
              </thead>
              <tbody>
                {[...ohlcvData.dates].map((_, idx) => {
                  const i = ohlcvData.dates.length - 1 - idx; // reverse: newest first
                  const date = ohlcvData.dates[i];
                  const change = i > 0
                    ? ((ohlcvData.close[i] - ohlcvData.close[i - 1]) / ohlcvData.close[i - 1]) * 100
                    : 0;
                  return (
                    <tr key={date}>
                      <td className="mono-sm">{date?.includes('T') ? date.split('T')[0] : date}</td>
                      <td className="num">{ohlcvData.open[i]?.toFixed(2)}</td>
                      <td className="num">{ohlcvData.high[i]?.toFixed(2)}</td>
                      <td className="num">{ohlcvData.low[i]?.toFixed(2)}</td>
                      <td className="num" style={{ fontWeight: 500 }}>{ohlcvData.close[i]?.toFixed(2)}</td>
                      <td className="num">{ohlcvData.volume[i]?.toLocaleString()}</td>
                      <td className={`num ${change >= 0 ? 'positive' : 'negative'}`}>
                        {change >= 0 ? '+' : ''}{change.toFixed(2)}%
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'eda' && (
        <>
          <div className="metric-grid">
            <MetricCard label="Data Points" value={q?.total_rows ?? '—'} />
            <MetricCard label="Quality Score" value={q ? `${q.quality_score}%` : '—'} />
            <MetricCard label="Completeness" value={q ? `${q.completeness_pct}%` : '—'} />
            <MetricCard label="Ann. Volatility" value={d ? `${(d.annualized_volatility * 100).toFixed(1)}%` : '—'} />
            <MetricCard label="Skewness" value={d?.skewness?.toFixed(4) ?? '—'} />
            <MetricCard label="Kurtosis" value={d?.kurtosis?.toFixed(4) ?? '—'} />
          </div>

          <div className="grid-2">
            {distData && (
              <PlotlyChart
                title="Return Distribution"
                data={[{
                  x: distData.histogram_bins.slice(0, -1),
                  y: distData.histogram_counts,
                  type: 'bar' as Plotly.PlotType,
                  marker: { color: '#0a0a0a' },
                }]}
                layout={{ xaxis: { title: { text: 'Daily Log Return' } }, yaxis: { title: { text: 'Frequency' } } }}
              />
            )}

            {volCluster && (
              <PlotlyChart
                title="Volatility Clustering"
                data={[{
                  x: (volCluster as { dates: string[] }).dates,
                  y: (volCluster as { rolling_volatility: number[] }).rolling_volatility,
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines' as Plotly.ScatterData['mode'],
                  line: { color: '#7c3aed', width: 1.5 },
                  name: 'Rolling Volatility',
                }]}
                layout={{ yaxis: { title: { text: 'Ann. Volatility' } } }}
              />
            )}
          </div>

          {acfData && (
            <div className="grid-2">
              <PlotlyChart
                title="Autocorrelation (ACF)"
                data={[{
                  x: acfData.lags,
                  y: acfData.acf_values,
                  type: 'bar' as Plotly.PlotType,
                  marker: { color: '#0a0a0a' },
                }, {
                  x: acfData.lags,
                  y: acfData.lags.map(() => acfData.confidence_interval),
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines' as Plotly.ScatterData['mode'],
                  line: { dash: 'dash', color: '#dc2626', width: 1 },
                }, {
                  x: acfData.lags,
                  y: acfData.lags.map(() => -acfData.confidence_interval),
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines' as Plotly.ScatterData['mode'],
                  line: { dash: 'dash', color: '#dc2626', width: 1 },
                }]}
                layout={{ xaxis: { title: { text: 'Lag' } }, barmode: 'group' }}
              />
              <PlotlyChart
                title="Partial Autocorrelation (PACF)"
                data={[{
                  x: acfData.lags,
                  y: acfData.pacf_values,
                  type: 'bar' as Plotly.PlotType,
                  marker: { color: '#2563eb' },
                }, {
                  x: acfData.lags,
                  y: acfData.lags.map(() => acfData.confidence_interval),
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines' as Plotly.ScatterData['mode'],
                  line: { dash: 'dash', color: '#dc2626', width: 1 },
                }, {
                  x: acfData.lags,
                  y: acfData.lags.map(() => -acfData.confidence_interval),
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines' as Plotly.ScatterData['mode'],
                  line: { dash: 'dash', color: '#dc2626', width: 1 },
                }]}
                layout={{ xaxis: { title: { text: 'Lag' } } }}
              />
            </div>
          )}

          {q && (
            <div className="card">
              <div className="title-md" style={{ marginBottom: 'var(--space-4)' }}>Data Quality Report</div>
              <div className="metadata-row">
                <div className="meta-item"><span className="meta-key">Rows</span><span className="meta-value">{q.total_rows}</span></div>
                <span className="text-tertiary">·</span>
                <div className="meta-item"><span className="meta-key">Completeness</span><span className="meta-value">{q.completeness_pct}%</span></div>
                <span className="text-tertiary">·</span>
                <div className="meta-item"><span className="meta-key">Gaps</span><span className="meta-value">{q.trading_days_gaps?.length || 0}</span></div>
                <span className="text-tertiary">·</span>
                <div className="meta-item"><span className="meta-key">Score</span><span className="meta-value">{q.quality_score}%</span></div>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
