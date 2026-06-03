# QuantScope — USP Research & Feature Roadmap

> **Purpose:** Research notes for 6 chosen USPs + MiroFish methodology analysis.  
> Read this before making implementation decisions.

---

## 🔮 MiroFish — Methodology & What We Can Adapt

### What MiroFish Is

MiroFish (GitHub: `666ghj/MiroFish`, **44.7k stars, built in 10 days**) is a **Swarm Intelligence Prediction Engine**. It does not predict the future through mathematics — it simulates *how groups of humans behave in response to information* and uses that emergent collective behavior as a prediction.

**Core pipeline:**
```
SEED MATERIAL (news, report, novel, policy draft)
        ↓
   GraphRAG → builds a knowledge graph of entities + relationships
        ↓
   Persona Creation → generates thousands of AI "agents" with unique personalities,
                      long-term memory, and behavioral logic
        ↓
   OASIS Simulation → agents interact in a simulated social media environment
                      (debate, form coalitions, shift opinions — like Twitter)
        ↓
   Emergent Patterns → what does the crowd believe? What opinion wins?
        ↓
   ReportAgent → synthesizes a structured prediction report
   Deep Interaction → user can "talk" to any agent or the ReportAgent
```

**The fundamental insight:** Traditional ML predicts prices using historical number patterns. MiroFish predicts *human collective behavior* in response to information — and on short timescales, markets ARE human collective behavior.

**Tech stack used:**
- **OASIS** (CAMEL-AI open-source) — simulation engine, scalable to 1M agents
- **GraphRAG** (Microsoft open-source) — entity/relationship extraction from text
- **Zep Cloud** — persistent agent memory across simulation rounds
- **Qwen-plus / any OpenAI-compatible LLM** — agent reasoning
- **NetworkX / Neo4j** — graph storage

---

### 🎯 The QuantScope Adaptation: "Market Oracle"

We do not need to implement full MiroFish. Here is a lighter, finance-specific version:

**Instead of 1 million social agents → 5 investor archetype agents**  
**Instead of simulated Twitter → structured reasoning prompts**  
**Instead of Zep Cloud memory → stateless per-analysis runs**

```
STEP 1 — TRIGGER
  User opens RELIANCE.NS on a day when there is major news:
  "Mukesh Ambani sells 10% stake to KKR"

STEP 2 — KNOWLEDGE GRAPH LOOKUP
  We know RELIANCE's relationships:
  - OWNS: Jio Platforms (66%, telecom)
  - OWNS: Reliance Retail (100%, FMCG)
  - COMPETES: Bharti Airtel (telecom)
  - INDEX_MEMBER: NIFTY50
  - CORRELATED: HDFC Bank (ρ=0.72), Infosys (ρ=0.51)
  - SUPPLIER: Saudi Aramco (crude oil)

STEP 3 — AGENT REASONING (5 parallel LLM calls)
  Each agent reads the news through their behavioral lens:

  🐿️ RETAIL PANIC AGENT:      "Insider selling is bearish. SELL."
  🏦 INSTITUTIONAL CALM AGENT: "PE firm investing = vote of confidence. BUY."
  📊 QUANT SIGNAL AGENT:       "Volume is 2.1x normal. MACD negative. HOLD."
  📰 SENTIMENT AGENT:          "News sentiment score: -0.24 (mildly negative)"
  🔗 RIPPLE EFFECT AGENT:      "JIO unaffected operationally. Airtel may see 1% gain."

STEP 4 — NARRATIVE SYNTHESIS (1 final LLM call)
  "RELIANCE.NS is experiencing mixed signals following the stake sale.
   While institutional logic interprets PE involvement positively,
   retail sentiment shows fear of insider selling. Quant signals are
   neutral-to-negative. Ripple effect: JIO Platforms likely unaffected
   operationally. Watch Bharti Airtel for a sympathy move of 0.5–1.2%.
   NIFTY50 may see mild drag from this anchor stock."
```

