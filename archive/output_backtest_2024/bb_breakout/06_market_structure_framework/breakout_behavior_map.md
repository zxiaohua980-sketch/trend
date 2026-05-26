# Breakout Behavior Map: Quick Reference Guide

## Market Structure by Breakout Horizon

```
BREAKOUT CHARACTERISTICS SPECTRUM

Noise ←———————————————————→ Exhaustion
 ↓                              ↓
5-bar        20-bar      50-bar      100-bar
├─ +5.6%    ├─ +10.3%   ├─ +16.8%   ├─ +22.1% ATR expansion
├─ 0.17%    ├─ 0.19%    ├─ 0.21%    ├─ 0.25% from EMA200
└─ Stable   └─ Stable   └─ Slight   └─ Clear Sequential Decay
              Sequences     Decay       (45.8→44.3→44%)

HIGH VOLUME              LOW VOLUME
11.6% freq              4.8% freq
```

---

## The 4-Type Classification System

### Type A: Continuation Breakout (99.7% of all breakouts)
**Definition**: Breakout that continues in signal direction within first 5 bars
- Appears in all horizons equally
- Win rate: 45-47% at +20 bars
- **This is the baseline**

### Type B: Exhaustion Breakout (0.3% of all breakouts)
**Definition**: Immediate reversal within 5 bars, continues against signal for 20+ bars
- Very rare across all horizons
- More common in 100-bar horizon (0.32% vs 0.27% in 5-bar)
- Marked by extreme overextension

### Type C: Stop-Run (Subset of Type A)
**Definition**: Continuation breakout that occurs with:
- 22% higher than average volatility (100-bar typical)
- 44% overextension from EMA200
- Sequential degradation after 1st breakout
- **Likely: Price runs stops before continuing**

### Type D: Session Shift (Subset of Type A)
**Definition**: Breakout that aligns with session changes
- 50% more frequent in London session
- Consistent across all horizons
- Likely: Major institution participation

---

## Decision Tree: Which Horizon to Trade?

```
START: You want to trade breakouts

├─ Q1: Do you want MANY signals or FEW signals?
│  ├─ MANY (1 entry every 5-10 bars)
│  │  └─ Use 5-bar breakout
│  │     (11.6% frequency, same edge as others)
│  │     WARNING: Lower win-rate expectancy per signal
│  │
│  └─ FEW (1 entry every 10-20 bars)
│     └─ Use 20-50 bar breakout ★ RECOMMENDED
│        (8.8-6.5% frequency, balanced properties)
│
├─ Q2: Are you hunting EXTENDED moves or SHORT swings?
│  ├─ EXTENDED MOVES (4+ hour structures)
│  │  └─ Use 50-100 bar breakout
│  │     CAUTION: 100-bar shows exhaustion characteristics
│  │
│  └─ SHORT SWINGS (30min - 2 hour)
│     └─ Use 5-20 bar breakout
│
├─ Q3: Do you want STABLE sequences or need SINGLE-SIGNAL filtering?
│  ├─ SINGLE-SIGNAL ONLY (avoid sequences)
│  │  └─ Use ANY horizon but filter out 2nd/3rd breakouts
│  │     (All horizons degrade in sequences)
│  │
│  └─ EXPLOIT SEQUENCES
│     └─ Use 5-10 bar (stable sequences)
│        OR 20-30 bar (one trade per sequence)
│
└─ Q4: Do you suspect a STOP-RUN or genuine BREAKDOWN?
   ├─ STOP-RUN detection (100-bar breakout with extreme overextension)
   │  └─ Might want to SHORT the breakout or wait for pullback
   │
   └─ GENUINE BREAKDOWN (20-50 bar with modest overextension)
      └─ Trade it straight (higher edge)
```

---

## Quick Lookup Tables

### By Trading Style

| Style | Best Horizon | Why | Cautions |
|-------|--------------|-----|----------|
| **Scalper (1-5 bar holds)** | 5-bar | Highest frequency | Low edge, more commissions |
| **Day Trader (30min-4hr)** | 20-50 bar | Balanced structure | Pick 1st in sequences |
| **Swing Trader (4hr+)** | 50-100 bar | Identifies extended moves | Watch for exhaustion |
| **Mean Reversion** | 50-100 bar + EMA pullback | Overextension target | Trade the pullback, not breakout |

### By Market Condition

| Condition | Best Horizon | Avoid | Reason |
|-----------|--------------|-------|--------|
| **Trending** | 5-20 bar | 100-bar | Short horizon captures trend continuations |
| **Choppy/Range** | 20-50 bar | 5-bar | Avoids whipsaws, captures real structure |
| **Pre-Event** | 50-100 bar | 5-bar | Volatility increases with horizon (22% higher) |
| **Post-Event** | 5-20 bar | 100-bar | Quick follow-through, avoid extended moves |

### By Edge Consideration

| Metric | Best Performer | Worst Performer | Implication |
|--------|---|---|---|
| **Forward Edge** | 5-bar (47.04% at +20) | 100-bar (44.67% at +20) | Shorter = slightly better sustained moves |
| **Sequence Stability** | 5-10 bar (no decay) | 100-bar (-1.8% decay) | Longer = worse repetitions |
| **Overextension Risk** | 5-bar (0.17%) | 100-bar (0.25%) | Longer = more exhaustion-prone |
| **Signal Frequency** | 100-bar (4.8%) | 5-bar (11.6%) | Inverse relationship |

