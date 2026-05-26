# USDCAD London Asian Range Breakout - Round 2 Robustness Audit

## Best Configuration Found
- **Range Filter**: 30 pips
- **London Window End**: 10:00 UTC+2
- **Target Profit**: 3.0R
- **Total Trades**: 125
- **Net R**: 10.77R
- **Win Rate**: 60.80%
- **Average R per Trade**: 0.086R

## 1. EDGE CONCENTRATION ANALYSIS

### Profit Distribution
- **Total R**: 10.77R
- **Top 1 Trade**: 2.77R (25.7% of total)
- **Top 3 Trades**: 7.92R (73.6% of total)
- **Top 5 Trades**: 11.41R (106.0% of total)

### Robustness Without Largest Trades
- **Without best 1 trade**: 8.00R
- **Without best 3 trades**: 2.84R
- **Without best 5 trades**: -0.64R

### Distribution Stats
- **Median R**: 0.234R
- **Std Dev**: 1.037R
- **10th percentile**: -1.324R
- **25th percentile**: -0.568R
- **50th percentile**: 0.234R
- **75th percentile**: 1.000R
- **90th percentile**: 1.000R

### Top 5 Winning Trades
- Trade 14: LONG 2.77R on 2025-03-20
- Trade 57: LONG 2.66R on 2025-09-02
- Trade 77: LONG 2.50R on 2025-10-31
- Trade 105: LONG 1.82R on 2026-03-13
- Trade 1: LONG 1.67R on 2025-01-02


### Worst 5 Losing Trades
- Trade 94: SHORT -2.99R on 2026-02-09
- Trade 115: SHORT -1.99R on 2026-04-27
- Trade 112: SHORT -1.82R on 2026-04-14
- Trade 31: SHORT -1.74R on 2025-06-05
- Trade 113: SHORT -1.72R on 2026-04-17


## 2. ANNUAL & MONTHLY BREAKDOWN

### Yearly Performance
- **2025**: 90 trades | 14.32R | 0.159R avg | 60.0% win rate
- **2026**: 35 trades | -3.55R | -0.101R avg | 62.9% win rate


### Monthly Count
Total months in backtest: 17

Monthly range: -4.91R to 8.72R

Unprofitable months: 7 out of 17

## 3. LONG VS SHORT DECOMPOSITION

### Long Trades
- **Total**: 81 trades
- **Net R**: 58.30R
- **Win Rate**: 93.83%
- **Average R**: 0.720R
- **Median R**: 0.772R

### Short Trades
- **Total**: 44 trades
- **Net R**: -47.54R
- **Win Rate**: 0.00%
- **Average R**: -1.080R
- **Median R**: -1.257R

## 4. WEEKDAY ANALYSIS

- **Mon**: 14 trades | -2.29R | 42.9%
- **Tue**: 24 trades | 8.59R | 75.0%
- **Wed**: 31 trades | -1.67R | 58.1%
- **Thu**: 26 trades | -3.97R | 50.0%
- **Fri**: 30 trades | 10.11R | 70.0%


## 5. BREAKOUT HOUR ANALYSIS

- **Hour 7:00**: 44 trades | -3.53R | 52.3%
- **Hour 8:00**: 32 trades | 7.28R | 71.9%
- **Hour 9:00**: 49 trades | 7.01R | 61.2%


## 6. TIME-SLICE STABILITY TEST

Testing if edge is consistent across different time periods:

- **first_50%**: 60 trades | 10.59R | 60.0%
- **second_50%**: 65 trades | 0.77R | 61.5%
- **train_70%**: 88 trades | 14.21R | 60.2%
- **test_30%**: 38 trades | -6.44R | 60.5%


## 7. PARAMETER NEIGHBORHOOD ANALYSIS

Testing 100 parameter combinations in neighborhood:

### Best Combo Ranking
- Best combination ranks **#4** out of 100


### Top 10 Parameter Combinations
1. Range 30pips | London 10h | TP 3.25R → 11.27R 
2. Range 30pips | London 10h | TP 3.50R → 10.78R 
3. Range 30pips | London 10h | TP 3.00R → 10.77R ← BEST
4. Range 30pips | London 10h | TP 2.75R → 10.27R 
5. Range 30pips | London 10h | TP 2.50R → 9.70R 
6. Range 35pips | London 10h | TP 3.25R → 9.02R 
7. Range 30pips | London 11h | TP 3.25R → 8.86R 
8. Range 35pips | London 10h | TP 3.50R → 8.53R 
9. Range 35pips | London 10h | TP 3.00R → 8.52R 
10. Range 30pips | London 11h | TP 3.50R → 8.37R 


## 8. COST SENSITIVITY ANALYSIS

Testing resilience to increased execution costs:

- **Current (3pips)**: 10.77R (change: +0.00R, +0.0%)
- **Cost +0.2pips (3.2)**: 9.48R (change: -1.28R, -11.9%)
- **Cost +0.5pips (3.5)**: 7.56R (change: -3.21R, -29.8%)
- **Cost +1.0pips (4.0)**: 4.30R (change: -6.47R, -60.1%)


## 9. FALSE BREAKOUT ANALYSIS

Re-entry to Asian range within N bars after entry:

- **1_bars**: 0 false breakouts (0.0%)
- **2_bars**: 0 false breakouts (0.0%)
- **3_bars**: 0 false breakouts (0.0%)
- **4_bars**: 2 false breakouts (1.6%)


## 10. FUTURE FUNCTION CHECK

Verification that no future data is used:

✓ **PASSED** - No obvious future functions detected



## AUDIT CONCLUSIONS

### A. Edge Concentration
⚠️ **MODERATE RISK**: Top 5 trades contribute 106.0% of profits.

### B. Parameter Island Detection
✓ **GOOD**: Best combo is a local peak (rank #4), not an isolated island.

### C. Cost Resilience
✗ **FRAGILE**: 60.1% degradation with 1.0pip cost increase.

### D. Development Recommendation
✓✓ **CONDITIONAL**: Edge has potential but needs address fragile areas.


---
**Audit Date**: 2026-05-26 05:52:55
**Symbol**: USDCAD
