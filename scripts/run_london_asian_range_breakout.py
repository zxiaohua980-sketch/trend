"""
Backtest runner for London Asian Range Breakout strategy
Supports parameter grid testing
"""

import pandas as pd
import numpy as np
import os
import json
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


class BacktestRunner:
    """Backtest runner with parameter grid support"""

    def __init__(self, data_dir: str, output_dir: str):
        self.data_dir = data_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def load_data(self, symbol: str, timeframe: str = "M15") -> pd.DataFrame:
        """Load OHLC data"""
        csv_path = os.path.join(self.data_dir, f"{symbol}_{timeframe}.csv")

        if not os.path.exists(csv_path):
            # Try alternative timeframes
            for tf in ["M30", "H1"]:
                csv_path = os.path.join(self.data_dir, f"{symbol}_{tf}.csv")
                if os.path.exists(csv_path):
                    print(f"  Using {tf} data instead of {timeframe}")
                    break
            else:
                raise FileNotFoundError(f"No data found for {symbol}")

        df = pd.read_csv(csv_path)
        return df

    def run_single_backtest(
        self,
        symbol: str,
        session_config: SessionConfig,
        compression_filters: CompressionFilters,
        breakout_config: BreakoutConfig,
        exit_config: ExitConfig,
        cost_config: CostConfig,
    ) -> dict:
        """Run a single backtest"""

        try:
            data = self.load_data(symbol)
            strategy = LondonAsianRangeBreakout(
                data,
                symbol,
                session_config,
                compression_filters,
                breakout_config,
                exit_config,
                cost_config,
            )

            trades = strategy.run_backtest()

            if len(trades) == 0:
                return {
                    'symbol': symbol,
                    'total_trades': 0,
                    'win_rate': 0,
                    'net_r': 0,
                    'avg_r': 0,
                    'error': 'No trades generated'
                }

            return self._calculate_stats(symbol, trades, strategy)

        except Exception as e:
            return {
                'symbol': symbol,
                'total_trades': 0,
                'error': str(e)
            }

    def _calculate_stats(self, symbol: str, trades: list, strategy: LondonAsianRangeBreakout) -> dict:
        """Calculate comprehensive backtest statistics"""

        df = strategy.get_trades_df()

        total_trades = len(df)
        winning_trades = len(df[df['r_multiple'] > 0])
        losing_trades = len(df[df['r_multiple'] < 0])
        break_even = len(df[df['r_multiple'] == 0])

        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        net_r = df['r_multiple'].sum()
        avg_r = df['r_multiple'].mean()
        median_r = df['r_multiple'].median()

        profit_sum = df[df['r_multiple'] > 0]['r_multiple'].sum()
        loss_sum = abs(df[df['r_multiple'] < 0]['r_multiple'].sum())
        profit_factor = profit_sum / loss_sum if loss_sum > 0 else (profit_sum if profit_sum > 0 else 0)

        # Expectancy
        expectancy = (win_rate * df[df['r_multiple'] > 0]['r_multiple'].mean() if winning_trades > 0 else 0) - \
                     ((1 - win_rate) * abs(df[df['r_multiple'] < 0]['r_multiple'].mean()) if losing_trades > 0 else 0)

        # Consecutive losses
        max_loss_streak = 0
        current_streak = 0
        for r in df['r_multiple']:
            if r < 0:
                current_streak += 1
                max_loss_streak = max(max_loss_streak, current_streak)
            else:
                current_streak = 0

        # Max Drawdown
        cumulative_r = df['r_multiple'].cumsum()
        running_max = cumulative_r.expanding().max()
        drawdown = cumulative_r - running_max
        max_drawdown = drawdown.min()

        # False breakout rate
        false_breakout_count = len(df[df['is_false_breakout'] == True])
        false_breakout_rate = false_breakout_count / total_trades if total_trades > 0 else 0

        # MAE/MFE stats
        avg_mae = df['mae_pips'].mean()
        avg_mfe = df['mfe_pips'].mean()
        mae_to_risk_ratio = avg_mae / (df['risk_pips'].mean() / 10000) if df['risk_pips'].mean() > 0 else 0
        mfe_to_risk_ratio = avg_mfe / (df['risk_pips'].mean() / 10000) if df['risk_pips'].mean() > 0 else 0

        # By side (long vs short)
        long_trades = df[df['side'] == 'long']
        short_trades = df[df['side'] == 'short']
        long_win_rate = len(long_trades[long_trades['r_multiple'] > 0]) / len(long_trades) if len(long_trades) > 0 else 0
        short_win_rate = len(short_trades[short_trades['r_multiple'] > 0]) / len(short_trades) if len(short_trades) > 0 else 0

        return {
            'symbol': symbol,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'break_even': break_even,
            'win_rate': round(win_rate, 4),
            'long_win_rate': round(long_win_rate, 4),
            'short_win_rate': round(short_win_rate, 4),
            'net_r': round(net_r, 2),
            'avg_r': round(avg_r, 3),
            'median_r': round(median_r, 3),
            'max_r': round(df['r_multiple'].max(), 2),
            'min_r': round(df['r_multiple'].min(), 2),
            'profit_factor': round(profit_factor, 3),
            'expectancy': round(expectancy, 3),
            'max_loss_streak': max_loss_streak,
            'max_drawdown': round(max_drawdown, 2),
            'false_breakout_rate': round(false_breakout_rate, 4),
            'avg_mae_pips': round(avg_mae, 2),
            'avg_mfe_pips': round(avg_mfe, 2),
            'mae_to_risk_ratio': round(mae_to_risk_ratio, 3),
            'mfe_to_risk_ratio': round(mfe_to_risk_ratio, 3),
            'trades_df': df,
        }

    def run_parameter_grid(
        self,
        symbols: list,
        param_ranges: dict,
    ) -> list:
        """Run backtest with parameter grid"""

        # Define parameter combinations
        range_abs_filters = param_ranges.get('range_abs_filter_pips', [None])
        range_atr_ratios = param_ranges.get('range_atr_ratio_filter', [None])
        london_ends = param_ranges.get('london_end', [10])
        tp_rs = param_ranges.get('tp_r', [2.0])
        sl_modes = param_ranges.get('sl_placement', ['asia_opposite'])
        entry_modes = param_ranges.get('entry_mode', ['close'])

        results = []
        param_combinations = list(product(
            symbols,
            range_abs_filters,
            range_atr_ratios,
            london_ends,
            tp_rs,
            sl_modes,
            entry_modes,
        ))

        total_combos = len(param_combinations)
        print(f"\nRunning {total_combos} parameter combinations...\n")

        for idx, (symbol, range_abs, range_atr, london_end, tp_r, sl_mode, entry_mode) in enumerate(param_combinations):

            status_str = f"{symbol} | Range:{range_abs}pips"
            if range_atr is not None:
                status_str += f" | ATR:{range_atr}"
            status_str += f" | End:{london_end}h | TP:{tp_r}R | SL:{sl_mode}"

            print(f"[{idx+1}/{total_combos}] {status_str}")

            session_config = SessionConfig(london_end=london_end)
            compression_filters = CompressionFilters(
                range_abs_filter_pips=range_abs,
                range_atr_ratio_filter=range_atr,
            )
            breakout_config = BreakoutConfig(entry_mode=entry_mode)
            exit_config = ExitConfig(
                tp_r=tp_r,
                sl_placement=sl_mode,
            )
            cost_config = CostConfig()

            result = self.run_single_backtest(
                symbol,
                session_config,
                compression_filters,
                breakout_config,
                exit_config,
                cost_config,
            )

            result.update({
                'range_abs_filter_pips': range_abs,
                'range_atr_ratio_filter': range_atr,
                'london_end': london_end,
                'tp_r': tp_r,
                'sl_placement': sl_mode,
                'entry_mode': entry_mode,
            })

            results.append(result)

        return results

    def save_results(self, results: list, prefix: str = "london_breakout"):
        """Save comprehensive backtest results"""

        # Filter out results with errors for summary
        valid_results = [r for r in results if 'error' not in r]

        if len(valid_results) == 0:
            print("\nNo valid results to save.")
            return

        # Summary CSV with all metrics
        summary_df = pd.DataFrame([
            {
                'symbol': r['symbol'],
                'range_abs_filter_pips': r.get('range_abs_filter_pips', ''),
                'range_atr_ratio_filter': r.get('range_atr_ratio_filter', ''),
                'london_end': r.get('london_end', ''),
                'tp_r': r.get('tp_r', ''),
                'sl_placement': r.get('sl_placement', ''),
                'entry_mode': r.get('entry_mode', ''),
                'total_trades': r['total_trades'],
                'winning_trades': r['winning_trades'],
                'losing_trades': r['losing_trades'],
                'win_rate': r['win_rate'],
                'long_win_rate': r.get('long_win_rate', ''),
                'short_win_rate': r.get('short_win_rate', ''),
                'net_r': r['net_r'],
                'avg_r': r['avg_r'],
                'median_r': r['median_r'],
                'max_r': r['max_r'],
                'min_r': r['min_r'],
                'profit_factor': r['profit_factor'],
                'expectancy': r['expectancy'],
                'max_loss_streak': r['max_loss_streak'],
                'max_drawdown': r.get('max_drawdown', ''),
                'false_breakout_rate': r.get('false_breakout_rate', ''),
                'avg_mae_pips': r.get('avg_mae_pips', ''),
                'avg_mfe_pips': r.get('avg_mfe_pips', ''),
            }
            for r in valid_results
        ])

        summary_path = os.path.join(self.output_dir, f"{prefix}_summary.csv")
        summary_df.to_csv(summary_path, index=False)
        print(f"Saved: {summary_path}")

        # Top 20 combinations by net_r
        top_results = summary_df.nlargest(20, 'net_r')
        top_path = os.path.join(self.output_dir, f"{prefix}_top20.csv")
        top_results.to_csv(top_path, index=False)
        print(f"Saved: {top_path}")

        # Detailed trades CSV for best result
        if len(valid_results) > 0:
            best_result = max(valid_results, key=lambda x: x['net_r'])
            trades_df = best_result['trades_df'].copy()

            trades_path = os.path.join(self.output_dir, f"{prefix}_trades_{best_result['symbol']}.csv")
            trades_df.to_csv(trades_path, index=False)
            print(f"Saved: {trades_path}")

            # Monthly PnL breakdown
            monthly_pnl = self._calculate_monthly_pnl(trades_df)
            monthly_path = os.path.join(self.output_dir, f"{prefix}_monthly_pnl.csv")
            monthly_pnl.to_csv(monthly_path, index=False)
            print(f"Saved: {monthly_path}")

            # Weekday analysis
            weekday_analysis = self._analyze_by_weekday(trades_df)
            weekday_path = os.path.join(self.output_dir, f"{prefix}_by_weekday.csv")
            weekday_analysis.to_csv(weekday_path, index=False)
            print(f"Saved: {weekday_path}")

            # Hour analysis
            hour_analysis = self._analyze_by_hour(trades_df)
            hour_path = os.path.join(self.output_dir, f"{prefix}_by_hour.csv")
            hour_analysis.to_csv(hour_path, index=False)
            print(f"Saved: {hour_path}")

            # Save best params
            best_params = {
                'symbol': best_result['symbol'],
                'range_abs_filter_pips': best_result.get('range_abs_filter_pips'),
                'range_atr_ratio_filter': best_result.get('range_atr_ratio_filter'),
                'london_end': best_result.get('london_end'),
                'tp_r': best_result.get('tp_r'),
                'sl_placement': best_result.get('sl_placement'),
                'entry_mode': best_result.get('entry_mode'),
                'total_trades': best_result['total_trades'],
                'win_rate': best_result['win_rate'],
                'net_r': best_result['net_r'],
                'avg_r': best_result['avg_r'],
                'expectancy': best_result['expectancy'],
                'max_drawdown': best_result.get('max_drawdown'),
            }

            params_path = os.path.join(self.output_dir, f"{prefix}_best_params.json")
            with open(params_path, 'w') as f:
                json.dump(best_params, f, indent=2)
            print(f"Saved: {params_path}")

    def _calculate_monthly_pnl(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Calculate monthly PnL breakdown"""
        trades_df = trades_df.copy()
        trades_df['entry_datetime'] = pd.to_datetime(trades_df['entry_time'], unit='s')
        trades_df['year_month'] = trades_df['entry_datetime'].dt.to_period('M')

        monthly = trades_df.groupby('year_month').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean', 'std'],
            'is_winner': 'sum',
        }).reset_index()

        monthly.columns = ['year_month', 'trades', 'net_r', 'avg_r', 'std_r', 'winners']
        monthly['win_rate'] = monthly['winners'] / monthly['trades']
        monthly = monthly.round(4)

        return monthly

    def _analyze_by_weekday(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze trades by weekday"""
        weekday_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        analysis = trades_df.groupby('entry_weekday').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean'],
            'is_winner': 'sum',
        }).reset_index()

        analysis.columns = ['weekday', 'trades', 'net_r', 'avg_r', 'winners']
        analysis['win_rate'] = analysis['winners'] / analysis['trades']
        analysis['weekday_name'] = analysis['weekday'].map(lambda x: weekday_names[int(x)] if x < 5 else 'Weekend')
        analysis = analysis.round(4)

        return analysis[['weekday_name', 'trades', 'net_r', 'avg_r', 'win_rate', 'winners']]

    def _analyze_by_hour(self, trades_df: pd.DataFrame) -> pd.DataFrame:
        """Analyze trades by entry hour (breakout hour)"""
        analysis = trades_df.groupby('entry_hour').agg({
            'trade_id': 'count',
            'r_multiple': ['sum', 'mean'],
            'is_winner': 'sum',
        }).reset_index()

        analysis.columns = ['hour', 'trades', 'net_r', 'avg_r', 'winners']
        analysis['win_rate'] = analysis['winners'] / analysis['trades']
        analysis = analysis.round(4)

        return analysis[['hour', 'trades', 'net_r', 'avg_r', 'win_rate', 'winners']]