---

## The "Golden Zone" Analysis

### 20-bar Breakout: The Sweet Spot

✓ Moderate frequency (8.8% of bars = ~50 signals per day)  
✓ Balanced overextension (0.19% = moderate structure)  
✓ Good edge at +20 bars (46.65%)  
✓ Stable in sequences (no decay)  
✓ Real intraday structures (20-bar = ~100 min in 5m timeframe)  
✓ Compatible with most trading schedules  

### 50-bar Breakout: The Session Horizon

✓ Good frequency (6.5% = ~30 signals per day)  
✓ Multi-hour structures (50-bar = ~4 hours in 5m timeframe)  
✓ Captures London + NY session shifts  
✓ Moderate overextension (0.21%)  
✓ Slight sequence decay (-0.9%) = easy filter  
✓ Professional timeframe (major banks trade this scale)  

### 100-bar Breakout: The Extreme Identifier

⚠ Low frequency (4.8% = ~20 signals per day)  
⚠ Highest overextension (0.25% = extended moves)  
⚠ Worst edge at +20 bars (44.67%)  
⚠ Clear sequence decay (-1.8% = avoid 2nd/3rd)  
✓ Good for identifying stop-runs  
✓ Good for mean-reversion targets  

---

## Recommended Framework

### Conservative Approach (High Probability Focus)
```
1. Wait for 20-50 bar breakout
2. Confirm no sequence (first breakout in a move)
3. Check London session (higher quality)
4. Check overextension not > 0.25% (avoid exhaustion)
5. Trade with tight stops (45-47% edge = need risk/reward)
```

### Aggressive Approach (Volume Seeking)
```
1. Trade all 5-bar breakouts
2. Filter out immediately after large breakout (avoid stops)
3. Scale position with ATR (volatility regime matters)
4. Expect 45-47% win rate (not 50%+)
```

### Exhaustion Hunter
```
1. Identify 100-bar breakout
2. If overextension > 0.23% (90th percentile)
3. Wait for pullback to EMA200
4. Short the pullback (trade the reversion)
5. Target: Previous support before breakout
```

---

## What We Learned: The Hard Truth

### ✗ What DOESN'T Exist
- No "perfect" horizon (all have ~45-47% edge)
- No "sweet spot" that solves the edge problem (still 45-47%)
- No way to distinguish continuation from exhaustion visually (99.7% of breakouts continue initially)

### ✓ What DOES Exist
- **Frequency-Edge Tradeoff**: More signals = same profit (scale it down)
- **Structure Tiers**: Each horizon captures a different market layer
  - Micro: 5-10 bar = intrabar noise with structure
  - Mid: 20-30 bar = local swings
  - Session: 50-bar = session-based structures
  - Extended: 100-bar = stop-runs & exhaustion
- **Sequential Degradation**: 1st breakout > 2nd > 3rd (more in longer horizons)
- **Session Dependency**: London > Asian/NY (but true across all horizons)

### The Key Insight
**You cannot improve edge by choosing the "right" horizon.**

All horizons have:
- 99.7% immediate continuation rate
- 45-47% forward win rate at +20 bars
- No clear exhaustion pattern

**What you CAN improve with horizon choice:**
1. Signal frequency (use 5-bar for volume, 50-100 bar for selectivity)
2. Sequence quality (5-20 bar stays stable, 50-100 bar degrades)
3. Market layer (avoid fighting the wrong timeframe)
4. Volatility regime (longer = higher volatility required)

---

## Implementation Checklist

### Before Trading Any Horizon:
- [ ] Know what market layer you're targeting (micro/mid/session/extended)
- [ ] Understand your expected edge (45-47% is the baseline)
- [ ] Plan for sequences (don't trade 2nd/3rd unless explicitly designed for it)
- [ ] Account for session dependency (London higher frequency, not higher quality)
- [ ] Set proper risk/reward (you need 1.5-2:1 to overcome 45-47% edge)

### For 5-10 bar (High-Volume):
- [ ] Expect 1 signal every 5-10 bars
- [ ] Tight stops (same height as breakout range)
- [ ] Fast exits (don't hold beyond +20 bars)
- [ ] Small position size (commissions will hurt)

### For 20-30 bar (Balanced):
- [ ] Expect 1 signal every 10-15 bars
- [ ] Filter out sequences (only 1st breakout)
- [ ] Medium-sized positions
- [ ] Can hold longer (edge extends to +20 bars)

### For 50-100 bar (Low-Volume):
- [ ] Expect 1 signal every 15-20 bars
- [ ] Be selective (lower frequency already filters)
- [ ] Watch for sequence degradation
- [ ] Monitor for overextension (> 0.25% = risk)

---

## Why This Matters

This analysis shows that **choosing the "best" breakout horizon won't solve your trading edge problem**. 

All horizons have identical core properties:
- Same continuation rate (99.7%)
- Same forward edge (45-47%)
- Same basic market behavior

**The choice of horizon is about MARKET STRUCTURE, not EDGE.**

Use horizons to:
1. **Align timeframe** with your trading schedule
2. **Filter noise** vs capturing relevant structures
3. **Identify market layers** (what are the institutions trading?)
4. **Manage sequences** (avoid weak 2nd/3rd entries)

But don't expect a 60% win rate or 2:1 edge ratio just by switching from 5-bar to 100-bar.

The work is in **execution, not parameters**.
