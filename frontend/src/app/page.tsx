'use client';

import Link from 'next/link';
import styles from './page.module.css';

function QuantScopeLogo() {
  return (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="1" y="1" width="22" height="22" rx="3" stroke="currentColor" strokeWidth="1.5" />
      <path d="M5 17L9 10L13 13L19 5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="19" cy="5" r="2" fill="currentColor" />
      <path d="M5 19H19" stroke="currentColor" strokeWidth="1" strokeOpacity="0.3" />
    </svg>
  );
}

const CAPABILITIES = [
  {
    title: 'Backtest strategy ideas on real data',
    description: 'Three rule-based templates — momentum, mean reversion, MA crossover — with preset-based configuration, transaction cost modelling, and parameter sensitivity grids.',
  },
  {
    title: 'Peer-grade fundamental context',
    description: 'Dynamic peer discovery via screener. Same-exchange sector peers and global comparables with P/E, P/B, ROE, D/E, and performance windows.',
  },
  {
    title: 'Honest risk metrics',
    description: 'Sharpe ratio, maximum drawdown, Calmar ratio, hit rate, profit factor, and yearly sub-period breakdowns. No cherry-picked numbers.',
  },
  {
    title: 'ML signal generation',
    description: 'Walk-forward validated models (Logistic, XGBoost, LightGBM) with Monte Carlo permutation testing and anomaly detection.',
  },
  {
    title: 'Any listed stock, any exchange',
    description: 'NSE, BSE, NYSE, LSE, TSE, and global exchanges. Daily OHLCV with adjusted prices, corporate action handling, and data quality scoring.',
  },
];

const STEPS = [
  { step: '01', title: 'Search a ticker', description: 'Enter any stock symbol — RELIANCE.NS, AAPL, 7203.T — and load its full history.' },
  { step: '02', title: 'Pick a strategy', description: 'Choose a template, select a preset, set your transaction cost, and run the backtest.' },
  { step: '03', title: 'Read the results', description: 'Equity curve, drawdown chart, risk metrics, sensitivity grid, peer comparison — all in one workspace.' },
];

export default function LandingPage() {
  return (
    <div className={styles.landing}>
      {/* ── Header ── */}
      <header className={styles.header}>
        <Link href="/" className={styles.logoLink}>
          <QuantScopeLogo /> <span>QuantScope</span>
        </Link>
        <nav className={styles.headerNav}>
          <Link href="/dashboard">Dashboard</Link>
          <Link href="/research">Research</Link>
        </nav>
      </header>

      {/* ── Hero ── */}
      <section className={styles.hero}>
        <h1 className={styles.heroTitle}>
          Single-ticker research workstation<br />
          for evidence-driven investing
        </h1>
        <p className={styles.heroSubtext}>
          Search any stock. Test a strategy idea on historical data. See the returns,
          the drawdowns, the peer context — and decide whether the idea holds up.
        </p>
        <Link href="/dashboard" className={styles.ctaButton}>
          Open Workstation →
        </Link>
      </section>

      {/* ── Capabilities ── */}
      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>What you can do</h2>
        <div className={styles.capGrid}>
          {CAPABILITIES.map((cap) => (
            <div key={cap.title} className={styles.capCard}>
              <div className={styles.capTitle}>{cap.title}</div>
              <div className={styles.capDesc}>{cap.description}</div>
            </div>
          ))}
        </div>
      </section>

      {/* ── How it works ── */}
      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>How it works</h2>
        <div className={styles.stepsGrid}>
          {STEPS.map((s) => (
            <div key={s.step} className={styles.stepCard}>
              <span className={styles.stepNumber}>{s.step}</span>
              <div className={styles.stepTitle}>{s.title}</div>
              <div className={styles.stepDesc}>{s.description}</div>
            </div>
          ))}
        </div>
      </section>

      {/* ── Footer ── */}
      <footer className={styles.footer}>
        <div className={styles.footerDisclaimer}>
          Built for retail quants and finance students. This is a research tool, not financial advice.
          Past performance does not guarantee future results.
        </div>
        <div className={styles.footerMeta}>QuantScope v1.0</div>
      </footer>
    </div>
  );
}
