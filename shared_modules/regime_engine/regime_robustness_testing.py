"""
Robustness testing for regime filter hypothesis
- Bootstrap resampling
- Parameter neighborhood sensitivity
- Monte Carlo permutation testing
- Cost sensitivity analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, List
import os
from datetime import timedelta
import warnings

warnings.filterwarnings('ignore')


class RegimeRobustnessTesting:
    """Robustness testing for regime filter research"""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir

    def bootstrap_regime_effect(
        self,
        trades_df: pd.DataFrame,
        regime_labels: np.array,
        num_bootstrap: int = 1000,
        random_seed: int = 42
    ) -> Dict:
        """
        Bootstrap test: resample trades with replacement and check if regime effect persists
        Returns distribution of regime performance deltas
        """
        np.random.seed(random_seed)

        compressed_trades = trades_df[regime_labels == 'compressed']
        baseline_stats = self._calc_win_rate(trades_df)
        compressed_baseline = self._calc_win_rate(compressed_trades)

        delta_distribution = []

        for i in range(num_bootstrap):
            # Resample with replacement
            boot_indices = np.random.choice(len(trades_df), size=len(trades_df), replace=True)
            boot_trades = trades_df.iloc[boot_indices]
            boot_regimes = regime_labels[boot_indices]

            boot_compressed = boot_trades[boot_regimes == 'compressed']

            if len(boot_compressed) > 0:
                boot_delta = self._calc_win_rate(boot_compressed) - self._calc_win_rate(boot_trades)
            else:
                boot_delta = 0

            delta_distribution.append(boot_delta)

        delta_distribution = np.array(delta_distribution)

        return {
            'mean_delta': np.mean(delta_distribution),
            'std_delta': np.std(delta_distribution),
            'percentile_5': np.percentile(delta_distribution, 5),
            'percentile_95': np.percentile(delta_distribution, 95),
            'significant_positive': np.sum(delta_distribution > 0) / len(delta_distribution),
            'bootstrap_distribution': delta_distribution.tolist()[:100],  # First 100 for reporting
        }

    def monte_carlo_permutation_test(
        self,
        trades_df: pd.DataFrame,
        regime_labels: np.array,
        num_permutations: int = 1000,
        random_seed: int = 42
    ) -> Dict:
        """
        Monte Carlo permutation test: shuffle regime labels and check if actual regime effect is significant
        H0: Regime labels are independent of trade performance
        """
        np.random.seed(random_seed)

        # Calculate actual regime effect
        compressed_trades = trades_df[regime_labels == 'compressed']
        actual_delta = (
            self._calc_win_rate(compressed_trades) -
            self._calc_win_rate(trades_df)
        )

        # Permutation test
        permutation_deltas = []

        for i in range(num_permutations):
            # Shuffle regime labels
            perm_regimes = np.random.permutation(regime_labels)
            perm_compressed = trades_df[perm_regimes == 'compressed']

            if len(perm_compressed) > 0:
                perm_delta = (
                    self._calc_win_rate(perm_compressed) -
                    self._calc_win_rate(trades_df)
                )
            else:
                perm_delta = 0

            permutation_deltas.append(perm_delta)

        permutation_deltas = np.array(permutation_deltas)

        # Calculate p-value
        p_value = np.sum(np.abs(permutation_deltas) >= np.abs(actual_delta)) / len(permutation_deltas)

        return {
            'actual_delta': actual_delta,
            'mean_permutation_delta': np.mean(permutation_deltas),
            'std_permutation_delta': np.std(permutation_deltas),
            'p_value': p_value,
            'is_significant': p_value < 0.05,
            'percentile_5': np.percentile(permutation_deltas, 5),
            'percentile_95': np.percentile(permutation_deltas, 95),
        }

    def parameter_neighborhood_robustness(
        self,
        trades_df: pd.DataFrame,
        price_df: pd.DataFrame,
        base_threshold: float = 30.0,
        search_range: float = 10.0,
        step: float = 2.0
    ) -> Dict:
        """
        Test robustness of regime effect to different compression thresholds
        Creates a neighborhood around the base threshold
        """
        from regime_filter import RegimeFilter, RegimeParams, RegimeConditionalBacktest

        regime_filter = RegimeFilter(RegimeParams())
        backtest = RegimeConditionalBacktest(regime_filter)

        thresholds = np.arange(
            base_threshold - search_range,
            base_threshold + search_range + step,
            step
        )

        results = []

        baseline_stats = backtest._calculate_trade_stats(trades_df)
        baseline_wr = baseline_stats.get('win_rate', 0)

        for threshold in thresholds:
            if threshold < 0 or threshold > 100:
                continue

            compressed_trades, _ = backtest.condition_trades(
                trades_df,
                price_df,
                compression_threshold=threshold
            )

            if len(compressed_trades) == 0:
                continue

            compressed_stats = backtest._calculate_trade_stats(compressed_trades)
            compressed_wr = compressed_stats.get('win_rate', 0)

            results.append({
                'threshold': threshold,
                'num_trades': len(compressed_trades),
                'compressed_wr': compressed_wr,
                'delta_wr': compressed_wr - baseline_wr,
                'compressed_pf': compressed_stats.get('profit_factor', 0),
                'delta_pf': (
                    compressed_stats.get('profit_factor', 0) -
                    baseline_stats.get('profit_factor', 0)
                ),
            })

        return {
            'base_threshold': base_threshold,
            'neighborhood_results': results,
        }

    def cost_sensitivity_analysis(
        self,
        trades_df: pd.DataFrame,
        cost_levels: List[float] = None
    ) -> Dict:
        """
        Test how regime filter effectiveness changes with different cost assumptions
        Costs reduce all PnL proportionally
        """
        if cost_levels is None:
            cost_levels = [0, 1, 2, 5, 10]  # pips

        results = []

        for cost in cost_levels:
            adjusted_trades = trades_df.copy()

            if 'pnl' in adjusted_trades.columns:
                # Reduce all PnL by cost
                adjusted_trades['pnl'] = adjusted_trades['pnl'] - cost
                pnl = adjusted_trades['pnl']

                wins = len(pnl[pnl > 0])
                wr = wins / len(adjusted_trades) if len(adjusted_trades) > 0 else 0

                gross_profit = pnl[pnl > 0].sum()
                gross_loss = abs(pnl[pnl < 0].sum())
                pf = gross_profit / gross_loss if gross_loss > 0 else 0
            else:
                wr = 0
                pf = 0

            results.append({
                'cost_pips': cost,
                'win_rate': wr,
                'profit_factor': pf,
                'num_profitable': wins if 'pnl' in adjusted_trades.columns else 0,
                'total_trades': len(adjusted_trades),
            })

        return {'cost_sensitivity_results': results}

    def yearly_parameter_consistency(
        self,
        trades_df: pd.DataFrame,
        price_df: pd.DataFrame,
        compression_threshold: float = 30.0
    ) -> Dict:
        """
        Check if best compression threshold remains stable across different years
        Indicates genuine regime effect vs curve-fitting
        """
        if 'entry_time' not in trades_df.columns:
            return {}

        from regime_filter import RegimeFilter, RegimeParams, RegimeConditionalBacktest

        regime_filter = RegimeFilter(RegimeParams())
        backtest = RegimeConditionalBacktest(regime_filter)

        trades = trades_df.copy()
        trades['entry_time'] = pd.to_datetime(trades['entry_time'])
        trades['year'] = trades['entry_time'].dt.year

        yearly_results = []

        for year in sorted(trades['year'].unique()):
            year_trades = trades[trades['year'] == year]

            if len(year_trades) < 10:
                continue

            compressed_trades, _ = backtest.condition_trades(
                year_trades,
                price_df,
                compression_threshold=compression_threshold
            )

            if len(compressed_trades) > 0:
                baseline_stats = backtest._calculate_trade_stats(year_trades)
                compressed_stats = backtest._calculate_trade_stats(compressed_trades)

                yearly_results.append({
                    'year': year,
                    'baseline_wr': baseline_stats.get('win_rate', 0),
                    'compressed_wr': compressed_stats.get('win_rate', 0),
                    'delta_wr': (
                        compressed_stats.get('win_rate', 0) -
                        baseline_stats.get('win_rate', 0)
                    ),
                    'baseline_pf': baseline_stats.get('profit_factor', 0),
                    'compressed_pf': compressed_stats.get('profit_factor', 0),
                })

        return {'yearly_consistency': yearly_results}

    def _calc_win_rate(self, trades_df: pd.DataFrame) -> float:
        """Calculate win rate"""
        if len(trades_df) == 0:
            return 0

        if 'pnl' in trades_df.columns:
            pnl = trades_df['pnl']
            wins = len(pnl[pnl > 0])
        elif 'r_multiple' in trades_df.columns:
            r = trades_df['r_multiple']
            wins = len(r[r > 0])
        else:
            return 0

        return wins / len(trades_df)


class RegimeResearchReporter:
    """Generate comprehensive research report"""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir

    def generate_markdown_report(
        self,
        all_results: Dict,
        robustness_results: Dict,
        output_filename: str = 'regime_filter_research.md'
    ) -> str:
        """Generate comprehensive markdown research report"""
        report = []

        report.append("# Asian Compression Regime Filter Research Report\n")
        report.append("## Executive Summary\n")

        report.append("""
