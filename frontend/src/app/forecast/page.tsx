'use client';

import { useEffect, useState } from 'react';
import { useApp } from '@/components/AppShell';
import MetricCard from '@/components/MetricCard';
import PlotlyChart from '@/components/PlotlyChart';
import { EmptyTicker, ErrorState } from '@/components/StatusStates';
import { runForecast, fetchDecomposition, getErrorMessage } from '@/lib/api';

const MODELS = ['prophet', 'sarima', 'lstm'];

export default function ForecastPage() {
  const { ticker } = useApp();
  const [modelType, setModelType] = useState('prophet');
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [decomp, setDecomp] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [decompLoading, setDecompLoading] = useState(false);
  const [error, setError] = useState('');

  // Auto-load decomposition
  useEffect(() => {
    if (!ticker) return;
    setDecompLoading(true);
    fetchDecomposition(ticker).then(d => { setDecomp(d); setDecompLoading(false); }).catch(() => setDecompLoading(false));
  }, [ticker]);

  const handleRun = async () => {
    setLoading(true);
    setError('');
    try {
      const r = await runForecast({ ticker, model_type: modelType, horizon: 30 });
      setResult(r);
    } catch (e) {
      setError(getErrorMessage(e));
    }
    setLoading(false);
  };

  const forecast = result?.forecast as { dates: string[]; predicted: number[]; lower_ci?: number[]; upper_ci?: number[] } | undefined;
  const hist = result?.historical as { dates: string[]; actual: number[]; fitted?: number[] } | undefined;
  const metrics = result?.metrics as Record<string, number> | undefined;
  const dec = decomp as { dates: string[]; observed: number[]; trend: number[]; seasonal: number[]; residual: number[] } | null;

  if (!ticker) return <EmptyTicker message="Search for a stock in the sidebar to run forecasts." />;

  return (
    <>
      {error && <ErrorState message={error} onRetry={handleRun} />}
      <div className="page-header">
        <h1 className="page-title">Time Series Forecasting</h1>
        <div className="flex-row">
          <div className="segment-group">
            {MODELS.map(m => (
              <button key={m} className={`segment-btn ${modelType === m ? 'active' : ''}`} onClick={() => setModelType(m)}>
                {m.toUpperCase()}
              </button>
            ))}
          </div>
          <button className="btn-primary" onClick={handleRun} disabled={loading}>
            {loading ? 'Forecasting...' : 'Run Forecast ▶'}
          </button>
        </div>
      </div>

      {loading && <div className="loading"><div className="spinner" />Running {modelType} forecast...</div>}

      {metrics && (
        <div className="metric-grid">
          <MetricCard label="RMSE" value={metrics.rmse?.toFixed(2)} />
          <MetricCard label="MAE" value={metrics.mae?.toFixed(2)} />
          <MetricCard label="MAPE" value={`${metrics.mape?.toFixed(1)}%`} />
          <MetricCard label="Model" value={modelType.toUpperCase()} mono={false} />
        </div>
      )}

      {hist && forecast && (
        <PlotlyChart
          title="Forecast"
          data={[
            { x: hist.dates, y: hist.actual, type: 'scatter' as Plotly.PlotType, mode: 'lines' as Plotly.ScatterData['mode'], name: 'Historical', line: { color: '#0a0a0a', width: 1.5 } },
            ...(hist.fitted ? [{ x: hist.dates, y: hist.fitted, type: 'scatter' as Plotly.PlotType, mode: 'lines' as Plotly.ScatterData['mode'], name: 'Fitted', line: { color: '#9ca3af', width: 1 } }] : []),
            { x: forecast.dates, y: forecast.predicted, type: 'scatter' as Plotly.PlotType, mode: 'lines' as Plotly.ScatterData['mode'], name: 'Forecast', line: { color: '#2563eb', width: 2 } },
            ...(forecast.upper_ci ? [{
              x: [...forecast.dates, ...[...forecast.dates].reverse()],
              y: [...forecast.upper_ci, ...[...(forecast.lower_ci || [])].reverse()],
              type: 'scatter' as Plotly.PlotType,
              fill: 'toself' as const,
              fillcolor: 'rgba(37,99,235,0.12)',
              line: { color: 'transparent' },
              name: '95% CI',
              showlegend: true,
            }] : []),
          ]}
          layout={{
            showlegend: true,
            legend: { x: 0.02, y: 0.98, font: { size: 10 } },
            yaxis: { title: { text: 'Price' } },
          }}
          style={{ height: '400px' }}
        />
      )}

      {!decompLoading && dec && (
        <>
          <div className="title-md">STL Decomposition</div>
          {(['observed', 'trend', 'seasonal', 'residual'] as const).map(comp => (
            <PlotlyChart
              key={comp}
              title={comp.charAt(0).toUpperCase() + comp.slice(1)}
              data={[{
                x: dec.dates,
                y: dec[comp],
                type: 'scatter' as Plotly.PlotType,
                mode: 'lines' as Plotly.ScatterData['mode'],
                line: { color: comp === 'residual' ? '#d97706' : comp === 'seasonal' ? '#7c3aed' : comp === 'trend' ? '#2563eb' : '#0a0a0a', width: 1 },
              }]}
              style={{ height: '120px' }}
              layout={{ margin: { l: 50, r: 20, t: 10, b: 25 } }}
            />
          ))}
        </>
      )}
    </>
  );
}
