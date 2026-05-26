"""
Diagnostic script to understand signal generation
"""

import pandas as pd
import numpy as np
from strategy_bb_breakout import (
    BBBreakoutStrategy,
    BBConfig,
    BreakoutConfig,
    ExitConfig,
    CostConfig,
)


def diagnose_signals():
    """Diagnose why we get so few signals"""

    # Generate test data
    np.random.seed(42)
    rows = 500

    base = 1.08
    returns = np.random.normal(0.00005, 0.005, rows)
    prices = base * np.exp(np.cumsum(returns))

    opens = prices
    highs = prices * (1 + np.abs(np.random.normal(0, 0.003, rows)))
    lows = prices * (1 - np.abs(np.random.normal(0, 0.003, rows)))
    closes = prices * (1 + np.random.normal(0, 0.001, rows))

    times = []
    for i in range(rows):
        h = (i // 4) % 24
        m = (i % 4) * 15
        times.append(h * 100 + m)

    df = pd.DataFrame({
        'open': opens,
        'high': highs,
        'low': lows,
        'close': closes,
        'time': times
    })

    df['high'] = df[['open', 'high', 'close']].max(axis=1)
    df['low'] = df[['open', 'low', 'close']].min(axis=1)

    print("="*70)
    print("SIGNAL GENERATION DIAGNOSTICS")
    print("="*70)

    config = BreakoutConfig(
        lookback=50,
        bb_config=BBConfig(period=20, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy = BBBreakoutStrategy(df, "TEST", config, exit_cfg, cost_cfg)

    # Check BB calculation
    print("\nBollinger Band Check:")
    i = 60
    if i < len(strategy.data):
        row = strategy.data.iloc[i]
        print(f"Bar {i}:")
        print(f"  Close: {row['close']:.6f}")
        print(f"  BB Upper: {row['bb_upper']:.6f}")
        print(f"  BB Lower: {row['bb_lower']:.6f}")
        print(f"  BB Width: {row['bb_width']:.6f}")
        print(f"  Close > Upper: {row['close'] > row['bb_upper']}")
        print(f"  Close < Lower: {row['close'] < row['bb_lower']}")

    # Check 50K high/low
    print(f"\n50-bar High/Low Check:")
    if i >= 50:
        row = strategy.data.iloc[i]
        print(f"Bar {i}:")
        print(f"  Highest (last 50): {row['highest_50']:.6f}")
        print(f"  Lowest (last 50): {row['lowest_50']:.6f}")
        print(f"  Close: {row['close']:.6f}")
        print(f"  Close > Highest: {row['close'] > row['highest_50']}")
        print(f"  Close < Lowest: {row['close'] < row['lowest_50']}")

    # Check signal count by condition
    print(f"\nSignal Component Analysis (bars {50} to {100}):")

    bb_upper_breaks = 0
    bb_lower_breaks = 0
    high_breaks = 0
    low_breaks = 0
    combined_long = 0
    combined_short = 0

    for j in range(50, min(100, len(strategy.data))):
        row = strategy.data.iloc[j]

        if row['close'] > row['bb_upper']:
            bb_upper_breaks += 1
        if row['close'] < row['bb_lower']:
            bb_lower_breaks += 1

        if row['close'] > row['highest_50']:
            high_breaks += 1
        if row['close'] < row['lowest_50']:
            low_breaks += 1

        if row['close'] > row['bb_upper'] and row['close'] > row['highest_50']:
            combined_long += 1
        if row['close'] < row['bb_lower'] and row['close'] < row['lowest_50']:
            combined_short += 1

    print(f"  BB Upper Breaks: {bb_upper_breaks}")
    print(f"  BB Lower Breaks: {bb_lower_breaks}")
    print(f"  50K High Breaks: {high_breaks}")
    print(f"  50K Low Breaks: {low_breaks}")
    print(f"  Combined Long (BB + High): {combined_long}")
    print(f"  Combined Short (BB + Low): {combined_short}")
    print(f"  Total Combined: {combined_long + combined_short}")

    # Run backtest
    print(f"\nBacktest Results:")
    trades = strategy.run_backtest()
    print(f"  Total trades: {len(trades)}")

    if trades:
        print(f"\nFirst trade details:")
        t = trades[0]
        print(f"  Entry bar: {t.entry_bar_index}")
        print(f"  Side: {t.side}")
        print(f"  Entry price: {t.entry_price:.6f}")
        print(f"  SL: {t.sl_price:.6f}")
        print(f"  TP: {t.tp_price:.6f}")
        print(f"  Exit reason: {t.exit_reason}")
        print(f"  PnL: {t.pnl:.2f} pips")
        print(f"  R-multiple: {t.r_multiple:.2f}")


if __name__ == '__main__':
    diagnose_signals()
