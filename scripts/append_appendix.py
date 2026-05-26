report_path = r'C:\Users\86640\london_breakout\output\integration\eurusd_filter_integration_report.md'

appendix = '''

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
'''

with open(report_path, 'a', encoding='utf-8') as f:
    f.write(appendix)

print(f'Appended to {report_path}')
print(f'File size: {len(open(report_path).read())} bytes')
