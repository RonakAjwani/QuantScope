# Design System: QuantCodex
### Visual Language for a Research-Grade Financial Intelligence Platform
*Inspired by OpenAI Codex Security — adapted for financial ML dashboards*

---

## 1. Creative North Star: "The Research Terminal"

This platform is a **precision instrument**, not a consumer app. It is used by engineers and quants who trust data over decoration. The aesthetic directive is **Functional Austerity** — every visual decision must earn its place by communicating information more clearly or faster.

The defining characteristics:
- **Zero decorative noise.** No gradients, no glassmorphism, no shadows for show.
- **Typography does the heavy lifting.** Hierarchy is built through weight, size, and spacing — not color or borders.
- **Borders are functional, not stylistic.** Used only to delimit interactive zones, never to "section" a page decoratively.
- **Data is the hero.** Charts, tables, and code blocks take visual precedence. UI chrome recedes.

The interface should feel like a well-typeset financial research report that happens to be interactive.

---

## 2. Color System

### Philosophy
Color is used for **orientation and signal** only. The palette is near-zero chroma — no hue bias in neutral surfaces. The only saturated colors are semantic (status, severity, diff).

### CSS Custom Properties

```css
:root {
  /* ── Surfaces ── */
  --surface-base:        #fafafa;   /* Page background */
  --surface-raised:      #ffffff;   /* Cards, panels, modals */
  --surface-sunken:      #f5f5f5;   /* Input fields, sidebar bg */
  --surface-muted:       #ebebeb;   /* Hover states, active rows */
  --surface-inverse:     #0a0a0a;   /* Dark panels, code blocks */

  /* ── Type ── */
  --text-primary:        #0a0a0a;   /* Headlines, body */
  --text-secondary:      #4a4a4a;   /* Subheadings, metadata */
  --text-tertiary:       #888888;   /* Labels, captions, timestamps */
  --text-disabled:       #bbbbbb;
  --text-inverse:        #f5f5f5;   /* Text on dark surfaces */
  --text-code:           #1a1a1a;   /* Code on light bg */

  /* ── Borders (functional only) ── */
  --border-subtle:       rgba(0, 0, 0, 0.08);   /* Dividers, card edges */
  --border-default:      rgba(0, 0, 0, 0.14);   /* Input outlines */
  --border-strong:       rgba(0, 0, 0, 0.24);   /* Focus rings, active */

  /* ── Primary Action ── */
  --action-primary:      #0a0a0a;   /* Primary buttons, active links */
  --action-primary-text: #ffffff;
  --action-hover:        #2a2a2a;   /* Hover state for primary */

  /* ── Semantic: Status ── */
  --status-success:      #16a34a;
  --status-success-bg:   #f0fdf4;
  --status-warning:      #d97706;
  --status-warning-bg:   #fffbeb;
  --status-error:        #dc2626;
  --status-error-bg:     #fef2f2;
  --status-info:         #2563eb;
  --status-info-bg:      #eff6ff;
  --status-neutral:      #6b7280;
  --status-neutral-bg:   #f9fafb;

  /* ── Semantic: Severity (Security/Signal findings) ── */
  --severity-critical:      #7c3aed;
  --severity-critical-bg:   #f5f3ff;
  --severity-high:          #dc2626;
  --severity-high-bg:       #fef2f2;
  --severity-medium:        #d97706;
  --severity-medium-bg:     #fffbeb;
  --severity-low:           #2563eb;
  --severity-low-bg:        #eff6ff;
  --severity-info:          #6b7280;
  --severity-info-bg:       #f9fafb;

  /* ── Semantic: Code Diff ── */
  --diff-added-bg:       #f0fff4;
  --diff-added-text:     #15803d;
  --diff-added-gutter:   #bbf7d0;
  --diff-removed-bg:     #fff5f5;
  --diff-removed-text:   #b91c1c;
  --diff-removed-gutter: #fecaca;
  --diff-line-num:       #9ca3af;

  /* ── Financial Chart Colors ── */
  --chart-bull:          #16a34a;   /* Bullish candles, positive returns */
  --chart-bear:          #dc2626;   /* Bearish candles, negative returns */
  --chart-signal-buy:    #2563eb;   /* Buy signal overlay */
  --chart-signal-sell:   #7c3aed;   /* Sell signal overlay */
  --chart-volume:        rgba(37, 99, 235, 0.25);
  --chart-equity:        #0a0a0a;   /* Equity curve line */
  --chart-benchmark:     #9ca3af;   /* Buy & Hold benchmark line */
  --chart-forecast:      #2563eb;   /* Forecast line */
  --chart-ci:            rgba(37, 99, 235, 0.12); /* Confidence interval fill */
  --chart-grid:          rgba(0, 0, 0, 0.05);
  --chart-axis:          #d1d5db;

  /* ── ML / Model Colors (for multi-model comparison) ── */
  --model-lr:            #0a0a0a;   /* Logistic Regression */
  --model-xgb:           #2563eb;   /* XGBoost / LightGBM */
  --model-lstm:          #7c3aed;   /* LSTM / GRU */
  --model-isolation:     #d97706;   /* Isolation Forest */

  /* ── Spacing Scale ── */
  --space-1:  0.25rem;   /*  4px */
  --space-2:  0.5rem;    /*  8px */
  --space-3:  0.75rem;   /* 12px */
  --space-4:  1rem;      /* 16px */
  --space-5:  1.25rem;   /* 20px */
  --space-6:  1.5rem;    /* 24px */
  --space-8:  2rem;      /* 32px */
  --space-10: 2.5rem;    /* 40px */
  --space-12: 3rem;      /* 48px */
  --space-16: 4rem;      /* 64px */

  /* ── Border Radius ── */
  --radius-xs:  0.125rem;  /* 2px  — buttons, badges */
  --radius-sm:  0.25rem;   /* 4px  — cards, inputs */
  --radius-md:  0.375rem;  /* 6px  — modals, dropdowns */
  /* Nothing above 6px. Large radii are consumer-grade. */

  /* ── Shadows (minimal, atmospheric) ── */
  --shadow-sm:  0 1px 2px rgba(0, 0, 0, 0.06);
  --shadow-md:  0 4px 16px rgba(0, 0, 0, 0.07);
  --shadow-lg:  0 8px 40px rgba(0, 0, 0, 0.08);
  /* No spread. No heavy color. Paper-like depth only. */

  /* ── Z-Index Scale ── */
  --z-base:     0;
  --z-raised:   10;
  --z-dropdown: 100;
  --z-modal:    200;
  --z-toast:    300;
}
```

