"""
PHASE 3: MONTE CARLO & ROBUSTNESS
Validate strategy's real-world viability
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict
import sys
import warnings
warnings.filterwarnings('ignore')

# Add research directory to path
sys.path.insert(0, str(Path(__file__).parent))

OUTPUT_DIR = Path(r"C:\Users\86640\london_breakout\research_output")
DATA_DIR = Path(r"C:\Users\86640\mt5_data")


def _calculate_atr(df, period=14):
    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift(1)).abs(),
        (df['low'] - df['close'].shift(1)).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()


class MonteCarlo:
    """Monte Carlo simulation for strategy robustness"""

    @staticmethod
    def run_backtest(df: pd.DataFrame, signal_column: str,
                    take_profit_offset: float = 1.5) -> Dict:
        """Run a single backtest"""
        total_r = 0
        trades = 0
        winning_trades = 0
        losing_trades = 0
        consecutive_losses = 0
        max_consecutive_losses = 0

        for idx in range(len(df) - 1):
            if not df.iloc[idx][signal_column]:
                continue

            entry_price = df.iloc[idx + 1]['open']
            entry_idx = idx + 1

            # Find outcome
            won = False
            for ahead in range(1, 51):
                if entry_idx + ahead >= len(df):
                    break

                next_close = df.iloc[entry_idx + ahead]['close']
                ret = next_close - entry_price

                if ret > 0:
                    total_r += ret
                    winning_trades += 1
                    won = True
                    consecutive_losses = 0
                    break
                elif ret < 0:
                    total_r += ret
                    losing_trades += 1
                    consecutive_losses += 1
                    max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
                    break

            if not won and ahead == 50:
                # Exit at 50 bars
                ret = df.iloc[entry_idx + 50]['close'] - entry_price
                total_r += ret
                if ret > 0:
                    winning_trades += 1
                else:
                    losing_trades += 1
                    consecutive_losses += 1
                    max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)

            trades += 1

        return {
            'total_r': total_r,
            'trades': trades,
            'wr': winning_trades / trades if trades > 0 else 0,
            'win': winning_trades,
            'loss': losing_trades,
            'avg_r_per_trade': total_r / trades if trades > 0 else 0,
            'max_consecutive_losses': max_consecutive_losses,
        }

    @staticmethod
    def monte_carlo_shuffle(df: pd.DataFrame, trades: list,
                           iterations: int = 500) -> pd.DataFrame:
        """
        Bootstrap resampling: randomly reshuffle trade outcomes
        """
        results = []

        for iteration in range(iterations):
            # Randomly resample trades with replacement
            sampled_trades = np.random.choice(len(trades), size=len(trades), replace=True)

            # Calculate total P&L from sampled trades
            total_pnl = 0
            win_count = 0

            for trade_idx in sampled_trades:
                trade = trades[trade_idx]
                if 'pnl_r' in trade:
                    total_pnl += trade['pnl_r']
                    if trade['pnl_r'] > 0:
                        win_count += 1

            results.append({
                'iteration': iteration,
                'total_pnl_r': total_pnl,
                'avg_pnl_r': total_pnl / len(trades) if trades else 0,
                'win_count': win_count,
                'wr': win_count / len(trades) if trades else 0,
            })

        return pd.DataFrame(results)

    @staticmethod
    def parameter_stability(df: pd.DataFrame,
                           bb_periods: list = [10, 20, 30],
                           bb_stds: list = [1.5, 2.0, 2.5],
                           lookbacks: list = [20, 50, 100],
                           ema_periods: list = [100, 200, 300]) -> pd.DataFrame:
        """
        Test parameter sensitivity
        不要寻找最优参数 - 寻找稳定性
        """
        from edge_research_v2 import BreakoutStrategy

        results = []

        for bb_period in bb_periods:
            for bb_std in bb_stds:
                for lookback in lookbacks:
                    for ema_period in ema_periods:
                        try:
                            strategy = BreakoutStrategy(
                                bb_period=bb_period,
                                bb_std=bb_std,
                                breakout_lookback=lookback,
                                ema_period=ema_period
                            )

                            df_test = df.copy()
                            df_test = strategy.calculate_signals(df_test)

                            # Simple test: count signals
                            long_signals = df_test['long_signal'].sum()
                            short_signals = df_test['short_signal'].sum()

                            # Generate quick backtest
                            trades = strategy.generate_trades(df_test)

                            if len(trades) > 0:
                                pnl_values = []
                                for trade in trades:
                                    entry_bar = trade['entry_bar']
                                    entry_price = trade['entry_price']

                                    if entry_bar + 10 < len(df_test):
                                        exit_price = df_test.iloc[entry_bar + 10]['close']
                                        if trade['type'] == 'LONG':
                                            pnl_r = (exit_price - entry_price) / trade['risk_points']
                                        else:
                                            pnl_r = (entry_price - exit_price) / trade['risk_points']
                                        pnl_values.append(pnl_r)

                                if pnl_values:
                                    avg_pnl = np.mean(pnl_values)
                                    pnl_std = np.std(pnl_values)
                                else:
                                    avg_pnl = 0
                                    pnl_std = 0
                            else:
                                avg_pnl = 0
                                pnl_std = 0

                            results.append({
                                'bb_period': bb_period,
                                'bb_std': bb_std,
                                'lookback': lookback,
                                'ema_period': ema_period,
                                'long_signals': long_signals,
                                'short_signals': short_signals,
                                'total_trades': len(trades),
                                'avg_pnl_10bar': avg_pnl,
                                'pnl_std': pnl_std,
                            })

                        except Exception as e:
                            pass

        return pd.DataFrame(results)


def main():
    print("=" * 80)
    print("PHASE 3: MONTE CARLO & ROBUSTNESS")
    print("=" * 80)
    print()

    # Load one major dataset for testing
    print("Phase 3.1: Bootstrap Resampling")
    print("-" * 80)

    # Use USDJPY_M30 as it showed strongest edge
    data_path = DATA_DIR / "USDJPY_M30.csv"
    df = pd.read_csv(data_path)
    try:
        df['time'] = pd.to_datetime(df['time'], unit='s')
    except:
        df['time'] = pd.to_datetime(df['time'])

    trades_df = pd.read_csv(OUTPUT_DIR / "USDJPY_M30_trades.csv")

    # Add P&L to trades
    for idx, trade in trades_df.iterrows():
        signal_bar = int(trade['signal_bar'])
        entry_bar = int(trade['entry_bar'])

        if entry_bar + 10 < len(df):
            exit_price = df.iloc[entry_bar + 10]['close']
            entry_price = trade['entry_price']

            if trade['type'] == 'LONG':
                pnl_r = (exit_price - entry_price) / trade['risk_points'] if trade['risk_points'] > 0 else 0
            else:
                pnl_r = (entry_price - exit_price) / trade['risk_points'] if trade['risk_points'] > 0 else 0

            trades_df.loc[idx, 'pnl_r'] = pnl_r

    trades_list = trades_df.to_dict('records')

    mc = MonteCarlo()

    # Bootstrap resampling
    print(f"\nRunning 500 iterations of bootstrap resampling...")
    mc_results = mc.monte_carlo_shuffle(df, trades_list, iterations=500)
    mc_results.to_csv(OUTPUT_DIR / "monte_carlo_results.csv", index=False)

    # Statistics
    print(f"\nBootstrap Results (500 iterations):")
    print(f"  Mean total PNL: {mc_results['total_pnl_r'].mean():+.3f}R")
    print(f"  Median total PNL: {mc_results['total_pnl_r'].median():+.3f}R")
    print(f"  Std Dev: {mc_results['total_pnl_r'].std():.3f}R")
    print(f"  Worst 5% DD: {mc_results['total_pnl_r'].quantile(0.05):+.3f}R")
    print(f"  Best 5%: {mc_results['total_pnl_r'].quantile(0.95):+.3f}R")
    print(f"  Probability of loss: {(mc_results['total_pnl_r'] < 0).mean():.1%}")

    # Risk of ruin estimate
    negative_samples = mc_results[mc_results['total_pnl_r'] < 0]
    if len(negative_samples) > 0:
        worst_drawdown = negative_samples['total_pnl_r'].min()
        print(f"  Worst case scenario: {worst_drawdown:.3f}R")
        print(f"  Risk of total loss: {(negative_samples['total_pnl_r'] < worst_drawdown * 0.5).mean():.1%}")

    # Phase 3.2: Parameter Stability
    print(f"\n{'='*80}")
    print(f"Phase 3.2: Parameter Stability Analysis")
    print(f"-{'='*79}")

    print(f"\nTesting parameter combinations...")
    param_results = mc.parameter_stability(
        df,
        bb_periods=[10, 20, 30],
        bb_stds=[1.5, 2.0, 2.5],
        lookbacks=[20, 50, 100],
        ema_periods=[100, 200, 300]
    )

    param_results.to_csv(OUTPUT_DIR / "parameter_stability.csv", index=False)

    # Find best/worst combos
    print(f"\nParameter Combinations (avg P&L @10bars):")
    print(f"  Total combinations tested: {len(param_results)}")
    print(f"  With trades: {(param_results['total_trades'] > 0).sum()}")

    # Best combinations
    valid = param_results[param_results['total_trades'] > 0].copy()
    if len(valid) > 0:
        best = valid.nlargest(5, 'avg_pnl_10bar')[['bb_period', 'bb_std', 'lookback', 'ema_period', 'avg_pnl_10bar', 'total_trades']]
        print(f"\nBest 5 combinations:")
        for idx, row in best.iterrows():
            print(f"  BB={int(row['bb_period'])}, Std={row['bb_std']:.1f}, LB={int(row['lookback'])}, EMA={int(row['ema_period'])}: {row['avg_pnl_10bar']:+.3f}R ({int(row['total_trades'])} trades)")

        worst = valid.nsmallest(5, 'avg_pnl_10bar')[['bb_period', 'bb_std', 'lookback', 'ema_period', 'avg_pnl_10bar', 'total_trades']]
        print(f"\nWorst 5 combinations:")
        for idx, row in worst.iterrows():
            print(f"  BB={int(row['bb_period'])}, Std={row['bb_std']:.1f}, LB={int(row['lookback'])}, EMA={int(row['ema_period'])}: {row['avg_pnl_10bar']:+.3f}R ({int(row['total_trades'])} trades)")

        # Stability metric
        edge_spread = valid['avg_pnl_10bar'].max() - valid['avg_pnl_10bar'].min()
        edge_std = valid['avg_pnl_10bar'].std()

        print(f"\nStability Metrics:")
        print(f"  Parameter spread: {edge_spread:.3f}R")
        print(f"  Parameter std dev: {edge_std:.3f}R")
        print(f"  Edge consistency: {'HIGH' if edge_std < 0.01 else 'MEDIUM' if edge_std < 0.02 else 'LOW'}")

    print(f"\n{'='*80}")
    print(f"✓ Phase 3 complete")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
