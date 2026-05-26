# Asian Compression Regime Filter Research Plan

## Overview
Transitioning from independent breakout strategy development to regime filter research.

**Previous Finding:** Asian compression + London breakout strategy shows no stable independent alpha.
- Profits mainly from USDCAD long exposure
- Few extreme profitable trades
- Parameter dependency (curve fitting)
- Cost sensitive
- Out-of-sample collapse

**New Direction:** Can Asian compression serve as a **market state filter** to improve existing trend strategies?

---

## Research Framework

### Core Hypothesis
> When Asian volatility compresses, is London directional expansion more likely?

Rather than:
- Predicting direction
- Optimizing entry signals

We investigate:
- **Does compression improve runner extraction?**
- **Does it reduce false breakouts?**
- **Is the effect stable across symbols/time?**

---

## Implementation Components

### 1. Regime Filter Module (`regime_filter.py`)

10 Compression Metrics:
1. **asian_range_abs** - Absolute price range during Asian session
2. **asian_range / ADR** - Compression ratio to average daily range
3. **asian_range / ATR** - Compression ratio to average true range
4. **asian_range_pct** - Percentile ranking of compression
5. **rolling_median_ratio** - Ratio to rolling median
6. **overlap_ratio** - Session boundary overlap characteristics
7. **realized_vol_pct** - Realized volatility percentile
8. **inside_bar_density** - Proportion of range-inside bars
9. **wick_compression** - Wick-to-body ratio
10. **asian_efficiency** - Directional efficiency of Asian session

All parameters configurable via `RegimeParams` class.

---

### 2. Conditional Performance Analysis (`research_regime_filter.py`)

**Three-Way Comparison:**

| Scenario | Description |
|----------|-------------|
| **A. Baseline** | All trades (full period) |
| **B. Compressed Only** | Trades only on compression days (asian_range_pct < 30th) |
| **C. Excluding Compressed** | Trades on normal/expansion days |

**Key Metrics:**
- Win rate
- Profit factor
- Average R-multiple
- >3R move frequency
- >5R move frequency
- MAE/MFE distribution
- Drawdown characteristics
- Trailing stop expectancy

---

### 3. Robustness Testing (`regime_robustness_testing.py`)

To distinguish real effects from data mining:

1. **Bootstrap Resampling** (1000 iterations)
   - Resample trades with replacement
   - Check if regime effect persists
   - Build null distribution

2. **Monte Carlo Permutation Test** (1000 permutations)
   - Shuffle regime labels
   - Calculate p-value
   - Test: H0 = regime labels independent of performance

3. **Parameter Neighborhood Analysis**
   - Test thresholds: 20% to 40% (step 2%)
   - Check if optimal threshold is robust
   - Avoid curve fitting within threshold

4. **Cost Sensitivity**
   - Test with cost levels: 0, 1, 2, 5, 10 pips
   - Real trading includes fees/spread
   - Edge must survive realistic costs

5. **Yearly Stability**
   - Analyze 2020-2024 separately
   - Check if effect consistent year-to-year
   - Distinguish genuine regime vs period-specific luck

---

### 4. Analysis Outputs

#### CSV Reports
- `conditional_performance_by_regime.csv` - Main results summary
- `runner_analysis.csv` - Runner extraction by regime
- `yearly_regime_stability.csv` - Year-by-year breakdown
- `compression_percentile_analysis.csv` - Threshold sensitivity
- `parameter_robustness.csv` - Parameter neighborhood test
- `cost_sensitivity.csv` - Cost impact analysis

#### JSON Files
- `regime_research_results.json` - Complete analysis results
- `robustness_test_results.json` - Detailed robustness tests
- `research_summary.json` - Summary statistics

#### Markdown Reports
- `regime_filter_research.md` - Comprehensive research report
- `FINAL_CONCLUSIONS.md` - Executive summary with conclusions

---

## Research Questions to Answer

### A. Stability of Regime Value
**Question:** Does Asian compression have stable regime value?

**Tests:**
- Consistency across symbols (EURUSD, GBPUSD, XAUUSD, USDCAD, USDJPY)
- Consistency across time periods (yearly analysis)
- Statistical significance (Monte Carlo p-value < 0.05)
- Bootstrap confidence intervals

**Success Criteria:**
- ✓ Improvement >0.05 (5%) in win rate OR >0.5 in profit factor
- ✓ Improvement consistent (>70% of years positive)
- ✓ Monte Carlo p-value < 0.05 for ≥2 symbols
- ✓ Bootstrap 95% CI excludes zero

---

### B. Best Use Case: Entry Signal vs Regime Filter?
**Question:** Should we use compression as entry signal or regime filter?

**Diagnostic:**
- Compare improvement in runner extraction vs win rate
- **Runner improvement > WR improvement** → Use as regime filter
- **WR improvement > Runner improvement** → Use as entry signal

**Tests:**
- >3R frequency delta
- >5R frequency delta
- False breakout reduction
- MAE/MFE characteristics

---

### C. Strategy Type Compatibility
**Question:** Which strategy types benefit most?

**Candidates:**
1. **MA Runner Systems** - Should benefit from better runner extraction
2. **Trend Following** - Should benefit from larger directional moves
3. **Breakout + Trailing** - Should benefit from compression → expansion pattern
4. **Double Bottom Continuation** - Should benefit from compression signal
5. **Existing EURUSD/GBPUSD/XAUUSD systems** - Should benefit from regime filter

**Test Approach:**
- Overlay regime filter on existing strategy rules
- Don't change entry logic
- Only add regime-conditional checks
- Measure: Improvement in trailing stop expectancy

---

### D. Pair-Specific Edges
**Question:** Which pairs show strongest conditional edge?

