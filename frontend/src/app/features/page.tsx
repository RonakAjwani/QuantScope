'use client';

import { useEffect, useState, useCallback } from 'react';
import { useApp } from '@/components/AppShell';
import PlotlyChart from '@/components/PlotlyChart';
import { fetchCorrelation, fetchImportance, fetchPCA } from '@/lib/api';

type LoadState = 'idle' | 'loading' | 'done' | 'error';

export default function FeaturesPage() {
  const { ticker } = useApp();

  const [corr, setCorr]           = useState<Record<string, unknown> | null>(null);
  const [importance, setImportance] = useState<Record<string, unknown> | null>(null);
  const [pca, setPca]             = useState<Record<string, unknown> | null>(null);

  const [corrState, setCorrState]     = useState<LoadState>('idle');
  const [impState, setImpState]       = useState<LoadState>('idle');
  const [pcaState, setPcaState]       = useState<LoadState>('idle');

  const loadAll = useCallback(() => {
    if (!ticker) return;

    // Load each chart independently so one failure doesn't block others
    setCorrState('loading');
    fetchCorrelation(ticker)
      .then(d => { setCorr(d); setCorrState('done'); })
      .catch(() => setCorrState('error'));

    setImpState('loading');
    fetchImportance(ticker)
      .then(d => { setImportance(d); setImpState('done'); })
      .catch(() => setImpState('error'));

    setPcaState('loading');
    fetchPCA(ticker)
      .then(d => { setPca(d); setPcaState('done'); })
      .catch(() => setPcaState('error'));
  }, [ticker]);

  useEffect(() => {
    setCorr(null); setImportance(null); setPca(null);
    setCorrState('idle'); setImpState('idle'); setPcaState('idle');
    loadAll();
  }, [loadAll]);

  const corrData = corr as { columns: string[]; matrix: number[][] } | null;
  const impData  = importance as {
    features: Array<{ feature: string; average: number; random_forest: number; xgboost: number }>;
  } | null;
  const pcaData  = pca as {
    explained_variance: number[];
    cumulative_variance: number[];
    total_explained_variance_pct: number;
    components: Array<{ component: string; explained_variance_pct: number }>;
  } | null;

  const sectionStyle: React.CSSProperties = {
    background: 'var(--surface-raised)',
    border: '1px solid var(--border-subtle)',
    borderRadius: 'var(--radius-sm)',
    padding: 'var(--space-5) var(--space-6)',
    marginBottom: 'var(--space-4)',
    boxShadow: 'var(--shadow-sm)',
  };

  const ChartShell = ({
    title, state, onRetry, children,
  }: {
    title: string; state: LoadState; onRetry: () => void; children: React.ReactNode;
  }) => (
    <div style={sectionStyle}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
        <span style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--text-primary)' }}>{title}</span>
        {state === 'error' && (
          <button onClick={onRetry} style={{
            fontSize: '0.75rem', padding: '2px 10px', cursor: 'pointer',
            background: 'transparent', border: '1px solid var(--border-default)',
            borderRadius: 'var(--radius-xs)', color: 'var(--text-secondary)',
          }}>Retry</button>
        )}
      </div>
      {state === 'loading' && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', padding: 'var(--space-8) 0', justifyContent: 'center' }}>
          <div className="spinner" />
          <span style={{ fontSize: '0.8125rem', color: 'var(--text-tertiary)' }}>Computing…</span>
        </div>
      )}
      {state === 'error' && (
        <div style={{ padding: 'var(--space-6) 0', textAlign: 'center' }}>
          <div style={{ fontSize: '0.8125rem', color: 'var(--status-error)', marginBottom: 'var(--space-2)' }}>
            Failed to compute — server error
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-tertiary)' }}>
            Try a ticker with more data history (5Y+) or retry below.
          </div>
        </div>
      )}
      {state === 'done' && children}
    </div>
  );

  if (!ticker) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: 'calc(100vh - 120px)', gap: 'var(--space-4)' }}>
        <span style={{ fontSize: '0.875rem', color: 'var(--text-tertiary)' }}>Select a ticker to view feature engineering analysis.</span>
      </div>
    );
  }

  // Top-15 features sorted by average importance, reversed for horizontal bar chart
  const top15 = impData?.features.slice(0, 15) ?? [];
  const top15Rev = [...top15].reverse();

  // PCA: build x-axis labels from components array
  const pcaLabels   = pcaData?.components.map(c => c.component) ?? [];
  const pcaIndiv    = pcaData?.explained_variance ?? [];
  const pcaCumul    = pcaData?.cumulative_variance ?? [];
  const pcaTotal    = pcaData?.total_explained_variance_pct ?? 0;

  return (
    <>
      <div className="page-header" style={{ marginBottom: 'var(--space-5)' }}>
        <h1 className="page-title">Feature Engineering</h1>
        <span className="mono-md text-tertiary">{ticker}</span>
      </div>

      {/* ── Correlation Heatmap ── */}
      <ChartShell title="Feature Correlation Matrix" state={corrState} onRetry={() => {
        setCorrState('loading');
        fetchCorrelation(ticker).then(d => { setCorr(d); setCorrState('done'); }).catch(() => setCorrState('error'));
      }}>
        {corrData && (
          <PlotlyChart
            title=""
            data={[{
              z: corrData.matrix,
              x: corrData.columns,
              y: corrData.columns,
              type: 'heatmap' as Plotly.PlotType,
              colorscale: [
                [0,   '#2563eb'],
                [0.5, '#fafafa'],
                [1,   '#dc2626'],
              ],
              zmin: -1,
              zmax: 1,
              showscale: true,
              colorbar: { thickness: 12, len: 0.9 },
            }]}
            layout={{
              margin: { l: 130, b: 130, t: 10, r: 20 },
              xaxis: { tickangle: -45, tickfont: { size: 8 }, automargin: true },
              yaxis: { tickfont: { size: 8 }, automargin: true },
            }}
            style={{ height: '520px' }}
          />
        )}
      </ChartShell>

      {/* ── Importance + PCA side by side ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>

        {/* Feature Importance */}
        <ChartShell title="Feature Importance (RF + XGBoost avg)" state={impState} onRetry={() => {
          setImpState('loading');
          fetchImportance(ticker).then(d => { setImportance(d); setImpState('done'); }).catch(() => setImpState('error'));
        }}>
          {impData && (
            <>
              <PlotlyChart
                title=""
                data={[
                  {
                    y: top15Rev.map(f => f.feature),
                    x: top15Rev.map(f => f.random_forest),
                    type: 'bar' as Plotly.PlotType,
                    orientation: 'h',
                    name: 'Random Forest',
                    marker: { color: 'rgba(10,10,10,0.75)' },
                  },
                  {
                    y: top15Rev.map(f => f.feature),
                    x: top15Rev.map(f => f.xgboost),
                    type: 'bar' as Plotly.PlotType,
                    orientation: 'h',
                    name: 'XGBoost',
                    marker: { color: 'rgba(37,99,235,0.65)' },
                  },
                ]}
                layout={{
                  barmode: 'group',
                  margin: { l: 140, r: 20, t: 8, b: 48 },
                  xaxis: {
                    title: { text: 'Importance Score', font: { size: 10 } },
                    tickfont: { size: 9 },
                    gridcolor: 'rgba(0,0,0,0.05)',
                  },
                  yaxis: { tickfont: { size: 9 } },
                  showlegend: true,
                  legend: { x: 0.6, y: 0.02, font: { size: 9 } },
                }}
                style={{ height: '420px' }}
              />
              {/* Top 5 features summary */}
              <div style={{ marginTop: 'var(--space-3)', borderTop: '1px solid var(--border-subtle)', paddingTop: 'var(--space-3)' }}>
                <div style={{ fontSize: '0.6875rem', fontWeight: 600, letterSpacing: '0.06em', textTransform: 'uppercase', color: 'var(--text-tertiary)', marginBottom: 'var(--space-2)' }}>
                  Top Contributors
                </div>
                {impData.features.slice(0, 5).map((f, i) => (
                  <div key={f.feature} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', padding: '4px 0' }}>
                    <span style={{ fontSize: '0.6875rem', color: 'var(--text-tertiary)', fontFamily: 'var(--font-mono)', width: 14 }}>#{i + 1}</span>
                    <div style={{ flex: 1, height: 4, background: 'var(--surface-sunken)', borderRadius: 2, overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${(f.average / (impData.features[0]?.average || 1)) * 100}%`, background: 'var(--text-primary)', borderRadius: 2 }} />
                    </div>
                    <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)', minWidth: 60 }}>{f.feature}</span>
                    <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--text-tertiary)', minWidth: 40, textAlign: 'right' }}>
                      {(f.average * 100).toFixed(2)}%
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}
        </ChartShell>

        {/* PCA */}
        <ChartShell title={`PCA — ${pcaTotal ? `${pcaTotal}% variance explained` : 'Principal Component Analysis'}`} state={pcaState} onRetry={() => {
          setPcaState('loading');
          fetchPCA(ticker).then(d => { setPca(d); setPcaState('done'); }).catch(() => setPcaState('error'));
        }}>
          {pcaData && pcaLabels.length > 0 && (
            <PlotlyChart
              title=""
              data={[
                {
                  x: pcaLabels,
                  y: pcaIndiv,
                  type: 'bar' as Plotly.PlotType,
                  name: 'Individual',
                  marker: { color: 'rgba(37,99,235,0.7)' },
                },
                {
                  x: pcaLabels,
                  y: pcaCumul,
                  type: 'scatter' as Plotly.PlotType,
                  mode: 'lines+markers' as Plotly.ScatterData['mode'],
                  name: 'Cumulative',
                  line: { color: '#0a0a0a', width: 2 },
                  marker: { size: 6, color: '#0a0a0a' },
                  yaxis: 'y2',
                },
              ]}
              layout={{
                margin: { l: 50, r: 50, t: 8, b: 48 },
                xaxis: { title: { text: 'Principal Component', font: { size: 10 } }, tickfont: { size: 10 } },
                yaxis: {
                  title: { text: 'Variance %', font: { size: 10 } },
                  tickfont: { size: 9 },
                  gridcolor: 'rgba(0,0,0,0.05)',
                },
                yaxis2: {
                  title: { text: 'Cumulative %', font: { size: 10 } },
                  overlaying: 'y',
                  side: 'right',
                  tickfont: { size: 9 },
                  range: [0, 105],
                  showgrid: false,
                },
                showlegend: true,
                legend: { x: 0.02, y: 0.98, font: { size: 9 } },
              }}
              style={{ height: '420px' }}
            />
          )}
        </ChartShell>
      </div>
    </>
  );
}