### Dark Mode Overrides

```css
[data-theme="dark"] {
  --surface-base:     #0a0a0a;
  --surface-raised:   #111111;
  --surface-sunken:   #161616;
  --surface-muted:    #1e1e1e;
  --surface-inverse:  #f5f5f5;

  --text-primary:     #f0f0f0;
  --text-secondary:   #a0a0a0;
  --text-tertiary:    #606060;
  --text-disabled:    #3a3a3a;
  --text-inverse:     #0a0a0a;
  --text-code:        #e2e2e2;

  --border-subtle:    rgba(255, 255, 255, 0.06);
  --border-default:   rgba(255, 255, 255, 0.10);
  --border-strong:    rgba(255, 255, 255, 0.20);

  --action-primary:      #f0f0f0;
  --action-primary-text: #0a0a0a;
  --action-hover:        #d0d0d0;

  --chart-equity:    #e0e0e0;
  --chart-grid:      rgba(255, 255, 255, 0.04);
  --chart-axis:      #333333;
}
```

---

## 3. Typography

### Font Stack

```css
/* Display + UI: IBM Plex Sans — bridges Swiss precision with technical authority */
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');

/* Code + Data: JetBrains Mono — best-in-class for financial/technical data */
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500&display=swap');

:root {
  --font-sans: 'IBM Plex Sans', 'Helvetica Neue', sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
}
```

> **Rationale:** IBM Plex Sans was designed by IBM for exactly this use case — technical, high-density, data-first interfaces. It has more personality than Inter while being equally legible at small sizes. JetBrains Mono's ligatures and spacing make code diffs, commit hashes, and numeric data significantly easier to read than system monospace.

### Type Scale

