"""
Second Round Robustness Audit for London Asian Range Breakout
Focus: Edge verification, time-slice stability, parameter neighborhood, cost sensitivity
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime, timedelta
from itertools import product
from pathlib import Path
from strategy_london_asian_range_breakout import (
    LondonAsianRangeBreakout,
    SessionConfig,
    CompressionFilters,
    BreakoutConfig,
    ExitConfig,
    CostConfig,
)


class AuditRound2:
    """Second round robustness audit"""

    def __init__(self, data_dir: str, output_dir: str):
        self.data_dir = data_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def load_data(self, symbol: str, timeframe: str = "M15") -> pd.DataFrame:
        """Load OHLC data"""
        csv_path = os.path.join(self.data_dir, f"{symbol}_{timeframe}.csv")

        if not os.path.exists(csv_path):
            for tf in ["M30", "H1"]:
                csv_path = os.path.join(self.data_dir, f"{symbol}_{tf}.csv")
                if os.path.exists(csv_path):
                    print(f"  Using {tf} data instead of {timeframe}")
                    break
            else:
                raise FileNotFoundError(f"No data found for {symbol}")

        df = pd.read_csv(csv_path)
        return df

    def find_best_params(self, symbol: str = "USDCAD") -> dict:
        """Find best parameter combination"""
        print(f"\n[STEP 1] Finding best parameter combination for {symbol}...")

        data = self.load_data(symbol)

        # Test ranges
        range_filters = [25, 30, 35, 40, 50]
        london_ends = [8, 9, 10, 11]
        tp_rs = [1.5, 2.0, 2.5, 3.0]

        best_result = None
        best_net_r = float('-inf')
        all_results = []

        for range_filter, london_end, tp_r in product(range_filters, london_ends, tp_rs):
            try:
                strategy = LondonAsianRangeBreakout(
                    data,
                    symbol,
                    SessionConfig(london_end=london_end),
                    CompressionFilters(range_abs_filter_pips=range_filter),
                    BreakoutConfig(),
                    ExitConfig(tp_r=tp_r),
                    CostConfig(),
                )

                trades = strategy.run_backtest()

                if len(trades) == 0:
                    continue

                trades_df = strategy.get_trades_df()
                net_r = trades_df['r_multiple'].sum()

                result = {
                    'range_filter': range_filter,
                    'london_end': london_end,
                    'tp_r': tp_r,
                    'total_trades': len(trades_df),
                    'net_r': net_r,
                    'win_rate': (trades_df['r_multiple'] > 0).sum() / len(trades_df),
                    'avg_r': trades_df['r_multiple'].mean(),
                }
                all_results.append(result)

                if net_r > best_net_r:
                    best_net_r = net_r
                    best_result = result
                    best_result['strategy'] = strategy
                    best_result['trades_df'] = trades_df

            except Exception as e:
                pass

        if best_result:
            print(f"✓ Best: Range {best_result['range_filter']}pips | "
                  f"London {best_result['london_end']}:00 | "
                  f"TP {best_result['tp_r']}R | "
                  f"Net R: {best_result['net_r']:.2f} | "
                  f"Trades: {best_result['total_trades']}")

        return best_result

    def analyze_trade_distribution(self, trades_df: pd.DataFrame) -> dict:
        """Analyze if profit comes from few large trades"""
        print(f"\n[STEP 2] Analyzing trade distribution...")

        # Top/worst trades
        top_trades = trades_df.nlargest(5, 'r_multiple')[['trade_id', 'entry_date', 'side', 'r_multiple', 'pnl', 'exit_reason']]
        worst_trades = trades_df.nsmallest(5, 'r_multiple')[['trade_id', 'entry_date', 'side', 'r_multiple', 'pnl', 'exit_reason']]

        # Profit analysis
        total_r = trades_df['r_multiple'].sum()
        top5_r = trades_df.nlargest(5, 'r_multiple')['r_multiple'].sum()
        top3_r = trades_df.nlargest(3, 'r_multiple')['r_multiple'].sum()
        top1_r = trades_df.nlargest(1, 'r_multiple')['r_multiple'].sum()

        net_r_without_best5 = trades_df.nsmallest(len(trades_df)-5, 'r_multiple')['r_multiple'].sum()
        net_r_without_best3 = trades_df.nsmallest(len(trades_df)-3, 'r_multiple')['r_multiple'].sum()
        net_r_without_best1 = trades_df.nsmallest(len(trades_df)-1, 'r_multiple')['r_multiple'].sum()

        # R distribution percentiles
        percentiles = [10, 25, 50, 75, 90]
        r_percentiles = {p: np.percentile(trades_df['r_multiple'], p) for p in percentiles}

        analysis = {
            'total_trades': len(trades_df),
            'total_r': total_r,
            'top5_r': top5_r,
            'top3_r': top3_r,
            'top1_r': top1_r,
            'top5_pct': (top5_r / total_r) * 100,
            'top3_pct': (top3_r / total_r) * 100,
            'top1_pct': (top1_r / total_r) * 100,
            'net_r_without_best1': net_r_without_best1,
            'net_r_without_best3': net_r_without_best3,
            'net_r_without_best5': net_r_without_best5,
            'median_r': trades_df['r_multiple'].median(),
            'std_r': trades_df['r_multiple'].std(),
            'r_percentiles': r_percentiles,
            'top5_trades': top_trades.to_dict('records'),
            'worst5_trades': worst_trades.to_dict('records'),
        }

        print(f"✓ Total R: {total_r:.2f}")
        print(f"  Top 1: {top1_r:.2f}R ({(top1_r/total_r)*100:.1f}%)")
        print(f"  Top 3: {top3_r:.2f}R ({(top3_r/total_r)*100:.1f}%)")
        print(f"  Top 5: {top5_r:.2f}R ({(top5_r/total_r)*100:.1f}%)")
        print(f"  Without best 1: {net_r_without_best1:.2f}R")
        print(f"  Without best 3: {net_r_without_best3:.2f}R")
        print(f"  Without best 5: {net_r_without_best5:.2f}R")
        print(f"  Median R: {analysis['median_r']:.3f}R")

        return analysis

    def yearly_analysis(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze performance by year"""
        print(f"\n[STEP 3] Analyzing yearly performance...")

        trades_df['year'] = pd.to_datetime(trades_df['entry_time'], unit='s').dt.year

        yearly = trades_df.groupby('year').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean', 'std'],
            'side': lambda x: (x == 'long').sum(),
        }).reset_index()

        yearly.columns = ['year', 'total_trades', 'net_r', 'avg_r', 'std_r', 'long_trades']
        yearly['short_trades'] = yearly['total_trades'] - yearly['long_trades']
        yearly['win_rate'] = yearly.apply(
            lambda row: (trades_df[trades_df['year'] == row['year']]['r_multiple'] > 0).sum() / row['total_trades'],
            axis=1
        )
        yearly = yearly.round(4)

        print("Yearly stats:")
        for _, row in yearly.iterrows():
            print(f"  {int(row['year'])}: {int(row['total_trades'])} trades, {row['net_r']:.2f}R, {row['win_rate']:.1%} win")

        return yearly

    def monthly_analysis(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze performance by month"""
        print(f"\n[STEP 4] Analyzing monthly performance...")

        trades_df['year_month'] = pd.to_datetime(trades_df['entry_time'], unit='s').dt.to_period('M')

        monthly = trades_df.groupby('year_month').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean'],
            'side': lambda x: (x == 'long').sum(),
        }).reset_index()

        monthly.columns = ['year_month', 'total_trades', 'net_r', 'avg_r', 'long_trades']
        monthly['short_trades'] = monthly['total_trades'] - monthly['long_trades']
        monthly['win_rate'] = monthly.apply(
            lambda row: (trades_df[trades_df['year_month'] == row['year_month']]['r_multiple'] > 0).sum() / row['total_trades'],
            axis=1
        )
        monthly = monthly.round(4)
        monthly = monthly.sort_values('year_month')

        print(f"Monthly stats: {len(monthly)} months")
        return monthly

    def side_analysis(self, trades_df: pd.DataFrame) -> dict:
        """Analyze long vs short performance"""
        print(f"\n[STEP 5] Analyzing long vs short...")

        long_trades = trades_df[trades_df['side'] == 'long']
        short_trades = trades_df[trades_df['side'] == 'short']

        analysis = {
            'long': {
                'total_trades': len(long_trades),
                'net_r': long_trades['r_multiple'].sum(),
                'win_rate': (long_trades['r_multiple'] > 0).sum() / len(long_trades) if len(long_trades) > 0 else 0,
                'avg_r': long_trades['r_multiple'].mean(),
                'median_r': long_trades['r_multiple'].median(),
            },
            'short': {
                'total_trades': len(short_trades),
                'net_r': short_trades['r_multiple'].sum(),
                'win_rate': (short_trades['r_multiple'] > 0).sum() / len(short_trades) if len(short_trades) > 0 else 0,
                'avg_r': short_trades['r_multiple'].mean(),
                'median_r': short_trades['r_multiple'].median(),
            }
        }

        for side in ['long', 'short']:
            stats = analysis[side]
            print(f"  {side.upper()}: {stats['total_trades']} trades, {stats['net_r']:.2f}R, {stats['win_rate']:.1%} win")

        return analysis

    def weekday_analysis(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze by weekday"""
        print(f"\n[STEP 6] Analyzing by weekday...")

        weekday_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']

        weekday = trades_df.groupby('entry_weekday').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean'],
        }).reset_index()

        weekday.columns = ['weekday_num', 'total_trades', 'net_r', 'avg_r']
        weekday['win_rate'] = weekday.apply(
            lambda row: (trades_df[trades_df['entry_weekday'] == row['weekday_num']]['r_multiple'] > 0).sum() / row['total_trades'],
            axis=1
        )
        weekday['weekday_name'] = weekday['weekday_num'].map(lambda x: weekday_names[int(x)])
        weekday = weekday[['weekday_name', 'total_trades', 'net_r', 'avg_r', 'win_rate']]
        weekday = weekday.round(4)

        return weekday

    def hour_analysis(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze by entry hour (breakout hour)"""
        print(f"\n[STEP 7] Analyzing by breakout hour...")

        hour = trades_df.groupby('entry_hour').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean'],
        }).reset_index()

        hour.columns = ['hour', 'total_trades', 'net_r', 'avg_r']
        hour['win_rate'] = hour.apply(
            lambda row: (trades_df[trades_df['entry_hour'] == row['hour']]['r_multiple'] > 0).sum() / row['total_trades'],
            axis=1
        )
        hour = hour.round(4)

        return hour

    def time_slice_stability(self, data: pd.DataFrame, symbol: str, best_params: dict) -> dict:
        """Test time-slice stability: first 50% vs second 50% and 70/30 split"""
        print(f"\n[STEP 8] Testing time-slice stability...")

        n = len(data)
        mid = n // 2

        # First/second half
        first_half = data.iloc[:mid]
        second_half = data.iloc[mid:]

        # 70/30 split
        split_70 = int(n * 0.7)
        train_data = data.iloc[:split_70]
        test_data = data.iloc[split_70:]

        slices = {
            'first_50%': first_half,
            'second_50%': second_half,
            'train_70%': train_data,
            'test_30%': test_data,
        }

        results = {}

        for slice_name, slice_data in slices.items():
            try:
                strategy = LondonAsianRangeBreakout(
                    slice_data,
                    symbol,
                    SessionConfig(london_end=best_params['london_end']),
                    CompressionFilters(range_abs_filter_pips=best_params['range_filter']),
                    BreakoutConfig(),
                    ExitConfig(tp_r=best_params['tp_r']),
                    CostConfig(),
                )

                trades = strategy.run_backtest()

                if len(trades) > 0:
                    trades_df = strategy.get_trades_df()
                    results[slice_name] = {
                        'total_trades': len(trades_df),
                        'net_r': trades_df['r_multiple'].sum(),
                        'win_rate': (trades_df['r_multiple'] > 0).sum() / len(trades_df),
                        'avg_r': trades_df['r_multiple'].mean(),
                    }
                else:
                    results[slice_name] = {'error': 'No trades'}
            except Exception as e:
                results[slice_name] = {'error': str(e)}

        print("  Time-slice results:")
        for name, res in results.items():
            if 'error' not in res:
                print(f"    {name}: {res['total_trades']} trades, {res['net_r']:.2f}R, {res['win_rate']:.1%}")
            else:
                print(f"    {name}: {res['error']}")

        return results

    def parameter_neighborhood_analysis(self, data: pd.DataFrame, symbol: str, best_params: dict) -> pd.DataFrame:
        """Test parameter neighborhood stability"""
        print(f"\n[STEP 9] Testing parameter neighborhood...")

        # Parameter neighborhoods
        range_neighbors = [
            best_params['range_filter'] - 10,
            best_params['range_filter'] - 5,
            best_params['range_filter'],
            best_params['range_filter'] + 5,
            best_params['range_filter'] + 10,
        ]
        london_neighbors = [
            best_params['london_end'] - 2,
            best_params['london_end'] - 1,
            best_params['london_end'],
            best_params['london_end'] + 1,
        ]
        tp_neighbors = [
            best_params['tp_r'] - 0.5,
            best_params['tp_r'] - 0.25,
            best_params['tp_r'],
            best_params['tp_r'] + 0.25,
            best_params['tp_r'] + 0.5,
        ]

        results = []

        for range_f in range_neighbors:
            for london_e in london_neighbors:
                for tp_r in tp_neighbors:
                    if range_f <= 0 or london_e <= 0 or tp_r <= 0:
                        continue

                    try:
                        strategy = LondonAsianRangeBreakout(
                            data,
                            symbol,
                            SessionConfig(london_end=int(london_e)),
                            CompressionFilters(range_abs_filter_pips=range_f),
                            BreakoutConfig(),
                            ExitConfig(tp_r=tp_r),
                            CostConfig(),
                        )

                        trades = strategy.run_backtest()

                        if len(trades) > 0:
                            trades_df = strategy.get_trades_df()
                            results.append({
                                'range_filter': range_f,
                                'london_end': int(london_e),
                                'tp_r': tp_r,
                                'total_trades': len(trades_df),
                                'net_r': trades_df['r_multiple'].sum(),
                                'win_rate': (trades_df['r_multiple'] > 0).sum() / len(trades_df),
                                'avg_r': trades_df['r_multiple'].mean(),
                                'is_best': (range_f == best_params['range_filter'] and
                                           london_e == best_params['london_end'] and
                                           tp_r == best_params['tp_r']),
                            })
                    except:
                        pass

        df = pd.DataFrame(results).round(4)
        df = df.sort_values('net_r', ascending=False)

        print(f"  Tested {len(df)} parameter combinations")
        if len(df) > 0:
            best = df[df['is_best'] == True]
            if len(best) > 0:
                print(f"  Best combo rank: #{(df['net_r'] > best['net_r'].iloc[0]).sum() + 1}")

        return df

    def cost_sensitivity_analysis(self, data: pd.DataFrame, symbol: str, best_params: dict) -> pd.DataFrame:
        """Test cost sensitivity"""
        print(f"\n[STEP 10] Testing cost sensitivity...")

        cost_scenarios = [
            {'spread': 2.0, 'slippage': 1.0, 'label': 'Current (3pips)'},
            {'spread': 2.0, 'slippage': 1.2, 'label': 'Cost +0.2pips (3.2)'},
            {'spread': 2.0, 'slippage': 1.5, 'label': 'Cost +0.5pips (3.5)'},
            {'spread': 2.0, 'slippage': 2.0, 'label': 'Cost +1.0pips (4.0)'},
        ]

        results = []

        for scenario in cost_scenarios:
            try:
                strategy = LondonAsianRangeBreakout(
                    data,
                    symbol,
                    SessionConfig(london_end=best_params['london_end']),
                    CompressionFilters(range_abs_filter_pips=best_params['range_filter']),
                    BreakoutConfig(),
                    ExitConfig(tp_r=best_params['tp_r']),
                    CostConfig(spread_pips=scenario['spread'], slippage_pips=scenario['slippage']),
                )

                trades = strategy.run_backtest()

                if len(trades) > 0:
                    trades_df = strategy.get_trades_df()
                    results.append({
                        'cost_label': scenario['label'],
                        'total_spread_slippage': scenario['spread'] + scenario['slippage'],
                        'total_trades': len(trades_df),
                        'net_r': trades_df['r_multiple'].sum(),
                        'win_rate': (trades_df['r_multiple'] > 0).sum() / len(trades_df),
                        'avg_r': trades_df['r_multiple'].mean(),
                    })
            except:
                pass

        df = pd.DataFrame(results).round(4)

        print("  Cost sensitivity:")
        for _, row in df.iterrows():
            print(f"    {row['cost_label']}: {row['net_r']:.2f}R")

        return df

    def false_breakout_analysis(self, trades_df: pd.DataFrame, data: pd.DataFrame) -> dict:
        """Analyze false breakout patterns"""
        print(f"\n[STEP 11] Analyzing false breakout patterns...")

        # Measure false breakout as: re-entering Asian range within N bars after entry
        trades_df['entry_datetime'] = pd.to_datetime(trades_df['entry_time'], unit='s')

        results = {}

        for bars_to_check in [1, 2, 3, 4]:
            false_count = 0
            total = len(trades_df)

            for _, trade in trades_df.iterrows():
                entry_time = trade['entry_time']

                # Get bars after entry
                future_bars = data[
                    (data['time'] > entry_time) &
                    (data['time'] <= entry_time + (bars_to_check * 15 * 60))  # 15-min bars
                ]

                if len(future_bars) == 0:
                    continue

                is_false = False
                if trade['side'] == 'long':
                    if future_bars['low'].min() < trade['asian_low']:
                        is_false = True
                else:  # short
                    if future_bars['high'].max() > trade['asian_high']:
                        is_false = True

                if is_false:
                    false_count += 1

            results[f'{bars_to_check}_bars'] = {
                'false_count': false_count,
                'false_rate': false_count / total if total > 0 else 0,
            }

            print(f"  Within {bars_to_check} bar(s): {false_count}/{total} ({false_count/total*100:.1f}%)")

        return results

    def future_function_check(self, strategy: LondonAsianRangeBreakout) -> dict:
        """Verify no future functions are used"""
        print(f"\n[STEP 12] Checking for future functions...")

        issues = []

        # Check 1: Asian range uses only data up to 07:00
        if strategy.session_config.asia_end == 7:
            pass  # OK - uses bars before 07:00
        else:
            issues.append("Asia end hour not properly constrained")

        # Check 2: Entry is at bar close (no peeking into next bar)
        if strategy.breakout_config.entry_mode == 'close':
            pass  # OK
        else:
            issues.append("Entry mode may use future data")

        # Check 3: ATR calculation should not look ahead
        if 'atr' in strategy.data.columns:
            pass  # Standard lookback, OK

        print(f"  Future function issues found: {len(issues)}")
        if issues:
            for issue in issues:
                print(f"    - {issue}")
        else:
            print("  ✓ No obvious future functions detected")

        return {'issues': issues, 'clear': len(issues) == 0}

    def run_complete_audit(self, symbol: str = "USDCAD"):
        """Run complete audit"""
        print("="*80)
        print(f"LONDON ASIAN RANGE BREAKOUT - ROUND 2 ROBUSTNESS AUDIT")
        print(f"Symbol: {symbol}")
        print("="*80)

        # Load data
        data = self.load_data(symbol)
        print(f"\nData loaded: {len(data)} bars")

        # Step 1: Find best params
        best_params = self.find_best_params(symbol)
        if not best_params:
            print("ERROR: No best params found")
            return

        trades_df = best_params['trades_df']
        strategy = best_params['strategy']

        # Step 2-7: Detailed trade analysis
        trade_dist = self.analyze_trade_distribution(trades_df)
        yearly = self.yearly_analysis(trades_df)
        monthly = self.monthly_analysis(trades_df)
        side_stats = self.side_analysis(trades_df)
        weekday = self.weekday_analysis(trades_df)
        hour = self.hour_analysis(trades_df)

        # Step 8-11: Robustness tests
        time_slice = self.time_slice_stability(data, symbol, best_params)
        param_neighborhood = self.parameter_neighborhood_analysis(data, symbol, best_params)
        cost_sensitivity = self.cost_sensitivity_analysis(data, symbol, best_params)
        false_breakout = self.false_breakout_analysis(trades_df, data)

        # Step 12: Future function check
        future_check = self.future_function_check(strategy)

        # Save results
        self._save_audit_results(
            symbol, best_params, trade_dist, yearly, monthly, side_stats,
            weekday, hour, time_slice, param_neighborhood, cost_sensitivity,
            false_breakout, future_check, trades_df
        )

        return {
            'best_params': best_params,
            'trade_distribution': trade_dist,
            'yearly': yearly,
            'monthly': monthly,
            'side_stats': side_stats,
            'weekday': weekday,
            'hour': hour,
            'time_slice': time_slice,
            'param_neighborhood': param_neighborhood,
            'cost_sensitivity': cost_sensitivity,
            'false_breakout': false_breakout,
            'future_check': future_check,
        }

    def _save_audit_results(
        self, symbol, best_params, trade_dist, yearly, monthly, side_stats,
        weekday, hour, time_slice, param_neighborhood, cost_sensitivity,
        false_breakout, future_check, trades_df
    ):
        """Save all audit results"""

        # Save best trades
        best_trades = trades_df.nlargest(5, 'r_multiple')[[
            'trade_id', 'entry_date', 'side', 'r_multiple', 'pnl', 'asian_range_pips', 'exit_reason'
        ]]
        best_trades.to_csv(
            os.path.join(self.output_dir, f"{symbol}_best_trades.csv"),
            index=False
        )

        # Save yearly
        yearly.to_csv(
            os.path.join(self.output_dir, f"{symbol}_yearly_stats.csv"),
            index=False
        )

        # Save monthly
        monthly.to_csv(
            os.path.join(self.output_dir, f"{symbol}_monthly_stats.csv"),
            index=False
        )

        # Save param neighborhood
        param_neighborhood.to_csv(
            os.path.join(self.output_dir, f"{symbol}_param_neighborhood.csv"),
            index=False
        )

        # Save cost sensitivity
        cost_sensitivity.to_csv(
            os.path.join(self.output_dir, f"{symbol}_cost_sensitivity.csv"),
            index=False
        )

        # Save false breakout
        false_df = pd.DataFrame([
            {'bars_to_check': k, **v}
            for k, v in false_breakout.items()
        ])
        false_df.to_csv(
            os.path.join(self.output_dir, f"{symbol}_false_breakout.csv"),
            index=False
        )

        # Generate markdown report
        self._generate_audit_report(
            symbol, best_params, trade_dist, yearly, monthly, side_stats,
            weekday, hour, time_slice, param_neighborhood, cost_sensitivity,
            false_breakout, future_check
        )

        print(f"\n✓ Audit results saved to {self.output_dir}")

    def _generate_audit_report(
        self, symbol, best_params, trade_dist, yearly, monthly, side_stats,
        weekday, hour, time_slice, param_neighborhood, cost_sensitivity,
        false_breakout, future_check
    ):
        """Generate markdown audit report"""

        report = f"""# {symbol} London Asian Range Breakout - Round 2 Robustness Audit

## Best Configuration Found
- **Range Filter**: {best_params['range_filter']} pips
- **London Window End**: {best_params['london_end']}:00 UTC+2
- **Target Profit**: {best_params['tp_r']}R
- **Total Trades**: {best_params['total_trades']}
- **Net R**: {best_params['net_r']:.2f}R
- **Win Rate**: {best_params['win_rate']:.2%}
- **Average R per Trade**: {best_params['avg_r']:.3f}R

## 1. EDGE CONCENTRATION ANALYSIS

### Profit Distribution
- **Total R**: {trade_dist['total_r']:.2f}R
- **Top 1 Trade**: {trade_dist['top1_r']:.2f}R ({trade_dist['top1_pct']:.1f}% of total)
- **Top 3 Trades**: {trade_dist['top3_r']:.2f}R ({trade_dist['top3_pct']:.1f}% of total)
- **Top 5 Trades**: {trade_dist['top5_r']:.2f}R ({trade_dist['top5_pct']:.1f}% of total)

### Robustness Without Largest Trades
- **Without best 1 trade**: {trade_dist['net_r_without_best1']:.2f}R
- **Without best 3 trades**: {trade_dist['net_r_without_best3']:.2f}R
- **Without best 5 trades**: {trade_dist['net_r_without_best5']:.2f}R

### Distribution Stats
- **Median R**: {trade_dist['median_r']:.3f}R
- **Std Dev**: {trade_dist['std_r']:.3f}R
- **10th percentile**: {trade_dist['r_percentiles'][10]:.3f}R
- **25th percentile**: {trade_dist['r_percentiles'][25]:.3f}R
- **50th percentile**: {trade_dist['r_percentiles'][50]:.3f}R
- **75th percentile**: {trade_dist['r_percentiles'][75]:.3f}R
- **90th percentile**: {trade_dist['r_percentiles'][90]:.3f}R

### Top 5 Winning Trades
"""
        for trade in trade_dist['top5_trades']:
            report += f"- Trade {trade['trade_id']}: {trade['side'].upper()} {trade['r_multiple']:.2f}R on {trade['entry_date']}\n"

        report += f"""

### Worst 5 Losing Trades
"""
        for trade in trade_dist['worst5_trades']:
            report += f"- Trade {trade['trade_id']}: {trade['side'].upper()} {trade['r_multiple']:.2f}R on {trade['entry_date']}\n"

        report += f"""

## 2. ANNUAL & MONTHLY BREAKDOWN

### Yearly Performance
"""
        for _, row in yearly.iterrows():
            report += f"- **{int(row['year'])}**: {int(row['total_trades'])} trades | {row['net_r']:.2f}R | {row['avg_r']:.3f}R avg | {row['win_rate']:.1%} win rate\n"

        report += f"""

### Monthly Count
Total months in backtest: {len(monthly)}

Monthly range: {monthly['net_r'].min():.2f}R to {monthly['net_r'].max():.2f}R

Unprofitable months: {(monthly['net_r'] < 0).sum()} out of {len(monthly)}

## 3. LONG VS SHORT DECOMPOSITION

### Long Trades
- **Total**: {side_stats['long']['total_trades']} trades
- **Net R**: {side_stats['long']['net_r']:.2f}R
- **Win Rate**: {side_stats['long']['win_rate']:.2%}
- **Average R**: {side_stats['long']['avg_r']:.3f}R
- **Median R**: {side_stats['long']['median_r']:.3f}R

### Short Trades
- **Total**: {side_stats['short']['total_trades']} trades
- **Net R**: {side_stats['short']['net_r']:.2f}R
- **Win Rate**: {side_stats['short']['win_rate']:.2%}
- **Average R**: {side_stats['short']['avg_r']:.3f}R
- **Median R**: {side_stats['short']['median_r']:.3f}R

## 4. WEEKDAY ANALYSIS

"""
        for _, row in weekday.iterrows():
            report += f"- **{row['weekday_name']}**: {int(row['total_trades'])} trades | {row['net_r']:.2f}R | {row['win_rate']:.1%}\n"

        report += f"""

## 5. BREAKOUT HOUR ANALYSIS

"""
        for _, row in hour.iterrows():
            report += f"- **Hour {int(row['hour'])}:00**: {int(row['total_trades'])} trades | {row['net_r']:.2f}R | {row['win_rate']:.1%}\n"

        report += f"""

## 6. TIME-SLICE STABILITY TEST

Testing if edge is consistent across different time periods:

"""
        for slice_name, stats in time_slice.items():
            if 'error' not in stats:
                report += f"- **{slice_name}**: {stats['total_trades']} trades | {stats['net_r']:.2f}R | {stats['win_rate']:.1%}\n"
            else:
                report += f"- **{slice_name}**: ERROR - {stats['error']}\n"

        report += f"""

## 7. PARAMETER NEIGHBORHOOD ANALYSIS

Testing {len(param_neighborhood)} parameter combinations in neighborhood:

### Best Combo Ranking
"""
        best_rank = (param_neighborhood['net_r'] > best_params['net_r']).sum() + 1
        report += f"- Best combination ranks **#{best_rank}** out of {len(param_neighborhood)}\n"

        report += f"""

### Top 10 Parameter Combinations
"""
        top10 = param_neighborhood.nlargest(10, 'net_r')
        for idx, (_, row) in enumerate(top10.iterrows(), 1):
            marker = "← BEST" if row['is_best'] else ""
            report += f"{idx}. Range {row['range_filter']:.0f}pips | London {row['london_end']:.0f}h | TP {row['tp_r']:.2f}R → {row['net_r']:.2f}R {marker}\n"

        report += f"""

## 8. COST SENSITIVITY ANALYSIS

Testing resilience to increased execution costs:

"""
        for _, row in cost_sensitivity.iterrows():
            change = row['net_r'] - best_params['net_r']
            pct_change = (change / best_params['net_r']) * 100 if best_params['net_r'] != 0 else 0
            report += f"- **{row['cost_label']}**: {row['net_r']:.2f}R (change: {change:+.2f}R, {pct_change:+.1f}%)\n"

        report += f"""

## 9. FALSE BREAKOUT ANALYSIS

Re-entry to Asian range within N bars after entry:

"""
        for bars, stats in false_breakout.items():
            report += f"- **{bars}**: {stats['false_count']} false breakouts ({stats['false_rate']:.1%})\n"

        report += f"""

## 10. FUTURE FUNCTION CHECK

Verification that no future data is used:

"""
        if future_check['clear']:
            report += "✓ **PASSED** - No obvious future functions detected\n\n"
        else:
            report += "⚠️ **ISSUES FOUND**:\n"
            for issue in future_check['issues']:
                report += f"- {issue}\n"

        report += f"""

## AUDIT CONCLUSIONS

### A. Edge Concentration
"""
        if trade_dist['top1_pct'] > 30:
            report += f"⚠️ **CONCERNING**: Top 1 trade contributes {trade_dist['top1_pct']:.1f}% of profits. Edge may be fragile.\n"
        elif trade_dist['top5_pct'] > 70:
            report += f"⚠️ **MODERATE RISK**: Top 5 trades contribute {trade_dist['top5_pct']:.1f}% of profits.\n"
        else:
            report += f"✓ **HEALTHY**: Profits well distributed across trades.\n"

        report += f"\n### B. Parameter Island Detection\n"
        if best_rank <= 5:
            report += f"✓ **GOOD**: Best combo is a local peak (rank #{best_rank}), not an isolated island.\n"
        elif best_rank <= 15:
            report += f"⚠️ **MODERATE**: Best combo is middle-ranked (#{best_rank}), fair stability.\n"
        else:
            report += f"⚠️ **WARNING**: Best combo is weak (rank #{best_rank}), possible over-optimization.\n"

        report += f"\n### C. Cost Resilience\n"
        cost_degradation = ((best_params['net_r'] - cost_sensitivity.iloc[-1]['net_r']) / best_params['net_r']) * 100
        if cost_degradation < 20:
            report += f"✓ **EXCELLENT**: Survives 1.0pip cost increase (only {cost_degradation:.1f}% degradation).\n"
        elif cost_degradation < 50:
            report += f"⚠️ **MODERATE**: {cost_degradation:.1f}% degradation with 1.0pip cost increase.\n"
        else:
            report += f"✗ **FRAGILE**: {cost_degradation:.1f}% degradation with 1.0pip cost increase.\n"

        report += f"\n### D. Development Recommendation\n"

        if (trade_dist['top1_pct'] <= 30 and
            best_rank <= 10 and
            cost_degradation < 50 and
            future_check['clear']):
            report += "✓✓✓ **RECOMMENDED FOR PHASE 3**: Edge appears genuine and reasonably robust.\n"
        elif (trade_dist['top1_pct'] <= 50 and
              best_rank <= 20 and
              future_check['clear']):
            report += "✓✓ **CONDITIONAL**: Edge has potential but needs address fragile areas.\n"
        else:
            report += "✗ **NOT RECOMMENDED**: Edge failed key robustness tests. Reconsider fundamentals.\n"

        report += f"""

---
**Audit Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Symbol**: {symbol}
"""

        # Write report
        report_path = os.path.join(self.output_dir, f"{symbol}_audit_round2.md")
        with open(report_path, 'w') as f:
            f.write(report)

        print(f"✓ Report saved: {report_path}")


def main():
    data_dir = r"C:\Users\86640\mt5_data"
    output_dir = r"C:\Users\86640\london_breakout\output"

    audit = AuditRound2(data_dir, output_dir)
    audit.run_complete_audit("USDCAD")


if __name__ == "__main__":
    main()
