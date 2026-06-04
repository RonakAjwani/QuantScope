'use client';

import { useState } from 'react';
import { useApp } from '@/components/AppShell';
import MetricCard from '@/components/MetricCard';
import PlotlyChart from '@/components/PlotlyChart';
import { EmptyTicker } from '@/components/StatusStates';
import { trainModel, fetchAnomalies } from '@/lib/api';

const MODEL_TYPES = ['logistic', 'xgboost', 'lightgbm'];

// In 3-class stock classification, random baseline = 33%.
// Benchmarks: <43% = weak, 43-55% = useful, >55% = strong
function getAccuracyContext(accuracy: number): { label: string; color: string } {
  if (accuracy >= 0.55) return { label: 'Strong', color: '#16a34a' };
  if (accuracy >= 0.43) return { label: 'Useful', color: '#d97706' };
  return { label: 'Weak', color: '#dc2626' };
}

export default function SignalsPage() {
  const { ticker } = useApp();
  const [modelType, setModelType] = useState('xgboost');
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [anomalies, setAnomalies] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleTrain = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const [r, a] = await Promise.all([
        trainModel({ ticker, model_type: modelType }),
        fetchAnomalies(ticker),
      ]);
      setResult(r);
      setAnomalies(a);
    } catch (e: unknown) {
      const msg = e && typeof e === 'object' && 'response' in e
        ? (e as { response: { data: { detail: string } } }).response?.data?.detail
        : String(e);
      setError(msg || 'Training failed. Check the backend is running and the ticker has enough data.');
    }
    setLoading(false);
  };

  const tm = result?.test_metrics as Record<string, number> | undefined;
  const cm = result?.test_metrics
    ? (result.test_metrics as Record<string, unknown>).confusion_matrix as number[][] | undefined
    : undefined;
  const preds = result?.predictions as {
    dates: string[];
    signals: string[];
    probabilities: Record<string, number[]>;
  } | undefined;
  const anomalyData = anomalies as {
    anomaly_count: number;
    anomaly_pct: number;
  } | null;
  const dataSummary = result?.data_summary as {
    target_distribution: Record<string, number>;
    train_rows: number;
    test_rows: number;
    num_features: number;
  } | undefined;
  const accuracyCtx = tm ? getAccuracyContext(tm.accuracy) : null;

  if (!ticker) return <EmptyTicker message="Search for a stock in the sidebar to train ML models." />;

  return (
    <>
      <div className="page-header">
        <h1 className="page-title">ML Signal Generation</h1>
        <div className="flex-row">
          <span className="mono-md text-tertiary">{ticker}</span>
          <button className="btn-primary" onClick={handleTrain} disabled={loading}>
            {loading ? 'Training...' : 'Train Model ▶'}
          </button>
        </div>
      </div>

      {/* Model selector */}
      <div className="flex-row" style={{ marginBottom: 'var(--space-3)' }}>
        <div className="sidebar-section-title">Model</div>
        <div className="segment-group">
          {MODEL_TYPES.map(m => (
            <button
              key={m}
              className={`segment-btn ${modelType === m ? 'active' : ''}`}
              onClick={() => setModelType(m)}
            >
              {m.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Context banner — always visible, sets honest expectations */}
      <div className="card" style={{ marginBottom: 'var(--space-3)', borderLeft: '3px solid var(--border-default)' }}>
        <div className="body-sm text-secondary" style={{ lineHeight: 1.65 }}>
          <strong className="text-primary">How to read these metrics: </strong>
          Markets are near-efficient — a random 3-class guess gives <strong>33% accuracy</strong>.
          Above <strong style={{ color: '#d97706' }}>43%</strong> is statistically meaningful.
          Above <strong style={{ color: '#16a34a' }}>55%</strong> is strong.
          The real validation is the <strong>Backtest tab</strong> — a 48% model can beat
          Buy-and-Hold if it correctly identifies the big market moves.
        </div>
      </div>

      {loading && (
        <div className="loading">
          <div className="spinner" />Training {modelType} on {ticker}...
        </div>
      )}

      {error && (
        <div className="card" style={{ borderColor: 'var(--status-error)', background: 'var(--status-error-bg)' }}>
          <div className="title-sm" style={{ color: 'var(--status-error)', marginBottom: 'var(--space-2)' }}>
            Training Error
          </div>
          <div className="body-sm" style={{ color: 'var(--text-secondary)' }}>{error}</div>
        </div>
      )}

      {tm && (
        <>
          {/* Data summary row */}
          {dataSummary && (
            <div style={{
              display: 'flex',
              gap: 'var(--space-4)',
              marginBottom: 'var(--space-3)',
              padding: 'var(--space-2) var(--space-3)',
              background: 'var(--surface-raised)',
              borderRadius: 'var(--radius-md)',
              flexWrap: 'wrap',
              alignItems: 'center',
            }}>
              <span className="body-sm text-tertiary">
                Train: <strong className="text-primary font-mono">{dataSummary.train_rows}</strong> ·
                Test: <strong className="text-primary font-mono">{dataSummary.test_rows}</strong> ·
                Features: <strong className="text-primary font-mono">{dataSummary.num_features}</strong>
              </span>
              <span className="body-sm text-tertiary" style={{ marginLeft: 'auto' }}>
                Label split →&nbsp;
                <span style={{ color: '#16a34a', fontWeight: 600 }}>
                  Buy {dataSummary.target_distribution.buy}
                </span>
                &nbsp;·&nbsp;
                <span style={{ color: '#9ca3af', fontWeight: 600 }}>
                  Hold {dataSummary.target_distribution.hold}
                </span>
                &nbsp;·&nbsp;
                <span style={{ color: '#dc2626', fontWeight: 600 }}>
                  Sell {dataSummary.target_distribution.sell}
                </span>
              </span>
            </div>
          )}

          {/* Metric cards */}
          <div className="metric-grid">
            <div className="card" style={{ position: 'relative' }}>
              {accuracyCtx && (
                <span style={{
                  position: 'absolute', top: 'var(--space-2)', right: 'var(--space-2)',
                  fontSize: '0.6875rem', fontWeight: 600, letterSpacing: '0.04em',
                  color: accuracyCtx.color,
                  background: `${accuracyCtx.color}18`,
                  padding: '2px 6px', borderRadius: 'var(--radius-xs)',
                }}>
                  {accuracyCtx.label}
                </span>
              )}
              <MetricCard label="Accuracy" value={(tm.accuracy * 100).toFixed(1) + '%'} />
            </div>
            <MetricCard label="Precision" value={(tm.precision * 100).toFixed(1) + '%'} />
            <MetricCard label="Recall" value={(tm.recall * 100).toFixed(1) + '%'} />
            <MetricCard label="F1 Score" value={(tm.f1_score * 100).toFixed(1) + '%'} />
            <MetricCard label="ROC AUC" value={(result?.roc_auc as number)?.toFixed(4) ?? '—'} />
            <MetricCard label="Anomalies" value={anomalyData ? `${anomalyData.anomaly_count} (${anomalyData.anomaly_pct}%)` : '—'} />
          </div>

          {/* Charts */}
          <div className="grid-2">
            {cm && (
              <PlotlyChart
                title="Confusion Matrix"
                data={[{
                  z: cm,
                  x: ['Sell', 'Hold', 'Buy'],
                  y: ['Sell', 'Hold', 'Buy'],
                  type: 'heatmap' as Plotly.PlotType,
                  colorscale: [[0, '#fafafa'], [1, '#0a0a0a']],
                  showscale: false,
                  text: cm.map(row => row.map(v => String(v))) as unknown as string[],
                  texttemplate: '%{text}',
                  textfont: { color: '#ffffff', size: 14 },
                }]}
                layout={{
                  xaxis: { title: { text: 'Predicted' } },
                  yaxis: { title: { text: 'Actual' }, autorange: 'reversed' },
                  margin: { l: 60, r: 20, t: 10, b: 50 },
                }}
              />
            )}

            {preds && (
              <PlotlyChart
                title="Signal Probabilities"
                data={[
                  {
                    x: preds.dates, y: preds.probabilities.buy,
                    type: 'scatter' as Plotly.PlotType,
                    mode: 'lines' as Plotly.ScatterData['mode'],
                    name: 'Buy', line: { color: '#16a34a', width: 1.5 },
                    hovertemplate: 'Buy: %{y:.2f}<extra></extra>',
                  },
                  {
                    x: preds.dates, y: preds.probabilities.sell,
                    type: 'scatter' as Plotly.PlotType,
                    mode: 'lines' as Plotly.ScatterData['mode'],
                    name: 'Sell', line: { color: '#dc2626', width: 1.5 },
                    hovertemplate: 'Sell: %{y:.2f}<extra></extra>',
                  },
                  {
                    x: preds.dates, y: preds.probabilities.hold,
                    type: 'scatter' as Plotly.PlotType,
                    mode: 'lines' as Plotly.ScatterData['mode'],
                    name: 'Hold', line: { color: '#9ca3af', width: 1.5, dash: 'dot' },
                    hovertemplate: 'Hold: %{y:.2f}<extra></extra>',
                  },
                ]}
                layout={{
                  showlegend: true,
                  legend: {
                    orientation: 'h', x: 0.5, xanchor: 'center',
                    y: -0.22, yanchor: 'top', font: { size: 11 },
                    bgcolor: 'rgba(0,0,0,0)',
                  },
                  margin: { t: 10, b: 60, l: 55, r: 10 },
                  yaxis: { title: { text: 'Probability' }, range: [0, 1] },
                  hovermode: 'x unified',
                }}
                style={{ height: '320px' }}
              />
            )}
          </div>

          {/* Nudge to backtest */}
          <div className="card" style={{ marginTop: 'var(--space-3)', borderLeft: '3px solid var(--border-default)' }}>
            <div className="body-sm text-secondary">
              <strong className="text-primary">Validate these signals in the Backtest tab →</strong>&nbsp;
              See how much money this strategy would have made over 5 years. A model with
              48% accuracy can still show Sharpe Ratio &gt;1.0 if it catches the major market moves.
            </div>
          </div>
        </>
      )}
    </>
  );
}