```css
/* Display — for top-level metrics, key numbers, section intros */
.display-lg { font-size: 2.5rem;   line-height: 1.1;  font-weight: 300; letter-spacing: -0.03em; }
.display-md { font-size: 2rem;     line-height: 1.15; font-weight: 300; letter-spacing: -0.02em; }
.display-sm { font-size: 1.5rem;   line-height: 1.2;  font-weight: 400; letter-spacing: -0.02em; }

/* Title — section headers, card titles, panel headings */
.title-lg   { font-size: 1.125rem; line-height: 1.4;  font-weight: 600; letter-spacing: -0.01em; }
.title-md   { font-size: 1rem;     line-height: 1.4;  font-weight: 600; letter-spacing: -0.01em; }
.title-sm   { font-size: 0.875rem; line-height: 1.4;  font-weight: 600; letter-spacing: 0; }

/* Body — research text, descriptions, finding summaries */
.body-lg    { font-size: 1rem;      line-height: 1.6;  font-weight: 400; }
.body-md    { font-size: 0.875rem;  line-height: 1.6;  font-weight: 400; }
.body-sm    { font-size: 0.8125rem; line-height: 1.5;  font-weight: 400; }

/* Label — metadata keys, column headers, badge text */
.label-lg   { font-size: 0.75rem;   line-height: 1.4;  font-weight: 500; letter-spacing: 0.06em; text-transform: uppercase; }
.label-md   { font-size: 0.6875rem; line-height: 1.4;  font-weight: 500; letter-spacing: 0.06em; text-transform: uppercase; }
.label-sm   { font-size: 0.625rem;  line-height: 1.4;  font-weight: 500; letter-spacing: 0.08em; text-transform: uppercase; }

/* Mono — tickers, commit hashes, numbers, code */
.mono-lg    { font-family: var(--font-mono); font-size: 0.9375rem; font-weight: 400; }
.mono-md    { font-family: var(--font-mono); font-size: 0.8125rem; font-weight: 400; }
.mono-sm    { font-family: var(--font-mono); font-size: 0.75rem;   font-weight: 300; }
```

### Typographic Rules
- **Ticker symbols** always use `.mono-md` or `.mono-lg` — never sans-serif.
- **Numbers in tables/metrics** always use `font-family: var(--font-mono)` with `font-variant-numeric: tabular-nums` for alignment.
- **Timestamps and commit hashes** use `.mono-sm` at `color: var(--text-tertiary)`.
- **All-caps labels** (column headers, metadata keys) use `.label-md`. Never use `font-weight: 700` — `600` is the absolute ceiling.
- **Body text** in research/report sections must have `line-height: 1.6` minimum.

---

## 4. Layout & Navigation

### Global Shell

```
┌─────────────────────────────────────────────────────────────────┐
│  TOPBAR (48px fixed)                                            │
│  [● QuantCodex]    [Data][Signals][Backtest][Forecast][EDA]  [⚙][👤] │
├─────────────────────────────────────────────────────────────────┤
│  SUBNAV (40px) — context-sensitive tabs per module             │
├──────────┬──────────────────────────────────────────────────────┤
│ SIDEBAR  │  MAIN CONTENT AREA                                  │
│  (240px) │  (fluid, max-width: 1400px, centered)               │
│          │                                                     │
│  filter  │                                                     │
│  config  │                                                     │
│  panels  │                                                     │
└──────────┴──────────────────────────────────────────────────────┘
```

### Topbar
- Height: `48px`, `background: var(--surface-raised)`, bottom border: `1px solid var(--border-subtle)`.
- Logo: ticker-style wordmark in `.mono-lg` weight 500. Dot separator between logo and nav links.
- Nav links: `.label-md` style, `color: var(--text-secondary)`. Active: `color: var(--text-primary)` + `2px solid var(--action-primary)` bottom underline.
- No background fills, no colored accents, no badges in the topbar.

### Subnav / Tabs
- Height: `40px`. Separated from topbar by `--border-subtle` bottom rule only.
- Tab style: **underline only**. No pill, no box, no background fill.
- Active tab: `color: var(--text-primary)`, `font-weight: 600`, `2px solid var(--action-primary)` underline.
- Inactive tab: `color: var(--text-secondary)`, `font-weight: 400`, no underline.
- Tab padding: `0 var(--space-4)`. Minimum tap target `40px tall`.