**Cost:** ~$0.03 per analysis (5 small LLM calls + 1 synthesis = ~2000 tokens total)  
**Speed:** 5–10 seconds with parallel agent calls  
**Complexity to build:** HIGH for full version — Medium for v1 (2 agents, static graph)

---

## 📊 The 6 USPs: Deep Research

---

### USP 1 — "What If" Scenario Engine

**The idea:** Portfolio simulator with historical replay and forward projection. User asks: *"What if I had invested ₹1 lakh in NIFTY50 + AAPL + Gold on Jan 1, 2020?"*

**Competitive gap:**  
- Portfolio Visualizer (closest competitor) charges **$30/month** for this  
- All open-source alternatives (quantstats, pyfolio, bt) require coding  
- **Gap:** Zero-code, beautiful, narrative-driven simulator for non-technical users

**Data sources required:**
- **yfinance** — already integrated, covers all tickers, indices, gold, crypto, forex
- No new APIs needed

**How it works technically:**
```python
# Pure Python math — no new ML required
tickers = ["^NSEI", "AAPL", "GC=F"]  # NIFTY50, Apple, Gold
weights = [0.5, 0.3, 0.2]
initial_capital = 100000  # ₹1 lakh

# fetch OHLCV for each ticker (yfinance — already built)
# calculate portfolio value at each date using weights
# compute: max_drawdown, sharpe_ratio, recovery_time, CAGR
# run Monte Carlo for forward projection (scipy/numpy)
```

**Frontend output ideas:**
1. Portfolio growth line vs individual holdings vs inflation
2. "Worst day" annotation on chart — *"In COVID crash you lost 42%"*
3. Emotional impact text — *"Could you have held through this?"*
4. Forward fan chart with 3 scenarios (bear/base/bull)
5. Plain English summary — *"This grew 34% but had a rough patch in 2022"*

**Pre-built quick scenarios (no ticker entry needed):**
- NIFTY50 + Gold (classic Indian allocation)
- S&P500 + Bitcoin (US aggressive)
- NIFTY50 + S&P500 + Gold + Bond (global balanced)
- Indian IT basket (Infosys + TCS + Wipro + HCL)

**Effort estimate:** 3–4 days (backend math + frontend UI)  
**Complexity:** Medium  
**Impact:** Very High — this alone would make QuantScope more useful than Zerodha for an investor

---

### USP 2 — Global Market Intelligence Hub

**The idea:** A live pre-market dashboard showing overnight global pulse before Indian/Asian markets open. Context for what to expect when markets open.

**Competitive gap:**  
- Zerodha Kite: India-only, no global context  
- ET Markets: Shows data but no AI synthesis  
- **Gap:** Contextual pre-market intelligence with AI summary

**Data sources — all FREE via yfinance:**
```
Global Indices:     ^GSPC (S&P500), ^DJI (Dow), ^IXIC (Nasdaq)
US Futures:         ES=F (S&P futures), NQ=F (Nasdaq futures)
Asian Indices:      ^N225 (Nikkei), ^HSI (Hang Seng), ^AXJO (ASX)
Indian Indices:     ^NSEI (NIFTY50), ^BSESN (Sensex), ^INDIAVIX (India VIX)
Volatility:         ^VIX (CBOE Fear Index)
Commodities:        CL=F (Crude Oil), GC=F (Gold), SI=F (Silver)
Forex:              USDINR=X, EURINR=X, GBPINR=X
Crypto:             BTC-USD, ETH-USD
```

**FII/DII data (NSE public API):**  
NSE India publishes daily FII/DII trading activity as public CSV files.  
URL pattern: `https://archives.nseindia.com/content/fo/fiidiidata{date}.csv`  
This is legal, free, and parseable.

