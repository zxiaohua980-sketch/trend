"""
Walk-Forward Validation: Test parameter stability
分割数据，在历史段优化，在未来段验证
"""

import pandas as pd
import numpy as np
from real_data_backtest import RealDataBacktester, Trade
from typing import Dict, List, Tuple


class WalkForwardValidator:
    """Walk-forward validation framework"""

    def __init__(self, symbol: str, timeframe: str, df: pd.DataFrame,
                 train_test_split: float = 0.7):
        """
        初始化
        train_test_split: 训练数据比例
        """
        self.symbol = symbol
        self.timeframe = timeframe
        self.full_df = df.copy()
        self.n_total = len(df)

        # Split into train and test
        self.n_train = int(self.n_total * train_test_split)
        self.df_train = df.iloc[:self.n_train].reset_index(drop=True)
        self.df_test = df.iloc[self.n_train:].reset_index(drop=True)

        print(f"Train: {len(self.df_train)} candles | Test: {len(self.df_test)} candles")

    def optimize_ema_period_version_c(self, periods: List[int] = None) -> Tuple[int, Dict]:
        """
        在训练集上优化版本C的EMA周期
        """
        if periods is None:
            periods = [100, 150, 200, 250, 300]

        print(f"\nOptimizing EMA periods on training data ({len(self.df_train)} candles)...")

        best_period = None
        best_stats = None
        best_net_r = -float('inf')

        for period in periods:
            backtest = RealDataBacktester(self.symbol, self.timeframe, self.df_train)

            # Modify EMA200 to use custom period
            ema = pd.Series(self.df_train['close']).ewm(span=period, adjust=False).mean().values
            backtest.df['ema_custom'] = ema

            # Get version A signals
            long, short = backtest.get_version_a_signals()

            # Apply custom trend filter
            trend_up = self.df_train['close'].values > ema
            trend_down = self.df_train['close'].values < ema

            long_filtered = (long & trend_up).astype(int)
            short_filtered = (short & trend_down).astype(int)

            # Backtest
            trades = backtest.backtest_signals(long_filtered, short_filtered, exit_mode="1R_TP")
            stats = backtest.calculate_stats(trades)

            print(f"  EMA={period:3d}: {int(stats['total_trades']):3d} trades, "
                  f"WR={stats['win_rate']*100:5.1f}%, Net R={stats['net_r']:+6.2f}")

            if stats['net_r'] > best_net_r:
                best_net_r = stats['net_r']
                best_period = period
                best_stats = stats

        print(f"\n✅ Best EMA period: {best_period} (Net R={best_net_r:+.2f})")
        return best_period, best_stats

    def validate_on_test_set(self, ema_period: int) -> Dict:
        """
        在测试集上验证优化的参数
        """
        print(f"\nValidating on test data ({len(self.df_test)} candles) "
              f"with EMA={ema_period}...")

        backtest = RealDataBacktester(self.symbol, self.timeframe, self.df_test)

        # Apply custom EMA period
        ema = pd.Series(self.df_test['close']).ewm(span=ema_period, adjust=False).mean().values
        backtest.df['ema_custom'] = ema

        # Get signals with custom EMA
        long, short = backtest.get_version_a_signals()

        trend_up = self.df_test['close'].values > ema
        trend_down = self.df_test['close'].values < ema

        long_filtered = (long & trend_up).astype(int)
        short_filtered = (short & trend_down).astype(int)

        # Backtest
        trades = backtest.backtest_signals(long_filtered, short_filtered, exit_mode="1R_TP")
        stats = backtest.calculate_stats(trades)

        print(f"Test Results:")
        print(f"  Trades: {int(stats['total_trades'])}")
        print(f"  Win Rate: {stats['win_rate']*100:.1f}%")
        print(f"  Net R: {stats['net_r']:+.2f}")
        print(f"  PF: {stats['profit_factor']:.2f}")

        return stats


def run_walk_forward_test(symbol: str, timeframe: str):
    """Run full walk-forward test"""
    print(f"\n{'='*80}")
    print(f"Walk-Forward Validation: {symbol} {timeframe}")
    print(f"{'='*80}")

    # Load data
    filepath = f"C:\\Users\\86640\\mt5_data\\{symbol}_{timeframe}.csv"
    try:
        df = pd.read_csv(filepath)
        df['time'] = pd.to_numeric(df['time'], errors='coerce')
        df = df.dropna(subset=['open', 'high', 'low', 'close'])
        df = df.sort_values('time').reset_index(drop=True)
    except FileNotFoundError:
        print(f"File not found: {filepath}")
        return None

    # Run walk-forward
    validator = WalkForwardValidator(symbol, timeframe, df, train_test_split=0.7)

    # Optimize on training data
    best_period, train_stats = validator.optimize_ema_period_version_c(
        periods=[100, 150, 200, 250, 300]
    )

    # Validate on test data
    test_stats = validator.validate_on_test_set(best_period)

    # Compare train vs test
    print(f"\nTrain vs Test Comparison:")
    print(f"{'Metric':<20} {'Train':>15} {'Test':>15} {'Diff':>15}")
    print("-" * 65)

    metrics = [
        ('Win Rate', train_stats['win_rate'] * 100, test_stats['win_rate'] * 100, '%'),
        ('Net R', train_stats['net_r'], test_stats['net_r'], 'R'),
        ('PF', train_stats['profit_factor'], test_stats['profit_factor'], ''),
        ('Max DD', train_stats['max_dd_r'], test_stats['max_dd_r'], 'R'),
    ]

    for name, train_val, test_val, unit in metrics:
        diff = test_val - train_val
        print(f"{name:<20} {train_val:>14.2f}{unit} {test_val:>14.2f}{unit} {diff:>+14.2f}{unit}")

    # Check overfitting
    print(f"\n{'='*80}")
    if abs(train_stats['win_rate'] - test_stats['win_rate']) < 0.05:
        print("✅ Performance stable: No significant overfitting detected")
        status = "STABLE"
    else:
        print("⚠️ Warning: Performance divergence between train and test")
        status = "WARNING"

    return {
        'symbol': symbol,
        'timeframe': timeframe,
        'best_ema': best_period,
        'train_wr': train_stats['win_rate'],
        'test_wr': test_stats['win_rate'],
        'train_net_r': train_stats['net_r'],
        'test_net_r': test_stats['net_r'],
        'train_pf': train_stats['profit_factor'],
        'test_pf': test_stats['profit_factor'],
        'status': status,
    }


def main():
    """Run walk-forward tests on all pairs"""
    print("="*80)
    print("WALK-FORWARD VALIDATION")
    print("="*80)

    symbols_tf = [
        ('EURUSD', 'M15'),
        ('EURUSD', 'M30'),
        ('GBPUSD', 'M30'),
    ]

    results = []

    for symbol, timeframe in symbols_tf:
        result = run_walk_forward_test(symbol, timeframe)
        if result:
            results.append(result)

    # Save results
    if results:
        results_df = pd.DataFrame(results)
        results_df.to_csv('C:\\Users\\86640\\london_breakout\\output\\walk_forward_results.csv',
                         index=False)

        print(f"\n{'='*80}")
        print("WALK-FORWARD SUMMARY")
        print(f"{'='*80}")
        print(results_df.to_string(index=False))
        print(f"\n✅ Results saved to: output/walk_forward_results.csv")


if __name__ == "__main__":
    main()
