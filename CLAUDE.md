# BB Exhaustion Reversal Research

## Project Context

**Research Goal**: Identify conditions where BB breakouts transition from continuation to exhaustion (mean-reversion).

**Previous Findings** (breakout series):
- BB + breakout continuation has no stable edge
- Long-period breakouts (50K/100K) resemble exhaustion, not continuation
- Price overextension from EMA200 degrades continuation expectancy
- Large upper wicks, sequential breakouts, extreme ATR precede mean reversion
- Slippage erodes weak continuation edges

## Current Focus

**BB Exhaustion Reversal** - Phase 1-5 Research Framework

### Core Hypothesis
When price:
1. Breaks Bollinger Band upper rail
2. Exceeds long-period structure highs (50K/100K)
3. Extends far from EMA200
4. Forms long upper wicks / large range / extreme ATR
5. Follows late-session or sequential breakouts

Then: The breakout is more likely **exhaustion**, not continuation.

### Critical Requirements
- ⚠️ NOT "touch upper band = short"
- Must research which **condition combinations** yield statistical significance
- Use real MT5 data from `C:\Users\86640\mt5_data\`
- Output includes forward mean-reversion analysis, factor ranking, and expectancy metrics

### Research Phases
1. **Exhaustion Signal Construction** - Define candidate signals
2. **Forward Mean-Reversion Study** - Verify statistical reversion
3. **Exhaustion Quality Analysis** - Rank which factors matter most
4. **Reversal Confirmation** - Identify reliable confirmation patterns
5. **Pseudo Strategy Validation** - Only after forward MR is proven

### Key Deliverables
- `exhaustion_construction.md` - Signal definitions
- `forward_mean_reversion.csv` - +1/+3/+5/+10/+20 bar returns
- `exhaustion_factors_ranking.csv` - Factor importance analysis
- `reversal_confirmation_study.csv` - Confirmation pattern effectiveness
- `exhaustion_pseudo_strategy.csv` - Strategy backtest results
- `exhaustion_conclusion.md` - Answers to 8 final questions

### Evaluation Metrics
- Trades, win rate, net R, avg R, profit factor
- Expectancy per trade
- Max drawdown R
- Split by long/short exhaustion
- Session breakdown (Asian/London/NY)

## Research Philosophy
- Rigorous statistical validation first, strategy second
- No "right-hand bias" or anchoring on previous findings
- Forward-looking analysis only
- Clear exclusion of noise via factor combination testing