**Dashboard mockup concept:**
```
┌──────────────────────────────────────────────────────────────┐
│  🌏 Pre-Market Brief — Friday, Mar 28 · 8:45 AM IST          │
├──────────────────────────────────────────────────────────────┤
│  S&P500 FUTURES   -0.3%  │  NASDAQ FUTURES    +0.1%         │
│  NIKKEI 225       -1.2%  │  HANG SENG          -0.8%        │
│  INDIA VIX         14.2  │  CRUDE OIL          -1.1%        │
│  USD/INR           83.4  │  GOLD               +0.4%        │
├──────────────────────────────────────────────────────────────┤
│  💡 AI: Asian markets weak on Fed hawkish tone.               │
│      SGX Nifty signals flat-to-positive open.                │
│      USD strength may weigh on IT and Pharma exporters.      │
├──────────────────────────────────────────────────────────────┤
│  FII/DII FLOW (yesterday):                                   │
│  FII: NET SELL ₹2,340 Cr  │  DII: NET BUY ₹1,890 Cr        │
└──────────────────────────────────────────────────────────────┘
```

**Sector impact analysis (simple rule-based):**
| If... | Then sector impact... |
|---|---|
| USD strengthens | IT/Pharma exports +, Import-heavy sectors – |
| Crude rises | Oil cos +, Aviation/Paints – |
| US markets close down >1% | NIFTY IT often opens –0.5 to –1.5% |
| FII sell >₹2000Cr | Market likely to open flat/negative |

**Effort estimate:** 2–3 days  
**Complexity:** Low–Medium  
**Impact:** High — unique to QuantScope among consumer-grade tools

---

### USP 3 — Smart Watchlist with Trigger Alerts

**The idea:** Context-aware notifications that fire on meaningful market events, not just price crossings.

**Competitive gap:**  
- Zerodha: Only price alerts  
- Groww: Only price alerts  
- TradingView: Has good alerts but at $15/month Pro tier  
- **Gap:** Free, intelligent, event-driven alerts in a research dashboard

**Alert types — all buildable with free APIs:**

| Alert Type | Data Source | Example |
|---|---|---|
| Earnings countdown | Finnhub (free) | "AAPL reports in 3 days. Avg ±6.2% post-earnings" |
| Analyst upgrade/downgrade | Finnhub (free) | "Goldman upgraded RELIANCE to BUY" |
| Volume anomaly | yfinance (free) | "INFY volume 3.2x 30-day average — unusual activity" |
| 52-week high/low | yfinance (free) | "TSLA at 52-week low — cheapest in 12 months" |
| Price threshold | yfinance (free) | User-set: "Alert when AAPL > $200" |
| RSI extreme | yfinance (free) | "NIFTYBANK RSI crossed 70 — overbought zone" |
| Sector event | Custom rules | "RBI policy in 2 days — Banking stocks historically ±2.4%" |

**Free APIs confirmed:**
- **Finnhub** free tier: earnings calendar, analyst ratings, company news, IPO calendar
  - 60 API calls/minute on free plan — sufficient for polling
- **yfinance**: real-time price, volume, historical data — all free
- Alpha Vantage: news sentiment (25 req/day free — limited, supplement only)

**Architecture:**
```
Backend: APScheduler job runs every 15 minutes
  → checks each watchlist ticker against alert conditions
  → stores triggered alerts in SQLite (no external DB needed)

Frontend: notification bell icon in Topbar
  → polling every 60s for new alerts
  → alert panel slides in from right
  → each alert has: ticker, type, message, timestamp, dismiss button
```

**Effort estimate:** 4–5 days (new infrastructure: APScheduler + SQLite + frontend notification system)  
**Complexity:** Medium  
**Impact:** High — changes QuantScope from passive tool to active advisor

---

### USP 4 — Agentic AI Analyst with Knowledge Graph

**The idea (your concept):** Context-aware narrative generation powered by a knowledge graph of company relationships. When Company A falls, the AI reasons about Company B through the graph. Inspired by Bloomberg's knowledge graph but open-source.

**This is the biggest differentiation of all 6 USPs.**

