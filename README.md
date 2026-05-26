# BB Exhaustion Reversal Research

A systematic research project investigating conditions where Bollinger Band breakouts transition from continuation to exhaustion (mean-reversion).

## Project Status

**Current Phase**: Market Condition & Regime Research

**What We've Proven Exhaustion**: Long-period breakouts (50K/100K bars), large upper wicks, sequential breakouts, extreme price extension from EMA200, and large ATR all precede mean reversion rather than continuation.

**What We've Ruled Out**:
- BB + breakout continuation has no stable edge
- Simple "touch upper band = short" signals lack statistical significance
- Naive breakout strategies without regime filtering perform poorly

## Research Architecture

### Key Components

#### 1. **Regime Engine** (`shared_modules/regime_engine/`)
- Market condition classification (trending, mean-reverting, choppy, etc.)
- Regime filters for conditional signal validation
- Robustness testing across different market regimes
- Core modules: `regime_filter.py`, `validate_regime_hypothesis.py`, `research_regime_filter.py`

#### 2. **Research Framework**
- **Phase 1-2**: Exhaustion signal construction & forward mean-reversion validation
- **Phase 3**: Exhaustion quality analysis (factor ranking)
- **Phase 4**: Reversal confirmation pattern identification
- **Phase 5**: Pseudo-strategy backtesting (validation only)

#### 3. **Data Sources**
- MT5 real tick data: `C:\Users\86640\mt5_data\`
- Local CSV results in `research_output/`
- **NOTE**: Raw MT5 data files (*.fxt, *.hst) are NOT committed to Git

## Directory Structure

```
london_breakout/
├── shared_modules/
│   └── regime_engine/          # Market regime classification & filtering
├── docs/                        # Research reports, findings, prompts
├── research_output/            # CSV results & analysis data
├── scripts/                    # Analysis and research executables
├── strategies/                 # Strategy implementations (future)
├── configs/                    # Configuration files (future)
├── archive/                    # Deprecated research & backtest outputs
└── README.md                   # This file
```

## Key Deliverables

- `exhaustion_construction.md` - Signal definitions
- `forward_mean_reversion.csv` - +1/+3/+5/+10/+20 bar returns
- `exhaustion_factors_ranking.csv` - Factor importance analysis
- `reversal_confirmation_study.csv` - Confirmation pattern effectiveness
- `exhaustion_pseudo_strategy.csv` - Strategy backtest results
- `exhaustion_conclusion.md` - Research conclusions

## Important Notes

### Data & Git Policy
- **MT5 raw data is excluded from Git** (`.gitignore` covers `data/raw/`, `*.fxt`, `*.hst`)
- CSV summaries in `research_output/` are committed
- Large raw files (`*_raw.csv`) are gitignored to keep repo lean

### Research Philosophy
- **Forward-looking analysis only** — no hindsight bias
- **Statistical validation first, strategy second** — prove mean-reversion before building signals
- **Regime-aware testing** — condition validity across market structures
- **Factor combination testing** — identify which conditions together yield significance

## Current Focus

**Market Condition / Regime Research**: Understanding which market regimes suppress or enhance mean-reversion patterns after exhaustion signals.

---

*Last Updated: 2026-05-26*
