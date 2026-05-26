# BB Exhaustion Reversal - Detailed Research Plan

## Phase 1: Exhaustion Signal Construction

### Objective
Define quantitative exhaustion signals based on core hypothesis.

### Signals to Test

#### 1.1 Multiple Timeframe Structures
- 20-bar breakout (recent high)
- 50-bar breakout (medium-term high)
- 100-bar breakout (long-term high)

#### 1.2 Bollinger Band Extremes
- close > Upper Bollinger Band (20, 2)
- high > Upper Bollinger Band
- Relative position: (close - lower) / (upper - lower)

#### 1.3 EMA200 Overextension
- distance from EMA200 = high - EMA200
- Normalized: distance / ATR(14)
- Levels: 0.5, 1.0, 1.5, 2.0, 3.0+

#### 1.4 Wick Analysis
- Upper wick size: (high - close)
- Wick %: (high - close) / range
- Body %: (close - open) / range
- Threat level: high wick + small body = high threat

#### 1.5 Volatility Metrics
- ATR percentile (based on 252-bar history)
- Extreme: ATR > 90th percentile
- Climax threshold: ATR > 95th percentile

#### 1.6 Sequential Breakout Detection
- Count consecutive closes above previous N-bar high
- Is this the 1st, 2nd, 3rd+ breakout in sequence?

#### 1.7 Session Dependency (for forex)
- Asian: 00:00-08:00 UTC
- London: 08:00-16:00 UTC  
- New York: 13:00-21:00 UTC
- Overlap: detect

### Output: `exhaustion_construction.md`
- Signal definitions with exact conditions
- Each signal as boolean flag
- Example: "Signal A: close > upper BB AND distance/ATR > 2.0 AND wick% > 40%"

---

## Phase 2: Forward Mean-Reversion Study

### Objective
Measure whether exhaustion signals precede statistical mean reversion.

### Analysis Structure
For each signal, calculate forward returns:

```
Bars Forward: +1, +3, +5, +10, +20
Metrics per bar:
  - close-to-close return
  - high of forward period
  - low of forward period
  - mean reversion magnitude
  - success rate (return < 0)
```

### Segmentation
- Long exhaustion (bullish breakout, test for short reversal)
- Short exhaustion (bearish breakdown, test for long reversal)
- By session
- By market structure (20/50/100-bar)

### Statistical Tests
- T-test: mean return vs 0
- Effect size: Cohen's d
- Median return vs mean (robustness)

### Output: `forward_mean_reversion.csv`
Columns:
```
signal_id,
timeframe,
bars_forward,
n_samples,
mean_return_bps,
median_return_bps,
std_dev,
t_stat,
p_value,
win_rate,
session,
long_short
```

---

## Phase 3: Exhaustion Quality Analysis

### Objective
Rank factors by their contribution to mean reversion.

### 3.1 EMA200 Overextension Impact

Test: Does greater overextension increase reversal probability?

```
distance/ATR buckets:
  0.5-1.0
  1.0-1.5
  1.5-2.0
  2.0-3.0
  3.0+

For each bucket:
  - win_rate_+5
  - mean_return_+5
  - sample_count
```

### 3.2 Wick Analysis Impact

Test: Do long wicks increase exhaustion probability?

```
upper_wick_% buckets:
  0-20%
  20-40%
  40-60%
  60%+

For each:
  - win_rate_+5
  - correlation with mean reversion
```

### 3.3 ATR Extreme Impact

Test: Does extreme volatility precede exhaustion?

```
atr_percentile buckets:
  50-70
  70-90
  90-95
  95+

Analyze: does 95%+ ATR = stronger reversals?
```

### 3.4 Sequential Breakout Impact

Test: Do consecutive breakouts weaken edge?

```
breakout_sequence: 1st, 2nd, 3rd+
  - Does 3rd breakout reverse stronger than 1st?
```

### 3.5 Session Dependency

Test: Which session produces best exhaustion reversals?

```
asian_exhaustion_rate
london_exhaustion_rate
ny_exhaustion_rate
overlap_exhaustion_rate
```

### Output: `exhaustion_factors_ranking.csv`
Columns:
```
factor,
factor_bucket,
win_rate_plus5,
avg_return_plus5_bps,
sample_count,
correlation_with_mr,
rank_score
```

---

## Phase 4: Reversal Confirmation Analysis

### Objective
Identify which post-breakout patterns best confirm exhaustion.

### 4.1 Failed Follow-Through
- Next bar fails to make new high (limit order would fail)
- Time cost: immediate detection
- Test: does this improve win_rate?

### 4.2 Close Back Inside BB
- Price closes back inside the 20,2 Bollinger Band
- Suggests rejection of extreme
- Test: improves selectivity?

### 4.3 Reversal Candle Patterns
- Pin bar: high wick, small body, opposite color
- Engulfing: next bar fully encompasses previous
- Outside bar: new high/low but larger range
- Test: pattern recognition + statistics

