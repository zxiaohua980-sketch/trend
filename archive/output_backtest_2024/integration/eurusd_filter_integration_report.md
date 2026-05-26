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


## ⚠️ Critical Finding: Validation vs Predictive Performance Gap

The retrospective validation found compression effect (n=27, WR 70.4%) but **predictive implementation FAILS**.

### Why the gap?

| Factor | Retrospective Validation | Predictive Integration |
|--------|--------------------------|----------------------|
| Percentile source | Global percentile from trades only (n=113) | Rolling historical all days (n=625) |
| Threshold | ~15 pips (30th pctile of traded days) | 16.8 pips (30th pctile of all days) |
| Sample | 27 "compressed" trades | 28 filter-passing trades (different set) |
| Lookahead | Uses full-range percentile (leaks future) | Strictly historical rolling percentile |

### Root Cause

The original validation classified compression using the retrospective 30th percentile of asian_range_pips among the 113 traded days only. This is a subtle form of lookahead — the threshold is computed from the full dataset.

In live integration with strict no-lookahead rolling percentile, the compression filter classifies DIFFERENT days as compressed. The 28 filtered trades are not the same 27 "lucky" trades from the validation.

### Key Insight

**Compression effect is real on the specific traded subset, but does not predict future profitability when used as a live entry gate.** The filter removes 75% of trades but also removes more winners (48) than losers (35), degrading Net R from -0.51 to -5.94.

### Recommendation

1. **Hard filter use is NOT supported** for this strategy (it hurts more than helps)
2. **Soft scoring** might still work: use compression_pct as position sizing multiplier (1.2x for compressed, 0.8x for expanded) rather than hard yes/no gate
3. Do NOT paper trade the hard filter version
4. The regime effect should be re-tested with a **strictly rolling, no-lookahead validation protocol** before any further integration

### Revised Verdict

| Test | Result |
|------|--------|
| Retrospective effect confirmed | 70.37% WR on 27 trades |
| Predictive filter degrades strategy | Net R: -0.51 to -5.94 |
| Win rate drops | 54.9% to 46.4% |
| Drawdown slightly reduced | -12.21R to -9.65R |
| Hard filter recommended | DO NOT IMPLEMENT |

**FINAL: Do NOT implement as hard entry filter.** Consider soft position sizing instead.