### Sidebar
- Width: `240px`, `background: var(--surface-sunken)`.
- No explicit right border — background color shift defines the boundary.
- Section headers: `.label-md`.
- Inputs/dropdowns use the underline input style (see §5.2).

### Content Grid
- Max-width: `1400px`, auto-centered. Padding: `var(--space-6)` all sides.
- Internal layout: CSS Grid. Avoid rigid 12-column bootstrap grids — let data width dictate spans.
- Standard two-column split: `2fr 1fr` for content + metadata panel.

---

## 5. Components

### 5.1 Buttons

```css
/* Primary — flat black, no gradient, ever */
.btn-primary {
  background: var(--action-primary);
  color: var(--action-primary-text);
  font-family: var(--font-sans);
  font-size: 0.875rem;
  font-weight: 500;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-xs);
  border: none;
  cursor: pointer;
  transition: background 120ms ease;
}
.btn-primary:hover { background: var(--action-hover); }

/* Secondary — ghost border, transparent fill */
.btn-secondary {
  background: transparent;
  color: var(--text-primary);
  border: 1px solid var(--border-default);
  font-size: 0.875rem;
  font-weight: 500;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-xs);
  transition: border-color 120ms ease, background 120ms ease;
}
.btn-secondary:hover {
  background: var(--surface-muted);
  border-color: var(--border-strong);
}

/* Tertiary — text only */
.btn-tertiary {
  background: transparent;
  color: var(--text-secondary);
  border: none;
  font-size: 0.875rem;
  font-weight: 400;
  padding: var(--space-2) var(--space-3);
  cursor: pointer;
  transition: color 100ms ease;
}
.btn-tertiary:hover { color: var(--text-primary); }

/* Destructive (Archive, Delete) */
.btn-destructive {
  background: transparent;
  color: var(--severity-high);
  border: 1px solid rgba(220, 38, 38, 0.25);
  font-size: 0.875rem;
  font-weight: 500;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-xs);
  transition: background 120ms ease, border-color 120ms ease;
}
.btn-destructive:hover {
  background: var(--severity-high-bg);
  border-color: var(--severity-high);
}
```

**Placement rule:** Primary actions (Run, Export, Create PR) sit in the **top-right of the detail header**, never in a footer. Destructive actions (Archive, Delete) use `.btn-destructive`. Constructive primary actions use `.btn-primary`.

---

### 5.2 Input Fields

```css
/* Underline-only — no boxed inputs */
.input-field {
  background: var(--surface-sunken);
  border: none;
  border-bottom: 1px solid var(--border-default);
  border-radius: var(--radius-xs) var(--radius-xs) 0 0;
  padding: var(--space-2) var(--space-3);
  font-family: var(--font-sans);
  font-size: 0.875rem;
  color: var(--text-primary);
  width: 100%;
  outline: none;
  transition: border-color 150ms ease;
}
.input-field:focus {
  border-bottom: 2px solid var(--action-primary);
}
.input-field::placeholder {
  color: var(--text-tertiary);
}
```

Focus indicator is always `--action-primary` (black underline). Never amber, orange, or any hue.

---

### 5.3 Cards & Panels

```css
.card {
  background: var(--surface-raised);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: var(--space-6);
  box-shadow: var(--shadow-sm);
}

/* Metric/KPI card */
.card-metric {
  background: var(--surface-raised);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: var(--space-5) var(--space-6);
}
.card-metric .metric-label  { color: var(--text-tertiary); }   /* .label-md */
.card-metric .metric-value  { color: var(--text-primary); font-family: var(--font-mono); }  /* .display-md */
.card-metric .metric-change { }                                 /* .body-sm */
.card-metric .metric-change.positive { color: var(--status-success); }
.card-metric .metric-change.negative { color: var(--status-error); }
```

**Card rules:**
- No dividers inside cards. Use `padding-top` for internal separation.
- List items use `gap: var(--space-4)` — never `<hr>` or border lines.
- Hover on list rows: background shifts to `var(--surface-muted)` only. No border change.
- No colored top-border "accent bars" on cards — a common dashboard anti-pattern to avoid.

---

### 5.4 Severity & Status Badges

