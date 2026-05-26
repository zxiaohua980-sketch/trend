"""
Complete execution pipeline for regime filter research
Runs all analysis components and generates final reports
"""

import pandas as pd
import numpy as np
import os
import json
import sys
from datetime import datetime
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')

from research_regime_filter import RegimeFilterResearch
from regime_robustness_testing import RegimeRobustnessTesting, RegimeResearchReporter
from regime_filter import RegimeFilter, RegimeParams


def main():
    """Execute complete research pipeline"""
    print("\n" + "="*80)
    print("COMPLETE ASIAN COMPRESSION REGIME FILTER RESEARCH PIPELINE")
    print("="*80)

    data_dir = r"C:\Users\86640\mt5_data"
    output_dir = r"C:\Users\86640\london_breakout\output"

    # Step 1: Run main research analysis
    print("\n[STEP 1] Running primary regime filter analysis...")
    print("-" * 80)

    research = RegimeFilterResearch(data_dir, output_dir)
    symbols = ['EURUSD', 'USDCAD']

    all_results = {}
    for symbol in symbols:
        try:
            result = research.run_single_symbol_analysis(
                symbol,
                compression_threshold=30.0
            )
            all_results[symbol] = result
        except Exception as e:
            print(f"  ERROR analyzing {symbol}: {str(e)}")
            import traceback
            traceback.print_exc()

    print(f"\nCompleted analysis for {len(all_results)} symbols")

    # Step 2: Save primary results to CSV
    print("\n[STEP 2] Saving primary results to CSV...")
    print("-" * 80)

    try:
        research.save_results_to_csv(all_results, output_dir)
    except Exception as e:
        print(f"  ERROR saving CSV results: {str(e)}")
        import traceback
        traceback.print_exc()

    # Step 3: Robustness testing
    print("\n[STEP 3] Running robustness tests...")
    print("-" * 80)

    robustness = RegimeRobustnessTesting(output_dir)
    robustness_results = {}

    for symbol in symbols:
        try:
            print(f"\n  {symbol}:")

            # Load trades
            trades_path = os.path.join(output_dir, f'london_breakout_trades_{symbol}.csv')
            if not os.path.exists(trades_path):
                print(f"    Skipping - no trade data")
                continue

            trades = pd.read_csv(trades_path)
            if 'entry_time' in trades.columns:
                trades['entry_time'] = pd.to_datetime(trades['entry_time'], unit='s')

            # Load price data
            price_df = research.load_price_data(symbol)
            if len(price_df) == 0:
                print(f"    Skipping - no price data")
                continue

            # Get regime labels
            regime_filter = RegimeFilter()
            compression_days = regime_filter.identify_compression_regime(
                price_df,
                compression_threshold=30.0
            )

            regime_array = np.array([
                'compressed' if val else 'normal'
                for val in compression_days
            ])

            # Run robustness tests
            symbol_robustness = {}

            # Bootstrap test
            print(f"    Running bootstrap test...")
            symbol_robustness['bootstrap'] = robustness.bootstrap_regime_effect(
                trades,
                regime_array,
                num_bootstrap=1000
            )

            # Monte Carlo test
            print(f"    Running Monte Carlo permutation test...")
            symbol_robustness['monte_carlo'] = robustness.monte_carlo_permutation_test(
                trades,
                regime_array,
                num_permutations=1000
            )

            # Parameter neighborhood
            print(f"    Testing parameter neighborhood...")
            symbol_robustness['parameter_neighborhood'] = (
                robustness.parameter_neighborhood_robustness(
                    trades,
                    price_df,
                    base_threshold=30.0,
                    search_range=10.0
                )
            )

            # Cost sensitivity
            print(f"    Testing cost sensitivity...")
            symbol_robustness['cost_sensitivity'] = robustness.cost_sensitivity_analysis(
                trades,
                cost_levels=[0, 1, 2, 5, 10]
            )

            # Yearly consistency
            print(f"    Testing yearly consistency...")
            symbol_robustness['yearly_consistency'] = (
                robustness.yearly_parameter_consistency(
                    trades,
                    price_df,
                    compression_threshold=30.0
                )
            )

            robustness_results[symbol] = symbol_robustness

        except Exception as e:
            print(f"    ERROR in robustness testing: {str(e)}")
            import traceback
            traceback.print_exc()

    # Step 4: Save robustness results
    print("\n[STEP 4] Saving robustness test results...")
    print("-" * 80)

    robustness_json_path = os.path.join(output_dir, 'robustness_test_results.json')
    with open(robustness_json_path, 'w') as f:
        json.dump(robustness_results, f, indent=2, default=str)
    print(f"  Saved robustness_test_results.json")

    # Save parameter neighborhood as CSV
    param_results = []
    for symbol, symbol_results in robustness_results.items():
        if 'parameter_neighborhood' in symbol_results:
            param_data = symbol_results['parameter_neighborhood']
            if 'neighborhood_results' in param_data:
                for result in param_data['neighborhood_results']:
                    result['symbol'] = symbol
                    param_results.append(result)

    if param_results:
        param_df = pd.DataFrame(param_results)
        param_df.to_csv(
            os.path.join(output_dir, 'parameter_robustness.csv'),
            index=False
        )
        print(f"  Saved parameter_robustness.csv")

    # Save cost sensitivity as CSV
    cost_results = []
    for symbol, symbol_results in robustness_results.items():
        if 'cost_sensitivity' in symbol_results:
            cost_data = symbol_results['cost_sensitivity']
            if 'cost_sensitivity_results' in cost_data:
                for result in cost_data['cost_sensitivity_results']:
                    result['symbol'] = symbol
                    cost_results.append(result)

    if cost_results:
        cost_df = pd.DataFrame(cost_results)
        cost_df.to_csv(
            os.path.join(output_dir, 'cost_sensitivity.csv'),
            index=False
        )
        print(f"  Saved cost_sensitivity.csv")

    # Step 5: Generate markdown report
    print("\n[STEP 5] Generating comprehensive markdown report...")
    print("-" * 80)

    try:
        reporter = RegimeResearchReporter(output_dir)
        report = reporter.generate_markdown_report(
            all_results,
            robustness_results,
            output_filename='regime_filter_research.md'
        )
        print(f"  Generated regime_filter_research.md")
    except Exception as e:
        print(f"  ERROR generating report: {str(e)}")
        import traceback
        traceback.print_exc()

    # Step 6: Generate summary statistics
    print("\n[STEP 6] Generating summary statistics...")
    print("-" * 80)

    summary = generate_research_summary(all_results, robustness_results)

    summary_path = os.path.join(output_dir, 'research_summary.json')
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"  Saved research_summary.json")

    # Final summary
    print("\n" + "="*80)
    print("RESEARCH EXECUTION COMPLETE")
    print("="*80)

    print("\nGenerated files:")
    print("  1. regime_filter_research.md - Comprehensive research report")
    print("  2. conditional_performance_by_regime.csv - Performance comparison")
    print("  3. runner_analysis.csv - Runner extraction analysis")
    print("  4. yearly_regime_stability.csv - Yearly stability analysis")
    print("  5. compression_percentile_analysis.csv - Percentile sensitivity")
    print("  6. parameter_robustness.csv - Parameter neighborhood robustness")
    print("  7. cost_sensitivity.csv - Cost sensitivity analysis")
    print("  8. robustness_test_results.json - Detailed robustness results")
    print("  9. research_summary.json - Summary statistics")
    print("  10. regime_research_results.json - Complete analysis results")

    print("\nKey directories:")
    print(f"  Output: {output_dir}")

    print("\n" + "="*80 + "\n")


