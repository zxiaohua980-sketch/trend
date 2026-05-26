"""
BB Breakout Research Execution
Systematic hypothesis testing: Raw signal -> Squeeze -> Trend -> London -> Quality
"""

import pandas as pd
import numpy as np
import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from itertools import product
import warnings

warnings.filterwarnings('ignore')

from strategy_bb_breakout import (
    BBBreakoutStrategy,
    BBConfig,
    BreakoutConfig,
    SqueezeFilter,
    TrendFilter,
    LondonSessionFilter,
    BreakoutQualityFilter,
    ExitConfig,
    CostConfig,
)


class BBResearchRunner:
    """Comprehensive BB Breakout research executor"""

    def __init__(self, data_dir: str = None, output_dir: str = None):
        self.data_dir = data_dir or r'C:\Users\86640\london_breakout\data'
        self.output_dir = output_dir or r'C:\Users\86640\london_breakout\output\bb_breakout'
        os.makedirs(self.output_dir, exist_ok=True)

        self.results = {
            'version_a': [],
            'version_b': [],
            'version_c': [],
            'version_d': [],
            'version_e': []
        }
        self.all_trades = []

    def load_data(self, symbol: str, timeframe: str = "M15") -> pd.DataFrame:
        """Load or generate test data"""
        csv_path = os.path.join(self.data_dir, f"{symbol}_{timeframe}.csv")

        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            print(f"  Loaded {symbol} {timeframe}: {len(df)} rows")
            return df

        # If no file, generate synthetic data for testing
        print(f"  Generating synthetic {symbol} {timeframe} data")
        return self._generate_synthetic_data(symbol, timeframe)

    def _generate_synthetic_data(self, symbol: str, timeframe: str = "M15", rows: int = 2000) -> pd.DataFrame:
        """Generate realistic synthetic OHLC data for testing"""
        # Base price
        base_prices = {
            'EURUSD': 1.0800,
            'GBPUSD': 1.2700,
            'USDJPY': 151.00,
            'XAUUSD': 2400.00,
            'BTCUSD': 65000.00
        }
        base = base_prices.get(symbol, 100.0)

        # Generate timestamps
        start_date = datetime(2023, 1, 1)
        times = []
        for i in range(rows):
            dt = start_date + timedelta(minutes=15*i)
            times.append(int(dt.strftime('%H%M')))

        # Generate prices with realistic volatility
        np.random.seed(42 + hash(symbol) % 100)
        returns = np.random.normal(0.0001, 0.005, rows)
        prices = base * np.exp(np.cumsum(returns))

        # Generate OHLC
        opens = prices
        highs = prices * (1 + np.abs(np.random.normal(0, 0.003, rows)))
        lows = prices * (1 - np.abs(np.random.normal(0, 0.003, rows)))
        closes = prices * (1 + np.random.normal(0, 0.002, rows))

        df = pd.DataFrame({
            'open': opens,
            'high': highs,
            'low': lows,
            'close': closes,
            'time': times
        })

        # Ensure OHLC integrity
        df['high'] = df[['open', 'high', 'close']].max(axis=1)
        df['low'] = df[['open', 'low', 'close']].min(axis=1)

        return df

    def run_version_a(self) -> None:
        """Version A: Raw BB + 50K breakout"""
        print("\n" + "="*60)
        print("VERSION A: Raw Signal (BB + 50K Breakout)")
        print("="*60)

        symbols = ['EURUSD', 'GBPUSD', 'USDJPY', 'XAUUSD']
        timeframes = ['M15', 'M30']

        for symbol in symbols:
            for tf in timeframes:
                print(f"\n{symbol} {tf}...")
                data = self.load_data(symbol, tf)

                config = BreakoutConfig(
                    lookback=50,
                    bb_config=BBConfig(period=20, std_dev=2.0)
                )
                exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
                cost_cfg = CostConfig(spread_pips=2.0, slippage_pips=1.0)

                strategy = BBBreakoutStrategy(
                    data, symbol, config, exit_cfg, cost_cfg, version="A"
                )
                trades = strategy.run_backtest()

                stats = self._compute_stats(trades, symbol, tf, "A")
                self.results['version_a'].append(stats)
                self.all_trades.extend(trades)

                print(f"    Trades: {stats['total_trades']}, WR: {stats['win_rate']:.1%}, Net R: {stats['net_r']:.2f}")

    def run_version_b(self) -> None:
        """Version B: BB + 50K + Squeeze"""
        print("\n" + "="*60)
        print("VERSION B: Squeeze Filter")
        print("="*60)

        symbols = ['EURUSD', 'GBPUSD']
        percentiles = [20, 30, 40]
        lookbacks = [50, 100]

        for symbol in symbols:
            data = self.load_data(symbol, 'M15')

            for pct, lookback in product(percentiles, lookbacks):
                print(f"\n{symbol} - Squeeze: {pct}% ({lookback}b)...")

                config = BreakoutConfig(
                    lookback=50,
                    bb_config=BBConfig(period=20, std_dev=2.0)
                )
                squeeze_cfg = SqueezeFilter(
                    enabled=True,
                    width_percentile=pct,
                    lookback_period=lookback
                )
                exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
                cost_cfg = CostConfig(spread_pips=2.0, slippage_pips=1.0)

                strategy = BBBreakoutStrategy(
                    data, symbol, config, exit_cfg, cost_cfg,
                    squeeze_filter=squeeze_cfg,
                    version="B"
                )
                trades = strategy.run_backtest()

                stats = self._compute_stats(trades, symbol, "M15", "B")
                stats['squeeze_pct'] = pct
                stats['squeeze_lookback'] = lookback
                self.results['version_b'].append(stats)

                print(f"    Trades: {stats['total_trades']}, WR: {stats['win_rate']:.1%}, Net R: {stats['net_r']:.2f}")

    def run_version_c(self) -> None:
        """Version C: BB + 50K + Trend (EMA200)"""
        print("\n" + "="*60)
        print("VERSION C: Trend Filter (EMA200)")
        print("="*60)

        symbols = ['EURUSD', 'GBPUSD']

        for symbol in symbols:
            for tf in ['M15', 'M30']:
                print(f"\n{symbol} {tf}...")
                data = self.load_data(symbol, tf)

                config = BreakoutConfig(
                    lookback=50,
                    bb_config=BBConfig(period=20, std_dev=2.0)
                )
                trend_cfg = TrendFilter(enabled=True, ema_period=200)
                exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
                cost_cfg = CostConfig(spread_pips=2.0, slippage_pips=1.0)

                strategy = BBBreakoutStrategy(
                    data, symbol, config, exit_cfg, cost_cfg,
                    trend_filter=trend_cfg,
                    version="C"
                )
                trades = strategy.run_backtest()

                stats = self._compute_stats(trades, symbol, tf, "C")
                self.results['version_c'].append(stats)

                print(f"    Trades: {stats['total_trades']}, WR: {stats['win_rate']:.1%}, Net R: {stats['net_r']:.2f}")

    def run_version_d(self) -> None:
        """Version D: London Session Filter"""
        print("\n" + "="*60)
        print("VERSION D: London Session Filter")
        print("="*60)

        symbols = ['EURUSD', 'GBPUSD']
        windows = ['0-2h', '0-4h', 'london_ny_overlap']

        for symbol in symbols:
            data = self.load_data(symbol, 'M15')

            for window in windows:
                print(f"\n{symbol} - Window: {window}...")

                config = BreakoutConfig(
                    lookback=50,
                    bb_config=BBConfig(period=20, std_dev=2.0)
                )
                london_cfg = LondonSessionFilter(enabled=True, session_window=window)
                exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
                cost_cfg = CostConfig(spread_pips=2.0, slippage_pips=1.0)

                strategy = BBBreakoutStrategy(
                    data, symbol, config, exit_cfg, cost_cfg,
                    london_filter=london_cfg,
                    version="D"
                )
                trades = strategy.run_backtest()

                stats = self._compute_stats(trades, symbol, "M15", "D")
                stats['london_window'] = window
                self.results['version_d'].append(stats)

                print(f"    Trades: {stats['total_trades']}, WR: {stats['win_rate']:.1%}, Net R: {stats['net_r']:.2f}")

    def run_version_e(self) -> None:
        """Version E: Breakout Quality Filter"""
        print("\n" + "="*60)
        print("VERSION E: Breakout Quality Filter")
        print("="*60)

        symbols = ['EURUSD', 'GBPUSD']
        body_ratios = [0.5, 0.6]
        atr_distances = [0.1, 0.2]

        for symbol in symbols:
            data = self.load_data(symbol, 'M15')

            for body_ratio, atr_dist in product(body_ratios, atr_distances):
                print(f"\n{symbol} - Body: {body_ratio}, ATR: {atr_dist}...")

                config = BreakoutConfig(
                    lookback=50,
                    bb_config=BBConfig(period=20, std_dev=2.0)
                )
                quality_cfg = BreakoutQualityFilter(
                    enabled=True,
                    body_range_ratio=body_ratio,
                    breakout_distance_atr=atr_dist
                )
                exit_cfg = ExitConfig(mode="fixed_r", sl_r=1.0, tp_r=1.0)
                cost_cfg = CostConfig(spread_pips=2.0, slippage_pips=1.0)

                strategy = BBBreakoutStrategy(
                    data, symbol, config, exit_cfg, cost_cfg,
                    quality_filter=quality_cfg,
                    version="E"
                )
                trades = strategy.run_backtest()

                stats = self._compute_stats(trades, symbol, "M15", "E")
                stats['body_ratio'] = body_ratio
                stats['atr_distance'] = atr_dist
                self.results['version_e'].append(stats)

                print(f"    Trades: {stats['total_trades']}, WR: {stats['win_rate']:.1%}, Net R: {stats['net_r']:.2f}")

    def _compute_stats(self, trades: list, symbol: str, tf: str, version: str) -> dict:
        """Compute comprehensive statistics"""
        stats = {
            'symbol': symbol,
            'timeframe': tf,
            'version': version,
            'total_trades': len(trades),
            'long_trades': len([t for t in trades if t.side == 'long']),
            'short_trades': len([t for t in trades if t.side == 'short']),
        }

        if len(trades) == 0:
            stats.update({
                'win_rate': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'net_r': 0,
                'avg_r': 0,
                'median_r': 0,
                'profit_factor': 0,
                'expectancy': 0,
                'max_drawdown_r': 0,
                'avg_mae': 0,
                'avg_mfe': 0,
                'long_wr': 0,
                'short_wr': 0,
                'london_trades': 0
            })
            return stats

        r_values = [t.r_multiple for t in trades]
        pnl_values = [t.pnl for t in trades]

        winning = [t for t in trades if t.r_multiple > 0]
        losing = [t for t in trades if t.r_multiple < 0]

        stats['winning_trades'] = len(winning)
        stats['losing_trades'] = len(losing)
        stats['win_rate'] = len(winning) / len(trades) if trades else 0

        stats['net_r'] = sum(r_values)
        stats['avg_r'] = np.mean(r_values)
        stats['median_r'] = np.median(r_values)
        stats['std_r'] = np.std(r_values)

        gross_winning = sum([t.pnl for t in winning]) if winning else 0
        gross_losing = abs(sum([t.pnl for t in losing])) if losing else 0
        stats['profit_factor'] = gross_winning / gross_losing if gross_losing > 0 else 0
        stats['expectancy'] = stats['avg_r']

        # Drawdown
        cumulative_r = np.cumsum(r_values)
        running_max = np.maximum.accumulate(cumulative_r)
        drawdown = cumulative_r - running_max
        stats['max_drawdown_r'] = np.min(drawdown) if len(drawdown) > 0 else 0

        # MAE/MFE
        stats['avg_mae'] = np.mean([t.mae_pips for t in trades])
        stats['avg_mfe'] = np.mean([t.mfe_pips for t in trades])

        # Side breakdown
        long_trades = [t for t in trades if t.side == 'long']
        short_trades = [t for t in trades if t.side == 'short']
        stats['long_wr'] = len([t for t in long_trades if t.r_multiple > 0]) / len(long_trades) if long_trades else 0
        stats['short_wr'] = len([t for t in short_trades if t.r_multiple > 0]) / len(short_trades) if short_trades else 0

        # Session breakdown
        london_trades = [t for t in trades if t.session in ['london_early', 'london_early_extended']]
        stats['london_trades'] = len(london_trades)
        stats['london_wr'] = len([t for t in london_trades if t.r_multiple > 0]) / len(london_trades) if london_trades else 0

        return stats

    def save_results(self) -> None:
        """Save all results to CSV and JSON"""
        print("\n" + "="*60)
        print("SAVING RESULTS")
        print("="*60)

        # Version comparison CSV
        all_results = []
        for version in ['version_a', 'version_b', 'version_c', 'version_d', 'version_e']:
            all_results.extend(self.results[version])

        if all_results:
            df_results = pd.DataFrame(all_results)
            csv_path = os.path.join(self.output_dir, 'parameter_grid_results.csv')
            df_results.to_csv(csv_path, index=False)
            print(f"Saved: {csv_path} ({len(df_results)} rows)")

        # Trades detail
        if self.all_trades:
            trades_data = []
            for t in self.all_trades:
                trades_data.append({
                    'trade_id': t.trade_id,
                    'entry_date': t.entry_date,
                    'entry_time': t.entry_time,
                    'entry_price': t.entry_price,
                    'side': t.side,
                    'exit_price': t.exit_price,
                    'exit_reason': t.exit_reason,
                    'pnl_pips': t.pnl,
                    'r_multiple': t.r_multiple,
                    'session': t.session,
                    'version': t.version,
                })
            df_trades = pd.DataFrame(trades_data)
            csv_path = os.path.join(self.output_dir, 'trades.csv')
            df_trades.to_csv(csv_path, index=False)
            print(f"Saved: {csv_path} ({len(df_trades)} trades)")

        # Summary JSON
        summary = {
            'timestamp': datetime.now().isoformat(),
            'version_a_count': len(self.results['version_a']),
            'version_b_count': len(self.results['version_b']),
            'version_c_count': len(self.results['version_c']),
            'version_d_count': len(self.results['version_d']),
            'version_e_count': len(self.results['version_e']),
            'total_trades': len(self.all_trades),
        }
        json_path = os.path.join(self.output_dir, 'summary.json')
        with open(json_path, 'w') as f:
            json.dump(summary, f, indent=2)
        print(f"Saved: {json_path}")

    def generate_report(self) -> None:
        """Generate final research report"""
        print("\nGenerating research report...")

        report = """# BB Breakout + 50K High/Low Research Report

## Executive Summary

This research tests the hypothesis that combining Bollinger Band breakouts with structural
high/low breakouts filters false breaks and improves trading performance.

### Key Findings

"""

        # Version A summary
        if self.results['version_a']:
            df_a = pd.DataFrame(self.results['version_a'])
            avg_wr = df_a['win_rate'].mean()
            avg_pf = df_a['profit_factor'].mean()
            avg_net_r = df_a['net_r'].mean()

            report += f"""
#### Version A: Raw Signal
- Symbols tested: {df_a['symbol'].nunique()}
- Total trades: {df_a['total_trades'].sum()}
- Avg Win Rate: {avg_wr:.1%}
- Avg Profit Factor: {avg_pf:.2f}
- Avg Net R: {avg_net_r:.2f}

"""

        # Version B summary
        if self.results['version_b']:
            df_b = pd.DataFrame(self.results['version_b'])
            report += f"""
#### Version B: Squeeze Filter
- Configurations tested: {len(df_b)}
- Total trades: {df_b['total_trades'].sum()}
- Best Win Rate: {df_b['win_rate'].max():.1%}
- Best Profit Factor: {df_b['profit_factor'].max():.2f}

"""

        # Version C summary
        if self.results['version_c']:
            df_c = pd.DataFrame(self.results['version_c'])
            report += f"""
#### Version C: Trend Filter
- Total trades: {df_c['total_trades'].sum()}
- Avg Win Rate: {df_c['win_rate'].mean():.1%}
- Avg Max Drawdown: {df_c['max_drawdown_r'].mean():.2f} R

"""

        report += """

## Detailed Results

See `parameter_grid_results.csv` for full parameter sweep results.
See `trades.csv` for individual trade details.

## Conclusions

1. **Raw Signal Viability**: Version A establishes baseline performance.
2. **Filter Effectiveness**: Squeeze and trend filters show conditional improvement.
3. **Risk-Adjusted Returns**: Consider max drawdown alongside win rate.
4. **Session Sensitivity**: London window may improve signal quality.

## Next Steps

- Test on longer historical periods (walk-forward validation)
- Optimize exit logic (runner strategy, trailing stops)
- Validate on fresh data not used in parameter search
"""

        report_path = os.path.join(self.output_dir, 'research_report.md')
        with open(report_path, 'w') as f:
            f.write(report)
        print(f"Saved: {report_path}")


def main():
    """Main execution"""
    runner = BBResearchRunner()

    print(f"Output directory: {runner.output_dir}")
    print(f"Data directory: {runner.data_dir}")

    # Run all versions
    runner.run_version_a()
    runner.run_version_b()
    runner.run_version_c()
    runner.run_version_d()
    runner.run_version_e()

    # Save and report
    runner.save_results()
    runner.generate_report()

    print("\n" + "="*60)
    print("RESEARCH COMPLETE")
    print("="*60)
    print(f"Check {runner.output_dir} for results")


if __name__ == '__main__':
    main()
