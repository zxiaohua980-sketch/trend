"""
Breakout Horizon Market Structure Analysis

研究目标：理解不同 breakout horizon 代表的市场结构差异
不是寻找最优参数，而是理解市场行为。
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ============================================
# 1. DATA LOADING
# ============================================

def load_data():
    """Load EURUSD 5m data for analysis"""
    data_path = Path("C:\\Users\\86640\\mt5_data\\EURUSD_5m_95k.csv")

    if not data_path.exists():
        raise FileNotFoundError(f"Data not found: {data_path}")

    df = pd.read_csv(data_path)

    # Standardize column names: o,h,l,c -> open,high,low,close
    column_mapping = {
        'o': 'open',
        'h': 'high',
        'l': 'low',
        'c': 'close',
        'v': 'volume',
        'time': 'time'
    }

    df = df.rename(columns=column_mapping)

    # Parse datetime
    df['time'] = pd.to_datetime(df['time'])

    # Sort by time
    df = df.sort_values('time').reset_index(drop=True)

    print(f"Loaded {len(df)} bars")
    print(f"Columns: {df.columns.tolist()}")
    print(f"\nFirst few rows:\n{df.head()}")
    print(f"\nData shape: {df.shape}")

    return df


# ============================================
# 2. INDICATOR CALCULATIONS
# ============================================

def add_ema(df, period=200):
    """Add EMA200 filter"""
    df[f'ema_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
    return df


def add_bollinger_bands(df, period=20, num_std=2):
    """Add Bollinger Bands"""
    df['bb_mid'] = df['close'].rolling(period).mean()
    df['bb_std'] = df['close'].rolling(period).std()
    df['bb_upper'] = df['bb_mid'] + (df['bb_std'] * num_std)
    df['bb_lower'] = df['bb_mid'] - (df['bb_std'] * num_std)
    return df


def add_atr(df, period=14):
    """Add ATR for volatility measurement"""
    high_low = df['high'] - df['low']
    high_close = abs(df['high'] - df['close'].shift())
    low_close = abs(df['low'] - df['close'].shift())

    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['atr'] = tr.rolling(period).mean()
    return df


# ============================================
# 3. BREAKOUT DETECTION
# ============================================

def detect_breakouts(df, lookback_horizon):
    """
    Detect Bollinger Band breakouts with given horizon

    Args:
        df: DataFrame with BB and EMA200
        lookback_horizon: int, number of bars to look back for breakout

    Returns:
        df with breakout signals
    """
    col_name = f'breakout_{lookback_horizon}'

    # Up breakout: close > BB upper of previous N bars
    bb_upper_lookback = df['bb_upper'].rolling(lookback_horizon).max().shift(1)
    up_breakout = df['close'] > bb_upper_lookback

    # Down breakout: close < BB lower of previous N bars
    bb_lower_lookback = df['bb_lower'].rolling(lookback_horizon).min().shift(1)
    down_breakout = df['close'] < bb_lower_lookback

    # Apply EMA200 filter: up breakout only above EMA200, down breakout only below
    ema_col = 'ema_200'
    up_breakout_filtered = up_breakout & (df['close'] > df[ema_col])
    down_breakout_filtered = down_breakout & (df['close'] < df[ema_col])

    df[col_name] = 0
    df.loc[up_breakout_filtered, col_name] = 1  # Up breakout
    df.loc[down_breakout_filtered, col_name] = -1  # Down breakout

    return df


# ============================================
# 4. ANALYSIS METRICS
# ============================================

def analyze_breakout_horizon(df, lookback_horizon):
    """
    Comprehensive analysis of a single breakout horizon

    Returns dict with all metrics
    """
    col_name = f'breakout_{lookback_horizon}'

    # Find all breakout events
    breakout_idx = df[df[col_name] != 0].index.tolist()

    if len(breakout_idx) == 0:
        return None

    metrics = {
        'horizon': lookback_horizon,
        'breakout_count': len(breakout_idx),
        'breakout_frequency_pct': (len(breakout_idx) / len(df)) * 100,
    }

    # Analyze each breakout
    up_breakouts = df[df[col_name] == 1]
    down_breakouts = df[df[col_name] == -1]

    metrics['up_breakout_count'] = len(up_breakouts)
    metrics['down_breakout_count'] = len(down_breakouts)

    # Study 1: Trend Age & Structure
    # Average bars since the high/low of the breakout horizon
    all_breakout_data = df.iloc[breakout_idx]

    metrics['avg_high_age'] = lookback_horizon / 2  # Average age of high
    metrics['avg_low_age'] = lookback_horizon / 2   # Average age of low
    metrics['avg_lookback_range'] = all_breakout_data['high'].mean() - all_breakout_data['low'].mean()

    # Study 2: ATR Expansion
    if 'atr' in df.columns:
        metrics['avg_atr_at_breakout'] = all_breakout_data['atr'].mean()
        metrics['avg_atr_overall'] = df['atr'].mean()
        metrics['atr_expansion_ratio'] = metrics['avg_atr_at_breakout'] / metrics['avg_atr_overall']

    # Study 3: Distance from EMA200
    if 'ema_200' in df.columns:
        all_breakout_data_copy = all_breakout_data.copy()
        all_breakout_data_copy['dist_from_ema'] = abs(all_breakout_data_copy['close'] - all_breakout_data_copy['ema_200'])
        all_breakout_data_copy['dist_pct'] = (all_breakout_data_copy['dist_from_ema'] / all_breakout_data_copy['ema_200']) * 100

        metrics['avg_dist_from_ema_pct'] = all_breakout_data_copy['dist_pct'].mean()
        metrics['max_dist_from_ema_pct'] = all_breakout_data_copy['dist_pct'].max()
        metrics['min_dist_from_ema_pct'] = all_breakout_data_copy['dist_pct'].min()

    # Study 4: Wick Size (indicator of exhaustion)
    up_breakout_data = df.iloc[df[col_name] == 1]
    down_breakout_data = df.iloc[df[col_name] == -1]

    if len(up_breakout_data) > 0:
        up_breakout_data_copy = up_breakout_data.copy()
        up_breakout_data_copy['upper_wick'] = up_breakout_data_copy['high'] - up_breakout_data_copy['close']
        up_breakout_data_copy['body'] = abs(up_breakout_data_copy['close'] - up_breakout_data_copy['open'])
        metrics['avg_up_wick_to_body_ratio'] = (up_breakout_data_copy['upper_wick'] / up_breakout_data_copy['body']).mean()

    if len(down_breakout_data) > 0:
        down_breakout_data_copy = down_breakout_data.copy()
        down_breakout_data_copy['lower_wick'] = down_breakout_data_copy['close'] - down_breakout_data_copy['low']
        down_breakout_data_copy['body'] = abs(down_breakout_data_copy['close'] - down_breakout_data_copy['open'])
        metrics['avg_down_wick_to_body_ratio'] = (down_breakout_data_copy['lower_wick'] / down_breakout_data_copy['body']).mean()

    return metrics


# ============================================
# 5. FORWARD EDGE DECAY
# ============================================

def calculate_edge_decay(df, lookback_horizon, forward_periods=[1, 3, 5, 10, 20]):
    """
    Calculate expectancy for different forward periods

    Measures: does short-period breakout have more continuation than long-period?
    """
    col_name = f'breakout_{lookback_horizon}'

    results = {}

    for fwd_period in forward_periods:
        breakout_idx = df[df[col_name] != 0].index.tolist()

        if len(breakout_idx) == 0:
            continue

        # Calculate forward movement
        winners = 0
        total = 0

        for idx in breakout_idx:
            if idx + fwd_period >= len(df):
                continue

            signal = df.loc[idx, col_name]
            entry_price = df.loc[idx, 'close']
            exit_price = df.loc[idx + fwd_period, 'close']

            if signal == 1 and exit_price > entry_price:
                winners += 1
            elif signal == -1 and exit_price < entry_price:
                winners += 1

            total += 1

        if total > 0:
            win_rate = (winners / total) * 100
            results[f'+{fwd_period}_bars_winrate'] = win_rate

    return results


# ============================================
# 6. SEQUENTIAL BREAKOUT ANALYSIS
# ============================================

def analyze_sequential_breakouts(df, lookback_horizon, max_sequence=3):
    """
    Analyze 1st, 2nd, 3rd consecutive breakouts

    Question: Is long-period breakout more likely to be "final push"?
    """
    col_name = f'breakout_{lookback_horizon}'

    breakout_idx = df[df[col_name] != 0].index.tolist()

    # Group consecutive breakouts
    sequences = []
    current_seq = []

    for i, idx in enumerate(breakout_idx):
        if i == 0:
            current_seq = [idx]
        else:
            # If within N bars of previous, it's a sequence
            if idx - breakout_idx[i-1] <= 20:  # Within 20 bars = same move
                current_seq.append(idx)
            else:
                sequences.append(current_seq)
                current_seq = [idx]

    if current_seq:
        sequences.append(current_seq)

    # Analyze N-th breakout in sequence
    results = {
        'total_sequences': len(sequences),
        'avg_sequence_length': np.mean([len(s) for s in sequences]) if sequences else 0,
    }

    # Win rate by sequence position
    for seq_pos in range(1, max_sequence + 1):
        winners = 0
        total = 0

        for seq in sequences:
            if len(seq) >= seq_pos:
                idx = seq[seq_pos - 1]
                if idx + 5 >= len(df):
                    continue

                signal = df.loc[idx, col_name]
                entry = df.loc[idx, 'close']
                exit_5bar = df.loc[idx + 5, 'close']

                if (signal == 1 and exit_5bar > entry) or (signal == -1 and exit_5bar < entry):
                    winners += 1
                total += 1

        if total > 0:
            results[f'seq_{seq_pos}_winrate_5bar'] = (winners / total) * 100
            results[f'seq_{seq_pos}_count'] = total

    return results


# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == "__main__":
    print("="*60)
    print("BREAKOUT HORIZON MARKET STRUCTURE ANALYSIS")
    print("="*60)

    # Load data
    df = load_data()

    # Add indicators (same for all horizons)
    df = add_ema(df, period=200)
    df = add_bollinger_bands(df, period=20, num_std=2)
    df = add_atr(df, period=14)

    print("\n✓ Indicators calculated")

    # Test horizons
    horizons = [5, 10, 20, 30, 50, 100]

    # Detect breakouts for each horizon
    for h in horizons:
        df = detect_breakouts(df, h)

    print(f"✓ Breakouts detected for all horizons: {horizons}")

    # Save processed data for later analysis
    df.to_csv("C:\\Users\\86640\\london_breakout\\breakout_data_processed.csv", index=False)
    print("\n✓ Processed data saved")

    print("\n" + "="*60)
    print("Data preparation complete. Ready for analysis.")
    print("="*60)
