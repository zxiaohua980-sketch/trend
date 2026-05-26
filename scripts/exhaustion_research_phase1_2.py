"""
BB Exhaustion Reversal Research - Phase 1 & 2
Exhaustion Signal Construction & Forward Mean-Reversion Analysis
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_DIR = Path(r'C:\Users\86640\mt5_data')
OUTPUT_DIR = Path(r'C:\Users\86640\london_breakout')

# Select pairs to analyze (start with major forex pairs)
PAIRS_TO_ANALYZE = [
    'EURUSD_5m_95k.csv',
    'GBPUSD_5m_95k.csv',
    'AUDUSD_5m_95k.csv',
]

# BB and EMA parameters
BB_PERIOD = 20
BB_STDDEV = 2.0
EMA_PERIOD = 200
ATR_PERIOD = 14
RSI_PERIOD = 14

# Structure breakout periods
STRUCTURE_PERIODS = [20, 50, 100]

# Forward analysis horizons
FORWARD_HORIZONS = [1, 3, 5, 10, 20]

# Session boundaries (UTC)
SESSIONS = {
    'Asian': (0, 8),
    'London': (8, 16),
    'NewYork': (13, 21),
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_session(hour):
    """Identify session from UTC hour"""
    if 0 <= hour < 8:
        return 'Asian'
    elif 8 <= hour < 13:
        return 'London'
    elif 13 <= hour < 21:
        return 'NewYork'
    elif 21 <= hour < 24:
        return 'Asian'
    return 'Unknown'

def calculate_indicators(df):
    """Calculate all indicators needed"""
    df = df.copy()

    # Bollinger Bands
    df['sma20'] = df['c'].rolling(BB_PERIOD).mean()
    df['std20'] = df['c'].rolling(BB_PERIOD).std()
    df['bb_upper'] = df['sma20'] + BB_STDDEV * df['std20']
    df['bb_lower'] = df['sma20'] - BB_STDDEV * df['std20']

    # EMA200
    df['ema200'] = df['c'].rolling(EMA_PERIOD).mean()  # Use SMA for speed

    # ATR
    df['tr'] = np.maximum(
        df['h'] - df['l'],
        np.maximum(
            abs(df['h'] - df['c'].shift(1)),
            abs(df['l'] - df['c'].shift(1))
        )
    )
    df['atr'] = df['tr'].rolling(ATR_PERIOD).mean()

    # ATR percentile (based on 252-bar history)
    df['atr_percentile'] = df['atr'].rolling(252).apply(
        lambda x: (x.iloc[-1] > np.percentile(x[:-1], [50, 70, 90, 95])).sum() * 25
        if len(x) >= 2 else 0
    )

    # RSI
    delta = df['c'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    rs = gain.rolling(RSI_PERIOD).mean() / loss.rolling(RSI_PERIOD).mean()
    df['rsi'] = 100 - (100 / (1 + rs))

    # Structure highs/lows
    for period in STRUCTURE_PERIODS:
        df[f'high_{period}'] = df['h'].rolling(period).max().shift(1)
        df[f'low_{period}'] = df['l'].rolling(period).min().shift(1)

    # Wick analysis
    df['range'] = df['h'] - df['l']
    df['upper_wick'] = df['h'] - df['c']
    df['lower_wick'] = df['o'] - df['l']
    df['wick_pct'] = np.where(
        df['range'] > 0,
        df['upper_wick'] / df['range'],
        0
    )
    df['body_pct'] = np.where(
        df['range'] > 0,
        abs(df['c'] - df['o']) / df['range'],
        0
    )

    # Session
    df['hour'] = pd.to_datetime(df['time']).dt.hour
    df['session'] = df['hour'].apply(get_session)

    return df

# ============================================================================
# SIGNAL CONSTRUCTION - PHASE 1
# ============================================================================

def identify_long_exhaustion_signals(df):
    """
    Long exhaustion signals (bearish reversal candidates)
    - Price breaks above structure high
    - Close above upper BB
    - Overextended from EMA200
    - Long upper wick
    - High volatility
    """
    signals = pd.DataFrame(index=df.index)
    signals['timestamp'] = df['time']
    signals['pair'] = df.get('pair', 'UNKNOWN')

    # Basic conditions
    signals['above_bb_upper'] = df['c'] > df['bb_upper']
    signals['high_above_bb_upper'] = df['h'] > df['bb_upper']

    # Structure breakouts
    for period in STRUCTURE_PERIODS:
        signals[f'break_{period}'] = df['h'] > df[f'high_{period}']

    # EMA200 overextension (normalized by ATR)
    df['ema_dist'] = df['h'] - df['ema200']
    df['ema_dist_norm'] = np.where(
        df['atr'] > 0,
        df['ema_dist'] / df['atr'],
        0
    )
    signals['ema_dist_0.5_atr'] = df['ema_dist_norm'] > 0.5
    signals['ema_dist_1.0_atr'] = df['ema_dist_norm'] > 1.0
    signals['ema_dist_1.5_atr'] = df['ema_dist_norm'] > 1.5
    signals['ema_dist_2.0_atr'] = df['ema_dist_norm'] > 2.0
    signals['ema_dist_3.0_atr'] = df['ema_dist_norm'] > 3.0

    # Wick analysis
    signals['wick_pct_40'] = df['wick_pct'] > 0.40
    signals['wick_pct_50'] = df['wick_pct'] > 0.50
    signals['wick_pct_60'] = df['wick_pct'] > 0.60

    # ATR extremes
    signals['atr_90'] = df['atr_percentile'] >= 90
    signals['atr_95'] = df['atr_percentile'] >= 95

    # Session
    signals['session'] = df['session']
    signals['price'] = df['c']
    signals['bb_upper'] = df['bb_upper']
    signals['atr'] = df['atr']
    signals['ema_dist_norm'] = df['ema_dist_norm']
    signals['wick_pct'] = df['wick_pct']

    return signals

def identify_short_exhaustion_signals(df):
    """
    Short exhaustion signals (bullish reversal candidates)
    Mirror of long exhaustion
    """
    signals = pd.DataFrame(index=df.index)
    signals['timestamp'] = df['time']
    signals['pair'] = df.get('pair', 'UNKNOWN')

    # Basic conditions
    signals['below_bb_lower'] = df['c'] < df['bb_lower']
    signals['low_below_bb_lower'] = df['l'] < df['bb_lower']

    # Structure breakdowns
    for period in STRUCTURE_PERIODS:
        signals[f'break_{period}'] = df['l'] < df[f'low_{period}']

    # EMA200 underextension
    df['ema_dist'] = df['ema200'] - df['l']
    df['ema_dist_norm'] = np.where(
        df['atr'] > 0,
        df['ema_dist'] / df['atr'],
        0
    )
    signals['ema_dist_0.5_atr'] = df['ema_dist_norm'] > 0.5
    signals['ema_dist_1.0_atr'] = df['ema_dist_norm'] > 1.0
    signals['ema_dist_1.5_atr'] = df['ema_dist_norm'] > 1.5
    signals['ema_dist_2.0_atr'] = df['ema_dist_norm'] > 2.0
    signals['ema_dist_3.0_atr'] = df['ema_dist_norm'] > 3.0

    # Wick analysis (lower wick)
    signals['wick_pct_40'] = df['lower_wick'] / df['range'] > 0.40
    signals['wick_pct_50'] = df['lower_wick'] / df['range'] > 0.50
    signals['wick_pct_60'] = df['lower_wick'] / df['range'] > 0.60

    # ATR extremes
    signals['atr_90'] = df['atr_percentile'] >= 90
    signals['atr_95'] = df['atr_percentile'] >= 95

    # Session
    signals['session'] = df['session']
    signals['price'] = df['c']
    signals['bb_lower'] = df['bb_lower']
    signals['atr'] = df['atr']
    signals['ema_dist_norm'] = df['ema_dist_norm']
    signals['wick_pct'] = df['lower_wick'] / df['range']

    return signals

# ============================================================================
# FORWARD MEAN-REVERSION ANALYSIS - PHASE 2
# ============================================================================

def analyze_forward_returns(df, signal_condition, signal_name, signal_type='long'):
    """
    For each signal occurrence, measure forward returns
    signal_type: 'long' (expect downside) or 'short' (expect upside)
    """
    results = []
    signal_indices = np.where(signal_condition)[0]

    if len(signal_indices) == 0:
        return pd.DataFrame()

    for idx in signal_indices:
        if idx + max(FORWARD_HORIZONS) >= len(df):
            continue  # Skip if not enough forward data

        for horizon in FORWARD_HORIZONS:
            future_idx = idx + horizon
            entry_price = df.iloc[idx]['c']
            future_close = df.iloc[future_idx]['c']

            # Measure return (in basis points, reversed if short)
            if signal_type == 'long':
                # Expect downside, so negative return is good
                return_bps = (future_close - entry_price) / entry_price * 10000
            else:
                # Expect upside, so positive return is good
                return_bps = (future_close - entry_price) / entry_price * 10000

            # Additional metrics
            future_slice = df.iloc[idx:future_idx+1]
            if signal_type == 'long':
                min_price = future_slice['l'].min()
                max_price = future_slice['h'].max()
                reversion_magnitude = (entry_price - min_price) / entry_price * 10000 if min_price > 0 else 0
                reversal_fail = max_price > entry_price
            else:
                min_price = future_slice['l'].min()
                max_price = future_slice['h'].max()
                reversion_magnitude = (max_price - entry_price) / entry_price * 10000 if entry_price > 0 else 0
                reversal_fail = min_price < entry_price

            results.append({
                'signal': signal_name,
                'signal_type': signal_type,
                'timestamp': df.iloc[idx]['time'],
                'bars_forward': horizon,
                'entry_price': entry_price,
                'future_price': future_close,
                'return_bps': return_bps,
                'reversion_magnitude_bps': reversion_magnitude,
                'reversal_failed': reversal_fail,
                'session': df.iloc[idx]['session'],
                'pair': df.iloc[idx].get('pair', 'UNKNOWN'),
            })

    return pd.DataFrame(results)

# ============================================================================
# MAIN ANALYSIS
# ============================================================================

def run_exhaustion_analysis():
    """Main execution"""
    print(f"[{datetime.now()}] Starting BB Exhaustion Reversal Research...")
    print(f"Data directory: {DATA_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")

    all_forward_results = []

    for pair_file in PAIRS_TO_ANALYZE:
        pair_path = DATA_DIR / pair_file
        if not pair_path.exists():
            print(f"Warning: {pair_file} not found, skipping")
            continue

        print(f"\n[{datetime.now()}] Processing {pair_file}...")

        # Load data
        df = pd.read_csv(pair_path)
        df['time'] = pd.to_datetime(df['time'])
        df['pair'] = pair_file.split('_')[0]
        df = df.sort_values('time').reset_index(drop=True)
        print(f"  Loaded {len(df)} bars")

        # Calculate indicators
        df = calculate_indicators(df)
        print(f"  Indicators calculated")

        # Identify signals
        long_signals = identify_long_exhaustion_signals(df)
        short_signals = identify_short_exhaustion_signals(df)

        # Analyze forward returns for key signal combinations
        # Signal A: BB break + moderate EMA overextension + high wick
        signal_a_long = (
            (long_signals['above_bb_upper']) &
            (long_signals['ema_dist_1.0_atr']) &
            (long_signals['wick_pct_40'])
        )

        signal_a_short = (
            (short_signals['below_bb_lower']) &
            (short_signals['ema_dist_1.0_atr']) &
            (short_signals['wick_pct_40'])
        )

        # Signal B: Structure break + extreme EMA + high wick
        signal_b_long = (
            (long_signals['break_50']) &
            (long_signals['ema_dist_2.0_atr']) &
            (long_signals['wick_pct_50'])
        )

        signal_b_short = (
            (short_signals['break_50']) &
            (short_signals['ema_dist_2.0_atr']) &
            (short_signals['wick_pct_50'])
        )

        # Signal C: BB break + extreme volatility + high wick
        signal_c_long = (
            (long_signals['above_bb_upper']) &
            (long_signals['atr_95']) &
            (long_signals['wick_pct_50'])
        )

        signal_c_short = (
            (short_signals['below_bb_lower']) &
            (short_signals['atr_95']) &
            (short_signals['wick_pct_50'])
        )

        # Analyze each signal
        for signal_cond, signal_name, signal_type in [
            (signal_a_long, 'Signal_A', 'long'),
            (signal_a_short, 'Signal_A', 'short'),
            (signal_b_long, 'Signal_B', 'long'),
            (signal_b_short, 'Signal_B', 'short'),
            (signal_c_long, 'Signal_C', 'long'),
            (signal_c_short, 'Signal_C', 'short'),
        ]:
            print(f"  Analyzing {signal_name} ({signal_type}): {signal_cond.sum()} occurrences")
            forward = analyze_forward_returns(df, signal_cond, signal_name, signal_type)
            if len(forward) > 0:
                all_forward_results.append(forward)

    # Combine all results
    if all_forward_results:
        forward_df = pd.concat(all_forward_results, ignore_index=True)

        # Save raw forward returns
        forward_df.to_csv(OUTPUT_DIR / 'forward_mean_reversion_raw.csv', index=False)
        print(f"\n[{datetime.now()}] Saved forward_mean_reversion_raw.csv")

        # Calculate summary statistics
        summary_stats = []
        for signal in forward_df['signal'].unique():
            for signal_type in ['long', 'short']:
                for bars in FORWARD_HORIZONS:
                    subset = forward_df[
                        (forward_df['signal'] == signal) &
                        (forward_df['signal_type'] == signal_type) &
                        (forward_df['bars_forward'] == bars)
                    ]

                    if len(subset) >= 30:  # Minimum sample size
                        mean_return = subset['return_bps'].mean()
                        median_return = subset['return_bps'].median()
                        std_return = subset['return_bps'].std()
                        win_rate = (subset['return_bps'] < 0 if signal_type == 'long'
                                   else subset['return_bps'] > 0).mean()

                        # T-test
                        from scipy import stats
                        t_stat, p_value = stats.ttest_1samp(subset['return_bps'], 0)

                        summary_stats.append({
                            'signal': signal,
                            'signal_type': signal_type,
                            'bars_forward': bars,
                            'n_samples': len(subset),
                            'mean_return_bps': mean_return,
                            'median_return_bps': median_return,
                            'std_dev': std_return,
                            't_stat': t_stat,
                            'p_value': p_value,
                            'win_rate': win_rate,
                        })

        summary_df = pd.DataFrame(summary_stats)
        summary_df.to_csv(OUTPUT_DIR / 'forward_mean_reversion.csv', index=False)
        print(f"[{datetime.now()}] Saved forward_mean_reversion.csv")

        # Print summary
        print("\n" + "="*80)
        print("FORWARD MEAN-REVERSION SUMMARY")
        print("="*80)
        print(summary_df.to_string(index=False))

        # Identify statistically significant signals (p < 0.05)
        sig_signals = summary_df[summary_df['p_value'] < 0.05]
        if len(sig_signals) > 0:
            print("\n✓ Statistically Significant Signals (p < 0.05):")
            print(sig_signals.to_string(index=False))
        else:
            print("\n✗ No statistically significant mean-reversion found in Phase 2")

    print(f"\n[{datetime.now()}] Phase 1 & 2 analysis complete!")

if __name__ == '__main__':
    run_exhaustion_analysis()
