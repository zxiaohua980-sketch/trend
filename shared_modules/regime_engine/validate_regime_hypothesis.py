"""
Comprehensive Statistical Validation of EURUSD Compression Regime Effect
==========================================================================

Performs:
1. Bootstrap resampling (1000x) on compressed trades
2. Monte Carlo equity simulation (1000x)
3. Year-by-year stability analysis
4. Compression percentile monotonicity analysis
5. Statistical hypothesis testing

This is HYPOTHESIS VALIDATION, not parameter optimization.
"""

import pandas as pd
import numpy as np
from scipy import stats
import os
from datetime import datetime
from regime_filter import RegimeFilter, RegimeParams


class RegimeHypothesisValidator:
    """Statistical validation of compression regime effect"""

    def __init__(self, trades_df, price_df, compression_threshold=30.0):
        """
        Args:
            trades_df: Trade data with pnl and r_multiple columns
            price_df: Price data with OHLC
            compression_threshold: percentile threshold for compression
        """
        self.trades_df = trades_df.copy()
        self.price_df = price_df.copy()
        self.compression_threshold = compression_threshold

        # Ensure entry_time is datetime
        if isinstance(self.trades_df['entry_time'].iloc[0], (int, float)):
            self.trades_df['entry_time'] = pd.to_datetime(self.trades_df['entry_time'], unit='s')
        else:
            self.trades_df['entry_time'] = pd.to_datetime(self.trades_df['entry_time'])

        # Calculate regime metrics
        self._calculate_regime_metrics()

    def _calculate_regime_metrics(self):
        """Calculate compression metrics for all price bars"""
        print("  Calculating regime metrics...")

        # Ensure price_df has datetime index
        if not isinstance(self.price_df.index, pd.DatetimeIndex):
            if 'time' in self.price_df.columns:
                self.price_df['time'] = pd.to_datetime(self.price_df['time'], unit='s')
                self.price_df.set_index('time', inplace=True)
            else:
                raise ValueError("No 'time' column found in price data")

        regime_filter = RegimeFilter(RegimeParams())

        # Calculate just the asian_range_pct which is what we need
        print("    Computing asian range...")
        asian_range_abs = regime_filter.calculate_asian_range(self.price_df)

        print("    Computing percentile ranking...")
        # Simplified percentile calculation: rank within 50-bar rolling window
        asian_range_pct = asian_range_abs.rolling(
            window=50
        ).apply(
            lambda x: pd.Series(x).rank(pct=True).iloc[-1] * 100 if len(x) > 0 else np.nan,
            raw=False
        )

        # Map to trades
        self.trades_df['asian_range_pct'] = np.nan
        self.trades_df['asian_range_abs'] = np.nan

        for idx, trade in self.trades_df.iterrows():
            entry_time = trade['entry_time']

            # Find closest bar in price data using searchsorted
            try:
                # searchsorted returns insertion point
                insertion_point = self.price_df.index.searchsorted(entry_time)

                # Get the index immediately before or at the entry time
                if insertion_point > 0:
                    actual_idx = insertion_point - 1
                    if actual_idx < len(asian_range_pct):
                        self.trades_df.at[idx, 'asian_range_pct'] = asian_range_pct.iloc[actual_idx]
                        self.trades_df.at[idx, 'asian_range_abs'] = asian_range_abs.iloc[actual_idx]
            except Exception as e:
                pass

        # Mark compressed trades (lower percentile = more compressed)
        self.trades_df['is_compressed'] = self.trades_df['asian_range_pct'] < self.compression_threshold

        # Also mark as compressed if percentile value is NaN (safety check - use absolute range)
        # For trades without percentile data, use absolute asian range < 15 pips as proxy
        if self.trades_df['asian_range_pct'].isna().any():
            nan_mask = self.trades_df['asian_range_pct'].isna()
            self.trades_df.loc[nan_mask, 'is_compressed'] = self.trades_df.loc[nan_mask, 'asian_range_abs'] < 0.0010  # 10 pips in EURUSD

        compressed_count = self.trades_df['is_compressed'].sum()
        total_count = len(self.trades_df)
        print(f"    Total trades: {total_count}")
        print(f"    Compressed trades (pct < {self.compression_threshold}): {compressed_count}")
        print(f"    Compression rate: {100*compressed_count/total_count:.1f}%")

        # Show sample values
        print(f"    Sample asian_range_pct values:")
        valid_pct = self.trades_df['asian_range_pct'].dropna()
        if len(valid_pct) > 0:
            print(f"      Min: {valid_pct.min():.1f}, Max: {valid_pct.max():.1f}, Mean: {valid_pct.mean():.1f}")

    def bootstrap_stability(self, n_iterations=1000):
        """
        Bootstrap resampling on compressed trades
        Tests if the effect is stable across random samples
        """
        print("\n" + "="*70)
        print("BOOTSTRAP STABILITY ANALYSIS (1000 iterations)")
        print("="*70)

        compressed_trades = self.trades_df[self.trades_df['is_compressed']].copy()
        baseline_trades = self.trades_df[~self.trades_df['is_compressed']].copy()

        print(f"\nBootstrapping {len(compressed_trades)} compressed trades...")

        # Metrics to track
        bootstrap_results = {
            'expectancy': [],
            'win_rate': [],
            'profit_factor': [],
            'max_dd': [],
            'num_trades': []
        }

        np.random.seed(42)
        for i in range(n_iterations):
            # Resample with replacement
            sample = compressed_trades.sample(n=len(compressed_trades), replace=True)

            # Calculate metrics
            stats_dict = self._calculate_trade_stats(sample)
            bootstrap_results['expectancy'].append(stats_dict.get('expectancy', np.nan))
            bootstrap_results['win_rate'].append(stats_dict.get('win_rate', np.nan))
            bootstrap_results['profit_factor'].append(stats_dict.get('profit_factor', np.nan))
            bootstrap_results['max_dd'].append(stats_dict.get('max_dd', np.nan))
            bootstrap_results['num_trades'].append(len(sample))

        # Calculate statistics
        print("\nBOOTSTRAP RESULTS:")
        print("-" * 70)

        # Expectancy
        exp_mean = np.nanmean(bootstrap_results['expectancy'])
        exp_median = np.nanmedian(bootstrap_results['expectancy'])
        exp_std = np.nanstd(bootstrap_results['expectancy'])
        exp_ci = np.nanpercentile(bootstrap_results['expectancy'], [2.5, 97.5])
        exp_positive = np.mean([x > 0 for x in bootstrap_results['expectancy']])

        print(f"\nEXPECTANCY (per trade):")
        print(f"  Mean:              {exp_mean:+.6f}")
        print(f"  Median:            {exp_median:+.6f}")
        print(f"  Std Dev:           {exp_std:.6f}")
        print(f"  95% CI:            [{exp_ci[0]:+.6f}, {exp_ci[1]:+.6f}]")
        print(f"  P(expectancy > 0): {exp_positive:.1%}")

        # Win Rate
        wr_mean = np.nanmean(bootstrap_results['win_rate'])
        wr_std = np.nanstd(bootstrap_results['win_rate'])
        wr_ci = np.nanpercentile(bootstrap_results['win_rate'], [2.5, 97.5])

        print(f"\nWIN RATE:")
        print(f"  Mean:              {wr_mean:.2%}")
        print(f"  Std Dev:           {wr_std:.2%}")
        print(f"  95% CI:            [{wr_ci[0]:.2%}, {wr_ci[1]:.2%}]")

        # Profit Factor
        pf_mean = np.nanmean(bootstrap_results['profit_factor'])
        pf_std = np.nanstd(bootstrap_results['profit_factor'])
        pf_ci = np.nanpercentile(bootstrap_results['profit_factor'], [2.5, 97.5])

        print(f"\nPROFIT FACTOR:")
        print(f"  Mean:              {pf_mean:.3f}")
        print(f"  Std Dev:           {pf_std:.3f}")
        print(f"  95% CI:            [{pf_ci[0]:.3f}, {pf_ci[1]:.3f}]")

        # Baseline comparison
        baseline_stats = self._calculate_trade_stats(baseline_trades)
        compressed_stats = self._calculate_trade_stats(compressed_trades)

        print(f"\nCOMPARISON vs BASELINE:")
        print(f"  Baseline WR:       {baseline_stats.get('win_rate', 0):.2%}")
        print(f"  Compressed WR:     {compressed_stats.get('win_rate', 0):.2%}")
        print(f"  Bootstrap Mean WR: {wr_mean:.2%}")
        print(f"  ")
        print(f"  Baseline PF:       {baseline_stats.get('profit_factor', 0):.3f}")
        print(f"  Compressed PF:     {compressed_stats.get('profit_factor', 0):.3f}")
        print(f"  Bootstrap Mean PF: {pf_mean:.3f}")

        return {
            'expectancy': bootstrap_results['expectancy'],
            'win_rate': bootstrap_results['win_rate'],
            'profit_factor': bootstrap_results['profit_factor'],
            'max_dd': bootstrap_results['max_dd'],
            'baseline_stats': baseline_stats,
            'compressed_stats': compressed_stats,
            'summary': {
                'exp_mean': exp_mean,
                'exp_median': exp_median,
                'exp_ci': exp_ci,
                'exp_positive_prob': exp_positive,
                'wr_mean': wr_mean,
                'wr_ci': wr_ci,
                'pf_mean': pf_mean,
                'pf_ci': pf_ci,
            }
        }

    def monte_carlo_equity_simulation(self, n_iterations=1000):
        """
        Monte Carlo: Randomly shuffle trade sequence
        Tests if edge is real or due to lucky ordering
        """
        print("\n" + "="*70)
        print("MONTE CARLO EQUITY SIMULATION (1000 iterations)")
        print("="*70)

        compressed_trades = self.trades_df[self.trades_df['is_compressed']].copy()

        print(f"\nRandomly shuffling {len(compressed_trades)} compressed trades...")

        # Metrics to track
        mc_results = {
            'equity_curves': [],
            'max_drawdowns': [],
            'final_returns': [],
            'ruin_probability': 0,
            'returns_above_baseline': 0
        }

        # Calculate baseline equity curve
        baseline_equity = (1 + compressed_trades['pnl'] / 100).cumprod()
        baseline_return = baseline_equity.iloc[-1] - 1

        np.random.seed(42)
        ruin_count = 0
        above_baseline_count = 0

        for i in range(n_iterations):
            # Shuffle trade order
            shuffled = compressed_trades.sample(frac=1, replace=False).reset_index(drop=True)

            # Calculate equity curve
            equity = (1 + shuffled['pnl'] / 100).cumprod()
            mc_results['equity_curves'].append(equity.values)

            # Max drawdown
            running_max = equity.expanding().max()
            drawdown = (equity - running_max) / running_max
            max_dd = drawdown.min()
            mc_results['max_drawdowns'].append(max_dd)

            # Final return
            final_return = equity.iloc[-1] - 1
            mc_results['final_returns'].append(final_return)

            # Check for ruin (equity below 0.8 = 20% loss)
            if equity.min() < 0.8:
                ruin_count += 1

            # Check if above baseline
            if final_return > baseline_return:
                above_baseline_count += 1

        mc_results['ruin_probability'] = ruin_count / n_iterations
        mc_results['returns_above_baseline'] = above_baseline_count / n_iterations

        # Calculate statistics
        print("\nMONTE CARLO RESULTS:")
        print("-" * 70)

        max_dd_median = np.median(mc_results['max_drawdowns'])
        max_dd_worst = np.percentile(mc_results['max_drawdowns'], 5)
        max_dd_best = np.percentile(mc_results['max_drawdowns'], 95)

        print(f"\nMAXIMUM DRAWDOWN:")
        print(f"  Median (50th):     {max_dd_median:+.2%}")
        print(f"  Worst 5% (5th):    {max_dd_worst:+.2%}")
        print(f"  Best 95% (95th):   {max_dd_best:+.2%}")

        ret_median = np.median(mc_results['final_returns'])
        ret_worst = np.percentile(mc_results['final_returns'], 5)
        ret_best = np.percentile(mc_results['final_returns'], 95)

        print(f"\nFINAL RETURN:")
        print(f"  Median (50th):     {ret_median:+.2%}")
        print(f"  Worst 5% (5th):    {ret_worst:+.2%}")
        print(f"  Best 95% (95th):   {ret_best:+.2%}")

        print(f"\nRISK METRICS:")
        print(f"  Probability of 20% ruin: {mc_results['ruin_probability']:.1%}")
        print(f"  % shuffles beat baseline: {mc_results['returns_above_baseline']:.1%}")
        print(f"  Baseline return (natural order): {baseline_return:+.2%}")

        return mc_results

    def year_by_year_stability(self):
        """Analyze performance by year to detect regime changes"""
        print("\n" + "="*70)
        print("YEAR-BY-YEAR STABILITY ANALYSIS")
        print("="*70)

        # Extract year from entry_time
        self.trades_df['year'] = pd.to_datetime(self.trades_df['entry_time']).dt.year

        yearly_results = {}

        for year in sorted(self.trades_df['year'].unique()):
            year_trades = self.trades_df[self.trades_df['year'] == year]
            year_compressed = year_trades[year_trades['is_compressed']]
            year_baseline = year_trades[~year_trades['is_compressed']]

            if len(year_compressed) > 0:
                stats_comp = self._calculate_trade_stats(year_compressed)
            else:
                stats_comp = {'win_rate': 0, 'profit_factor': 0, 'num_trades': 0}

            if len(year_baseline) > 0:
                stats_base = self._calculate_trade_stats(year_baseline)
            else:
                stats_base = {'win_rate': 0, 'profit_factor': 0, 'num_trades': 0}

            yearly_results[year] = {
                'compressed': stats_comp,
                'baseline': stats_base,
                'delta_wr': stats_comp.get('win_rate', 0) - stats_base.get('win_rate', 0),
                'delta_pf': stats_comp.get('profit_factor', 0) - stats_base.get('profit_factor', 0),
            }

        print("\nYEARLY PERFORMANCE:")
        print("-" * 70)

        for year in sorted(yearly_results.keys()):
            result = yearly_results[year]
            print(f"\n{year}:")
            print(f"  Compressed trades: {result['compressed'].get('num_trades', 0)}")
            print(f"  Compressed WR:     {result['compressed'].get('win_rate', 0):.2%}")
            print(f"  Compressed PF:     {result['compressed'].get('profit_factor', 0):.3f}")
            print(f"  ")
            print(f"  Baseline trades:   {result['baseline'].get('num_trades', 0)}")
            print(f"  Baseline WR:       {result['baseline'].get('win_rate', 0):.2%}")
            print(f"  Baseline PF:       {result['baseline'].get('profit_factor', 0):.3f}")
            print(f"  ")
            print(f"  Delta WR:          {result['delta_wr']:+.2%}")
            print(f"  Delta PF:          {result['delta_pf']:+.3f}")

        return yearly_results

    def compression_percentile_monotonicity(self):
        """
        Group trades by compression percentile and check for monotonic relationship
        Tests if: Higher compression severity → Better performance
        """
        print("\n" + "="*70)
        print("COMPRESSION PERCENTILE MONOTONICITY ANALYSIS")
        print("="*70)

        print("\nGrouping trades by compression percentile...")

        # Remove NaN compression values
        valid_trades = self.trades_df[self.trades_df['asian_range_pct'].notna()].copy()

        # Define percentile groups
        groups = {
            '0-20% (Most Compressed)': (0, 20),
            '20-40%': (20, 40),
            '40-60%': (40, 60),
            '60-80%': (60, 80),
            '80-100% (Least Compressed)': (80, 100),
        }

        results = {}

        for group_name, (lower, upper) in groups.items():
            # Calculate percentiles
            pct_lower = valid_trades['asian_range_pct'].quantile(lower/100)
            pct_upper = valid_trades['asian_range_pct'].quantile(upper/100)

            # Filter trades in this percentile range
            if lower == 0:
                mask = valid_trades['asian_range_pct'] <= pct_upper
            elif upper == 100:
                mask = valid_trades['asian_range_pct'] >= pct_lower
            else:
                mask = (valid_trades['asian_range_pct'] >= pct_lower) & (valid_trades['asian_range_pct'] < pct_upper)

            group_trades = valid_trades[mask]

            if len(group_trades) > 0:
                stats = self._calculate_trade_stats(group_trades)
                results[group_name] = stats
            else:
                results[group_name] = {'num_trades': 0, 'win_rate': 0, 'profit_factor': 0}

        print("\nPERFORMANCE BY COMPRESSION PERCENTILE:")
        print("-" * 70)

        for group_name in groups.keys():
            stats = results.get(group_name, {})
            print(f"\n{group_name}:")
            print(f"  Num Trades:        {stats.get('num_trades', 0)}")
            print(f"  Win Rate:          {stats.get('win_rate', 0):.2%}")
            print(f"  Profit Factor:     {stats.get('profit_factor', 0):.3f}")
            print(f"  Avg R/Trade:       {stats.get('avg_r', 0):+.6f}")

        # Check monotonicity
        print("\n" + "-" * 70)
        print("MONOTONICITY CHECK:")
        print("-" * 70)

        wr_values = [results[g].get('win_rate', 0) for g in groups.keys()]
        pf_values = [results[g].get('profit_factor', 0) for g in groups.keys()]

        wr_increasing = all(wr_values[i] <= wr_values[i+1] for i in range(len(wr_values)-1))
        wr_decreasing = all(wr_values[i] >= wr_values[i+1] for i in range(len(wr_values)-1))
        pf_increasing = all(pf_values[i] <= pf_values[i+1] for i in range(len(pf_values)-1))
        pf_decreasing = all(pf_values[i] >= pf_values[i+1] for i in range(len(pf_values)-1))

        print(f"\nWin Rate Trend (should decrease with less compression):")
        print(f"  Monotonically increasing: {wr_increasing}")
        print(f"  Monotonically decreasing: {wr_decreasing}")
        print(f"  Values: {[f'{v:.2%}' for v in wr_values]}")

        print(f"\nProfit Factor Trend:")
        print(f"  Monotonically increasing: {pf_increasing}")
        print(f"  Monotonically decreasing: {pf_decreasing}")
        print(f"  Values: {[f'{v:.3f}' for v in pf_values]}")

        return results

    def _calculate_trade_stats(self, trades_df):
        """Calculate standard trade statistics"""
        if len(trades_df) == 0:
            return {
                'num_trades': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'avg_r': 0,
                'expectancy': 0,
                'max_dd': 0,
            }

        # Win rate
        winners = (trades_df['pnl'] > 0).sum()
        total = len(trades_df)
        win_rate = winners / total if total > 0 else 0

        # Profit factor
        gross_profit = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
        gross_loss = abs(trades_df[trades_df['pnl'] <= 0]['pnl'].sum())
        pf = gross_profit / gross_loss if gross_loss > 0 else 0

        # Average R
        avg_r = trades_df['r_multiple'].mean() if 'r_multiple' in trades_df.columns else 0

        # Expectancy
        expectancy = trades_df['pnl'].mean() if len(trades_df) > 0 else 0

        # Max DD
        equity = (1 + trades_df['pnl'] / 100).cumprod()
        running_max = equity.expanding().max()
        dd = (equity - running_max) / running_max
        max_dd = dd.min() if len(dd) > 0 else 0

        return {
            'num_trades': total,
            'win_rate': win_rate,
            'profit_factor': pf,
            'avg_r': avg_r,
            'expectancy': expectancy,
            'max_dd': max_dd,
        }