def main():
    """Main backtest runner"""

    data_dir = r"C:\Users\86640\mt5_data"
    output_dir = r"C:\Users\86640\london_breakout\output"

    runner = BacktestRunner(data_dir, output_dir)

    # Test with multiple symbols (only include available ones)
    available_symbols = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD"]
    symbols = [s for s in available_symbols if os.path.exists(os.path.join(data_dir, f"{s}_M15.csv")) or
                                                os.path.exists(os.path.join(data_dir, f"{s}_M30.csv"))]

    if not symbols:
        print("No suitable M15/M30 data found. Defaulting to EURUSD")
        symbols = ["EURUSD"]

    print(f"Testing symbols: {symbols}")

    # Comprehensive parameter ranges
    param_ranges = {
        'range_abs_filter_pips': [30, 40, 50],  # Compression filter
        'range_atr_ratio_filter': [None],  # Can be extended later
        'london_end': [8, 9, 10],  # Test different windows
        'tp_r': [1.5, 2.0, 3.0],  # Different profit targets
        'sl_placement': ['asia_opposite'],
        'entry_mode': ['close'],  # Extend later with 'next_open'
    }

    results = runner.run_parameter_grid(symbols, param_ranges)
    runner.save_results(results)

    print("\n✓ Backtest completed")
    print(f"Total results saved: {len(results)}")


if __name__ == "__main__":
    main()