**Bloomberg's approach (research findings):**
- Bloomberg maintains a knowledge graph of millions of entities: companies, people, securities, locations, events
- Graph contains: supply chain relationships, corporate hierarchies, employment links, industry classifications, competitor mappings
- When news breaks, Bloomberg traverses the graph to identify which entities are affected
- LLMs then generate contextualized narratives grounded in the graph facts

**Our open-source stack for this:**

| Component | Tool | Cost |
|---|---|---|
| News seed | Finnhub API (free tier) | Free |
| Entity extraction | Microsoft GraphRAG or spaCy | Free/open-source |
| Graph storage | NetworkX (Python library) | Free (no Neo4j needed at our scale) |
| Company relationships | Wikidata API (auto-bootstrap) + yfinance metadata | Free |
| Agent reasoning | Google Gemini 1.5 Flash API | Free tier: 1500 req/day |
| Narrative synthesis | Same Gemini API | Free |

**v1 Knowledge Graph (simplified, manually curated):**
```
Top 50 NSE stocks + Top 50 US stocks + Top 10 Crypto

For each company, we store:
  - Sector, Industry, Country
  - Market cap tier (large/mid/small)
  - Index memberships (NIFTY50, S&P500, etc.)
  - 5 closest competitors (from yfinance peers)
  - 5 highest correlations (computed from price history)
  - Parent company / major subsidiaries (from Wikidata)
  - Key suppliers / customers (simplified, top-level only)
```

**v1 Agent design (2 agents, not 5):**
```python
# Agent 1: Fundamental/Sentiment Agent
# Looks at: news sentiment, analyst ratings, earnings context
# Produces: fundamental outlook paragraph

# Agent 2: Technical/Momentum Agent  
# Looks at: RSI, MACD, volume, recent price action
# Produces: technical setup paragraph

# Synthesis Agent: Combines both + graph context into final narrative
```

**Example output:**
```
▸ RELIANCE.NS   ₹1,280  -2.1%  NSE · CLOSED

━━━━━━━━━━━━ AI ANALYST ━━━━━━━━━━━━━━━━━━━

FUNDAMENTAL: Stake sale news is creating short-term uncertainty.
However, KKR's investment signals institutional confidence in long-term
value. Revenue diversification across telecom, retail and energy reduces
single-sector risk.

TECHNICAL: Price broke below the 20-day moving average on above-average
volume (1.9x normal). RSI is at 44 — not yet oversold. MACD shows
bearish crossover forming. Support at ₹1,240.

NETWORK RIPPLE: Jio Platforms (subsidiary) likely operationally
unaffected. Bharti Airtel (competitor) may see sympathy buying.
NIFTY50 will experience minor drag given Reliance's 9% index weight.

SIGNAL: Mixed. Watch for institutional accumulation near ₹1,240 support.
```

**v2 (future): Dynamic graph built via GraphRAG from news corpus**

**Key LLM decision needed:**
- Gemini 1.5 Flash API: Free (1500 requests/day), fast, good quality
- OpenAI GPT-4o-mini: ~$0.01/1000 tokens (very cheap), excellent quality
- Local Ollama (Llama 3.1 8B): Free, private, no API key, but needs GPU

**Effort estimate:** 2–3 weeks for v1  
**Complexity:** HIGH  
**Impact:** Extremely High — this is the "Bloomberg for everyone" moment

---

### USP 5 — Peer Comparison Engine

**The idea:** Never show a stock in isolation. Always show it ranked among its sector peers.

**Competitive gap:**  
- Tickertape shows peer comparison but India-only  
- Zerodha/Groww: no peer comparison at all  
- **Gap:** Global peer comparison integrated directly into the analysis dashboard

**Data sources:**
- **Finnhub** `/stock/peers` endpoint — returns list of comparable tickers (FREE)
- **yfinance** `.info` — P/E, market cap, revenue, EPS, analyst targets
- **yfinance** OHLCV — for YTD return calculation

