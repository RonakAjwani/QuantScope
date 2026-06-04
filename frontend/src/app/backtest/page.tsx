'use client';

import { useState } from 'react';
import { useApp } from '@/components/AppShell';
import MetricCard from '@/components/MetricCard';
import PlotlyChart from '@/components/PlotlyChart';
import { EmptyTicker } from '@/components/StatusStates';
import { runBacktest } from '@/lib/api';

export default function BacktestPage() {
  const { ticker } = useApp();
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [modelType, setModelType] = useState('xgboost');

  const handleRun = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await runBacktest({ ticker, model_type: modelType, monte_carlo_perms: 200 });
      setResult(r);
    } catch (e: unknown) {
      const msg = e && typeof e === 'object' && 'response' in e
        ? (e as { response: { data: { detail: string } } }).response?.data?.detail
        : String(e);
      setError(msg || 'Backtest failed. Ensure the ticker has enough data (>100 rows with features).');
    }
    setLoading(false);
  };

  const bt = result?.backtest as Record<string, unknown> | undefined;
  const mc = result?.monte_carlo as Record<string, unknown> | undefined;
  const equity = bt?.equity_curve as { dates: string[]; strategy: number[]; benchmark: number[] } | undefined;
  const dd = bt?.drawdown as { dates: string[]; values: number[] } | undefined;
  const trades = bt?.trade_log as Array<Record<string, unknown>> | undefined;
  const mcHist = mc?.histogram as { bins: number[]; counts: number[] } | undefined;

  if (!ticker) return <EmptyTicker message="Search for a stock in the sidebar to run backtests." />;

  return (
    <>
      <div className="disclaimer">Backtesting shows how a strategy would have performed on historical data. Past performance does not guarantee future results. All strategies are simulated with simplified assumptions — no real trades are executed.</div>
      <div className="page-header">
        <h1 className="page-title">Backtesting Engine</h1>
        <div className="flex-row">
          <div className="segment-group">
            {['logistic', 'xgboost', 'lightgbm'].map(m => (
              <button key={m} className={`segment-btn ${modelType === m ? 'active' : ''}`} onClick={() => setModelType(m)}>
                {m.toUpperCase()}
              </button>
            ))}
          </div>
          <button className="btn-primary" onClick={handleRun} disabled={loading}>
            {loading ? 'Running...' : 'Run Backtest ▶'}
          </button>
        </div>
      </div>

      {loading && <div className="loading"><div className="spinner" />Running backtest with Monte Carlo simulation...</div>}

      {error && (
        <div className="card" style={{ borderColor: 'var(--status-error)', background: 'var(--status-error-bg)' }}>
          <div className="title-sm" style={{ color: 'var(--status-error)', marginBottom: 'var(--space-2)' }}>Backtest Error</div>
          <div className="body-sm" style={{ color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      {bt && (
        <>
          <div className="metric-grid">
            <MetricCard label="Total Return" value={`${bt.total_return_pct}%`} change={bt.total_return_pct as number} />
            <MetricCard label="Benchmark" value={`${bt.benchmark_return_pct}%`} />
            <MetricCard label="Excess Return" value={`${bt.excess_return_pct}%`} change={bt.excess_return_pct as number} />
            <MetricCard label="Sharpe Ratio" value={(bt.sharpe_ratio as number)?.toFixed(2)} />
            <MetricCard label="Max Drawdown" value={`${bt.max_drawdown_pct}%`} />
            <MetricCard label="Win Rate" value={`${bt.win_rate_pct}%`} />
          </div>

          {mc && (
            <div className="card" style={{ padding: 'var(--space-4) var(--space-6)' }}>
              <div className="flex-row" style={{ justifyContent: 'space-between' }}>
                <div className="title-sm">Monte Carlo Permutation Test</div>
                <span className={`badge ${(mc.is_significant as boolean) ? 'badge-success' : 'badge-warning'}`}>
                  {(mc.is_significant as boolean) ? 'Significant' : 'Not Significant'}
                </span>
              </div>
              <div className="metadata-row" style={{ marginTop: 'var(--space-3)' }}>
                <div className="meta-item"><span className="meta-key">p-value</span><span className="meta-value">{String(mc.p_value)}</span></div>
                <span className="text-tertiary">·</span>
                <div className="meta-item"><span className="meta-key">permutations</span><span className="meta-value">{String(mc.n_permutations)}</span></div>
                <span className="text-tertiary">·</span>
                <div className="meta-item"><span className="meta-key">null mean</span><span className="meta-value">{String(mc.mean_null_return_pct)}%</span></div>
              </div>
            </div>
          )}

          {equity && (
            <PlotlyChart
              title="Equity Curve"
              data={[
                { x: equity.dates, y: equity.strategy, type: 'scatter' as Plotly.PlotType, mode: 'lines' as Plotly.ScatterData['mode'], name: 'Strategy', line: { color: '#0a0a0a', width: 2 } },
                { x: equity.dates, y: equity.benchmark, type: 'scatter' as Plotly.PlotType, mode: 'lines' as Plotly.ScatterData['mode'], name: 'Buy & Hold', line: { color: '#9ca3af', width: 1.5, dash: 'dash' } },
              ]}
              layout={{ showlegend: true, legend: { x: 0.02, y: 0.98, font: { size: 10 } }, yaxis: { title: { text: 'Portfolio Value' } } }}
              style={{ height: '350px' }}
            />
          )}

          <div className="grid-2">
            {dd && (
              <PlotlyChart
                title="Drawdown"
                data={[{
                  x: dd.dates,
                  y: dd.values,
                  type: 'scatter' as Plotly.PlotType,
                  fill: 'tozeroy',
                  fillcolor: 'rgba(220,38,38,0.1)',
                  line: { color: '#dc2626', width: 1 },
                }]}
                layout={{ yaxis: { title: { text: 'Drawdown %' } } }}
              />
            )}

            {mcHist && (
              <PlotlyChart
                title="Monte Carlo Distribution"
                data={[{
                  x: mcHist.bins.slice(0, -1),
                  y: mcHist.counts,
                  type: 'bar' as Plotly.PlotType,
                  marker: { color: '#d1d5db' },
                  name: 'Random Strategies',
                }]}
                layout={{
                  shapes: [{
                    type: 'line',
                    x0: mc?.actual_return_pct as number,
                    x1: mc?.actual_return_pct as number,
                    y0: 0, y1: 1,
                    yref: 'paper',
                    line: { color: '#0a0a0a', width: 2, dash: 'dash' },
                  }],
                  annotations: [{
                    x: mc?.actual_return_pct as number,
                    y: 1, yref: 'paper',
                    text: `Actual: ${mc?.actual_return_pct}%`,
                    showarrow: true, arrowhead: 2,
                    font: { size: 10, family: 'JetBrains Mono' },
                  }],
                  xaxis: { title: { text: 'Return %' } },
                }}
              />
            )}
          </div>

          {trades && trades.length > 0 && (
            <div className="card">
              <div className="title-md" style={{ marginBottom: 'var(--space-4)' }}>Trade Log ({trades.length} trades)</div>
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Entry Date</th>
                      <th>Exit Date</th>
                      <th>Position</th>
                      <th className="num">Entry Price</th>
                      <th className="num">Exit Price</th>
                      <th className="num">P&L</th>
                      <th className="num">P&L %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trades.slice(0, 25).map((t, i) => (
                      <tr key={i}>
                        <td className="mono-sm">{t.entry_date as string}</td>
                        <td className="mono-sm">{t.exit_date as string}</td>
                        <td><span className={`badge ${t.position === 'long' ? 'badge-buy' : 'badge-sell'}`}>{t.position as string}</span></td>
                        <td className="num">{(t.entry_price as number)?.toFixed(2)}</td>
                        <td className="num">{(t.exit_price as number)?.toFixed(2)}</td>
                        <td className={`num ${(t.pnl as number) >= 0 ? 'positive' : 'negative'}`}>{(t.pnl as number)?.toFixed(2)}</td>
                        <td className={`num ${(t.pnl_pct as number) >= 0 ? 'positive' : 'negative'}`}>{(t.pnl_pct as number)?.toFixed(2)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
