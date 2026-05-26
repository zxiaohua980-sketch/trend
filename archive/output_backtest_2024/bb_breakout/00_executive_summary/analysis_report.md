# London Asian Range Compression Breakout - Comprehensive Analysis Report

## Executive Summary

- **Total Parameter Combinations Tested**: 108
- **Profitable Combinations**: 22 (20.4%)
- **Best Net R**: 10.77R
- **Average Net R**: -6.68R
- **Average Win Rate**: 53.76%
- **Average Expectancy**: -0.04R per trade

## Best Configuration

**Symbol**: USDCAD
**Range Filter**: ≤ 30 pips
**London Window End**: 10:00 UTC+2
**Target Profit**: 3.0R
**Stop Loss**: Asian range opposite side
**Performance**: 10.77R | 60.80% win rate

## Parameter Sensitivity

### Range Absolute Filter
- **30 pips**: Avg R = -9.98, Count = 36
- **40 pips**: Avg R = -5.80, Count = 36
- **50 pips**: Avg R = -4.27, Count = 36

### London Window End Hour
- **Hour 8**: Avg R = -2.25, Count = 36
- **Hour 9**: Avg R = -5.71, Count = 36
- **Hour 10**: Avg R = -12.10, Count = 36

### Target Profit (in R multiples)
- **1.5R**: Avg R = -6.69, Count = 36
- **2.0R**: Avg R = -6.74, Count = 36
- **3.0R**: Avg R = -6.62, Count = 36

## Performance by Symbol

### AUDUSD
- **Best Net R**: 0.55R
- **Best Parameters**: 40pips, Hour 8, 1.5R TP
- **Average Net R**: -4.97R
- **Profitable Rate**: 7.4%

### EURUSD
- **Best Net R**: 8.48R
- **Best Parameters**: 40pips, Hour 8, 2.0R TP
- **Average Net R**: -15.81R
- **Profitable Rate**: 22.2%

### GBPUSD
- **Best Net R**: -0.28R
- **Best Parameters**: 50pips, Hour 9, 3.0R TP
- **Average Net R**: -6.68R
- **Profitable Rate**: 0.0%

### USDCAD
- **Best Net R**: 10.77R
- **Best Parameters**: 30pips, Hour 10, 3.0R TP
- **Average Net R**: 0.72R
- **Profitable Rate**: 51.8%

## Robustness Analysis

- **Profitable Combinations**: 22 out of 108 (20.4%)
- **Mean Profitability**: -6.68R per combination

## Recommendations

1. Test this configuration on out-of-sample data (newer data not used in optimization)
2. Verify that the edge persists across different time periods
3. Consider reducing leverage to match risk management profile
4. Monitor false breakout rate - currently high (>40%)
5. Test combination with other confirmation filters (volume, momentum)

## ⚠️ Warnings

- False breakout rate is high (41.6%) - consider adding confirmation filters