### 4.4 Momentum Loss
- RSI divergence (higher high in price, lower high in RSI)
- ATR contraction (ATR shrinks after extreme)
- Smaller follow-through candle (body size < previous)

### Output: `reversal_confirmation_study.csv`
Columns:
```
signal_id,
confirmation_pattern,
combined_with_signal,
win_rate,
avg_return_plus5_bps,
sample_count,
improvement_vs_signal_alone,
trade_quality_score
```

---

## Phase 5: Pseudo Strategy Validation

### Objective
Only test if Phase 2 proves forward mean reversion exists.

### Strategy Rules (Example)
```
Entry: signal conditions are met
Exit: 
  - +5 bars forward
  - or close back inside BB
  - or take X% profit
  
Position sizing: 1R per trade (fixed)
```

### Backtest Segments
- Full dataset combined
- By pair (EURUSD, GBPUSD, AUDUSD, etc.)
- By session (London best? Asian?)
- By market structure (50-bar breakouts only?)

### Evaluation Metrics
```
Total Trades: N
Win Rate: %
Net Profit: R
Avg Win: R
Avg Loss: R
Profit Factor: gross_win / gross_loss
Expectancy: (win_rate * avg_win) - ((1-win_rate) * avg_loss)
Max DD: R
Max DD trades: N
Consecutive Losses: max N

Long Exhaustion: separate stats
Short Exhaustion: separate stats
By Session: breakdown
```

### Output: `exhaustion_pseudo_strategy.csv` + detailed report

---

## Phase 6: Conclusions & Final Analysis

### 8 Critical Questions

1. **Does BB exhaustion reversal exist statistically?**
   - Is forward MR p-value < 0.05?

2. **Which signal combination is most reliable?**
   - Single factor or multi-factor?
   - Top 3 combinations by expectancy

3. **What is reversal expectancy per trade?**
   - bps? R?
   - vs. slippage/commissions?

4. **Is overextension monotonic?**
   - Does more overextension = stronger reversal?
   - Or diminishing returns?

5. **What conditions maximize exhaustion reversal?**
   - Session? Market structure? Volatility?
   - Best subset of pairs?

6. **Is this viable as standalone strategy?**
   - Enough trades? Enough expectancy?
   - Drawdown acceptable?

7. **Or better as decision support?**
   - Reverse exit from continuation trades?
   - Risk signal in position management?
   - Filter for other strategies?

8. **Proceed to next research phase?**
   - Multi-timeframe exhaustion?
   - Exhaustion + trend confluence?
   - Volume/spread analysis?

### Output: `exhaustion_conclusion.md`

---

## Data Sources & Sample Size

### Available Data
- `C:\Users\86640\mt5_data\` - MT5 CSV export
- Multiple pairs at 5m, M30, H1, H4
- Estimated: 50K+ bars per pair
- Sufficient for phase 2 validation

### Sample Minimum
- Per signal: target 100+ occurrences for p-value credibility
- Per combination: target 30+ minimum
- By session: target 20+ per session

---

## Implementation Order

1. **Data loading & preparation** (Python)
   - Load MT5 CSV
   - Calculate indicators: BB, EMA200, ATR, RSI
   - Identify session (if forex)

2. **Signal identification script** 
   - Scan all bars for signal conditions
   - Output: timestamp, signal_id, bar_context

3. **Forward return calculator**
   - From each signal, measure +1/+3/+5/+10/+20 returns
   - Output: forward_mean_reversion.csv

4. **Factor analysis script**
   - Slice by each factor
   - Calculate statistics per bucket
   - Output: factor_ranking.csv

5. **Confirmation pattern detector**
   - After signal, look for confirmation
   - Output: confirmation_study.csv

6. **Strategy backtest** (if Phase 2 validates)
   - Apply entry/exit rules
   - Calculate equity curve
   - Output: strategy results

7. **Summary report generation**
   - Consolidate findings
   - Answer 8 questions
   - Output: conclusion.md

---

## Risk Mitigations

- ⚠️ Avoid look-ahead bias: use only bar N data to predict bar N+1
- ⚠️ Avoid overfitting: phase-in new signals only if statistically significant
- ⚠️ Avoid selection bias: test ALL valid signal combinations, not cherry-picked
- ⚠️ Account for slippage: subtract 2-5 bps per trade expectancy
- ⚠️ Check correlation across pairs: is edge universal or pair-specific?

---

## Success Criteria

Phase 2 validates if:
- ✓ Forward mean reversion p-value < 0.05
- ✓ Effect size (Cohen's d) > 0.2 (small but meaningful)
- ✓ Win rate > 50%
- ✓ At least 100 signal occurrences

If Phase 2 fails, conclude: "No statistical exhaustion reversal detected" → research stops or pivots.

If Phase 2 passes: proceed to Phase 3-5.