```css
.badge {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 2px var(--space-2);
  border-radius: var(--radius-xs);
  font-family: var(--font-sans);
  font-size: 0.6875rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  white-space: nowrap;
}

/* Severity */
.badge-critical { background: var(--severity-critical-bg); color: var(--severity-critical); }
.badge-high     { background: var(--severity-high-bg);     color: var(--severity-high); }
.badge-medium   { background: var(--severity-medium-bg);   color: var(--severity-medium); }
.badge-low      { background: var(--severity-low-bg);      color: var(--severity-low); }
.badge-info     { background: var(--severity-info-bg);     color: var(--severity-info); }

/* ML Signal outputs */
.badge-buy      { background: #eff6ff; color: #2563eb; }
.badge-sell     { background: #fdf4ff; color: #7c3aed; }
.badge-hold     { background: var(--severity-info-bg); color: var(--severity-info); }
```

**Rule:** Badges always use contained fills, never ghost/outline variants. The fill communicates urgency at a glance without requiring reading.

---

### 5.5 Metadata Row

Used in: Finding Detail header, Backtest result header, Model run summary.

```css
.metadata-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  padding: var(--space-3) 0;
  border-top: 1px solid var(--border-subtle);
  border-bottom: 1px solid var(--border-subtle);
}
.meta-item {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
}
.meta-key   { color: var(--text-tertiary); }   /* .label-sm */
.meta-value { color: var(--text-secondary); }  /* .mono-sm or .body-sm */
```

Separate metadata items with a middot `·` character, not commas or pipes.

Example:
```
TICKER  RELIANCE.NS  ·  DATE  2024-01-15  ·  COMMIT  a3f8c12  ·  AUTHOR  quant-engine
```

---

### 5.6 Code Block & Diff Viewer

```css
/* Generic code block — dark surface */
.code-block {
  background: var(--surface-inverse);
  color: var(--text-inverse);
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  line-height: 1.65;
  padding: var(--space-5) var(--space-6);
  border-radius: var(--radius-sm);
  overflow-x: auto;
}

/* Diff viewer */
.diff-viewer {
  font-family: var(--font-mono);
  font-size: 0.8125rem;
  line-height: 1.65;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.diff-line {
  display: grid;
  grid-template-columns: 48px 48px 1fr;  /* old line num | new line num | content */
  min-height: 22px;
}
.diff-line-num {
  color: var(--diff-line-num);
  font-size: 0.6875rem;
  padding: 0 var(--space-3);
  text-align: right;
  user-select: none;
  background: rgba(0, 0, 0, 0.02);
  border-right: 1px solid var(--border-subtle);
}
.diff-line-content { padding: 0 var(--space-4); white-space: pre; }

.diff-line.added   { background: var(--diff-added-bg); }
.diff-line.added   .diff-line-num     { background: var(--diff-added-gutter); }
.diff-line.added   .diff-line-content { color: var(--diff-added-text); }

.diff-line.removed { background: var(--diff-removed-bg); }
.diff-line.removed .diff-line-num     { background: var(--diff-removed-gutter); }
.diff-line.removed .diff-line-content { color: var(--diff-removed-text); }

.diff-line.context { background: var(--surface-raised); }
.diff-line.context .diff-line-content { color: var(--text-secondary); }
```

Inline evidence snippets (within report/finding tabs) use `.code-block` with a labeled file header:
```
┌ EVIDENCE · path/to/file.py:42 ─────────────────┐
│  <code content>                                 │
└─────────────────────────────────────────────────┘
```

---

### 5.7 Data Tables

```css
.data-table { width: 100%; border-collapse: collapse; font-size: 0.8125rem; }

.data-table thead th {
  color: var(--text-tertiary);
  font-weight: 500;
  font-size: 0.6875rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--border-default);
  text-align: left;
  white-space: nowrap;
}
.data-table tbody td {
  padding: var(--space-3) var(--space-4);
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border-subtle);
  vertical-align: middle;
}
.data-table tbody tr:hover td { background: var(--surface-muted); }

/* Numeric columns */
.data-table td.num,
.data-table th.num {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
/* P&L / return coloring */
.data-table td.positive { color: var(--status-success); }
.data-table td.negative { color: var(--status-error); }
```

