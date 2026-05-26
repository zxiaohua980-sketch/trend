"""
Main research script for Asian Compression Regime Filter
Executes complete analysis pipeline:
1. Load strategy trades and price data
2. Calculate regime metrics
3. Compare regime-conditional performance (baseline vs compressed-only vs excluding)
4. Analyze runner extraction
5. Walk-forward stability testing
6. Generate comprehensive reports
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime, timedelta
from typing import Dict, Tuple, List
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')

from regime_filter import RegimeFilter, RegimeParams, RegimeConditionalBacktest


class RegimeFilterResearch:
    """Complete regime filter research pipeline"""

    def __init__(self, data_dir: str, output_dir: str):
        self.data_dir = data_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        self.regime_filter = RegimeFilter(RegimeParams())
        self.backtest = RegimeConditionalBacktest(self.regime_filter)

    def load_strategy_trades(self, symbol: str) -> pd.DataFrame:
        """Load trades from existing strategy output"""
        trades_path = os.path.join(
            self.output_dir.replace('output', ''),
            'output',
            f'london_breakout_trades_{symbol}.csv'
        )

        if not os.path.exists(trades_path):
            print(f"  WARNING: Trade file not found: {trades_path}")
            return pd.DataFrame()

        df = pd.read_csv(trades_path)
        if 'entry_time' in df.columns:
            df['entry_time'] = pd.to_datetime(df['entry_time'], unit='s')
        if 'exit_time' in df.columns:
            df['exit_time'] = pd.to_datetime(df['exit_time'], unit='s')

        return df

    def load_price_data(self, symbol: str, timeframe: str = "M30") -> pd.DataFrame:
        """Load OHLC price data"""
        # Try different timeframes
        for tf in [timeframe, "H1", "M15"]:
            csv_path = os.path.join(self.data_dir, f"{symbol}_{tf}.csv")
            if os.path.exists(csv_path):
                print(f"  Loaded {symbol} {tf}")
                df = pd.read_csv(csv_path)

                if 'time' in df.columns:
                    df['time'] = pd.to_datetime(df['time'], unit='s')
                    df.set_index('time', inplace=True)
                elif isinstance(df.index, pd.DatetimeIndex):
                    pass
                else:
                    # Try to parse first column as datetime
                    df.iloc[:, 0] = pd.to_datetime(df.iloc[:, 0], unit='s', errors='coerce')
                    df.set_index(df.columns[0], inplace=True)

                return df

        print(f"  ERROR: No price data found for {symbol}")
        return pd.DataFrame()

    def run_single_symbol_analysis(
        self,
        symbol: str,
        compression_threshold: float = 30.0
    ) -> Dict:
        """Run complete analysis for one symbol"""
        print(f"\n{'='*60}")
        print(f"ANALYZING {symbol}")
        print(f"{'='*60}")

        trades = self.load_strategy_trades(symbol)
        price_df = self.load_price_data(symbol)

        if len(trades) == 0 or len(price_df) == 0:
            print(f"  SKIP: Insufficient data")
            return {'symbol': symbol, 'status': 'insufficient_data'}

        # Calculate regime metrics
        print(f"\n[1] Calculating regime metrics...")
        metrics = self.regime_filter.calculate_compression_metrics(price_df)

        # Add metrics to price_df for reference
        for name, series in metrics.items():
            price_df[name] = series

        # Condition trades on regime
        print(f"[2] Conditioning trades on regime (threshold={compression_threshold}%)...")
        compressed_trades, excluding_trades = self.backtest.condition_trades(
            trades,
            price_df,
            compression_threshold=compression_threshold
        )

        print(f"  Total trades: {len(trades)}")
        print(f"  Compressed days: {len(compressed_trades)}")
        print(f"  Excluding compressed: {len(excluding_trades)}")

        # Compare performance
        print(f"[3] Comparing regime-conditional performance...")
        perf_comparison = self.backtest.compare_regime_performance(
            trades,
            price_df,
            compression_threshold=compression_threshold
        )

        # Runner analysis
        print(f"[4] Analyzing runner extraction...")
        runner_analysis = self._analyze_runner_extraction(trades, compressed_trades, excluding_trades)

        # MAE/MFE analysis
        print(f"[5] Analyzing MAE/MFE distribution...")
        mae_mfe_analysis = self._analyze_mae_mfe(trades, compressed_trades, excluding_trades)

        # Trend analysis
        print(f"[6] Analyzing trend characteristics...")
        trend_analysis = self._analyze_trends(trades, compressed_trades, excluding_trades)

        # Walk-forward analysis
        print(f"[7] Running walk-forward stability test...")
        wf_analysis = self._walk_forward_analysis(
            trades,
            price_df,
            compression_threshold=compression_threshold
        )

        # Yearly stability
        print(f"[8] Analyzing yearly stability...")
        yearly_analysis = self._yearly_stability_analysis(
            trades,
            price_df,
            compression_threshold=compression_threshold
        )

        # Compression percentile sensitivity
        print(f"[9] Analyzing compression percentile sensitivity...")
        percentile_analysis = self._compression_percentile_analysis(
            trades,
            price_df
        )

        result = {
            'symbol': symbol,
            'num_total_trades': len(trades),
            'num_compressed_trades': len(compressed_trades),
            'num_excluding_trades': len(excluding_trades),
            'performance_comparison': perf_comparison,
            'runner_analysis': runner_analysis,
            'mae_mfe_analysis': mae_mfe_analysis,
            'trend_analysis': trend_analysis,
            'walk_forward': wf_analysis,
            'yearly_stability': yearly_analysis,
            'percentile_analysis': percentile_analysis,
        }

        return result

    def _analyze_runner_extraction(
        self,
        total_trades: pd.DataFrame,
        compressed_trades: pd.DataFrame,
        excluding_trades: pd.DataFrame
    ) -> Dict:
        """Analyze runner extraction effectiveness"""
        results = {}

        for name, trades_df in [
            ('total', total_trades),
            ('compressed', compressed_trades),
            ('excluding', excluding_trades),
        ]:
            if len(trades_df) == 0:
                results[name] = {
                    'trend_day_freq': 0,
                    'gt_3r_freq': 0,
                    'gt_5r_freq': 0,
                    'avg_runner_size': 0,
                    'max_runner': 0,
                }
                continue

            r_vals = trades_df['r_multiple']

            trend_days = len(r_vals[r_vals > 1.5])
            gt_3r = len(r_vals[r_vals > 3])
            gt_5r = len(r_vals[r_vals > 5])

            runner_trades = trades_df[trades_df['r_multiple'] > 3]

            results[name] = {
                'trend_day_freq': trend_days / len(trades_df) if len(trades_df) > 0 else 0,
                'gt_3r_freq': gt_3r / len(trades_df) if len(trades_df) > 0 else 0,
                'gt_5r_freq': gt_5r / len(trades_df) if len(trades_df) > 0 else 0,
                'avg_runner_size': r_vals[r_vals > 3].mean() if len(runner_trades) > 0 else 0,
                'max_runner': r_vals.max() if len(r_vals) > 0 else 0,
                'runner_survival_rate': len(runner_trades) / len(trades_df) if len(trades_df) > 0 else 0,
            }

        return results

    def _analyze_mae_mfe(
        self,
        total_trades: pd.DataFrame,
        compressed_trades: pd.DataFrame,
        excluding_trades: pd.DataFrame
    ) -> Dict:
        """Analyze MAE/MFE characteristics"""
        results = {}

        for name, trades_df in [
            ('total', total_trades),
            ('compressed', compressed_trades),
            ('excluding', excluding_trades),
        ]:
            if len(trades_df) == 0 or 'mae' not in trades_df.columns:
                results[name] = {}
                continue

            mae = trades_df['mae'].abs()
            mfe = trades_df['mfe'].abs()

            results[name] = {
                'avg_mae': mae.mean() if len(mae) > 0 else 0,
                'avg_mfe': mfe.mean() if len(mfe) > 0 else 0,
                'mae_mfe_ratio': (
                    mfe.mean() / mae.mean() if mae.mean() != 0 else 0
                ),
                'median_mae': mae.median(),
                'median_mfe': mfe.median(),
            }

        return results

    def _analyze_trends(
        self,
        total_trades: pd.DataFrame,
        compressed_trades: pd.DataFrame,
        excluding_trades: pd.DataFrame
    ) -> Dict:
        """Analyze trend characteristics"""
        results = {}

        for name, trades_df in [
            ('total', total_trades),
            ('compressed', compressed_trades),
            ('excluding', excluding_trades),
        ]:
            if len(trades_df) == 0:
                results[name] = {}
                continue

            r_vals = trades_df['r_multiple']
            pnl = trades_df['pnl']

            results[name] = {
                'win_count': len(pnl[pnl > 0]),
                'loss_count': len(pnl[pnl < 0]),
                'avg_win_r': r_vals[r_vals > 0].mean() if len(r_vals[r_vals > 0]) > 0 else 0,
                'avg_loss_r': r_vals[r_vals < 0].mean() if len(r_vals[r_vals < 0]) > 0 else 0,
                'largest_win_r': r_vals.max(),
                'largest_loss_r': r_vals.min(),
                'consecutive_win_max': self._max_consecutive_wins(pnl),
                'consecutive_loss_max': self._max_consecutive_losses(pnl),
            }

        return results

    def _max_consecutive_wins(self, pnl_series: pd.Series) -> int:
        """Calculate max consecutive winning trades"""
        if len(pnl_series) == 0:
            return 0
        wins = (pnl_series > 0).astype(int)
        max_streak = 0
        current_streak = 0
        for w in wins:
            if w == 1:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0
        return max_streak

    def _max_consecutive_losses(self, pnl_series: pd.Series) -> int:
        """Calculate max consecutive losing trades"""
        if len(pnl_series) == 0:
            return 0
        losses = (pnl_series < 0).astype(int)
        max_streak = 0
        current_streak = 0
        for l in losses:
            if l == 1:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 0
        return max_streak

    def _walk_forward_analysis(
        self,
        trades: pd.DataFrame,
        price_df: pd.DataFrame,
        compression_threshold: float = 30.0,
        window_size: int = 3  # months
    ) -> Dict:
        """Run walk-forward analysis with rolling windows"""
        if 'entry_time' not in trades.columns:
            return {}

        trades = trades.copy()
        trades['entry_time'] = pd.to_datetime(trades['entry_time'])
        trades = trades.sort_values('entry_time')

        results = []
        start_date = trades['entry_time'].min()
        end_date = trades['entry_time'].max()

        current_date = start_date
        while current_date < end_date:
            window_end = current_date + timedelta(days=30*window_size)

            window_trades = trades[
                (trades['entry_time'] >= current_date) &
                (trades['entry_time'] < window_end)
            ]

            if len(window_trades) > 5:
                compressed, excluding = self.backtest.condition_trades(
                    window_trades,
                    price_df,
                    compression_threshold=compression_threshold
                )

                baseline_stats = self.backtest._calculate_trade_stats(window_trades)
                compressed_stats = self.backtest._calculate_trade_stats(compressed)
                excluding_stats = self.backtest._calculate_trade_stats(excluding)

                results.append({
                    'period': f"{current_date.date()} to {window_end.date()}",
                    'baseline_wr': baseline_stats.get('win_rate', 0),
                    'compressed_wr': compressed_stats.get('win_rate', 0),
                    'excluding_wr': excluding_stats.get('win_rate', 0),
                    'baseline_pf': baseline_stats.get('profit_factor', 0),
                    'compressed_pf': compressed_stats.get('profit_factor', 0),
                    'excluding_pf': excluding_stats.get('profit_factor', 0),
                })

            current_date = window_end

        return {'walk_forward_windows': results}

    def _yearly_stability_analysis(
        self,
        trades: pd.DataFrame,
        price_df: pd.DataFrame,
        compression_threshold: float = 30.0
    ) -> Dict:
        """Analyze regime effect across different years"""
        if 'entry_time' not in trades.columns:
            return {}

        trades = trades.copy()
        trades['entry_time'] = pd.to_datetime(trades['entry_time'])
        trades['year'] = trades['entry_time'].dt.year

        results = []

        for year in sorted(trades['year'].unique()):
            year_trades = trades[trades['year'] == year]

            if len(year_trades) > 5:
                compressed, excluding = self.backtest.condition_trades(
                    year_trades,
                    price_df,
                    compression_threshold=compression_threshold
                )

                baseline_stats = self.backtest._calculate_trade_stats(year_trades)
                compressed_stats = self.backtest._calculate_trade_stats(compressed)
                excluding_stats = self.backtest._calculate_trade_stats(excluding)

                results.append({
                    'year': year,
                    'num_trades': len(year_trades),
                    'num_compressed': len(compressed),
                    'num_excluding': len(excluding),
                    'baseline_wr': baseline_stats.get('win_rate', 0),
                    'compressed_wr': compressed_stats.get('win_rate', 0),
                    'excluding_wr': excluding_stats.get('win_rate', 0),
                    'baseline_pf': baseline_stats.get('profit_factor', 0),
                    'compressed_pf': compressed_stats.get('profit_factor', 0),
                    'baseline_avg_r': baseline_stats.get('avg_r', 0),
                    'compressed_avg_r': compressed_stats.get('avg_r', 0),
                })

        return {'yearly_results': results}

    def _compression_percentile_analysis(
        self,
        trades: pd.DataFrame,
        price_df: pd.DataFrame,
        percentile_levels: List[float] = None
    ) -> Dict:
        """Test different compression percentile thresholds"""
        if percentile_levels is None:
            percentile_levels = [10, 20, 30, 40, 50]

        metrics = self.regime_filter.calculate_compression_metrics(price_df)
        asian_pct = metrics['asian_range_pct'].dropna()

        results = []

        for pct_level in percentile_levels:
            compressed_trades, excluding_trades = self.backtest.condition_trades(
                trades,
                price_df,
                compression_threshold=pct_level
            )

            if len(compressed_trades) > 0:
                compressed_stats = self.backtest._calculate_trade_stats(compressed_trades)
            else:
                compressed_stats = {}

            baseline_stats = self.backtest._calculate_trade_stats(trades)

            delta_wr = (
                compressed_stats.get('win_rate', 0) -
                baseline_stats.get('win_rate', 0)
            )
            delta_pf = (
                compressed_stats.get('profit_factor', 0) -
                baseline_stats.get('profit_factor', 0)
            )

            results.append({
                'percentile_threshold': pct_level,
                'num_compressed': len(compressed_trades),
                'pct_of_total': len(compressed_trades) / len(trades) if len(trades) > 0 else 0,
                'compressed_wr': compressed_stats.get('win_rate', 0),
                'compressed_pf': compressed_stats.get('profit_factor', 0),
                'delta_wr': delta_wr,
                'delta_pf': delta_pf,
            })

        return {'percentile_results': results}

    def run_all_symbols(
        self,
        symbols: List[str] = None,
        compression_threshold: float = 30.0
    ) -> Dict[str, Dict]:
        """Run analysis for all symbols"""
        if symbols is None:
            symbols = ['EURUSD', 'USDCAD', 'GBPUSD']

        all_results = {}

        for symbol in symbols:
            result = self.run_single_symbol_analysis(
                symbol,
                compression_threshold=compression_threshold
            )
            all_results[symbol] = result

        return all_results

    def save_results_to_csv(self, all_results: Dict[str, Dict], output_dir: str = None):
        """Save results to multiple CSV files"""
        if output_dir is None:
            output_dir = self.output_dir

        # 1. Conditional Performance Summary
        perf_data = []
        for symbol, result in all_results.items():
            if 'performance_comparison' not in result:
                continue

            perf = result['performance_comparison']
            baseline = perf.get('baseline', {})
            compressed = perf.get('compressed_only', {})
            excluding = perf.get('excluding_compressed', {})

            perf_data.append({
                'symbol': symbol,
                'baseline_wr': baseline.get('win_rate', 0),
                'compressed_wr': compressed.get('win_rate', 0),
                'excluding_wr': excluding.get('win_rate', 0),
                'compressed_wr_delta': compressed.get('win_rate', 0) - baseline.get('win_rate', 0),
                'baseline_pf': baseline.get('profit_factor', 0),
                'compressed_pf': compressed.get('profit_factor', 0),
                'compressed_pf_delta': compressed.get('profit_factor', 0) - baseline.get('profit_factor', 0),
                'baseline_avg_r': baseline.get('avg_r', 0),
                'compressed_avg_r': compressed.get('avg_r', 0),
                'baseline_trades': result.get('num_total_trades', 0),
                'compressed_trades': result.get('num_compressed_trades', 0),
            })

        if perf_data:
            perf_df = pd.DataFrame(perf_data)
            perf_df.to_csv(
                os.path.join(output_dir, 'conditional_performance_by_regime.csv'),
                index=False
            )
            print(f"  Saved conditional_performance_by_regime.csv")

        # 2. Runner Analysis
        runner_data = []
        for symbol, result in all_results.items():
            if 'runner_analysis' not in result:
                continue

            runner = result['runner_analysis']
            for regime_type in ['total', 'compressed', 'excluding']:
                if regime_type in runner:
                    r_stats = runner[regime_type]
                    runner_data.append({
                        'symbol': symbol,
                        'regime': regime_type,
                        'trend_day_freq': r_stats.get('trend_day_freq', 0),
                        'gt_3r_freq': r_stats.get('gt_3r_freq', 0),
                        'gt_5r_freq': r_stats.get('gt_5r_freq', 0),
                        'avg_runner_size': r_stats.get('avg_runner_size', 0),
                        'max_runner': r_stats.get('max_runner', 0),
                    })

        if runner_data:
            runner_df = pd.DataFrame(runner_data)
            runner_df.to_csv(
                os.path.join(output_dir, 'runner_analysis.csv'),
                index=False
            )
            print(f"  Saved runner_analysis.csv")

        # 3. Yearly Stability
        yearly_data = []
        for symbol, result in all_results.items():
            if 'yearly_stability' not in result:
                continue

            yearly = result['yearly_stability']
            if 'yearly_results' in yearly:
                for year_result in yearly['yearly_results']:
                    year_result['symbol'] = symbol
                    yearly_data.append(year_result)

        if yearly_data:
            yearly_df = pd.DataFrame(yearly_data)
            yearly_df.to_csv(
                os.path.join(output_dir, 'yearly_regime_stability.csv'),
                index=False
            )
            print(f"  Saved yearly_regime_stability.csv")

        # 4. Compression Percentile Analysis
        percentile_data = []
        for symbol, result in all_results.items():
            if 'percentile_analysis' not in result:
                continue

            percentile = result['percentile_analysis']
            if 'percentile_results' in percentile:
                for pct_result in percentile['percentile_results']:
                    pct_result['symbol'] = symbol
                    percentile_data.append(pct_result)

        if percentile_data:
            percentile_df = pd.DataFrame(percentile_data)
            percentile_df.to_csv(
                os.path.join(output_dir, 'compression_percentile_analysis.csv'),
                index=False
            )
            print(f"  Saved compression_percentile_analysis.csv")


def main():
    """Execute research pipeline"""
    print("\n" + "="*70)
    print("ASIAN COMPRESSION REGIME FILTER RESEARCH")
    print("="*70)

    data_dir = r"C:\Users\86640\mt5_data"
    output_dir = r"C:\Users\86640\london_breakout\output"

    research = RegimeFilterResearch(data_dir, output_dir)

    # Run analysis for all symbols
    symbols = ['EURUSD', 'USDCAD']
    all_results = research.run_all_symbols(
        symbols=symbols,
        compression_threshold=30.0
    )

    # Save results
    print(f"\n{'='*70}")
    print("SAVING RESULTS")
    print(f"{'='*70}")

    research.save_results_to_csv(all_results, output_dir)

    # Save JSON for detailed inspection
    json_path = os.path.join(output_dir, 'regime_research_results.json')
    with open(json_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"  Saved regime_research_results.json")

    print(f"\n{'='*70}")
    print("RESEARCH COMPLETE")
    print(f"{'='*70}\n")


if __name__ == '__main__':
    main()
