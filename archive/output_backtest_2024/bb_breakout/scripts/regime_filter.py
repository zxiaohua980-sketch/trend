"""
Asian Compression Regime Filter Module
Tests whether Asian compression acts as a regime filter for trend strategies
"""

import pandas as pd
import numpy as np
from datetime import datetime, time, timedelta
from dataclasses import dataclass
from typing import Tuple, Dict, List, Optional
import warnings

warnings.filterwarnings('ignore')


@dataclass
class RegimeParams:
    """Configurable parameters for regime detection"""
    # Rolling window parameters
    adr_window: int = 14
    atr_window: int = 14
    volatility_window: int = 14
    efficiency_window: int = 10
    percentile_window: int = 50

    # Asian session hours (UTC+0 equivalent, adjust based on your timezone)
    asian_open: time = time(0, 0)  # Tokyo open
    asian_close: time = time(8, 30)  # Before London open

    london_open: time = time(8, 0)
    london_close: time = time(17, 0)

    ny_open: time = time(13, 0)
    ny_close: time = time(21, 0)


class RegimeFilter:
    """Calculate Asian compression regime metrics"""

    def __init__(self, params: RegimeParams = None):
        self.params = params or RegimeParams()

    def calculate_asian_range(self, df: pd.DataFrame) -> pd.Series:
        """
        Calculate Asian session range (high - low during Asian hours)
        Assumes df has 'time' column with datetime and OHLC columns
        """
        df_copy = df.copy()

        if isinstance(df_copy.index, pd.DatetimeIndex):
            df_copy['hour'] = df_copy.index.hour
        else:
            df_copy['time'] = pd.to_datetime(df_copy['time'])
            df_copy['hour'] = df_copy['time'].dt.hour

        asian_ranges = []

        for i in range(len(df_copy)):
            current_row = df_copy.iloc[i]
            current_date = current_row['time'] if 'time' in df_copy.columns else df_copy.index[i]
            current_date = pd.to_datetime(current_date)

            # Find all bars within Asian session for this day
            asian_start = current_date.replace(hour=0, minute=0)
            asian_end = current_date.replace(hour=8, minute=30)

            asian_bars = df_copy[(df_copy.index >= asian_start) & (df_copy.index < asian_end)]

            if len(asian_bars) > 0:
                asian_high = asian_bars['high'].max()
                asian_low = asian_bars['low'].min()
                asian_range = asian_high - asian_low
            else:
                asian_range = np.nan

            asian_ranges.append(asian_range)

        return pd.Series(asian_ranges, index=df_copy.index)

    def calculate_adr(self, df: pd.DataFrame) -> pd.Series:
        """Calculate Average Daily Range"""
        daily_range = df['high'] - df['low']
        adr = daily_range.rolling(window=self.params.adr_window).mean()
        return adr

    def calculate_atr(self, df: pd.DataFrame, use_typical: bool = True) -> pd.Series:
        """Calculate Average True Range"""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=self.params.atr_window).mean()
        return atr

    def calculate_compression_metrics(self, df: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        Calculate all 10 compression regime metrics
        Returns dict of all metrics
        """
        df = df.copy()

        # Ensure datetime index
        if not isinstance(df.index, pd.DatetimeIndex):
            df['datetime'] = pd.to_datetime(df['time'])
            df.set_index('datetime', inplace=True)

        metrics = {}

        # 1. Asian range (absolute)
        metrics['asian_range_abs'] = self.calculate_asian_range(df)

        # 2. Asian range / ADR
        adr = self.calculate_adr(df)
        metrics['asian_range_adr'] = metrics['asian_range_abs'] / (adr + 1e-10)

        # 3. Asian range / ATR
        atr = self.calculate_atr(df)
        metrics['asian_range_atr'] = metrics['asian_range_abs'] / (atr + 1e-10)

        # 4. Asian range percentile
        metrics['asian_range_pct'] = metrics['asian_range_abs'].rolling(
            window=self.params.percentile_window
        ).apply(
            lambda x: pd.Series(x).rank(pct=True).iloc[-1] * 100,
            raw=False
        )

        # 5. Rolling median ratio (Asian range vs rolling median of recent ranges)
        rolling_median = metrics['asian_range_abs'].rolling(
            window=self.params.percentile_window
        ).median()
        metrics['rolling_median_ratio'] = (metrics['asian_range_abs'] + 1e-10) / (rolling_median + 1e-10)

        # 6. Overlap ratio (bars that touch both Asian and London ranges)
        metrics['overlap_ratio'] = self._calculate_overlap_ratio(df)

        # 7. Realized volatility percentile
        returns = np.log(df['close'] / df['close'].shift(1))
        realized_vol = returns.rolling(window=self.params.volatility_window).std()
        vol_pct = realized_vol.rolling(window=self.params.percentile_window).apply(
            lambda x: pd.Series(x).rank(pct=True).iloc[-1] * 100,
            raw=False
        )
        metrics['realized_vol_pct'] = vol_pct

        # 8. Inside bar density (bars within previous bar's range)
        metrics['inside_bar_density'] = self._calculate_inside_bar_density(df)

        # 9. Wick compression (ratio of wicks to range)
        metrics['wick_compression'] = self._calculate_wick_compression(df)

        # 10. Asian session directional efficiency
        metrics['asian_efficiency'] = self._calculate_asian_efficiency(df)

        return metrics

    def _calculate_overlap_ratio(self, df: pd.DataFrame) -> pd.Series:
        """
        Calculate overlap ratio: proportion of bars that span across Asian/London boundary
        High overlap = less clean separation = more compression-like
        """
        overlap_ratios = []

        for i in range(len(df)):
            current_bar = df.iloc[i]

            # Check if this bar's high/low spans 8:00 UTC (Asian-London boundary)
            # This is a simplified calculation
            bar_range = current_bar['high'] - current_bar['low']

            if bar_range > 0:
                # As a proxy: lower range bars relative to recent avg = more overlap-like
                recent_ranges = (df.iloc[max(0, i-20):i]['high'] - df.iloc[max(0, i-20):i]['low']).mean()
                overlap_ratio = bar_range / (recent_ranges + 1e-10)
            else:
                overlap_ratio = np.nan

            overlap_ratios.append(overlap_ratio)

        return pd.Series(overlap_ratios, index=df.index)

    def _calculate_inside_bar_density(self, df: pd.DataFrame) -> pd.Series:
        """Count inside bars in rolling window"""
        window = 14
        inside_counts = []

        for i in range(len(df)):
            if i < window:
                inside_counts.append(np.nan)
                continue

            recent = df.iloc[i-window:i]
            prev_high = recent['high'].iloc[-2]
            prev_low = recent['low'].iloc[-2]
            curr_high = recent['high'].iloc[-1]
            curr_low = recent['low'].iloc[-1]

            inside = 1 if (curr_high <= prev_high and curr_low >= prev_low) else 0

            total_inside = sum([
                1 if (
                    (recent['high'].iloc[j] <= recent['high'].iloc[j-1]) and
                    (recent['low'].iloc[j] >= recent['low'].iloc[j-1])
                ) else 0
                for j in range(1, len(recent))
            ])

            inside_counts.append(total_inside / window)

        return pd.Series(inside_counts, index=df.index)

    def _calculate_wick_compression(self, df: pd.DataFrame) -> pd.Series:
        """Ratio of wicks (high-close + open-low) to full range"""
        close_open_diff = np.abs(df['close'] - df['open'])
        high_low_range = df['high'] - df['low']

        # Wick sizes
        upper_wick = df['high'] - np.maximum(df['open'], df['close'])
        lower_wick = np.minimum(df['open'], df['close']) - df['low']
        total_wicks = upper_wick + lower_wick

        body_ratio = (close_open_diff + 1e-10) / (high_low_range + 1e-10)
        wick_ratio = (total_wicks + 1e-10) / (high_low_range + 1e-10)

        return wick_ratio

    def _calculate_asian_efficiency(self, df: pd.DataFrame) -> pd.Series:
        """
        Calculate directional efficiency of Asian session
        = distance_moved / total_range
        High efficiency = strong directional move
        Low efficiency = choppy, ranging
        """
        efficiencies = []

        for i in range(len(df)):
            current_date = df.index[i]
            asian_start = current_date.replace(hour=0, minute=0)
            asian_end = current_date.replace(hour=8, minute=30)

            asian_bars = df[(df.index >= asian_start) & (df.index < asian_end)]

            if len(asian_bars) < 2:
                efficiencies.append(np.nan)
                continue

            # Direction: close of last bar - open of first bar
            distance_moved = abs(asian_bars['close'].iloc[-1] - asian_bars['open'].iloc[0])
            total_range = asian_bars['high'].max() - asian_bars['low'].min()

            if total_range > 0:
                efficiency = distance_moved / total_range
            else:
                efficiency = 0

            efficiencies.append(efficiency)

        return pd.Series(efficiencies, index=df.index)

    def identify_compression_regime(
        self,
        df: pd.DataFrame,
        compression_threshold_pct: float = 30.0
    ) -> pd.Series:
        """
        Identify compression days: asian_range_pct < threshold
        Returns boolean series
        """
        metrics = self.calculate_compression_metrics(df)
        compression_days = metrics['asian_range_pct'] < compression_threshold_pct
        return compression_days

    def create_regime_label(
        self,
        df: pd.DataFrame,
        compression_pct_threshold: float = 30.0,
        efficiency_threshold: float = 0.4
    ) -> pd.Series:
        """
        Create regime labels: 'compressed', 'normal', 'expansion'
        """
        metrics = self.calculate_compression_metrics(df)

        labels = []
        for i in range(len(df)):
            range_pct = metrics['asian_range_pct'].iloc[i]
            efficiency = metrics['asian_efficiency'].iloc[i]

            if pd.isna(range_pct) or pd.isna(efficiency):
                labels.append('unknown')
            elif range_pct < compression_pct_threshold:
                labels.append('compressed')
            elif efficiency > efficiency_threshold:
                labels.append('expansion')
            else:
                labels.append('normal')

        return pd.Series(labels, index=df.index)


class RegimeConditionalBacktest:
    """Test strategy performance conditional on regime"""

    def __init__(self, regime_filter: RegimeFilter):
        self.regime_filter = regime_filter

    def condition_trades(
        self,
        trades_df: pd.DataFrame,
        price_df: pd.DataFrame,
        regime_type: str = 'compressed',
        compression_threshold: float = 30.0
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Split trades into two groups:
        - trades during specified regime
        - trades during other regimes

        Returns (filtered_trades, excluded_trades)
        """
        # Calculate compression metric for each trade's entry date
        compression_days = self.regime_filter.identify_compression_regime(
            price_df,
            compression_threshold
        )

        # Add regime label to trades
        trades_df_copy = trades_df.copy()

        if 'entry_time' in trades_df_copy.columns:
            trades_df_copy['entry_datetime'] = pd.to_datetime(trades_df_copy['entry_time'])
        else:
            trades_df_copy['entry_datetime'] = pd.to_datetime(trades_df_copy.index)

        # Map compression status to each trade
        trades_df_copy['is_compressed'] = trades_df_copy['entry_datetime'].apply(
            lambda x: compression_days.get(x, False) if hasattr(compression_days, 'get') else False
        )

        filtered = trades_df_copy[trades_df_copy['is_compressed']]
        excluded = trades_df_copy[~trades_df_copy['is_compressed']]

        return filtered, excluded

    def compare_regime_performance(
        self,
        trades_df: pd.DataFrame,
        price_df: pd.DataFrame,
        compression_threshold: float = 30.0
    ) -> Dict[str, Dict]:
        """
        Compare performance: baseline vs compressed-only vs excluding-compressed

        Returns dict with stats for each scenario
        """
        results = {}

        # A. Baseline (all trades)
        baseline_stats = self._calculate_trade_stats(trades_df)
        results['baseline'] = baseline_stats

        # B. Compressed days only
        compressed_trades, excluded_trades = self.condition_trades(
            trades_df,
            price_df,
            compression_threshold=compression_threshold
        )
        compressed_stats = self._calculate_trade_stats(compressed_trades)
        results['compressed_only'] = compressed_stats

        # C. Excluding compressed days
        excluding_stats = self._calculate_trade_stats(excluded_trades)
        results['excluding_compressed'] = excluding_stats

        # Calculate differences
        results['comparison'] = {
            'compressed_win_rate_delta': (
                compressed_stats.get('win_rate', 0) - baseline_stats.get('win_rate', 0)
            ),
            'compressed_avg_r_delta': (
                compressed_stats.get('avg_r', 0) - baseline_stats.get('avg_r', 0)
            ),
            'compressed_pf_delta': (
                compressed_stats.get('profit_factor', 1) - baseline_stats.get('profit_factor', 1)
            ),
            'excluding_win_rate_delta': (
                excluding_stats.get('win_rate', 0) - baseline_stats.get('win_rate', 0)
            ),
        }

        return results

    def _calculate_trade_stats(self, trades_df: pd.DataFrame) -> Dict:
        """Calculate comprehensive trade statistics"""
        if len(trades_df) == 0:
            return {
                'num_trades': 0,
                'win_rate': 0,
                'avg_r': 0,
                'profit_factor': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'largest_win': 0,
                'largest_loss': 0,
                'consecutive_losses': 0,
            }

        stats = {
            'num_trades': len(trades_df),
        }

        # PnL analysis
        if 'pnl' in trades_df.columns or 'profit' in trades_df.columns:
            pnl_col = 'pnl' if 'pnl' in trades_df.columns else 'profit'
            pnl = trades_df[pnl_col]

            wins = pnl[pnl > 0]
            losses = pnl[pnl < 0]

            stats['win_rate'] = len(wins) / len(trades_df) if len(trades_df) > 0 else 0
            stats['total_pnl'] = pnl.sum()
            stats['avg_win'] = wins.mean() if len(wins) > 0 else 0
            stats['avg_loss'] = losses.mean() if len(losses) > 0 else 0

            gross_profit = wins.sum()
            gross_loss = abs(losses.sum())
            stats['profit_factor'] = gross_profit / gross_loss if gross_loss > 0 else 0

            stats['avg_r'] = pnl.mean()
            stats['largest_win'] = wins.max() if len(wins) > 0 else 0
            stats['largest_loss'] = losses.min() if len(losses) > 0 else 0

        # R-multiple analysis
        if 'r_multiple' in trades_df.columns:
            r_vals = trades_df['r_multiple']
            stats['avg_r_multiple'] = r_vals.mean()
            stats['std_r_multiple'] = r_vals.std()
            stats['large_r_count'] = len(r_vals[r_vals > 3])
            stats['very_large_r_count'] = len(r_vals[r_vals > 5])

        # MAE/MFE analysis
        if 'mae' in trades_df.columns and 'mfe' in trades_df.columns:
            stats['avg_mae'] = trades_df['mae'].mean()
            stats['avg_mfe'] = trades_df['mfe'].mean()
            stats['mae_mfe_ratio'] = (
                stats['avg_mfe'] / abs(stats['avg_mae'])
                if stats['avg_mae'] != 0 else 0
            )

        return stats