**Implementation is the simplest of all 6 USPs:**
```python
# Just 3 API calls
peers = finnhub.company_peers("AAPL")  # → ['MSFT', 'GOOGL', 'META', 'AMZN']
for peer in peers[:5]:
    info = yf.Ticker(peer).info
    ytd_return = calculate_ytd(peer)
    pe_ratio = info.get('trailingPE')
    analyst_rating = info.get('recommendationKey')
```

**UI concept:**
```
SECTOR: Technology → Consumer Electronics

                 YTD Return   P/E Ratio   Analyst Rating
  ► AAPL (you)    +8.2%         26x         BUY (4.1)
    MSFT          +14.1%        35x         BUY (4.4)
    GOOGL          -2.3%        21x         BUY (4.2)
    META          +31.0%        24x         BUY (4.3)
    AMZN           +5.7%        38x         BUY (4.5)

  Plain English: "AAPL ranks 3rd out of 5 peers on YTD return.
  It has the lowest P/E ratio in its group — cheapest on valuation."
```

**Effort estimate:** 1–2 days  
**Complexity:** Low  
**Impact:** High — immediate context, instant value add

---

### USP 6 — Portfolio Stress Test

**The idea:** User enters their portfolio holdings and we simulate how it would have performed in historical market crashes, and how diversified it actually is.

**Competitive gap:**
- Portfolio Visualizer charges **$30/month** for stress testing
- All open-source tools require Python coding (pyfolio, riskfolio-lib)
- **Gap:** Zero-code stress test with visual output and plain language explanation

**Data sources — all free:**
- **yfinance** for historical OHLCV of every holding
- **numpy/scipy** for correlation matrix and drawdown calculations
- No new APIs needed

**Built-in historical crash periods:**
```python
STRESS_SCENARIOS = {
    "COVID Crash":   ("2020-02-19", "2020-03-23"),
    "2022 Bear":     ("2022-01-03", "2022-10-12"),
    "2008 GFC":      ("2007-10-11", "2009-03-09"),
    "Dot-com Bust":  ("2000-03-24", "2002-10-09"),
    "Demonetization":("2016-11-08", "2016-12-30"),  # India-specific
    "COVID Recovery":("2020-03-23", "2021-01-01"),   # Bull run reference
}
```

**Portfolio input (simple form):**
```
AAPL    ₹50,000
RELIANCE.NS  ₹30,000
GOLD (GC=F)  ₹20,000
Total: ₹1,00,000
```

**Output:**
```
IN COVID CRASH (Feb 19 – Mar 23, 2020):

Your portfolio would have fallen from ₹1,00,000 to ₹76,200
    ↳ That's a loss of ₹23,800 (-23.8%) at the worst point

  AAPL:     -35.2% (lost ₹17,600 of your ₹50,000)
  RELIANCE: -28.4% (lost ₹8,520 of your ₹30,000)
  GOLD:     +12.1% (gained ₹2,420 — your safe haven)

  Gold saved you ₹7,200 in this scenario.
  Recovery time: 4.5 months (by Aug 2020)

CORRELATION ANALYSIS:
  AAPL ↔ RELIANCE: ρ = 0.31 (Low — good diversification)
  AAPL ↔ GOLD:     ρ = -0.12 (Negative — Gold is a hedge)
  RELIANCE ↔ GOLD: ρ = 0.08 (Very low — strong hedge)

  Overall: Your portfolio has good diversification. The gold
  allocation provides meaningful protection during market stress.
```

**Effort estimate:** 3–4 days  
**Complexity:** Medium  
**Impact:** Very High — this is otherwise a $30/month paid feature

---

## 📊 Priority Matrix

