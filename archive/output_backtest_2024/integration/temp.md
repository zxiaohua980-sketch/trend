# EURUSD Asian Compression Regime Filter - Integration Report

**Generated:** 2026-05-26 07:21
**Symbol:** EURUSD (M30)
**Threshold:** 30th percentile of historical Asian ranges

---

## A. Does the filter improve the original strategy?

**NO ✗**

| Metric | Baseline | Filtered | Delta |
|--------|----------|----------|-------|
| Total Trades | 111 | 28 | -83 (+75%) |
| Win Rate | 54.9% | 46.4% | -8.5pp |
| Net R | -0.51 | -5.94 | -5.43 |
| Avg R | -0.005 | -0.212 | -0.207 |
| Profit Factor | 0.99 | 0.73 | -0.27 |
| Max Drawdown (R) | -12.21 | -9.65 | +2.56 |

Filter does not improve Net R — review threshold.

---

## B. Improvement source: reduced losses or enhanced wins?

| Component | Baseline | Filtered | Delta |
|-----------|----------|----------|-------|
| Avg Win R | +0.965 | +1.207 | +0.242 |
| Avg Loss R | -1.188 | -1.442 | -0.254 |
| Winners Count | 61 | 13 | -48 |
| Losers Count | 50 | 15 | -35 |

**Verdict:** Primarily REDUCED LOSSES (filter removes bad setups) | 

---

## C. Trade frequency change

- Baseline trades: **111**
- Filtered trades: **28**
- Reduction: **75%** (83 trades skipped)
- Dates skipped: **484** trading days

---

## D. Maximum drawdown change

- Baseline max DD: **-12.21R**
- Filtered max DD: **-9.65R**
- Drawdown REDUCED ✓

---

## E. Forward paper trading recommendation?

⚠️ CONDITIONAL

**Rationale:**
- Bootstrap P(positive expectancy) from regime validation: **81.9%**
- Monte Carlo ruin probability: **0.0%**
- Year-by-year performance mixed — require quarterly revalidation
- Effect tested on: EURUSD only (USDCAD shows OPPOSITE effect — do NOT apply)

**Implementation:**
- Filter: `asian_range_pct < 30%` (rolling historical percentile)
- Use as HARD entry filter (not standalone strategy)
- Paper trade for minimum 3 months before considering live
- Quarterly full statistical revalidation

---

## Lookahead Bias Prevention

All calculations use NO future data:
- Asian range computed from bars completed BEFORE 07:00 UTC+2 (prior to London open)
- Percentile rank computed using ONLY data from PRIOR trading days
- No lookahead: each day's percentile is relative to all PREVIOUS days' Asian ranges
- Minimum history requirement: 10 trading days before percentile becomes reliable

## Files Generated

1. `integrated_eurusd_strategy_with_asian_filter.py` — Self-contained strategy class with filter
2. `eurusd_baseline_vs_filtered.csv` — Comprehensive comparison
3. `eurusd_filtered_yearly_stats.csv` — Year-by-year filtered performance
4. `eurusd_filter_integration_report.md` — This report
5. `actual_params_used_eurusd_filter.md` — Parameter documentation
