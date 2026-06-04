'use client';

import { useEffect, useState, useCallback } from 'react';
import { useApp } from '@/components/AppShell';
import PlotlyChart from '@/components/PlotlyChart';
import Tooltip, { METRIC_TOOLTIPS } from '@/components/Tooltip';
import InfoBlock from '@/components/InfoBlock';
import {
  fetchMarketInfo,
  fetchStrategyTemplates,
  runStrategyBacktest,
  runSensitivityGrid,
  fetchPeers,
  fetchCostInfo,
} from '@/lib/api';
import styles from './page.module.css';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyData = any;

export default function ResearchPage() {
  const { ticker } = useApp();

  // ── Market info ──
  const [marketInfo, setMarketInfo] = useState<AnyData>(null);

  // ── Strategy config ──
  const [templates, setTemplates] = useState<AnyData[]>([]);
  const [templateId, setTemplateId] = useState('ma_crossover');
  const [presetId, setPresetId] = useState('');
  const [params, setParams] = useState<Record<string, number>>({});
  const [costPct, setCostPct] = useState(0.1);

  // ── Results ──
  const [backtestResult, setBacktestResult] = useState<AnyData>(null);
  const [sensitivityResult, setSensitivityResult] = useState<AnyData>(null);
  const [peerResult, setPeerResult] = useState<AnyData>(null);
  const [costExplanation, setCostExplanation] = useState('');

  // ── Loading ──
  const [loadingBacktest, setLoadingBacktest] = useState(false);
  const [loadingSensitivity, setLoadingSensitivity] = useState(false);
  const [loadingPeers, setLoadingPeers] = useState(false);

  // ── Errors ──
  const [error, setError] = useState('');

  // ─────────────────────────────────────────────
  // INITIALISATION
  // ─────────────────────────────────────────────

  // Load templates on mount
  useEffect(() => {
    fetchStrategyTemplates()
      .then((data: AnyData) => {
        const tpls = data.templates || [];
        setTemplates(tpls);
        if (tpls.length > 0) {
          setTemplateId(tpls[0].id);
          if (tpls[0].presets?.length > 0) {
            setPresetId(tpls[0].presets[0].id);
            setParams(tpls[0].presets[0].default_params || {});
          }
        }
      })
      .catch(() => {});
  }, []);

  // Fetch market info when ticker changes
  useEffect(() => {
    if (!ticker) return;
    fetchMarketInfo(ticker).then(setMarketInfo).catch(() => setMarketInfo(null));
    // Fetch cost explanation
    fetchCostInfo(ticker, costPct)
      .then((d: AnyData) => setCostExplanation(d.explanation || ''))
      .catch(() => setCostExplanation(''));
    // Fetch peers
    setLoadingPeers(true);
    fetchPeers(ticker)
      .then((d: AnyData) => { setPeerResult(d); setLoadingPeers(false); })
      .catch(() => { setPeerResult(null); setLoadingPeers(false); });
  }, [ticker]); // eslint-disable-line react-hooks/exhaustive-deps

  // Update cost explanation when costPct changes
  useEffect(() => {
    if (!ticker) return;
    fetchCostInfo(ticker, costPct)
      .then((d: AnyData) => setCostExplanation(d.explanation || ''))
      .catch(() => {});
  }, [costPct, ticker]);

  // ─────────────────────────────────────────────
  // TEMPLATE / PRESET CHANGE HANDLERS
  // ─────────────────────────────────────────────

  const currentTemplate = templates.find((t: AnyData) => t.id === templateId);
  const currentPresets = currentTemplate?.presets || [];
  const currentPreset = currentPresets.find((p: AnyData) => p.id === presetId);

  const handleTemplateChange = useCallback((newId: string) => {
    setTemplateId(newId);
    const tpl = templates.find((t: AnyData) => t.id === newId);
    if (tpl?.presets?.length > 0) {
      setPresetId(tpl.presets[0].id);
      setParams(tpl.presets[0].default_params || {});
    }
    setBacktestResult(null);
    setSensitivityResult(null);
  }, [templates]);

  const handlePresetChange = useCallback((newPresetId: string) => {
    setPresetId(newPresetId);
    const preset = currentPresets.find((p: AnyData) => p.id === newPresetId);
    if (preset) {
      setParams(preset.default_params || {});
    }
    setBacktestResult(null);
    setSensitivityResult(null);
  }, [currentPresets]);

  // ─────────────────────────────────────────────
  // RUN BACKTEST
  // ─────────────────────────────────────────────

  const handleRunBacktest = useCallback(async () => {
    if (!ticker || !templateId || !presetId) return;
    setError('');
    setLoadingBacktest(true);
    setBacktestResult(null);
    setSensitivityResult(null);
    try {
      const result = await runStrategyBacktest({
        ticker,
        template_id: templateId,
        preset_id: presetId,
        params,
        cost_pct: costPct,
      });
      setBacktestResult(result);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Backtest failed';
      setError(msg);
    }
    setLoadingBacktest(false);
  }, [ticker, templateId, presetId, params, costPct]);

  // ─────────────────────────────────────────────
  // RUN SENSITIVITY
  // ─────────────────────────────────────────────

  const handleRunSensitivity = useCallback(async () => {
    if (!ticker || !templateId || !presetId) return;
    setLoadingSensitivity(true);
    try {
      const result = await runSensitivityGrid({
        ticker,
        template_id: templateId,
        preset_id: presetId,
        cost_pct: costPct,
      });
      setSensitivityResult(result);
    } catch {
      // Sensitivity is optional, don't block the UX
    }
    setLoadingSensitivity(false);
  }, [ticker, templateId, presetId, costPct]);

  // ─────────────────────────────────────────────
  // RENDERING HELPERS
  // ─────────────────────────────────────────────

  const fmtPct = (v: number | null | undefined) => {
    if (v == null) return '—';
    return `${v >= 0 ? '+' : ''}${v.toFixed(2)}%`;
  };

  const fmtNum = (v: number | null | undefined, digits = 2) => {
    if (v == null) return '—';
    return v.toFixed(digits);
  };

  const fmtMarketCap = (v: number | null | undefined) => {
    if (v == null) return '—';
    if (v >= 1e12) return `${(v / 1e12).toFixed(1)}T`;
    if (v >= 1e9) return `${(v / 1e9).toFixed(1)}B`;
    if (v >= 1e6) return `${(v / 1e6).toFixed(1)}M`;
    return v.toLocaleString();
  };

  // ─────────────────────────────────────────────
  // NO TICKER STATE
  // ─────────────────────────────────────────────

  if (!ticker) {
    return (
      <div className={styles.workspace}>
        <div className={styles.emptyState} style={{ minHeight: 'calc(100vh - 200px)' }}>
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-disabled)" strokeWidth="1" strokeLinecap="round">
            <path d="M3 3v18h18" /><path d="M7 16l4-6 4 4 4-8" />
          </svg>
          <div className="title-md" style={{ color: 'var(--text-secondary)' }}>
            No ticker selected
          </div>
          <div className="body-sm" style={{ color: 'var(--text-tertiary)' }}>
            Search for a stock in the sidebar to begin research.
          </div>
        </div>
      </div>
    );
  }

  // ─────────────────────────────────────────────
  // MAIN RENDER
  // ─────────────────────────────────────────────

  const metrics = backtestResult?.metrics;
  const costAnalysis = backtestResult?.cost_analysis;
  const signals = backtestResult?.signals;
  const equityCurve = backtestResult?.backtest?.equity_curve;
  const subPeriod = backtestResult?.sub_period;
  const drawdown = backtestResult?.backtest?.drawdown;

  return (
    <div className={styles.workspace}>

      {/* ─── Disclaimer ─── */}
      <div className={styles.disclaimer}>
        Backtesting shows how a strategy would have performed on historical data.
        Past performance does not guarantee future results. All strategies are
        simulated with simplified assumptions — no real trades are executed.
      </div>

      {/* ─── Section 1: Ticker Overview ─── */}
      <section className={styles.section}>
        <div className={styles.tickerHeader}>
          <span className={styles.tickerSymbol}>{ticker}</span>
          {marketInfo?.name && <span className={styles.tickerName}>{marketInfo.name}</span>}
          {marketInfo?.exchange && (
            <span className={styles.exchangeBadge}>
              {marketInfo.flag} {marketInfo.exchange}
            </span>
          )}
          <span className={styles.longOnlyBadge}>Long-only strategies</span>
        </div>

        {/* Overview metrics strip */}
        {peerResult?.queried_ticker_metrics && (
          <div className={styles.overviewStrip}>
            {marketInfo?.current_price != null && (
              <div className={styles.overviewItem}>
                <span className={styles.overviewLabel}>Price</span>
                <span className={styles.overviewValue}>{marketInfo.currency_symbol || ''}{Number(marketInfo.current_price).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
              </div>
            )}
            {peerResult.queried_ticker_metrics.ytd_return_pct != null && (
              <div className={styles.overviewItem}>
                <span className={styles.overviewLabel}>YTD</span>
                <span className={`${styles.overviewValue} ${peerResult.queried_ticker_metrics.ytd_return_pct >= 0 ? styles.textPositive : styles.textNegative}`}>
                  {fmtPct(peerResult.queried_ticker_metrics.ytd_return_pct)}
                </span>
              </div>
            )}
            {peerResult.queried_ticker_metrics.market_cap != null && (
              <div className={styles.overviewItem}>
                <span className={styles.overviewLabel}>Market Cap</span>
                <span className={styles.overviewValue}>{fmtMarketCap(peerResult.queried_ticker_metrics.market_cap)}</span>
              </div>
            )}
            {peerResult.queried_ticker_metrics.pe_ratio != null && (
              <div className={styles.overviewItem}>
                <span className={styles.overviewLabel}>P/E</span>
                <span className={styles.overviewValue}>{fmtNum(peerResult.queried_ticker_metrics.pe_ratio)}</span>
              </div>
            )}
            {peerResult.queried_ticker_metrics.analyst_rating && peerResult.queried_ticker_metrics.analyst_rating !== 'none' && (
              <div className={styles.overviewItem}>
                <span className={styles.overviewLabel}>Rating</span>
                <span className={styles.overviewValue}>{peerResult.queried_ticker_metrics.analyst_rating}</span>
              </div>
            )}
          </div>
        )}
      </section>

      {/* ─── Section 2: Price Chart + Signal Overlay ─── */}
      {backtestResult && signals && equityCurve && (
        <section className={styles.section}>
          <div className={styles.sectionTitle}>Price Chart + Signal Overlay</div>
          <PlotlyChart
            data={[
              {
                type: 'scatter' as const,
                x: equityCurve.dates,
                y: equityCurve.benchmark,
                mode: 'lines' as const,
                name: 'Price (Buy & Hold)',
                line: { color: 'var(--chart-benchmark)', width: 1.2 },
              },
              // Buy signals
              {
                type: 'scatter' as const,
                x: signals.dates.filter((_: string, i: number) =>
                  i > 0 && signals.values[i] === 2 && signals.values[i - 1] === 1
                ),
                y: signals.dates
                  .map((_: string, i: number) => {
                    if (i > 0 && signals.values[i] === 2 && signals.values[i - 1] === 1) {
                      return equityCurve.benchmark?.[i];
                    }
                    return null;
                  })
                  .filter((v: number | null) => v !== null),
                mode: 'markers' as const,
                name: 'Enter Long',
                marker: { symbol: 'triangle-up', size: 8, color: 'var(--chart-signal-buy)' },
              },
              // Exit signals
              {
                type: 'scatter' as const,
                x: signals.dates.filter((_: string, i: number) =>
                  i > 0 && signals.values[i] === 1 && signals.values[i - 1] === 2
                ),
                y: signals.dates
                  .map((_: string, i: number) => {
                    if (i > 0 && signals.values[i] === 1 && signals.values[i - 1] === 2) {
                      return equityCurve.benchmark?.[i];
                    }
                    return null;
                  })
                  .filter((v: number | null) => v !== null),
                mode: 'markers' as const,
                name: 'Exit',
                marker: { symbol: 'triangle-down', size: 8, color: 'var(--chart-signal-sell)' },
              },
            ]}
            layout={{
              showlegend: true,
              legend: { orientation: 'h' as const, y: -0.15, font: { size: 10 } },
              yaxis: { title: { text: 'Price' }, gridcolor: 'var(--chart-grid)' },
              xaxis: { rangeslider: { visible: false } },
              margin: { l: 50, r: 20, t: 10, b: 50 },
            }}
            style={{ height: '320px' }}
          />
        </section>
      )}

      {/* ─── Section 3: Strategy Experiment Panel ─── */}
      <section className={styles.section}>
        <div className={styles.sectionTitle}>Strategy Experiment</div>

        <div className={styles.experimentForm}>
          {/* Template selector */}
          <div className={styles.formGroup}>
            <label className={styles.formLabel}>Template</label>
            <select
              className={styles.formSelect}
              value={templateId}
              onChange={(e) => handleTemplateChange(e.target.value)}
            >
              {templates.map((t: AnyData) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
            </select>
          </div>

          {/* Transaction cost */}
          <div className={styles.formGroup}>
            <label className={styles.formLabel}>Transaction cost (%)</label>
            <input
              type="number"
              className={styles.formInput}
              value={costPct}
              onChange={(e) => setCostPct(Math.max(0, Math.min(5, parseFloat(e.target.value) || 0)))}
              step={0.05}
              min={0}
              max={5}
            />
          </div>

          {/* Preset selector */}
          <div className={styles.formGroup} style={{ gridColumn: '1 / -1' }}>
            <label className={styles.formLabel}>Preset</label>
            <div className={styles.presetGroup}>
              {currentPresets.map((p: AnyData) => (
                <button
                  key={p.id}
                  className={`${styles.presetBtn} ${p.id === presetId ? styles.presetBtnActive : ''}`}
                  onClick={() => handlePresetChange(p.id)}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          {/* Parameter inputs */}
          {currentPreset && Object.entries(currentPreset.default_params || {}).map(([key, defaultVal]) => (
            <div key={key} className={styles.formGroup}>
              <label className={styles.formLabel}>{key.replace(/_/g, ' ')}</label>
              <input
                type="number"
                className={styles.formInput}
                value={params[key] ?? (defaultVal as number)}
                onChange={(e) => setParams({ ...params, [key]: parseFloat(e.target.value) || 0 })}
                step={0.1}
              />
            </div>
          ))}

          {/* Cost explanation */}
          {costExplanation && (
            <div className={styles.costNote}>{costExplanation}</div>
          )}

          {/* Action buttons */}
          <div className={styles.formActions}>
            <button
              className={styles.btnPrimary}
              onClick={handleRunBacktest}
              disabled={loadingBacktest || !ticker}
            >
              {loadingBacktest ? 'Running...' : 'Run Backtest'}
            </button>
            <button
              className={styles.btnSecondary}
              onClick={handleRunSensitivity}
              disabled={loadingSensitivity || !backtestResult}
            >
              {loadingSensitivity ? 'Computing...' : 'Run Sensitivity'}
            </button>
          </div>
        </div>

        {error && (
          <div style={{ marginTop: 'var(--space-3)', fontSize: '0.8125rem', color: 'var(--status-error)' }}>
            {error}
          </div>
        )}
      </section>

      {/* ─── Section 4: Backtest Summary ─── */}
      {backtestResult && metrics && (
        <section className={styles.section}>
          <div className={styles.sectionTitle}>Backtest Results</div>
          <div className={styles.sectionSubtitle}>
            {backtestResult.strategy_info?.template_name} — {backtestResult.strategy_info?.preset_label}
          </div>

          {/* Metrics Grid */}
          <div className={styles.metricsGrid}>
            {[
              { key: 'total_return', val: fmtPct(metrics.total_return_pct), color: metrics.total_return_pct >= 0 },
              { key: 'excess_return', val: fmtPct(metrics.excess_return_pct), color: metrics.excess_return_pct >= 0 },
              { key: 'sharpe_ratio', val: fmtNum(metrics.sharpe_ratio, 4) },
              { key: 'max_drawdown', val: fmtPct(metrics.max_drawdown_pct), color: false },
              { key: 'calmar_ratio', val: fmtNum(metrics.calmar_ratio, 4) },
              { key: 'hit_rate', val: `${fmtNum(metrics.win_rate_pct, 1)}%` },
              { key: 'total_trades', val: metrics.total_trades },
              { key: 'profit_factor', val: fmtNum(metrics.profit_factor, 2) },
            ].map(({ key, val, color }) => {
              const tip = METRIC_TOOLTIPS[key];
              return (
                <div key={key} className={styles.metricCard}>
                  <div className={styles.metricLabel}>
                    {tip ? (
                      <Tooltip
                        label={key.replace(/_/g, ' ')}
                        definition={tip.definition}
                        example={tip.example}
                      />
                    ) : key.replace(/_/g, ' ')}
                  </div>
                  <div
                    className={styles.metricValue}
                    style={color !== undefined ? {
                      color: color ? 'var(--status-success)' : 'var(--status-error)'
                    } : undefined}
                  >
                    {val}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Equity curve chart */}
          {equityCurve && (
            <PlotlyChart
              data={[
                {
                  type: 'scatter' as const,
                  x: equityCurve.dates,
                  y: equityCurve.strategy,
                  mode: 'lines' as const,
                  name: 'Strategy',
                  line: { color: 'var(--chart-equity)', width: 1.5 },
                },
                {
                  type: 'scatter' as const,
                  x: equityCurve.dates,
                  y: equityCurve.benchmark,
                  mode: 'lines' as const,
                  name: 'Buy & Hold',
                  line: { color: 'var(--chart-benchmark)', width: 1, dash: 'dot' },
                },
              ]}
              layout={{
                showlegend: true,
                legend: { orientation: 'h' as const, y: -0.15, font: { size: 10 } },
                yaxis: { title: { text: 'Portfolio Value' }, gridcolor: 'var(--chart-grid)' },
                margin: { l: 60, r: 20, t: 10, b: 50 },
              }}
              style={{ height: '280px' }}
            />
          )}

          {/* Drawdown chart */}
          {drawdown && (
            <PlotlyChart
              data={[{
                type: 'scatter' as const,
                x: drawdown.dates || equityCurve?.dates,
                y: drawdown.values || drawdown,
                mode: 'lines' as const,
                fill: 'tozeroy' as const,
                name: 'Drawdown',
                line: { color: 'var(--status-error)', width: 1 },
                fillcolor: 'rgba(220, 38, 38, 0.08)',
              }]}
              layout={{
                yaxis: { title: { text: 'Drawdown %' }, gridcolor: 'var(--chart-grid)' },
                margin: { l: 60, r: 20, t: 10, b: 40 },
              }}
              style={{ height: '160px' }}
            />
          )}

          {/* Cost Analysis */}
          {costAnalysis && (
            <div className={styles.costRow}>
              <div style={{ flex: 1 }}>
                <div className="body-sm" style={{ color: 'var(--text-secondary)' }}>
                  Gross: <span className="mono-md">{fmtPct(costAnalysis.gross_return_pct)}</span>
                  {' → '}
                  Net: <span className="mono-md">{fmtPct(costAnalysis.net_return_pct)}</span>
                  {' | '}
                  Cost drag: <span className="mono-md">{fmtNum(costAnalysis.total_cost_drag_pct, 1)}%</span>
                </div>
              </div>
              {costAnalysis.cost_warning && (
                <span className={styles.costWarning}>
                  Cost drag exceeds 30%
                </span>
              )}
            </div>
          )}

          <InfoBlock title="How to read backtest results">
            These results show how the strategy would have performed on historical data.
            Total Return is the overall gain; Sharpe Ratio measures risk-adjusted returns.
            Max Drawdown shows the worst peak-to-trough drop. Remember: past performance
            does not guarantee future results, and transaction costs can significantly
            erode profits on high-frequency strategies.
          </InfoBlock>
        </section>
      )}

      {/* ─── Section 5: Sub-Period Performance ─── */}
      {subPeriod && subPeriod.length > 0 && (
        <section className={styles.section}>
          <div className={styles.sectionTitle}>Sub-Period Performance</div>
          <table className={styles.table}>
            <thead>
              <tr>
                <th>Year</th>
                <th>Return %</th>
                <th>Max Drawdown %</th>
                <th>Data Points</th>
              </tr>
            </thead>
            <tbody>
              {subPeriod.map((row: AnyData) => (
                <tr key={row.year}>
                  <td>{row.year}</td>
                  <td className={row.return_pct >= 0 ? styles.textPositive : styles.textNegative}>
                    {fmtPct(row.return_pct)}
                  </td>
                  <td className={styles.textNegative}>{fmtPct(row.max_drawdown_pct)}</td>
                  <td>{row.data_points}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <InfoBlock title="Why sub-period analysis matters">
            A strategy that performs well overall might still have years of significant
            losses. Sub-period breakdowns help you understand consistency and identify
            periods where the strategy struggled. Look for years with deep drawdowns
            relative to returns — they indicate fragility.
          </InfoBlock>
        </section>
      )}

      {/* ─── Section 6: Parameter Sensitivity Grid ─── */}
      {sensitivityResult && (
        <section className={styles.section}>
          <div className={styles.sectionTitle}>
            Parameter Sensitivity — {currentPreset?.label || presetId}
          </div>
          <div className={styles.sectionSubtitle}>
            {sensitivityResult.grid_size} combinations within the current preset
          </div>

          <div className={styles.sensitivityGrid}>
            {sensitivityResult.results?.map((r: AnyData, i: number) => (
              <div key={i} className={styles.sensitivityCell}>
                <div className={styles.sensitivityParam}>
                  {Object.entries(r.params || {}).map(([k, v]) => `${k}: ${v}`).join(', ')}
                </div>
                {r.error ? (
                  <div className={styles.textMuted}>{r.error}</div>
                ) : (
                  <>
                    <div className={styles.sensitivityValue}
                         style={{ color: (r.total_return_pct || 0) >= 0 ? 'var(--status-success)' : 'var(--status-error)' }}>
                      {fmtPct(r.total_return_pct)}
                    </div>
                    <div className="mono-sm" style={{ color: 'var(--text-tertiary)', marginTop: 2 }}>
                      Sharpe: {fmtNum(r.sharpe_ratio)} | DD: {fmtPct(r.max_drawdown_pct)} | Trades: {r.total_trades}
                    </div>
                    {r.cost_warning && (
                      <span className={styles.costWarning} style={{ marginTop: 4, fontSize: '0.5625rem' }}>
                        High cost drag
                      </span>
                    )}
                  </>
                )}
              </div>
            ))}
          </div>

          <InfoBlock title="What parameter sensitivity tells you">
            Sensitivity analysis shows how robust your strategy is to parameter changes.
            If small parameter tweaks cause large swings in performance, the strategy
            may be overfit to specific historical conditions. Look for parameter zones
            where performance is stable.
          </InfoBlock>
        </section>
      )}

      {loadingSensitivity && !sensitivityResult && (
        <section className={styles.section}>
          <div className={styles.emptyState}>
            <div className={styles.spinner} />
            <span className="body-sm">Computing sensitivity grid...</span>
          </div>
        </section>
      )}

      {/* ─── Section 7: Peer Comparison ─── */}
      <section className={styles.section}>
        <div className={styles.sectionTitle}>Peer Comparison</div>

        {loadingPeers ? (
          <div className={styles.emptyState}>
            <div className={styles.spinner} />
            <span className="body-sm">Loading peers...</span>
          </div>
        ) : peerResult ? (
          <>
            {peerResult.note && (
              <div className="body-sm" style={{ color: 'var(--text-tertiary)', marginBottom: 'var(--space-3)' }}>
                {peerResult.note}
              </div>
            )}
            <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th>Ticker</th>
                  <th>Company</th>
                  <th className={styles.thRight}>YTD Return</th>
                  <th className={styles.thRight}>P/E</th>
                  <th className={styles.thRight}>P/B</th>
                  <th className={styles.thRight}>ROE %</th>
                  <th className={styles.thRight}>D/E</th>
                  <th className={styles.thRight}>Market Cap</th>
                  <th>Rating</th>
                </tr>
              </thead>
              <tbody>
                {/* Queried ticker row */}
                {peerResult.queried_ticker_metrics && (
                  <tr className={styles.anchorRow}>
                    <td style={{ fontWeight: 500 }}>{peerResult.queried_ticker_metrics.ticker}</td>
                    <td style={{ fontFamily: 'var(--font-sans)' }}>{peerResult.queried_ticker_metrics.name || '—'}</td>
                    <td className={`${styles.tdRight} ${(peerResult.queried_ticker_metrics.ytd_return_pct ?? 0) >= 0 ? styles.textPositive : styles.textNegative}`}>
                      {fmtPct(peerResult.queried_ticker_metrics.ytd_return_pct)}
                    </td>
                    <td className={styles.tdRight}>{fmtNum(peerResult.queried_ticker_metrics.pe_ratio)}</td>
                    <td className={styles.tdRight}>{fmtNum(peerResult.queried_ticker_metrics.pb_ratio)}</td>
                    <td className={styles.tdRight}>{fmtPct(peerResult.queried_ticker_metrics.roe_pct)}</td>
                    <td className={styles.tdRight}>{fmtNum(peerResult.queried_ticker_metrics.debt_to_equity)}</td>
                    <td className={styles.tdRight}>{fmtMarketCap(peerResult.queried_ticker_metrics.market_cap)}</td>
                    <td>{peerResult.queried_ticker_metrics.analyst_rating && peerResult.queried_ticker_metrics.analyst_rating !== 'none' ? peerResult.queried_ticker_metrics.analyst_rating : '—'}</td>
                  </tr>
                )}

                {/* Sector peers */}
                {peerResult.sector_peers?.length > 0 && (
                  <>
                    <tr className={styles.groupSpacer}><td colSpan={9} /></tr>
                    <tr><td colSpan={9} className={styles.groupLabel}>Sector Peers ({peerResult.exchange_code})</td></tr>
                  </>
                )}
                {peerResult.sector_peers?.map((p: AnyData) => (
                  <tr key={p.ticker}>
                    <td>{p.ticker}</td>
                    <td style={{ fontFamily: 'var(--font-sans)' }}>{p.name || '—'}</td>
                    <td className={`${styles.tdRight} ${(p.ytd_return_pct ?? 0) >= 0 ? styles.textPositive : styles.textNegative}`}>
                      {fmtPct(p.ytd_return_pct)}
                    </td>
                    <td className={styles.tdRight}>{fmtNum(p.pe_ratio)}</td>
                    <td className={styles.tdRight}>{fmtNum(p.pb_ratio)}</td>
                    <td className={styles.tdRight}>{fmtPct(p.roe_pct)}</td>
                    <td className={styles.tdRight}>{fmtNum(p.debt_to_equity)}</td>
                    <td className={styles.tdRight}>{fmtMarketCap(p.market_cap)}</td>
                    <td>{p.analyst_rating && p.analyst_rating !== 'none' ? p.analyst_rating : '—'}</td>
                  </tr>
                ))}

                {/* Global comparables */}
                {peerResult.global_comparables?.length > 0 && (
                  <>
                    <tr className={styles.groupSpacer}><td colSpan={9} /></tr>
                    <tr><td colSpan={9} className={styles.groupLabel}>Global Comparables</td></tr>
                  </>
                )}
                {peerResult.global_comparables?.map((p: AnyData) => (
                  <tr key={p.ticker}>
                    <td>{p.ticker}</td>
                    <td style={{ fontFamily: 'var(--font-sans)' }}>{p.name || '—'}</td>
                    <td className={`${styles.tdRight} ${(p.ytd_return_pct ?? 0) >= 0 ? styles.textPositive : styles.textNegative}`}>
                      {fmtPct(p.ytd_return_pct)}
                    </td>
                    <td className={styles.tdRight}>{fmtNum(p.pe_ratio)}</td>
                    <td className={styles.tdRight}>{fmtNum(p.pb_ratio)}</td>
                    <td className={styles.tdRight}>{fmtPct(p.roe_pct)}</td>
                    <td className={styles.tdRight}>{fmtNum(p.debt_to_equity)}</td>
                    <td className={styles.tdRight}>{fmtMarketCap(p.market_cap)}</td>
                    <td>{p.analyst_rating && p.analyst_rating !== 'none' ? p.analyst_rating : '—'}</td>
                  </tr>
                ))}

                {/* Sector benchmark */}
                {peerResult.sector_benchmark && (
                  <>
                    <tr className={styles.groupSpacer}><td colSpan={9} /></tr>
                    <tr><td colSpan={9} className={styles.groupLabel}>Sector Benchmark</td></tr>
                    <tr>
                      <td>{peerResult.sector_benchmark.ticker}</td>
                      <td style={{ fontFamily: 'var(--font-sans)' }}>{peerResult.sector_benchmark.name || '—'}</td>
                      <td className={`${styles.tdRight} ${(peerResult.sector_benchmark.ytd_return_pct ?? 0) >= 0 ? styles.textPositive : styles.textNegative}`}>
                        {fmtPct(peerResult.sector_benchmark.ytd_return_pct)}
                      </td>
                      <td className={styles.tdRight}>{fmtNum(peerResult.sector_benchmark.pe_ratio)}</td>
                      <td className={styles.tdRight}>{fmtNum(peerResult.sector_benchmark.pb_ratio)}</td>
                      <td className={styles.tdRight}>{fmtPct(peerResult.sector_benchmark.roe_pct)}</td>
                      <td className={styles.tdRight}>{fmtNum(peerResult.sector_benchmark.debt_to_equity)}</td>
                      <td className={styles.tdRight}>{fmtMarketCap(peerResult.sector_benchmark.market_cap)}</td>
                      <td>{peerResult.sector_benchmark.analyst_rating && peerResult.sector_benchmark.analyst_rating !== 'none' ? peerResult.sector_benchmark.analyst_rating : '—'}</td>
                    </tr>
                  </>
                )}
              </tbody>
            </table>
            </div>

            <InfoBlock title="How to use peer comparison">
              Compare P/E and P/B ratios for relative valuation, ROE for profitability,
              and Debt/Equity for financial leverage. Peers are selected dynamically from
              the same sector and filtered by market cap proximity. Global comparables
              provide cross-market context. Some metrics may be unavailable for smaller
              or newly listed companies.
            </InfoBlock>
          </>
        ) : (
          <div className={styles.emptyState} style={{ minHeight: 100 }}>
            <span className="body-sm" style={{ color: 'var(--text-tertiary)' }}>
              Peer data will appear here once a ticker is loaded.
            </span>
          </div>
        )}
      </section>
    </div>
  );
}
