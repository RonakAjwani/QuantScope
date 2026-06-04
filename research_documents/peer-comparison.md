# INDmoney Peer Comparison Feature – Technical Analysis

INDmoney’s “peer comparison” is basically a sector-aware benchmarking view: for a given stock or fund, it pulls a curated peer set and shows all of them side-by-side on key metrics (returns, risk, valuation, size, etc.), so you can see where your chosen instrument stands in its category.[web:3][web:8][web:11][web:15] To implement this yourself, you need (1) a robust peer-selection layer and (2) a metrics/benchmarking service on top of your market-data store, wrapped in a low-latency API and aggressive caching.

---

## What INDmoney’s peer feature does

- INDmoney offers comparison tools for mutual funds that show multiple schemes side-by-side across returns, risk ratios, portfolio holdings, etc., explicitly branding this as a comparison tool for “detailed comparison” to “pick best funds for you.”[web:3][web:7][web:15]
- For stocks, the product experience includes a “Peer Comparison” tab in the analytics view of a stock, showing data such as market cap, revenue, PE and other key metrics vs peers in the same sector.[web:8][web:11][web:14]
- Under the hood, this is classic ratio/metric comparison against a same-sector peer group: P/E, ROE, debt-to-equity, performance over standard time windows, etc., as described in their educational content on “how to compare stocks from the same sector.”[web:14]

So logically, “peer comparison” is:

1. Choose the universe of comparable instruments (same category/sector).
2. Fetch standardized metrics for each instrument.
3. Rank / color-code / bucket them so the user quickly sees “better/worse than peers”.

---

## Core logic: peer selection

For each “primary” instrument (stock or fund), you need a deterministic way to fetch peers:

1. **Categorization source**
   - Stocks: sector, industry, sub-industry, and sometimes market-cap bucket (e.g., “Nifty IT” stocks or “large-cap banks”).
   - Funds: AMFI category, sub-category (e.g., “large cap”, “ELSS”, “equity savings”), scheme type, and style.[web:12][web:15]

2. **Peer selection rules**

   Examples you can encode:

   - Stocks:
     - Primary peer set: all stocks with same sector + industry.
     - Optional filters: same market-cap band, same country/exchange, active + minimum liquidity filter.
   - Mutual funds:
     - All schemes in same category (e.g., “equity savings” for Kotak Equity Savings Fund).[web:12]
     - Optional: direct vs regular plan separation; only funds older than X years.

3. **Peer set limiting**

   - Hard cap: e.g., top 10–20 peers by market cap or AUM.
   - Or ranking by similarity score (sector match + factor proximity like AUM/market cap).

You can treat this as a dedicated **PeerResolver** component: input = primary instrument ID, output = list of peer IDs.

---

## Core logic: metrics and scoring

Once you have peers, you need a set of metrics and a way to render them meaningfully:

1. **Metrics for stocks** (aligned with INDmoney’s public docs and content):
   - Price performance: 1D, 1W, 1M, 6M, 1Y, 3Y, 5Y returns.[web:14]
   - Valuation: P/E, P/B, EV/EBITDA, dividend yield.
   - Quality/health: ROE, ROA, debt-to-equity, interest coverage.[web:14]
   - Size: market cap, revenue, earnings.[web:8][web:11]

2. **Metrics for funds**
   - Returns: trailing returns over standard windows.
   - Risk: standard deviation, Sharpe, max drawdown.
   - Cost: expense ratio.
   - Portfolio traits: top sectors, top holdings, asset allocation.[web:3][web:7][web:15]

3. **Normalization & ranking**
   - For each metric, compute:
     - Group min, max, mean, median.
     - Percentile rank of the primary instrument within the peer group.
   - You can translate percentiles into simple UX flags:
     - Top 20%: “High vs peers” (green).
     - Middle: “In line with peers” (grey).
     - Bottom 20%: “Low vs peers” (red).

4. **Composed scores (optional)**
   - Build composite scores like:
     - “Valuation score” from normalized P/E, P/B, EV/EBITDA.
     - “Quality score” from normalized ROE, ROA, debt metrics.
   - Keep them transparent and explainable (hover tooltip: how it’s calculated).

---

## Data model and storage

At minimum, you need:

1. **Instrument master**
   - `instruments` table:
     - `id`, `ticker/scheme_code`, `type` (stock/fund), `exchange`, `sector`, `industry`, `category`, `aum/market_cap`, etc.