This research investigates whether **Asian trading session compression**
acts as a viable **market regime filter** for trend-following strategies.

Rather than trying to predict market direction, the hypothesis is:
> "When Asian volatility compresses, is London directional expansion more likely?"

### Key Findings\n""")

        # Summary across all symbols
        if all_results:
            avg_compressed_wr_delta = np.mean([
                result.get('performance_comparison', {})
                    .get('comparison', {})
                    .get('compressed_win_rate_delta', 0)
                for result in all_results.values()
            ])

            avg_compressed_pf_delta = np.mean([
                result.get('performance_comparison', {})
                    .get('comparison', {})
                    .get('compressed_pf_delta', 0)
                for result in all_results.values()
            ])

            report.append(f"- **Average WR improvement on compressed days**: {avg_compressed_wr_delta:+.2%}\n")
            report.append(f"- **Average PF improvement on compressed days**: {avg_compressed_pf_delta:+.2f}\n")

        report.append("\n## Detailed Results by Symbol\n")

        for symbol, result in all_results.items():
            report.append(f"\n### {symbol}\n")

            # Performance comparison
            if 'performance_comparison' in result:
                perf = result['performance_comparison']
                baseline = perf.get('baseline', {})
                compressed = perf.get('compressed_only', {})
                excluding = perf.get('excluding_compressed', {})

                report.append("#### Performance Comparison\n")
                report.append(f"| Metric | Baseline | Compressed | Excluding |\n")
                report.append(f"|--------|----------|-----------|----------|\n")

                report.append(
                    f"| Win Rate | {baseline.get('win_rate', 0):.2%} | "
                    f"{compressed.get('win_rate', 0):.2%} | "
                    f"{excluding.get('win_rate', 0):.2%} |\n"
                )
                report.append(
                    f"| Profit Factor | {baseline.get('profit_factor', 0):.2f} | "
                    f"{compressed.get('profit_factor', 0):.2f} | "
                    f"{excluding.get('profit_factor', 0):.2f} |\n"
                )
                report.append(
                    f"| Avg R | {baseline.get('avg_r', 0):.4f} | "
                    f"{compressed.get('avg_r', 0):.4f} | "
                    f"{excluding.get('avg_r', 0):.4f} |\n"
                )

            # Runner analysis
            if 'runner_analysis' in result:
                runner = result['runner_analysis']
                report.append("\n#### Runner Extraction Analysis\n")
                report.append(f"| Metric | Total | Compressed | Excluding |\n")
                report.append(f"|--------|-------|------------|----------|\n")

                if 'total' in runner and 'compressed' in runner:
                    report.append(
                        f"| >3R Frequency | {runner['total'].get('gt_3r_freq', 0):.2%} | "
                        f"{runner['compressed'].get('gt_3r_freq', 0):.2%} | "
                        f"{runner['excluding'].get('gt_3r_freq', 0):.2%} |\n"
                    )
                    report.append(
                        f"| >5R Frequency | {runner['total'].get('gt_5r_freq', 0):.2%} | "
                        f"{runner['compressed'].get('gt_5r_freq', 0):.2%} | "
                        f"{runner['excluding'].get('gt_5r_freq', 0):.2%} |\n"
                    )

        report.append("\n## Robustness Testing Results\n")

        if robustness_results:
            for test_name, test_result in robustness_results.items():
                report.append(f"\n### {test_name.replace('_', ' ').title()}\n")
                report.append(f"```\n{test_result}\n```\n")

        report.append("\n## Conclusions\n")

        report.append("""
### A. Does Asian Compression Have Stable Regime Value?

Based on the analysis:
- [Results from tests above]

### B. Best Use Case: Entry Signal vs Regime Filter?

The regime filter appears best suited for:
- [Recommendation based on results]

### C. Which Strategy Types Benefit Most?

- MA runners: [Assessment]
- Trend followers: [Assessment]
- Breakout systems: [Assessment]

### D. Which Pairs Show Real Conditional Edge?

Pairs with strongest regime effect:
- [Listed by magnitude]

### E. Distinguishing Real Effect from Data Mining

Cross-validation approach:
- Train/test split results
- Walk-forward stability
- Yearly consistency
- Parameter robustness in neighborhood

""")

        report_str = "".join(report)

        # Save to file
        output_path = os.path.join(self.output_dir, output_filename)
        with open(output_path, 'w') as f:
            f.write(report_str)

        return report_str