def generate_research_summary(all_results: dict, robustness_results: dict) -> dict:
    """Generate summary statistics"""
    summary = {
        'timestamp': datetime.now().isoformat(),
        'total_symbols_analyzed': len(all_results),
        'symbols': list(all_results.keys()),
    }

    # Average metrics across symbols
    win_rate_deltas = []
    pf_deltas = []
    gt_3r_freq_deltas = []
    gt_5r_freq_deltas = []

    for symbol, result in all_results.items():
        if 'performance_comparison' in result:
            perf = result['performance_comparison']
            if 'comparison' in perf:
                comp = perf['comparison']
                if comp.get('compressed_win_rate_delta'):
                    win_rate_deltas.append(comp.get('compressed_win_rate_delta', 0))
                if comp.get('compressed_pf_delta'):
                    pf_deltas.append(comp.get('compressed_pf_delta', 0))

        if 'runner_analysis' in result:
            runner = result['runner_analysis']
            if 'total' in runner and 'compressed' in runner:
                total_3r = runner['total'].get('gt_3r_freq', 0)
                compressed_3r = runner['compressed'].get('gt_3r_freq', 0)
                if total_3r > 0 and compressed_3r > 0:
                    gt_3r_freq_deltas.append(compressed_3r - total_3r)

                total_5r = runner['total'].get('gt_5r_freq', 0)
                compressed_5r = runner['compressed'].get('gt_5r_freq', 0)
                if total_5r > 0 and compressed_5r > 0:
                    gt_5r_freq_deltas.append(compressed_5r - total_5r)

    summary['average_metrics'] = {
        'avg_win_rate_delta': np.mean(win_rate_deltas) if win_rate_deltas else 0,
        'avg_pf_delta': np.mean(pf_deltas) if pf_deltas else 0,
        'avg_gt_3r_freq_delta': np.mean(gt_3r_freq_deltas) if gt_3r_freq_deltas else 0,
        'avg_gt_5r_freq_delta': np.mean(gt_5r_freq_deltas) if gt_5r_freq_deltas else 0,
    }

    # Robustness summary
    monte_carlo_p_values = []
    bootstrap_significant_pct = []

    for symbol, symbol_robustness in robustness_results.items():
        if 'monte_carlo' in symbol_robustness:
            mc = symbol_robustness['monte_carlo']
            monte_carlo_p_values.append(mc.get('p_value', 1))

        if 'bootstrap' in symbol_robustness:
            boot = symbol_robustness['bootstrap']
            bootstrap_significant_pct.append(
                boot.get('significant_positive', 0)
            )

    summary['robustness_summary'] = {
        'avg_monte_carlo_p_value': np.mean(monte_carlo_p_values) if monte_carlo_p_values else 1.0,
        'all_mc_significant': all(p < 0.05 for p in monte_carlo_p_values),
        'avg_bootstrap_positive_pct': np.mean(bootstrap_significant_pct) if bootstrap_significant_pct else 0,
    }

    return summary


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nResearch interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nFATAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
