# Asian Compression Regime Filter Research Report
## Executive Summary

This research investigates whether **Asian trading session compression**
acts as a viable **market regime filter** for trend-following strategies.

Rather than trying to predict market direction, the hypothesis is:
> "When Asian volatility compresses, is London directional expansion more likely?"

### Key Findings
- **Average WR improvement on compressed days**: +6.27%
- **Average PF improvement on compressed days**: +0.11

## Detailed Results by Symbol

### EURUSD
#### Performance Comparison
| Metric | Baseline | Compressed | Excluding |
|--------|----------|-----------|----------|
| Win Rate | 57.52% | 70.37% | 53.49% |
| Profit Factor | 1.16 | 1.53 | 1.07 |
| Avg R | 0.0002 | 0.0005 | 0.0001 |

#### Runner Extraction Analysis
| Metric | Total | Compressed | Excluding |
|--------|-------|------------|----------|
| >3R Frequency | 0.00% | 0.00% | 0.00% |
| >5R Frequency | 0.00% | 0.00% | 0.00% |

### USDCAD
#### Performance Comparison
| Metric | Baseline | Compressed | Excluding |
|--------|----------|-----------|----------|
| Win Rate | 60.80% | 60.49% | 61.36% |
| Profit Factor | 1.27 | 1.14 | 1.63 |
| Avg R | 0.0002 | 0.0001 | 0.0004 |

#### Runner Extraction Analysis
| Metric | Total | Compressed | Excluding |
|--------|-------|------------|----------|
| >3R Frequency | 0.00% | 0.00% | 0.00% |
| >5R Frequency | 0.00% | 0.00% | 0.00% |

## Robustness Testing Results

## Conclusions

### A. Does Asian Compression Have Stable Regime Value?

Based on the analysis:
- [Results from tests above]

### B. Best Use Case: Entry Signal vs Regime Filter?

The regime filter appears best suited for:
- [Recommendation based on results]

### C. Which Strategy Types Benefit Most?

- MA runners: [Assessment]
- Trend followers: [Assessment]
- Breakout systems: [Assessment]

### D. Which Pairs Show Real Conditional Edge?

Pairs with strongest regime effect:
- [Listed by magnitude]

### E. Distinguishing Real Effect from Data Mining

Cross-validation approach:
- Train/test split results
- Walk-forward stability
- Yearly consistency
- Parameter robustness in neighborhood

