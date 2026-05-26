"""
Bollinger Band Breakout + 50-bar High/Low Breakout - Real Data Research
Using actual MT5 historical data to validate the hypothesis rigorously.

Research Methodology:
1. Version A: Raw signal (BB breakout + 50K high/low)
2. Version B: Add squeeze filter
3. Version C: Add trend filter (EMA200)
4. Version D: Add London session filter
5. Version E: Add breakout quality filter

All versions tested on real historical data with proper lookahead prevention.
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json


class RealDataBBResearch:
    """Main research executor for real data validation"""

    def __init__(self, data_dir: str = "C:\\Users\\86640\\mt5_data"):
        self.data_dir = data_dir
        self.symbols = {
            'EURUSD': ['M15', 'M30'],
            'GBPUSD': ['M15', 'M30'],
            'USDJPY': ['M15', 'M30'],
            'XAUUSD': ['M15', 'M30'],
        }
        self.data_cache = {}
        self.results = {}

    def load_data(self, symbol: str, timeframe: str) -> Optional[pd.DataFrame]:
        """Load real data from MT5 CSV files"""
        key = f"{symbol}_{timeframe}"

        if key in self.data_cache:
            return self.data_cache[key]

        filepath = os.path.join(self.data_dir, f"{symbol}_{timeframe}.csv")

        if not os.path.exists(filepath):
            print(f"❌ File not found: {filepath}")
            return None

        try:
            df = pd.read_csv(filepath)
            # Ensure proper data types and sorting
            df['time'] = pd.to_numeric(df['time'], errors='coerce')
            df = df.sort_values('time').reset_index(drop=True)

            # Remove any rows with NaN
            df = df.dropna(subset=['open', 'high', 'low', 'close'])

            print(f"✅ Loaded {symbol} {timeframe}: {len(df)} candles")
            print(f"   Date range: {pd.to_datetime(df['time'], unit='s').min()} to {pd.to_datetime(df['time'], unit='s').max()}")

            self.data_cache[key] = df
            return df

        except Exception as e:
            print(f"❌ Error loading {filepath}: {e}")
            return None

    def calculate_bollinger_bands(self, df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> Dict[str, np.ndarray]:
        """Calculate Bollinger Bands (no lookahead)"""
        close = df['close'].values

        # Simple moving average
        sma = pd.Series(close).rolling(window=period, min_periods=1).mean().values

        # Standard deviation
        std = pd.Series(close).rolling(window=period, min_periods=1).std().values

        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)

        return {
            'upper': upper,
            'lower': lower,
            'middle': sma,
            'width': upper - lower,
        }

    def calculate_highest_lowest(self, df: pd.DataFrame, lookback: int = 50) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculate highest high and lowest low for past N bars (no lookahead).
        Important: Do NOT include current bar in the lookback window.
        """
        high = df['high'].values
        low = df['low'].values

        highest = np.zeros(len(high))
        lowest = np.zeros(len(low))

        for i in range(len(high)):
            if i == 0:
                highest[i] = high[0]
                lowest[i] = low[0]
            else:
                # Lookback from i-lookback to i-1 (excludes current bar i)
                start_idx = max(0, i - lookback)
                highest[i] = np.max(high[start_idx:i])  # Exclude high[i]
                lowest[i] = np.min(low[start_idx:i])    # Exclude low[i]

        return highest, lowest

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> np.ndarray:
        """Calculate Average True Range"""
        high = df['high'].values
        low = df['low'].values
        close = df['close'].values

        tr = np.zeros(len(high))
        for i in range(len(high)):
            tr[i] = max(
                high[i] - low[i],
                abs(high[i] - (close[i-1] if i > 0 else close[i])),
                abs(low[i] - (close[i-1] if i > 0 else close[i]))
            )

        atr = pd.Series(tr).rolling(window=period, min_periods=1).mean().values
        return atr

    def generate_version_a_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Version A: Raw signal
        - Close > upper BB AND close > highest_high (past 50)
        - Close < lower BB AND close < lowest_low (past 50)
        """
        df = df.copy()

        # Calculate indicators
        bb = self.calculate_bollinger_bands(df, period=20, std_dev=2.0)
        highest, lowest = self.calculate_highest_lowest(df, lookback=50)

        # Long signal: Close > upper BB AND close > highest (past 50)
        long_signal = (df['close'].values > bb['upper']) & (df['close'].values > highest)

        # Short signal: Close < lower BB AND close < lowest (past 50)
        short_signal = (df['close'].values < bb['lower']) & (df['close'].values < lowest)

        df['version_a_long'] = long_signal.astype(int)
        df['version_a_short'] = short_signal.astype(int)
        df['bb_upper'] = bb['upper']
        df['bb_lower'] = bb['lower']
        df['highest_50'] = highest
        df['lowest_50'] = lowest

        return df

    def generate_version_b_signals(self, df: pd.DataFrame,
                                   width_percentile: int = 30,
                                   squeeze_lookback: int = 100) -> pd.DataFrame:
        """
        Version B: Squeeze filter
        - Signal only when BB width is in low percentile of past N bars
        """
        df = df.copy()

        # Get base signals from Version A
        df = self.generate_version_a_signals(df)

        # Calculate BB width percentile
        bb_widths = df['bb_upper'] - df['bb_lower']
        width_percentile_values = pd.Series(bb_widths).rolling(
            window=squeeze_lookback, min_periods=1
        ).apply(lambda x: np.percentile(x, width_percentile), raw=True).values

        # Filter signals: only when BB width is in low percentile
        squeeze_filter = bb_widths <= width_percentile_values

        df['version_b_long'] = df['version_a_long'] & squeeze_filter
        df['version_b_short'] = df['version_a_short'] & squeeze_filter

        return df

    def calculate_ema(self, df: pd.DataFrame, period: int = 200) -> np.ndarray:
        """Calculate Exponential Moving Average"""
        return pd.Series(df['close']).ewm(span=period, adjust=False).mean().values

    def get_london_session_hour(self, timestamp: float, timezone_offset: int = 2) -> int:
        """
        Get hour of London open.
        London open is typically 08:00 GMT.
        If using UTC+2 (summer), that's 06:00 local.
        """
        dt = pd.to_datetime(timestamp, unit='s')
        # Simplified: just use UTC hour
        return dt.hour

    def generate_version_c_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Version C: Trend filter
        - Long signals only when close > EMA200
        - Short signals only when close < EMA200
        """
        df = df.copy()

        # Get base signals
        df = self.generate_version_a_signals(df)

        # Calculate EMA200
        ema200 = self.calculate_ema(df, period=200)
        df['ema200'] = ema200

        # Apply trend filter
        df['version_c_long'] = df['version_a_long'] & (df['close'] > ema200)
        df['version_c_short'] = df['version_a_short'] & (df['close'] < ema200)

        return df

    def generate_version_d_signals(self, df: pd.DataFrame,
                                   london_window: str = "0-4h") -> pd.DataFrame:
        """
        Version D: London session filter
        - Long/short only during London opening hours
        - windows: "0-2h" (first 2h after London open)
        -         "0-4h" (first 4h after London open)
        -         "london_ny" (London + NY overlap)

        London open: 08:00 GMT / 06:00 UTC+2 (summer)
        """
        df = df.copy()

        # Get base signals
        df = self.generate_version_a_signals(df)

        # Extract hour from timestamp (assume GMT/UTC)
        df['hour'] = pd.to_datetime(df['time'], unit='s').dt.hour

        # London open is 08:00 GMT, in UTC+2 that's 06:00
        # For simplicity, treating data as UTC
        london_open_hour = 8

        if london_window == "0-2h":
            # 2 hours after London open
            london_filter = (df['hour'] >= london_open_hour) & (df['hour'] < london_open_hour + 2)
        elif london_window == "0-4h":
            # 4 hours after London open
            london_filter = (df['hour'] >= london_open_hour) & (df['hour'] < london_open_hour + 4)
        elif london_window == "london_ny":
            # London open to NY close (08:00-17:00 GMT)
            london_filter = (df['hour'] >= london_open_hour) & (df['hour'] < 17)
        else:
            london_filter = np.ones(len(df), dtype=bool)

        df['london_session'] = london_filter.astype(int)
        df['version_d_long'] = df['version_a_long'] & london_filter
        df['version_d_short'] = df['version_a_short'] & london_filter

        return df

    def generate_version_e_signals(self, df: pd.DataFrame,
                                   body_ratio: float = 0.5,
                                   breakout_distance_atr: float = 0.1,
                                   max_range_atr: float = 2.5) -> pd.DataFrame:
        """
        Version E: Breakout quality filter
        - Entry candle body/range ratio >= threshold
        - Breakout distance from level >= N ATR
        - Exclude candles > 2.5 ATR range
        """
        df = df.copy()

        # Get base signals
        df = self.generate_version_a_signals(df)

        # Calculate ATR
        atr = self.calculate_atr(df, period=14)
        df['atr'] = atr

        # Candle body and range
        df['body'] = np.abs(df['close'] - df['open'])
        df['range'] = df['high'] - df['low']
        df['body_ratio'] = df['body'] / (df['range'] + 1e-10)

        # Quality filters
        body_quality = df['body_ratio'] >= body_ratio
        range_quality = df['range'] <= max_range_atr * atr

        # Breakout distance filter (simplified - distance from BB levels)
        bb_upper_distance = df['close'] - df['bb_upper']
        bb_lower_distance = df['bb_lower'] - df['close']
        breakout_quality_long = bb_upper_distance >= breakout_distance_atr * atr
        breakout_quality_short = bb_lower_distance >= breakout_distance_atr * atr

        df['version_e_long'] = (df['version_a_long'] & body_quality & range_quality & breakout_quality_long)
        df['version_e_short'] = (df['version_a_short'] & body_quality & range_quality & breakout_quality_short)

        return df

    def run_version_a_test(self, symbol: str, timeframe: str) -> Dict:
        """Test Version A on real data"""
        print(f"\n{'='*70}")
        print(f"Testing Version A (Raw Signal): {symbol} {timeframe}")
        print(f"{'='*70}")

        df = self.load_data(symbol, timeframe)
        if df is None:
            return {}

        df = self.generate_version_a_signals(df)

        # Count signals
        long_signals = df['version_a_long'].sum()
        short_signals = df['version_a_short'].sum()
        total_signals = long_signals + short_signals

        print(f"Long signals: {long_signals}")
        print(f"Short signals: {short_signals}")
        print(f"Total signals: {total_signals}")

        return {
            'version': 'A',
            'symbol': symbol,
            'timeframe': timeframe,
            'total_candles': len(df),
            'long_signals': long_signals,
            'short_signals': short_signals,
            'signal_density': total_signals / len(df) * 100,
        }

    def run_all_versions(self, symbol: str, timeframe: str) -> Dict:
        """Run all versions A-E for a symbol/timeframe"""
        print(f"\n{'='*70}")
        print(f"Testing ALL VERSIONS: {symbol} {timeframe}")
        print(f"{'='*70}")

        df = self.load_data(symbol, timeframe)
        if df is None:
            return {}

        results = {}

        # Version A
        df = self.generate_version_a_signals(df)
        a_long = df['version_a_long'].sum()
        a_short = df['version_a_short'].sum()
        results['A'] = {'long': a_long, 'short': a_short, 'total': a_long + a_short}

        # Version B
        df = self.generate_version_b_signals(df, width_percentile=30, squeeze_lookback=100)
        b_long = df['version_b_long'].sum()
        b_short = df['version_b_short'].sum()
        results['B'] = {'long': b_long, 'short': b_short, 'total': b_long + b_short}

        # Version C
        df = self.generate_version_c_signals(df)
        c_long = df['version_c_long'].sum()
        c_short = df['version_c_short'].sum()
        results['C'] = {'long': c_long, 'short': c_short, 'total': c_long + c_short}

        # Version D
        df = self.generate_version_d_signals(df, london_window="0-4h")
        d_long = df['version_d_long'].sum()
        d_short = df['version_d_short'].sum()
        results['D'] = {'long': d_long, 'short': d_short, 'total': d_long + d_short}

        # Version E
        df = self.generate_version_e_signals(df, body_ratio=0.5, breakout_distance_atr=0.1)
        e_long = df['version_e_long'].sum()
        e_short = df['version_e_short'].sum()
        results['E'] = {'long': e_long, 'short': e_short, 'total': e_long + e_short}

        # Print summary
        print(f"\nSignal Summary for {symbol} {timeframe}:")
        print(f"Version A (Raw):        L={a_long:4d}, S={a_short:4d}, Total={a_long+a_short:5d}")
        print(f"Version B (Squeeze):    L={b_long:4d}, S={b_short:4d}, Total={b_long+b_short:5d}")
        print(f"Version C (Trend):      L={c_long:4d}, S={c_short:4d}, Total={c_long+c_short:5d}")
        print(f"Version D (London):     L={d_long:4d}, S={d_short:4d}, Total={d_long+d_short:5d}")
        print(f"Version E (Quality):    L={e_long:4d}, S={e_short:4d}, Total={e_long+e_short:5d}")

        return results


def main():
    """Execute the real data research"""
    research = RealDataBBResearch()

    # Test on all symbols and timeframes
    all_results = {}

    for symbol, timeframes in research.symbols.items():
        for timeframe in timeframes:
            results = research.run_all_versions(symbol, timeframe)
            if results:
                all_results[f"{symbol}_{timeframe}"] = results

    # Save results
    print(f"\n{'='*70}")
    print("RESEARCH SUMMARY")
    print(f"{'='*70}")

    # Convert to summary dataframe
    summary_rows = []
    for key, versions in all_results.items():
        for version, counts in versions.items():
            symbol, timeframe = key.split('_')
            summary_rows.append({
                'symbol': symbol,
                'timeframe': timeframe,
                'version': version,
                'long_signals': counts['long'],
                'short_signals': counts['short'],
                'total_signals': counts['total'],
            })

    summary_df = pd.DataFrame(summary_rows)
    output_path = os.path.join(os.path.dirname(__file__), 'output', 'real_data_signal_summary.csv')
    summary_df.to_csv(output_path, index=False)
    print(f"\n✅ Summary saved to: {output_path}")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