| USP | User Impact | Build Complexity | APIs Needed | Recommended Phase |
|-----|-------------|-----------------|-------------|-------------------|
| Peer Comparison Engine | ★★★★★ | 🟢 Low (1–2 days) | Finnhub free + yfinance | **Phase 1** |
| What-If Scenario Engine | ★★★★★ | 🟡 Medium (3–4 days) | yfinance only | **Phase 1** |
| Portfolio Stress Test | ★★★★☆ | 🟡 Medium (3–4 days) | yfinance only | **Phase 2** |
| Global Intel Hub | ★★★★☆ | 🟢 Low-Med (2–3 days) | yfinance + NSE public | **Phase 2** |
| Smart Watchlist Alerts | ★★★☆☆ | 🟡 Medium (4–5 days) | Finnhub free + yfinance | **Phase 2** |
| Agentic AI Analyst | ★★★★★ | 🔴 High (2–3 weeks) | LLM API + Wikidata + Finnhub | **Phase 3** |
| Market Oracle (MiroFish) | ★★★★★ | 🔴 Very High (4–6 weeks) | LLM API + GraphRAG | **Phase 4** |

---

## ❓ Decisions Required Before Implementation

### Decision 1 — LLM Provider (needed for USP 4 & Market Oracle)
| Option | Cost | Privacy | Speed | Recommendation |
|--------|------|---------|-------|----------------|
| **Google Gemini 1.5 Flash** | Free (1500 req/day) | Cloud (Google) | Fast | ✅ Best for development |
| **OpenAI GPT-4o-mini** | ~$0.01/analysis | Cloud (OpenAI) | Fast | Good paid option |
| **Ollama (Llama 3.1 8B)** | Free | 100% local | Medium | Needs GPU |

### Decision 2 — Knowledge Graph Scope (for USP 4)
| Option | Description | Build Time |
|--------|-------------|------------|
| **A: Static curated** | Hand-pick 100 stocks, manually define relationships | 2 days |
| **B: Wikidata bootstrap** | Auto-fetch company relationships from Wikidata API | 3–4 days |
| **C: GraphRAG dynamic** | Build graph automatically from news corpus | 2–3 weeks |

### Decision 3 — User State Persistence (for Alerts + Stress Test)
| Option | Description | Complexity |
|--------|-------------|------------|
| **localStorage only** | Browser saves watchlists, no backend needed | Very Low |
| **SQLite backend** | Proper server-side storage, data survives browser changes | Medium |
| **Full auth + DB** | User accounts, login, saved portfolios across devices | High |

---

## 🗺️ Proposed 4-Phase Build Plan

```
PHASE 1 — Fix + Quick Wins (1–2 weeks)
  ├── Fix 1D intraday chart bug
  ├── Fix workspace state persistence (localStorage)
  ├── Peer Comparison Engine  ← simplest, highest impact
  └── What-If Scenario Engine ← no new APIs, big impact

PHASE 2 — Data Expansion (2–3 weeks)
  ├── Global Market Intelligence Hub (pre-market dashboard)
  ├── Smart Watchlist Alerts (Finnhub + APScheduler)
  └── Portfolio Stress Test (yfinance + numpy)

PHASE 3 — Intelligence Layer (3–4 weeks)
  ├── Agentic AI Analyst v1 (static graph + 2 agents)
  ├── News feed integration (Finnhub per ticker)
  └── Knowledge graph visualization

PHASE 4 — Market Oracle (4–6 weeks)
  ├── Dynamic GraphRAG knowledge graph
  ├── Full 5-archetype agent simulation (MiroFish-inspired)
  └── Narrative report export (PDF)
```

---

## 📚 Reference Links

- MiroFish GitHub: https://github.com/666ghj/MiroFish
- MiroFish simulation engine (OASIS): https://github.com/camel-ai/oasis
- Microsoft GraphRAG: https://github.com/microsoft/graphrag
- Finnhub API docs: https://finnhub.io/docs/api
- NSE FII/DII data: https://www.nseindia.com/market-data/fii-dii-activity
- Google Gemini API: https://ai.google.dev/
- FinGPT (financial LLM): https://github.com/AI4Finance-Foundation/FinGPT
- Portfolio Visualizer (competitor): https://www.portfoliovisualizer.com/
