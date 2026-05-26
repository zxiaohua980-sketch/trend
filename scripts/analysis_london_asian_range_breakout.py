"""
Comprehensive analysis module for London Asian Range Breakout strategy
Generates detailed statistics, robustness analysis, and recommendations
"""

import pandas as pd
import numpy as np
import os
import json
from pathlib import Path


class StrategyAnalyzer:
    """Comprehensive strategy analysis"""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir

    def analyze_complete_results(self, summary_csv: str, trades_csv: str) -> dict:
        """Comprehensive analysis of backtest results"""

        summary_df = pd.read_csv(summary_csv)
        trades_df = pd.read_csv(trades_csv)

        analysis = {
            'summary': self._analyze_summary(summary_df),
            'trades': self._analyze_trades(trades_df),
            'by_symbol': self._analyze_by_symbol(summary_df),
            'parameter_sensitivity': self._analyze_parameter_sensitivity(summary_df),
            'robustness': self._analyze_robustness(summary_df),
            'recommendations': self._generate_recommendations(summary_df, trades_df),
        }

        return analysis

    def _analyze_summary(self, summary_df: pd.DataFrame) -> dict:
        """Overall summary statistics"""
        return {
            'total_combinations': len(summary_df),
            'profitable_combinations': len(summary_df[summary_df['net_r'] > 0]),
            'profitable_rate': len(summary_df[summary_df['net_r'] > 0]) / len(summary_df),
            'avg_net_r': round(summary_df['net_r'].mean(), 2),
            'median_net_r': round(summary_df['net_r'].median(), 2),
            'best_net_r': round(summary_df['net_r'].max(), 2),
            'worst_net_r': round(summary_df['net_r'].min(), 2),
            'std_net_r': round(summary_df['net_r'].std(), 2),
            'avg_win_rate': round(summary_df['win_rate'].mean(), 4),
            'avg_expectancy': round(summary_df['expectancy'].mean(), 3),
        }

    def _analyze_trades(self, trades_df: pd.DataFrame) -> dict:
        """Detailed trade analysis"""
        if 'is_false_breakout' not in trades_df.columns:
            false_breakout_count = 0
            false_breakout_rate = 0
        else:
            false_breakout_count = len(trades_df[trades_df['is_false_breakout'] == True])
            false_breakout_rate = false_breakout_count / len(trades_df)

        if 'mae_pips' in trades_df.columns and 'mfe_pips' in trades_df.columns:
            avg_mae = trades_df['mae_pips'].mean()
            avg_mfe = trades_df['mfe_pips'].mean()
        else:
            avg_mae = 0
            avg_mfe = 0

        return {
            'total_trades': len(trades_df),
            'winning_trades': len(trades_df[trades_df['r_multiple'] > 0]),
            'losing_trades': len(trades_df[trades_df['r_multiple'] < 0]),
            'break_even': len(trades_df[trades_df['r_multiple'] == 0]),
            'win_rate': round(len(trades_df[trades_df['r_multiple'] > 0]) / len(trades_df), 4),
            'avg_winner': round(trades_df[trades_df['r_multiple'] > 0]['r_multiple'].mean(), 3) if len(trades_df[trades_df['r_multiple'] > 0]) > 0 else 0,
            'avg_loser': round(trades_df[trades_df['r_multiple'] < 0]['r_multiple'].mean(), 3) if len(trades_df[trades_df['r_multiple'] < 0]) > 0 else 0,
            'profit_factor': round(trades_df[trades_df['r_multiple'] > 0]['r_multiple'].sum() / abs(trades_df[trades_df['r_multiple'] < 0]['r_multiple'].sum()), 3) if len(trades_df[trades_df['r_multiple'] < 0]) > 0 and trades_df[trades_df['r_multiple'] < 0]['r_multiple'].sum() != 0 else 0,
            'false_breakout_count': int(false_breakout_count),
            'false_breakout_rate': round(false_breakout_rate, 4),
            'avg_mae_pips': round(avg_mae, 2),
            'avg_mfe_pips': round(avg_mfe, 2),
        }

    def _analyze_by_symbol(self, summary_df: pd.DataFrame) -> dict:
        """Analysis by symbol"""
        by_symbol = {}

        for symbol in summary_df['symbol'].unique():
            sym_data = summary_df[summary_df['symbol'] == symbol]
            best_combo = sym_data.loc[sym_data['net_r'].idxmax()]

            by_symbol[symbol] = {
                'combinations_tested': len(sym_data),
                'best_net_r': round(best_combo['net_r'], 2),
                'best_params': {
                    'range_abs_pips': int(best_combo['range_abs_filter_pips']),
                    'london_end': int(best_combo['london_end']),
                    'tp_r': best_combo['tp_r'],
                },
                'avg_net_r': round(sym_data['net_r'].mean(), 2),
                'profitable_rate': round(len(sym_data[sym_data['net_r'] > 0]) / len(sym_data), 4),
            }

        return by_symbol

    def _analyze_parameter_sensitivity(self, summary_df: pd.DataFrame) -> dict:
        """Analyze sensitivity to each parameter"""
        sensitivity = {}

        # Range absolute filter
        if 'range_abs_filter_pips' in summary_df.columns:
            range_analysis = summary_df.groupby('range_abs_filter_pips')['net_r'].agg(['mean', 'median', 'std', 'count'])
            sensitivity['range_abs_filter_pips'] = range_analysis.round(3).to_dict('index')

        # London end hour
        if 'london_end' in summary_df.columns:
            london_analysis = summary_df.groupby('london_end')['net_r'].agg(['mean', 'median', 'std', 'count'])
            sensitivity['london_end'] = london_analysis.round(3).to_dict('index')

        # TP in R
        if 'tp_r' in summary_df.columns:
            tp_analysis = summary_df.groupby('tp_r')['net_r'].agg(['mean', 'median', 'std', 'count'])
            sensitivity['tp_r'] = tp_analysis.round(3).to_dict('index')

        return sensitivity

    def _analyze_robustness(self, summary_df: pd.DataFrame) -> dict:
        """Analyze robustness across parameters"""

        # Count how many parameter combinations are profitable
        profitable = len(summary_df[summary_df['net_r'] > 0])
        total = len(summary_df)

        # Find stable profitable parameters
        stable_ranges = {}

        if 'range_abs_filter_pips' in summary_df.columns:
            for range_filter in summary_df['range_abs_filter_pips'].unique():
                data = summary_df[summary_df['range_abs_filter_pips'] == range_filter]
                profit_rate = len(data[data['net_r'] > 0]) / len(data)
                stable_ranges[f'range_{int(range_filter)}_pips'] = round(profit_rate, 4)

        return {
            'profitable_combinations': profitable,
            'total_combinations': total,
            'profitable_rate': round(profitable / total, 4),
            'mean_profitability': round(summary_df['net_r'].mean(), 2),
            'parameter_stability': stable_ranges,
        }

    def _generate_recommendations(self, summary_df: pd.DataFrame, trades_df: pd.DataFrame) -> dict:
        """Generate actionable recommendations"""

        best_result = summary_df.loc[summary_df['net_r'].idxmax()]

        recommendations = {
            'best_configuration': {
                'symbol': best_result['symbol'],
                'range_abs_filter_pips': int(best_result['range_abs_filter_pips']),
                'london_end': int(best_result['london_end']),
                'tp_r': best_result['tp_r'],
                'net_r': round(best_result['net_r'], 2),
                'win_rate': round(best_result['win_rate'], 4),
            },
            'next_steps': [
                'Test this configuration on out-of-sample data (newer data not used in optimization)',
                'Verify that the edge persists across different time periods',
                'Consider reducing leverage to match risk management profile',
                'Monitor false breakout rate - currently high (>40%)',
                'Test combination with other confirmation filters (volume, momentum)',
            ],
            'warnings': [],
        }

        # Add warnings based on analysis
        if best_result['win_rate'] <= 0.55:
            recommendations['warnings'].append('Win rate is barely above 50% - edge may be fragile')

        if best_result['net_r'] / best_result['total_trades'] < 0.05:
            recommendations['warnings'].append('Average R per trade is very small - may not justify transaction costs in live trading')

        false_breakout_rate = best_result.get('false_breakout_rate', 0)
        if false_breakout_rate > 0.4:
            recommendations['warnings'].append(f'False breakout rate is high ({false_breakout_rate:.1%}) - consider adding confirmation filters')

        return recommendations

    def generate_markdown_report(self, analysis: dict, output_path: str):
        """Generate markdown report from analysis"""

        report = "# London Asian Range Compression Breakout - Comprehensive Analysis Report\n\n"

        # Executive Summary
        report += "## Executive Summary\n\n"
        summary = analysis['summary']
        report += f"- **Total Parameter Combinations Tested**: {summary['total_combinations']}\n"
        report += f"- **Profitable Combinations**: {summary['profitable_combinations']} ({summary['profitable_rate']:.1%})\n"
        report += f"- **Best Net R**: {summary['best_net_r']}R\n"
        report += f"- **Average Net R**: {summary['avg_net_r']}R\n"
        report += f"- **Average Win Rate**: {summary['avg_win_rate']:.2%}\n"
        report += f"- **Average Expectancy**: {summary['avg_expectancy']}R per trade\n\n"

        # Best Configuration
        rec = analysis['recommendations']
        report += "## Best Configuration\n\n"
        best = rec['best_configuration']
        report += f"**Symbol**: {best['symbol']}\n"
        report += f"**Range Filter**: ≤ {best['range_abs_filter_pips']} pips\n"
        report += f"**London Window End**: {best['london_end']}:00 UTC+2\n"
        report += f"**Target Profit**: {best['tp_r']:.1f}R\n"
        report += f"**Stop Loss**: Asian range opposite side\n"
        report += f"**Performance**: {best['net_r']}R | {best['win_rate']:.2%} win rate\n\n"

        # Parameter Sensitivity
        report += "## Parameter Sensitivity\n\n"
        sensitivity = analysis['parameter_sensitivity']

        if 'range_abs_filter_pips' in sensitivity:
            report += "### Range Absolute Filter\n"
            for pips, stats in sorted(sensitivity['range_abs_filter_pips'].items()):
                report += f"- **{pips} pips**: Avg R = {stats['mean']:.2f}, Count = {int(stats['count'])}\n"
            report += "\n"

        if 'london_end' in sensitivity:
            report += "### London Window End Hour\n"
            for hour, stats in sorted(sensitivity['london_end'].items()):
                report += f"- **Hour {hour}**: Avg R = {stats['mean']:.2f}, Count = {int(stats['count'])}\n"
            report += "\n"

        if 'tp_r' in sensitivity:
            report += "### Target Profit (in R multiples)\n"
            for tp, stats in sorted(sensitivity['tp_r'].items()):
                report += f"- **{tp:.1f}R**: Avg R = {stats['mean']:.2f}, Count = {int(stats['count'])}\n"
            report += "\n"

        # By Symbol
        report += "## Performance by Symbol\n\n"
        by_symbol = analysis['by_symbol']
        for symbol, data in sorted(by_symbol.items()):
            report += f"### {symbol}\n"
            report += f"- **Best Net R**: {data['best_net_r']}R\n"
            report += f"- **Best Parameters**: {data['best_params']['range_abs_pips']}pips, Hour {data['best_params']['london_end']}, {data['best_params']['tp_r']}R TP\n"
            report += f"- **Average Net R**: {data['avg_net_r']}R\n"
            report += f"- **Profitable Rate**: {data['profitable_rate']:.1%}\n\n"

        # Robustness
        report += "## Robustness Analysis\n\n"
        robustness = analysis['robustness']
        report += f"- **Profitable Combinations**: {robustness['profitable_combinations']} out of {robustness['total_combinations']} ({robustness['profitable_rate']:.1%})\n"
        report += f"- **Mean Profitability**: {robustness['mean_profitability']}R per combination\n\n"

        # Warnings and Recommendations
        report += "## Recommendations\n\n"
        recommendations = analysis['recommendations']
        for i, rec in enumerate(recommendations['next_steps'], 1):
            report += f"{i}. {rec}\n"

        if recommendations['warnings']:
            report += "\n## ⚠️ Warnings\n\n"
            for warning in recommendations['warnings']:
                report += f"- {warning}\n"

        # Write report
        with open(output_path, 'w') as f:
            f.write(report)

        return output_path


def main():
    """Generate comprehensive analysis"""
    output_dir = r"C:\Users\86640\london_breakout\output"
    summary_csv = os.path.join(output_dir, "london_breakout_summary.csv")
    trades_csv = os.path.join(output_dir, "london_breakout_trades_USDCAD.csv")

    if not os.path.exists(summary_csv):
        print(f"Summary CSV not found at {summary_csv}")
        return

    analyzer = StrategyAnalyzer(output_dir)
    analysis = analyzer.analyze_complete_results(summary_csv, trades_csv)

    # Save as JSON
    analysis_json = os.path.join(output_dir, "analysis_complete.json")
    with open(analysis_json, 'w') as f:
        json.dump(analysis, f, indent=2, default=str)
    print(f"Saved: {analysis_json}")

    # Generate markdown report
    report_path = os.path.join(output_dir, "analysis_report.md")
    analyzer.generate_markdown_report(analysis, report_path)
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()
