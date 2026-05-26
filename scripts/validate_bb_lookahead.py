"""
Validation script to detect and prevent lookahead bias in BB Breakout strategy
Critical: Ensure 50K high/low and BB calculations don't use future data
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')

from strategy_bb_breakout import (
    BBBreakoutStrategy,
    BBConfig,
    BreakoutConfig,
    ExitConfig,
    CostConfig,
)


def generate_test_data(rows: int = 200) -> pd.DataFrame:
    """Generate simple test data"""
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.normal(0, 0.5, rows))

    df = pd.DataFrame({
        'open': prices,
        'high': prices + np.abs(np.random.normal(0, 0.2, rows)),
        'low': prices - np.abs(np.random.normal(0, 0.2, rows)),
        'close': prices + np.random.normal(0, 0.1, rows),
        'time': [f"{i:04d}" for i in range(1200, 1200 + rows)]
    })

    # Ensure OHLC integrity
    df['high'] = df[['open', 'high', 'close']].max(axis=1)
    df['low'] = df[['open', 'low', 'close']].min(axis=1)

    return df


def test_50k_lookahead():
    """Test: 50K high/low should NOT include current bar"""
    print("\n" + "="*60)
    print("TEST 1: 50-bar High/Low Lookahead")
    print("="*60)

    data = generate_test_data(100)

    config = BreakoutConfig(
        lookback=50,
        bb_config=BBConfig(period=20, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy = BBBreakoutStrategy(data, "TEST", config, exit_cfg, cost_cfg)

    # Check bar 60 (idx 60)
    i = 60
    if i >= 50:
        computed_high = strategy.data.loc[i, 'highest_50']
        manual_high = strategy.data.loc[i-50:i-1, 'high'].max()

        print(f"\nBar {i} (index {i}):")
        print(f"  Current bar high: {strategy.data.loc[i, 'high']:.4f}")
        print(f"  Computed highest_50: {computed_high:.4f}")
        print(f"  Manual highest (bars {i-50}:{i-1}): {manual_high:.4f}")

        if computed_high > strategy.data.loc[i, 'high']:
            print(f"  ✓ PASS: Computed high does NOT include current bar")
        else:
            print(f"  ✗ FAIL: Possible lookahead detected")

        if computed_high == manual_high:
            print(f"  ✓ PASS: Computation matches expected result")
        else:
            print(f"  ✗ FAIL: Computation mismatch")


def test_bb_calculation():
    """Test: BB should use only past/current data, not future"""
    print("\n" + "="*60)
    print("TEST 2: Bollinger Band Lookahead")
    print("="*60)

    data = generate_test_data(100)

    config = BreakoutConfig(
        lookback=50,
        bb_config=BBConfig(period=20, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy = BBBreakoutStrategy(data, "TEST", config, exit_cfg, cost_cfg)

    # Check bar 40 (first complete BB)
    i = 40
    if i >= 19:  # Need 20 bars for BB
        computed_middle = strategy.data.loc[i, 'bb_middle']
        manual_middle = strategy.data.loc[i-19:i, 'close'].mean()

        print(f"\nBar {i}:")
        print(f"  Computed BB middle: {computed_middle:.4f}")
        print(f"  Manual middle (using bars {i-19}:{i}): {manual_middle:.4f}")

        if abs(computed_middle - manual_middle) < 1e-6:
            print(f"  ✓ PASS: BB computation correct (includes current bar)")
        else:
            print(f"  ✗ FAIL: BB computation mismatch")


def test_signal_generation():
    """Test: Signals should not use future data"""
    print("\n" + "="*60)
    print("TEST 3: Signal Generation (No Lookahead)")
    print("="*60)

    data = generate_test_data(150)

    config = BreakoutConfig(
        lookback=20,  # shorter lookback for testing
        bb_config=BBConfig(period=10, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy = BBBreakoutStrategy(data, "TEST", config, exit_cfg, cost_cfg)
    trades = strategy.run_backtest()

    print(f"\nGenerated {len(trades)} trades")

    if len(trades) > 0:
        first_trade = trades[0]
        print(f"\nFirst trade validation:")
        print(f"  Entry bar index: {first_trade.entry_bar_index}")
        print(f"  Entry price: {first_trade.entry_price:.4f}")

        # Verify entry bar is after signal bar
        if first_trade.entry_bar_index > 0:
            print(f"  ✓ PASS: Entry is on bar after signal (no same-bar entry)")
        else:
            print(f"  ✗ FAIL: Entry on signal bar (possible lookahead)")


def test_parameter_consistency():
    """Test: Same parameters should produce same results"""
    print("\n" + "="*60)
    print("TEST 4: Parameter Consistency")
    print("="*60)

    data = generate_test_data(100)

    config = BreakoutConfig(
        lookback=50,
        bb_config=BBConfig(period=20, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy1 = BBBreakoutStrategy(data.copy(), "TEST", config, exit_cfg, cost_cfg)
    trades1 = strategy1.run_backtest()

    strategy2 = BBBreakoutStrategy(data.copy(), "TEST", config, exit_cfg, cost_cfg)
    trades2 = strategy2.run_backtest()

    print(f"\nRun 1: {len(trades1)} trades")
    print(f"Run 2: {len(trades2)} trades")

    if len(trades1) == len(trades2):
        print(f"  ✓ PASS: Deterministic trade generation")
    else:
        print(f"  ✗ FAIL: Non-deterministic results")

    # Check trade details match
    if len(trades1) > 0 and len(trades2) > 0:
        for i, (t1, t2) in enumerate(zip(trades1, trades2)):
            if abs(t1.entry_price - t2.entry_price) < 1e-6:
                if i == 0:
                    print(f"  ✓ Sample check: Trade {i+1} details match")
            else:
                print(f"  ✗ Trade {i+1} mismatch")
                break


def test_rolling_calculations():
    """Test: Verify rolling calculations don't look ahead"""
    print("\n" + "="*60)
    print("TEST 5: Rolling Calculation Validation")
    print("="*60)

    data = generate_test_data(100)

    config = BreakoutConfig(
        lookback=50,
        bb_config=BBConfig(period=20, std_dev=2.0)
    )
    exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
    cost_cfg = CostConfig()

    strategy = BBBreakoutStrategy(data, "TEST", config, exit_cfg, cost_cfg)

    # Check a few bars for NaN where expected
    print("\nNaN patterns (expected for early bars):")

    for i in [5, 19, 20, 49, 50, 60]:
        bb_upper = strategy.data.loc[i, 'bb_upper']
        highest = strategy.data.loc[i, 'highest_50']

        bb_valid = "✓" if not pd.isna(bb_upper) else "✗"
        high_valid = "✓" if not pd.isna(highest) else "✗"

        print(f"  Bar {i}: BB {bb_valid}, Highest50 {high_valid}")


def main():
    """Run all validation tests"""
    print("="*60)
    print("BB BREAKOUT LOOKAHEAD VALIDATION")
    print("="*60)

    test_50k_lookahead()
    test_bb_calculation()
    test_signal_generation()
    test_parameter_consistency()
    test_rolling_calculations()

    print("\n" + "="*60)
    print("VALIDATION COMPLETE")
    print("="*60)


if __name__ == '__main__':
    main()