**Ranking:**
Score = Sum of:
- +2 points: WR improvement > 5%
- +2 points: PF improvement > 0.5
- +3 points: >3R frequency improvement > 25%
- +2 points: Yearly consistency > 70%

**Expected Winners:**
- EURUSD (high volatility, trending)
- GBPUSD (similar characteristics)
- XAUUSD (safe haven, trending)
- USDJPY (Asia-sensitive)

**Expected Losers:**
- Exotics with low liquidity
- Mean-reverting pairs

---

### E. Data Mining Risk Assessment
**Question:** How to distinguish real effect from curve fitting?

**Critical Tests:**

1. **Monte Carlo Permutation**
   - If p < 0.05: Effect likely real
   - If p > 0.20: Effect likely noise

2. **Bootstrap Stability**
   - If >70% of replications positive: Robust
   - If 30-70%: Borderline
   - If <30%: Unreliable

3. **Parameter Robustness**
   - Test: 20%, 25%, 30%, 35%, 40% thresholds
   - If optimal always near 30%: Genuine signal
   - If optimal varies: Curve fitting

4. **Cost Sensitivity**
   - If edge survives 2-5 pips cost: Real
   - If edge disappears at 1-2 pips: Just noise

5. **Yearly Consistency**
   - If positive in 4/5 years: Real
   - If positive in 2/5 years: Period-specific

---

## Success Criteria

### Minimum Viable Result
- ✓ Regime filter shows positive effect in ≥2 symbols
- ✓ Improvement detectable but modest (2-5%)
- ✓ Effect survives bootstrapping
- ✓ Threshold robust to ±5% changes

### Strong Result
- ✓ Consistent >5% improvement across symbols
- ✓ Strong statistical significance (p < 0.01)
- ✓ Consistent across all years
- ✓ Works as regime filter (runner improvement)
- ✓ Robust to cost sensitivity (survives 2+ pips)

### Excellent Result
- ✓ >10% improvement in win rate OR >1.0 PF delta
- ✓ Strong runner extraction improvement (>25%)
- ✓ Significant at p < 0.001
- ✓ Perfect yearly consistency
- ✓ Clear mechanistic logic

---

## Failure Criteria

❌ If improvement <1%, consider negative (insufficient edge)
❌ If Monte Carlo p > 0.20, likely curve fitting
❌ If yearly inconsistency >50%, not reliable
❌ If effect disappears with <1 pip cost, not tradeable
❌ If bootstrap shows <40% positive replications, unstable

---

## Timeline

1. **Phase 1: Core Analysis** (10-15 min)
   - Calculate 10 regime metrics
   - Three-way trade comparison
   - Runner/tail analysis

2. **Phase 2: Robustness Testing** (10-20 min)
   - Bootstrap resampling
   - Monte Carlo permutation
   - Parameter neighborhood
   - Cost sensitivity

3. **Phase 3: Stability Analysis** (5-10 min)
   - Yearly breakdown
   - Walk-forward windows
   - Percentile sensitivity

4. **Phase 4: Reporting** (5-10 min)
   - Generate all CSV/JSON outputs
   - Create markdown reports
   - Draw final conclusions

**Total Estimated Time:** 30-55 minutes

---

## Expected Outcomes

### Best Case
✓ **Asian compression IS a reliable regime filter**
- Use with existing strategies
- Improve runner extraction by 15-25%
- Reduce false breakouts by 10-20%
- Consistent across symbols/time
- Practical edge after costs

**Recommendation:** Deploy as market state filter with runner-based exits

### Most Likely Case
~ **Asian compression shows MODEST regime effect**
- Improvement exists but inconsistent
- 2-5% win rate improvement
- Useful for signal confirmation
- Unreliable as primary filter

**Recommendation:** Use cautiously; don't over-optimize

### Pessimistic Case
✗ **No reliable regime effect**
- Effect is data mining / curve fitting
- Does not survive robustness tests
- Inconsistent across symbols/time
- No edge survives costs

**Recommendation:** Abandon this research direction

---

## Key Learnings

**If successful:**
- Market state filtering > market direction prediction
- Trailing stops > fixed profit targets for regime filter trades
- Runner extraction = key metric for regime effect validation
- Consistency > optimization in regime-based approaches

**If unsuccessful:**
- Be skeptical of regime-based claims
- Always validate with Monte Carlo before trading
- Cost sensitivity is killer for thin edges
- Out-of-sample > in-sample for strategy evaluation

---

## File Structure

```
london_breakout/
├── regime_filter.py                    # Core metrics & analysis
├── research_regime_filter.py           # Main research pipeline
├── regime_robustness_testing.py        # Robustness tests
├── execute_regime_research.py          # Full execution script
├── quick_regime_analysis.py            # Fast version
├── generate_conclusions.py             # Final conclusions
├── monitor_and_finalize.py             # Monitoring script
├── RESEARCH_PLAN.md                    # This file
│
└── output/
    ├── conditional_performance_by_regime.csv
    ├── runner_analysis.csv
    ├── yearly_regime_stability.csv
    ├── compression_percentile_analysis.csv
    ├── parameter_robustness.csv
    ├── cost_sensitivity.csv
    ├── regime_filter_research.md
    ├── FINAL_CONCLUSIONS.md
    ├── regime_research_results.json
    ├── robustness_test_results.json
    └── research_summary.json
```

---

## References

### Regime Filtering Literature
- Regime switching models (Hamilton)
- Market state detection (VIX regimes)
- Mean reversion vs trending states

### Related Research Topics
- Volatility clustering
- Session patterns in FX
- Breakout efficiency analysis
- Runner extraction strategies

---

**Status:** Research Framework Complete
**Next Steps:** Execute analysis pipeline, monitor for completion, generate conclusions
