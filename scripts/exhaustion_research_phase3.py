"""
BB Exhaustion Reversal Research - Phase 3
Exhaustion Quality Analysis - Factor Ranking
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = Path(r'C:\Users\86640\mt5_data')
OUTPUT_DIR = Path(r'C:\Users\86640\london_breakout')

def analyze_ema_overextension_impact():
    """
    Test: Does greater EMA200 overextension increase reversal probability?
    Analyze: forward returns by distance/ATR buckets
    """
    forward_df = pd.read_csv(OUTPUT_DIR / 'forward_mean_reversion_raw.csv')

    # For analysis, reload data to get ema_dist_norm values
    # We'll reconstruct from the signal definitions
    results = []

    # Analyze long exhaustion signals
    for pair_file in ['EURUSD_5m_95k.csv', 'GBPUSD_5m_95k.csv', 'AUDUSD_5m_95k.csv']:
        pair_path = DATA_DIR / pair_file
        if not pair_path.exists():
            continue

        df = pd.read_csv(pair_path)
        df['time'] = pd.to_datetime(df['time'])
        df['pair'] = pair_file.split('_')[0]

        # Recalculate indicators
        df['sma20'] = df['c'].rolling(20).mean()
        df['std20'] = df['c'].rolling(20).std()
        df['bb_upper'] = df['sma20'] + 2.0 * df['std20']
        df['ema200'] = df['c'].rolling(200).mean()
        df['atr'] = df['h'].sub(df['l']).rolling(14).mean()

        df['ema_dist'] = df['h'] - df['ema200']
        df['ema_dist_norm'] = np.where(df['atr'] > 0, df['ema_dist'] / df['atr'], 0)
        df['upper_wick'] = df['h'] - df['c']
        df['range'] = df['h'] - df['l']
        df['wick_pct'] = np.where(df['range'] > 0, df['upper_wick'] / df['range'], 0)

        # Signal A conditions (BB + moderate EMA + wick)
        signal_a_long = (
            (df['c'] > df['bb_upper']) &
            (df['ema_dist_norm'] > 1.0) &
            (df['wick_pct'] > 0.40)
        )

        # Analyze by EMA overextension buckets
        for idx in np.where(signal_a_long)[0]:
            if idx + 5 >= len(df):
                continue

            entry_price = df.iloc[idx]['c']
            future_price = df.iloc[idx+5]['c']
            return_bps = (future_price - entry_price) / entry_price * 10000

            ema_dist_norm = df.iloc[idx]['ema_dist_norm']

            # Bucket
            if ema_dist_norm < 1.0:
                bucket = '0.5-1.0'
            elif ema_dist_norm < 1.5:
                bucket = '1.0-1.5'
            elif ema_dist_norm < 2.0:
                bucket = '1.5-2.0'
            elif ema_dist_norm < 3.0:
                bucket = '2.0-3.0'
            else:
                bucket = '3.0+'

            results.append({
                'factor': 'EMA_overextension',
                'bucket': bucket,
                'ema_dist_norm': ema_dist_norm,
                'return_bps': return_bps,
                'success': return_bps < 0,
                'pair': df.iloc[idx]['pair'],
            })

    if results:
        ema_df = pd.DataFrame(results)
        buckets = ['0.5-1.0', '1.0-1.5', '1.5-2.0', '2.0-3.0', '3.0+']
        summary = []

        for bucket in buckets:
            subset = ema_df[ema_df['bucket'] == bucket]
            if len(subset) >= 30:
                summary.append({
                    'factor': 'EMA_overextension',
                    'bucket': bucket,
                    'sample_count': len(subset),
                    'win_rate': subset['success'].mean(),
                    'mean_return_bps': subset['return_bps'].mean(),
                    'median_return_bps': subset['return_bps'].median(),
                })

        return pd.DataFrame(summary)
    return pd.DataFrame()


def analyze_wick_analysis_impact():
    """Test: Do long wicks increase exhaustion probability?"""
    results = []

    for pair_file in ['EURUSD_5m_95k.csv', 'GBPUSD_5m_95k.csv', 'AUDUSD_5m_95k.csv']:
        pair_path = DATA_DIR / pair_file
        if not pair_path.exists():
            continue

        df = pd.read_csv(pair_path)
        df['time'] = pd.to_datetime(df['time'])
        df['pair'] = pair_file.split('_')[0]

        # Indicators
        df['sma20'] = df['c'].rolling(20).mean()
        df['std20'] = df['c'].rolling(20).std()
        df['bb_upper'] = df['sma20'] + 2.0 * df['std20']
        df['ema200'] = df['c'].rolling(200).mean()
        df['atr'] = df['h'].sub(df['l']).rolling(14).mean()

        df['ema_dist'] = df['h'] - df['ema200']
        df['ema_dist_norm'] = np.where(df['atr'] > 0, df['ema_dist'] / df['atr'], 0)
        df['upper_wick'] = df['h'] - df['c']
        df['range'] = df['h'] - df['l']
        df['wick_pct'] = np.where(df['range'] > 0, df['upper_wick'] / df['range'], 0)

        # Signal with wick
        signal = (
            (df['c'] > df['bb_upper']) &
            (df['ema_dist_norm'] > 1.0)
        )

        for idx in np.where(signal)[0]:
            if idx + 5 >= len(df):
                continue

            entry_price = df.iloc[idx]['c']
            future_price = df.iloc[idx+5]['c']
            return_bps = (future_price - entry_price) / entry_price * 10000
            wick_pct = df.iloc[idx]['wick_pct']

            # Bucket
            if wick_pct < 0.20:
                bucket = '0-20%'
            elif wick_pct < 0.40:
                bucket = '20-40%'
            elif wick_pct < 0.60:
                bucket = '40-60%'
            else:
                bucket = '60%+'

            results.append({
                'factor': 'wick_pct',
                'bucket': bucket,
                'wick_pct': wick_pct,
                'return_bps': return_bps,
                'success': return_bps < 0,
                'pair': df.iloc[idx]['pair'],
            })

    if results:
        wick_df = pd.DataFrame(results)
        buckets = ['0-20%', '20-40%', '40-60%', '60%+']
        summary = []

        for bucket in buckets:
            subset = wick_df[wick_df['bucket'] == bucket]
            if len(subset) >= 30:
                summary.append({
                    'factor': 'wick_pct',
                    'bucket': bucket,
                    'sample_count': len(subset),
                    'win_rate': subset['success'].mean(),
                    'mean_return_bps': subset['return_bps'].mean(),
                    'median_return_bps': subset['return_bps'].median(),
                })

        return pd.DataFrame(summary)
    return pd.DataFrame()


def analyze_atr_impact():
    """Test: Does extreme volatility precede exhaustion?"""
    results = []

    for pair_file in ['EURUSD_5m_95k.csv', 'GBPUSD_5m_95k.csv', 'AUDUSD_5m_95k.csv']:
        pair_path = DATA_DIR / pair_file
        if not pair_path.exists():
            continue

        df = pd.read_csv(pair_path)
        df['time'] = pd.to_datetime(df['time'])
        df['pair'] = pair_file.split('_')[0]

        # Indicators
        df['sma20'] = df['c'].rolling(20).mean()
        df['std20'] = df['c'].rolling(20).std()
        df['bb_upper'] = df['sma20'] + 2.0 * df['std20']
        df['atr'] = df['h'].sub(df['l']).rolling(14).mean()
        df['atr_pctl'] = df['atr'].rolling(252).apply(
            lambda x: (x.iloc[-1] > np.percentile(x[:-1], 90)) if len(x) >= 2 else False
        )

        # Signal
        signal = df['c'] > df['bb_upper']

        for idx in np.where(signal)[0]:
            if idx + 5 >= len(df):
                continue

            entry_price = df.iloc[idx]['c']
            future_price = df.iloc[idx+5]['c']
            return_bps = (future_price - entry_price) / entry_price * 10000
            atr_val = df.iloc[idx]['atr']
            atr_90 = df.iloc[idx]['atr_pctl']

            bucket = '90+' if atr_90 else '<90'

            results.append({
                'factor': 'atr_percentile',
                'bucket': bucket,
                'atr': atr_val,
                'return_bps': return_bps,
                'success': return_bps < 0,
                'pair': df.iloc[idx]['pair'],
            })

    if results:
        atr_df = pd.DataFrame(results)
        summary = []

        for bucket in ['<90', '90+']:
            subset = atr_df[atr_df['bucket'] == bucket]
            if len(subset) >= 30:
                summary.append({
                    'factor': 'atr_percentile',
                    'bucket': bucket,
                    'sample_count': len(subset),
                    'win_rate': subset['success'].mean(),
                    'mean_return_bps': subset['return_bps'].mean(),
                    'median_return_bps': subset['return_bps'].median(),
                })

        return pd.DataFrame(summary)
    return pd.DataFrame()


def analyze_session_dependency():
    """Test: Which session has best reversal signals?"""
    forward_df = pd.read_csv(OUTPUT_DIR / 'forward_mean_reversion_raw.csv')

    # Filter for key signals
    key_signals = forward_df[forward_df['signal'].isin(['Signal_A', 'Signal_B'])]
    key_signals = key_signals[key_signals['bars_forward'] == 5]

    summary = []
    for signal in ['Signal_A', 'Signal_B']:
        for signal_type in ['long', 'short']:
            for session in key_signals['session'].unique():
                subset = key_signals[
                    (key_signals['signal'] == signal) &
                    (key_signals['signal_type'] == signal_type) &
                    (key_signals['session'] == session)
                ]

                if len(subset) >= 20:
                    if signal_type == 'long':
                        success = (subset['return_bps'] < 0).mean()
                    else:
                        success = (subset['return_bps'] > 0).mean()

                    summary.append({
                        'factor': 'session',
                        'signal': signal,
                        'signal_type': signal_type,
                        'session': session,
                        'sample_count': len(subset),
                        'win_rate': success,
                        'mean_return_bps': subset['return_bps'].mean(),
                    })

    return pd.DataFrame(summary)


def run_phase3():
    """Execute Phase 3 analysis"""
    print(f"[{datetime.now()}] Starting Phase 3: Exhaustion Quality Analysis")

    # Run all factor analyses
    print(f"[{datetime.now()}] Analyzing EMA overextension impact...")
    ema_results = analyze_ema_overextension_impact()

    print(f"[{datetime.now()}] Analyzing wick analysis impact...")
    wick_results = analyze_wick_analysis_impact()

    print(f"[{datetime.now()}] Analyzing ATR extremes impact...")
    atr_results = analyze_atr_impact()

    print(f"[{datetime.now()}] Analyzing session dependency...")
    session_results = analyze_session_dependency()

    # Combine results
    all_factors = pd.concat([ema_results, wick_results, atr_results], ignore_index=True)

    if len(all_factors) > 0:
        all_factors.to_csv(OUTPUT_DIR / 'exhaustion_factors_ranking.csv', index=False)
        print(f"\n✓ Saved exhaustion_factors_ranking.csv")
        print("\nFactor Ranking Summary:")
        print(all_factors.to_string(index=False))

    if len(session_results) > 0:
        session_results.to_csv(OUTPUT_DIR / 'exhaustion_session_analysis.csv', index=False)
        print(f"\n✓ Saved exhaustion_session_analysis.csv")
        print("\nSession Dependency Summary:")
        print(session_results.to_string(index=False))

    print(f"\n[{datetime.now()}] Phase 3 analysis complete!")

if __name__ == '__main__':
    run_phase3()
