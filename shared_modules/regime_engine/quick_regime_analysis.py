"""
Quick regime filter analysis directly from existing trades
Bypasses full backtest - uses pre-existing trade data
"""

import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
from pathlib import Path

from regime_filter import RegimeFilter, RegimeParams, RegimeConditionalBacktest


def quick_analysis(symbol: str, data_dir: str, output_dir: str):
    """Run quick analysis for one symbol"""
    print(f"\n{'='*70}")
    print(f"QUICK REGIME ANALYSIS: {symbol}")
    print(f"{'='*70}")

    # Load trades
    trades_path = os.path.join(output_dir, f'london_breakout_trades_{symbol}.csv')
    if not os.path.exists(trades_path):
        print(f"  ERROR: No trades file found at {trades_path}")
        return None

    trades = pd.read_csv(trades_path)
    print(f"  Loaded {len(trades)} trades")

    if 'entry_time' in trades.columns:
        trades['entry_time'] = pd.to_datetime(trades['entry_time'], unit='s')

    # Load price data
    price_df = None
    for tf in ['M30', 'H1', 'M15']:
        path = os.path.join(data_dir, f"{symbol}_{tf}.csv")
        if os.path.exists(path):
            price_df = pd.read_csv(path)
            if 'time' in price_df.columns:
                price_df['time'] = pd.to_datetime(price_df['time'], unit='s')
                price_df.set_index('time', inplace=True)
            print(f"  Loaded {len(price_df)} bars ({tf})")
            break

    if price_df is None:
        print(f"  ERROR: No price data found")
        return None

    # Calculate regime metrics
    print(f"\n  Calculating regime metrics...")
    regime_filter = RegimeFilter(RegimeParams())
    metrics = regime_filter.calculate_compression_metrics(price_df)

    print(f"  Metrics calculated:")
    for name in metrics.keys():
        non_nan = metrics[name].notna().sum()
        print(f"    - {name}: {non_nan} valid values")

    # Condition trades
    print(f"\n  Conditioning trades on regime...")
    backtest = RegimeConditionalBacktest(regime_filter)

    compression_threshold = 30.0
    compressed_trades, excluding_trades = backtest.condition_trades(
        trades,
        price_df,
        compression_threshold=compression_threshold
    )

    print(f"  Trade counts:")
    print(f"    - Total: {len(trades)}")
    print(f"    - Compressed days (pct<{compression_threshold}): {len(compressed_trades)}")
    print(f"    - Excluding compressed: {len(excluding_trades)}")

    # Calculate stats
    print(f"\n  Calculating performance stats...")

    baseline = backtest._calculate_trade_stats(trades)
    compressed = backtest._calculate_trade_stats(compressed_trades)
    excluding = backtest._calculate_trade_stats(excluding_trades)

    # Summary
    results = {
        'symbol': symbol,
        'num_trades': len(trades),
        'num_compressed': len(compressed_trades),
        'num_excluding': len(excluding_trades),
        'baseline': baseline,
        'compressed': compressed,
        'excluding': excluding,
        'deltas': {
            'wr_delta': compressed.get('win_rate', 0) - baseline.get('win_rate', 0),
            'pf_delta': compressed.get('profit_factor', 0) - baseline.get('profit_factor', 0),
            'avg_r_delta': compressed.get('avg_r', 0) - baseline.get('avg_r', 0),
        },
    }

    print(f"\n  Results:")
    print(f"    Baseline WR: {baseline.get('win_rate', 0):.2%}")
    print(f"    Compressed WR: {compressed.get('win_rate', 0):.2%}")
    print(f"    Delta: {results['deltas']['wr_delta']:+.2%}")
    print(f"")
    print(f"    Baseline PF: {baseline.get('profit_factor', 0):.2f}")
    print(f"    Compressed PF: {compressed.get('profit_factor', 0):.2f}")
    print(f"    Delta: {results['deltas']['pf_delta']:+.2f}")

    return results


def main():
    """Run quick analysis for all symbols"""
    print("\n" + "="*70)
    print("QUICK REGIME FILTER ANALYSIS")
    print("="*70)

    data_dir = r"C:\Users\86640\mt5_data"
    output_dir = r"C:\Users\86640\london_breakout\output"

    symbols = ['EURUSD', 'USDCAD']
    all_results = {}

    for symbol in symbols:
        try:
            result = quick_analysis(symbol, data_dir, output_dir)
            if result:
                all_results[symbol] = result
        except Exception as e:
            print(f"  ERROR: {str(e)}")
            import traceback
            traceback.print_exc()

    # Save results
    print(f"\n{'='*70}")
    print("SAVING RESULTS")
    print(f"{'='*70}")

    # CSV summary
    summary_data = []
    for symbol, result in all_results.items():
        summary_data.append({
            'symbol': symbol,
            'num_trades': result['num_trades'],
            'num_compressed': result['num_compressed'],
            'num_excluding': result['num_excluding'],
            'baseline_wr': result['baseline'].get('win_rate', 0),
            'compressed_wr': result['compressed'].get('win_rate', 0),
            'wr_delta': result['deltas']['wr_delta'],
            'baseline_pf': result['baseline'].get('profit_factor', 0),
            'compressed_pf': result['compressed'].get('profit_factor', 0),
            'pf_delta': result['deltas']['pf_delta'],
            'baseline_avg_r': result['baseline'].get('avg_r', 0),
            'compressed_avg_r': result['compressed'].get('avg_r', 0),
            'avg_r_delta': result['deltas']['avg_r_delta'],
        })

    if summary_data:
        summary_df = pd.DataFrame(summary_data)
        csv_path = os.path.join(output_dir, 'quick_regime_analysis.csv')
        summary_df.to_csv(csv_path, index=False)
        print(f"\n  Saved quick_regime_analysis.csv")
        print(f"\n{summary_df.to_string(index=False)}")

    # JSON
    json_path = os.path.join(output_dir, 'quick_regime_analysis.json')
    with open(json_path, 'w') as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\n  Saved quick_regime_analysis.json")

    print(f"\n{'='*70}")
    print("QUICK ANALYSIS COMPLETE")
    print(f"{'='*70}\n")

    return all_results


if __name__ == '__main__':
    main()