**Table rules:**
- No zebra striping — hover tonal shift only.
- No outer border on tables — cards provide containment.
- Sticky `<thead>` on scrollable tables.
- Sortable columns show a faint `↑↓` icon in `.label-sm` on hover.

---

### 5.8 Segmented Time Window Selector

For lookback window (1W / 2W / 1M / 3M / ∞) and rolling/expanding toggle:

```css
.segment-group {
  display: inline-flex;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xs);
  overflow: hidden;
}
.segment-btn {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  padding: var(--space-1) var(--space-3);
  background: transparent;
  color: var(--text-secondary);
  border: none;
  border-right: 1px solid var(--border-default);
  cursor: pointer;
  transition: background 100ms ease, color 100ms ease;
}
.segment-btn:last-child { border-right: none; }
.segment-btn.active {
  background: var(--action-primary);
  color: var(--action-primary-text);
}
```

---

### 5.9 Chart Containers

All charts (candlestick, equity curve, ACF/PACF, ROC, confusion matrix) use this wrapper:

```css
.chart-container {
  background: var(--surface-raised);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: var(--space-5) var(--space-6);
}
.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: var(--space-5);
}
.chart-title   { /* .title-md */ }
.chart-actions { display: flex; gap: var(--space-2); }

/* Legend */
.chart-legend {
  display: flex;
  gap: var(--space-5);
  margin-top: var(--space-4);
  flex-wrap: wrap;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: 0.75rem;
  color: var(--text-secondary);
}
.legend-dot { width: 8px; height: 8px; border-radius: 50%; }
```

**Chart style rules:**
- Grid lines: `var(--chart-grid)`, horizontal only. No vertical grid lines.
- Axis labels: `.mono-sm`, `color: var(--text-tertiary)`.
- Candlestick: bull = `var(--chart-bull)`, bear = `var(--chart-bear)`.
- Volume bars at 25% opacity of the corresponding candle color.
- Signal overlays: triangle markers, `--chart-signal-buy` / `--chart-signal-sell)`, size 8px.
- Equity curve: `2px solid var(--chart-equity)`, no fill.
- Benchmark (Buy & Hold): `1.5px dashed var(--chart-benchmark)`.
- Forecast line: `2px solid var(--chart-forecast)` + CI fill `var(--chart-ci)`.
- Tooltip: `background: var(--surface-inverse)`, `color: var(--text-inverse)`, `var(--shadow-lg)`, `.mono-sm` for all values.

---

### 5.10 Metric / KPI Grid

```css
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}
```

Standard metrics per module:

| Module | Metrics to Display |
|--------|--------------------|
| Backtest | Sharpe Ratio, Max Drawdown, CAGR, Win Rate, Total Trades |
| ML Signal | Precision, Recall, F1, ROC-AUC, Accuracy |
| Forecast | RMSE, MAPE, MAE, Forecast Horizon |
| EDA | Annualized Vol, Skewness, Kurtosis, Autocorr (lag-1) |

---

### 5.11 Run Configuration Panel

Pattern for "Start a scan / Run backtest" forms:

```
┌─ CONFIGURE RUN ──────────────────────────────────────────┐
│                                                          │
│  TICKER                                                  │
│  [RELIANCE.NS                              ▼]            │
│                                                          │
│  DATE RANGE                                              │
│  [2022-01-01]  →  [2024-12-31]                          │
│                                                          │
│  MODEL                                                   │
│  [XGBoost / LightGBM                       ▼]            │
│                                                          │
│  LOOKBACK WINDOW                                        │
│  [1W] [2W] [1M] [3M] [∞]                               │
│                                                          │
│  ENABLE SIGNALS  ────────────────────────── [toggle]    │
│                                                          │
│                                      [Cancel]  [Run ▶]  │
└──────────────────────────────────────────────────────────┘
```

---

## 6. Module-Specific Layout Patterns

### Module 1 — Data Pipeline & EDA
- 2-column grid: EDA charts left (`2fr`), data quality report right (`1fr`).
- Data quality report: structured list with `.badge-high/medium/low` per issue.
- ACF/PACF plots side-by-side at `1fr 1fr`.
- Missing data heatmap spans full width.

### Module 2 — Feature Engineering
- Correlation heatmap: full width, square aspect ratio.
- Feature importance: horizontal bars, sorted descending, `--action-primary` fill.
- PCA: 2-panel — 2D scatter + explained variance bar chart side-by-side.

