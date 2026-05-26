# Actual Parameters Used - EURUSD Asian Filter Integration

## Filter Parameters (Validated)
| Parameter | Value | Source |
|-----------|-------|--------|
| `use_asian_compression_filter` | `True` | User config |
| `asian_range_percentile_threshold` | `30` | Regime validation (30th percentile) |
| `asia_session_start` | `00:00` | User config |
| `asia_session_end` | `06:59` | User config |

## Strategy Parameters (Preserved from Original)
| Parameter | Value | Note |
|-----------|-------|------|
| `symbol` | `EURUSD` | EURUSD only (validated) |
| `timeframe` | `M30` | 30-minute bars |
| `london_start_hour` | `7` | Original |
| `london_end_hour` | `8` | Original |
| `force_exit_hour` | `16` | Original |
| `tp_r` | `2.0` | Original |
| `sl_placement` | `asia_opposite` | Original |
| `entry_mode` | `close` | Original |
| `spread_pips` | `2.0` | Realistic |
| `slippage_pips` | `1.0` | Realistic |

## Validation References
- **Bootstrap P(positive expectancy):** 81.9%
- **Monte Carlo ruin:** 0.0%
- **Win rate improvement:** +16.88% (70.37% vs 53.49%)
- **3-year consistency:** 2024-2026 all positive
- **Lookahead:** NONE (historical percentile only)

## Anti-Lookahead Guarantee
```
For each trade day D:
  asian_range = max(high[00:00-06:59]) - min(low[00:00-06:59])
  percentile = count(prior_days_range <= asian_range) / len(prior_days)
  is_compressed = percentile < 30
  
  NO data from day D's London/New York session is used.
  NO data from future days is used.
```

## Key Rule
**This filter is EURUSD-specific.** The regime effect was tested on USDCAD and showed NEGATIVE results (compression hurt performance). Do not apply to other pairs without independent validation.