2. **Metrics tables**
   - `daily_prices` (for total return calculations).
   - `fund_trailing_returns` (precomputed 1M/3M/6M/1Y/3Y/5Y).
   - `stock_ratios` (P/E, P/B, ROE, debt-to-equity, etc. per date).
   - `fund_risk_metrics` (std dev, Sharpe, beta, etc. per date).

3. **Precomputed aggregates**
   - Nightly or intraday batch that:
     - Computes trailing returns over standard windows.
     - Computes ratios and risk metrics.
     - Optionally materializes `peer_stats` (per sector/category) with min/max/median, to avoid computing on each request.

This aligns with INDmoney’s description of “powerful data analysis” and analytics dashboards for mutual fund & portfolio analytics.[web:7][web:1]

---

## Service architecture for your app

Given your background and Abyssa’s incident-analysis architecture, you can treat peer comparison as a data-analytics microservice:

### 1. Peer Comparison API service

- **Endpoints**
  - `GET /peer-comparison/stocks/{ticker}`
  - `GET /peer-comparison/funds/{schemeCode}`
- **Responsibilities**
  - Resolve the primary instrument to internal ID.
  - Call **PeerResolver** to get peer IDs.
  - Fetch all required metrics for primary + peers from a metrics store.
  - Compute group stats and percentiles.
  - Shape a UI-friendly JSON response (ready for table rendering).

### 2. Metric computation pipeline

- **Batch job(s)** (Airflow / Dagster / Prefect):
  - Daily:
    - Ingest prices, fundamentals, fund NAVs.
    - Compute trailing returns, ratios, risk metrics.
    - Optionally generate `peer_aggregate` snapshots per sector/category.
- **Storage**
  - OLAP-friendly store: PostgreSQL with indexes, ClickHouse, or a time-series DB, depending on scale.
  - Consider a separate analytics schema (warehouse) vs OLTP.

### 3. Caching layer

- Peer comparison is read-heavy and mostly deterministic for a given symbol and date.
- Use:
  - Redis/KeyDB to cache:
    - Peer list per instrument.
    - Fully computed peer comparison responses, with TTL aligned to your data refresh (e.g., 5–15 minutes for prices, daily for fundamentals).

### 4. Frontend integration

- For each stock/fund detail page:
  - Lazy-load peer comparison tab (client fetch after user navigates to that tab).
  - Render:
    - A table with rows = instruments, columns = metrics.
    - Highlight row of primary instrument.
    - Use color coding or icons for percentile buckets.
- For multi-selection compare flows:
  - Re-use the same API; accept explicit list of instrument IDs as override.

This matches what INDmoney exposes in its “Compare” pages (table-style, side-by-side metrics).[web:3][web:8][web:11]

---

## Example: end-to-end flow (stocks)

Given ticker `INFY`:

1. **Request**
   - Frontend calls `GET /peer-comparison/stocks/INFY`.

2. **PeerResolver**
   - Look up `INFY` → sector `IT`, industry `IT Services`.
   - Select all Indian IT services stocks with market-cap between X and Y.
   - Limit to top 15 by market cap.

3. **Metrics fetch**
   - Query `stock_ratios` and `daily_prices` / `stock_trailing_returns` for `INFY` + peers:
     - P/E, P/B, ROE, debt-to-equity.
     - 1Y and 3Y returns.
     - Market cap, revenue.

4. **Stats & ranking**
   - Compute:
     - For each metric, group min/max/median.
     - For `INFY`, compute percentile rank and relative flag (“above median”, “top quartile”).

5. **Response shape**

```json
{
  "primary": "INFY",
  "peers": [
    { "symbol": "INFY", "pe": 25.3, "pe_percentile": 0.7, "pe_flag": "high_vs_peers", ... },
    { "symbol": "TCS",  "pe": 28.1, "pe_percentile": 0.9, ... },
    ...
  ],
  "group_stats": {
    "pe": { "min": 18.2, "max": 32.5, "median": 24.0 },
    ...
  }
}
```

6. **Frontend**
   - Render in table, sort by any column, highlight primary, show min/median lines in charts if you want.

---

## Adapting to your system / agents

Given Project Abyssa and your interest in agentic systems, you can easily make this feature “self-evolving”:

- **Schema/metric evolution agent**
  - Monitors new available metrics (e.g., new factors, ESG scores) and proposes schema + UI changes.
- **Peer-definition learning**
  - Start with rule-based peers, then train an embedding-based similarity model on historical co-movement/fund classifications to refine peer groups.
- **Anomaly detection**
  - Reuse your incident-analysis stack: alert if a stock/fund drifts significantly vs peer metrics (e.g., P/E decouples from peer band), creating “metric incidents” your system can surface as insights.