### Module 3 — ML Signal Generation
- Model selector tabs at top: LR / XGBoost / LSTM / Isolation Forest.
- ROC curve + Confusion Matrix side-by-side.
- Feature importance panel: visible for tree-based models only (hide for LR and LSTM).
- Signal output overlaid on candlestick chart.

### Module 4 — Backtesting Engine
- Walk-forward timeline: horizontal with fold markers.
- Monte Carlo distribution: histogram with observed value as a vertical dashed line.
- Equity curve: strategy vs. benchmark, with drawdown sub-panel below (`1fr` + `0.3fr` rows).
- Trade log: full-width sortable table with CSV/PDF export button top-right.

### Module 5 — Forecasting Panel
- Primary chart: historical + forecast + CI shading, full width.
- Decomposition: 4 stacked sub-charts (original, trend, seasonality, residuals), each `80px` tall.
- Error metrics in `.metric-grid`, 4 columns.

### Module 6 — Dashboard Overview
- Global filter bar (ticker, date range, model) pinned at top of content area.
- KPI strip: 5–6 `.card-metric` items full width.
- Primary chart: candlestick + signal overlay, full width.
- Secondary row: equity curve + model performance scorecard `2fr 1fr`.

---

## 7. Motion & Interaction

Fast and functional. This is a research tool, not a marketing page.

```css
--transition-fast: 100ms ease;
--transition-base: 150ms ease;
--transition-slow: 250ms ease;
```

| Interaction | Transition |
|-------------|------------|
| Hover states | `--transition-fast` |
| Panel open/close | `--transition-base` |
| Chart draw-on | 400ms ease-out, left-to-right |
| Toast slide-in | 200ms ease-out from bottom-right |
| Page/tab change | Opacity fade, `--transition-base` |

**Rules:**
- No bounce, spring, or elastic easing — ever.
- No slide transitions on page changes, only opacity.
- Hover state changes: always `≤ 150ms`.

---

## 8. Spacing & Density

Medium density by default — dense enough for data-rich views, never cramped.

| Context | Padding |
|---------|---------|
| Page content area | `var(--space-6)` all sides |
| Card internal | `var(--space-5)` or `var(--space-6)` |
| Table rows | `var(--space-3)` top/bottom · `var(--space-4)` left/right |
| Form fields | `var(--space-2)` top/bottom · `var(--space-3)` left/right |
| Buttons | `var(--space-2)` top/bottom · `var(--space-4)` left/right |
| Sidebar items | `var(--space-3)` top/bottom · `var(--space-4)` left/right |
| Gap between cards | `var(--space-4)` |
| Gap between sections | `var(--space-8)` |

---

## 9. Do's and Don'ts

### Do ✅
- Use `var(--font-mono)` for all numeric data, tickers, hashes, and timestamps.
- Use `.label-md` (all-caps + tracking) for all column headers and metadata keys.
- Use tonal background shifts (`--surface-muted`) for hover states on rows and list items.
- Use contained color fills for severity badges — never ghost/outline-only for severity.
- Let chart aspect ratios be dictated by data type (candlestick = 16:6, scatter = 1:1).
- Keep borders at `1px` only, using `--border-subtle` or `--border-default`.
- Position primary actions (Run, Export, Create PR) top-right of each detail header.
- Provide dark mode using `[data-theme="dark"]` token overrides.
- Use `font-variant-numeric: tabular-nums` on all numeric table columns.

### Don't ❌
- No gradients on buttons, headers, or any surface. Flat `--action-primary` only.
- No glassmorphism — not present in the reference Codex UI.
- No rounded corners above `0.375rem (6px)`.
- No drop shadows beyond `--shadow-lg` (40px blur, <10% opacity, no spread).
- No zebra striping in tables.
- No colored top-border "accent bars" on cards.
- No amber/orange focus indicators — use `--action-primary` (black underline).
- No Inter, Roboto, or system-ui as primary font — use IBM Plex Sans.
- Never use `font-weight: 700`. `600` is the maximum weight used anywhere.
- No horizontal divider lines inside cards — use padding only.
- No border-radius on badges above `2px`.
- No placeholder icons or emoji in production components.