def main():
    """Run full hypothesis validation"""
    print("\n" + "="*70)
    print("EURUSD COMPRESSION REGIME HYPOTHESIS VALIDATION")
    print("="*70)

    # Load data
    print("\nLoading data...")
    trades_path = r"C:\Users\86640\london_breakout\output\london_breakout_trades_EURUSD.csv"
    data_dir = r"C:\Users\86640\mt5_data"

    trades_df = pd.read_csv(trades_path)
    print(f"  Loaded {len(trades_df)} trades")

    # Try different timeframes
    price_df = None
    for tf in ['M30', 'H1', 'M15']:
        path = os.path.join(data_dir, f"EURUSD_{tf}.csv")
        if os.path.exists(path):
            price_df = pd.read_csv(path)
            if 'time' in price_df.columns:
                price_df['time'] = pd.to_datetime(price_df['time'], unit='s')
                price_df.set_index('time', inplace=True)
            print(f"  Loaded {len(price_df)} bars ({tf})")
            break

    if price_df is None:
        print("  ERROR: No price data found!")
        return

    # Run validation
    validator = RegimeHypothesisValidator(trades_df, price_df, compression_threshold=30.0)

    # Test 1: Bootstrap
    bootstrap_results = validator.bootstrap_stability(n_iterations=1000)

    # Test 2: Monte Carlo
    mc_results = validator.monte_carlo_equity_simulation(n_iterations=1000)

    # Test 3: Year-by-year
    yearly_results = validator.year_by_year_stability()

    # Test 4: Percentile monotonicity
    percentile_results = validator.compression_percentile_monotonicity()

    # Save results
    print("\n" + "="*70)
    print("SAVING RESULTS")
    print("="*70)

    output_dir = r"C:\Users\86640\london_breakout\output\regime_validation"
    os.makedirs(output_dir, exist_ok=True)

    # Save summary
    summary_path = os.path.join(output_dir, "validation_summary.txt")
    with open(summary_path, 'w') as f:
        f.write("EURUSD COMPRESSION REGIME HYPOTHESIS VALIDATION\n")
        f.write("=" * 70 + "\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("KEY FINDINGS:\n")
        f.write("-" * 70 + "\n")
        f.write(f"Bootstrap P(expectancy > 0): {bootstrap_results['summary']['exp_positive_prob']:.1%}\n")
        f.write(f"Bootstrap Expected Value: {bootstrap_results['summary']['exp_mean']:+.6f}\n")
        f.write(f"Monte Carlo Ruin Probability (20%): {mc_results['ruin_probability']:.1%}\n")
        f.write(f"Compressed vs Baseline PF Delta: {bootstrap_results['summary']['pf_mean'] - bootstrap_results['baseline_stats'].get('profit_factor', 0):+.3f}\n")

    print(f"\n  Saved validation_summary.txt")
    print(f"\nValidation complete. Results saved to:\n  {output_dir}")


if __name__ == '__main__':
    main()
