"""
BB Exhaustion Reversal Research - Phase 4
Reversal Confirmation Pattern Analysis
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = Path(r'C:\Users\86640\mt5_data')
OUTPUT_DIR = Path(r'C:\Users\86640\london_breakout')

def analyze_confirmation_patterns():
    """
    Test which post-breakout confirmation patterns improve reliability

    Patterns tested:
    1. Failed follow-through: next bar fails to make new high
    2. Close back inside BB: price closes back inside band
    3. Reversal candle: pin bar or engulfing
    4. Momentum loss: ATR contraction or smaller body
    """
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
        df['bb_lower'] = df['sma20'] - 2.0 * df['std20']
        df['ema200'] = df['c'].rolling(200).mean()
        df['atr'] = df['h'].sub(df['l']).rolling(14).mean()
        df['atr_prev'] = df['atr'].shift(1)

        df['ema_dist'] = df['h'] - df['ema200']
        df['ema_dist_norm'] = np.where(df['atr'] > 0, df['ema_dist'] / df['atr'], 0)
        df['upper_wick'] = df['h'] - df['c']
        df['range'] = df['h'] - df['l']
        df['wick_pct'] = np.where(df['range'] > 0, df['upper_wick'] / df['range'], 0)
        df['body'] = abs(df['c'] - df['o'])
        df['body_pct'] = np.where(df['range'] > 0, df['body'] / df['range'], 0)

        # Signal A long (bearish exhaustion)
        signal_a_long = (
            (df['c'] > df['bb_upper']) &
            (df['ema_dist_norm'] > 1.0) &
            (df['wick_pct'] > 0.40)
        )

        # Signal B long (structure + extreme)
        df['high_50'] = df['h'].rolling(50).max().shift(1)
        signal_b_long = (
            (df['h'] > df['high_50']) &
            (df['ema_dist_norm'] > 2.0) &
            (df['wick_pct'] > 0.50)
        )

        # Analyze confirmation for LONG signals (expect downside)
        for signal_name, signal_mask in [('Signal_A', signal_a_long), ('Signal_B', signal_b_long)]:
            for idx in np.where(signal_mask)[0]:
                if idx + 5 >= len(df) or idx + 1 >= len(df):
                    continue

                entry_price = df.iloc[idx]['c']
                next_high = df.iloc[idx+1]['h']
                future_close_5 = df.iloc[idx+5]['c']
                future_return = (future_close_5 - entry_price) / entry_price * 10000
                success = future_return < 0

                # Confirmation patterns
                # 1. Failed follow-through (next bar doesn't make new high)
                failed_followthrough = next_high <= df.iloc[idx]['h']

                # 2. Close back inside BB
                close_inside_bb = df.iloc[idx+1]['c'] < df.iloc[idx+1]['bb_upper']

                # 3. Reversal candle (small body, large wick)
                next_range = df.iloc[idx+1]['h'] - df.iloc[idx+1]['l']
                next_body = abs(df.iloc[idx+1]['c'] - df.iloc[idx+1]['o'])
                next_wick = df.iloc[idx+1]['h'] - df.iloc[idx+1]['c']
                pin_bar = (next_wick > next_body * 1.5) and (next_body < next_range * 0.3)

                # 4. Momentum loss (ATR contraction)
                atr_contraction = df.iloc[idx+1]['atr'] < df.iloc[idx]['atr']

                # 5. Smaller body
                smaller_body = df.iloc[idx+1]['body'] < df.iloc[idx]['body']

                results.append({
                    'signal': signal_name,
                    'pair': df.iloc[idx]['pair'],
                    'timestamp': df.iloc[idx]['time'],
                    'future_return_bps': future_return,
                    'success': success,
                    'failed_followthrough': failed_followthrough,
                    'close_inside_bb': close_inside_bb,
                    'pin_bar': pin_bar,
                    'atr_contraction': atr_contraction,
                    'smaller_body': smaller_body,
                })

        # Signal A short (bullish exhaustion)
        signal_a_short = (
            (df['c'] < df['bb_lower']) &
            (df['ema_dist_norm'] > 1.0)
        )

        for idx in np.where(signal_a_short)[0]:
            if idx + 5 >= len(df) or idx + 1 >= len(df):
                continue

            entry_price = df.iloc[idx]['c']
            future_close_5 = df.iloc[idx+5]['c']
            future_return = (future_close_5 - entry_price) / entry_price * 10000
            success = future_return > 0

            # Confirmation patterns
            next_low = df.iloc[idx+1]['l']
            failed_followthrough = next_low >= df.iloc[idx]['l']
            close_inside_bb = df.iloc[idx+1]['c'] > df.iloc[idx+1]['bb_lower']

            atr_contraction = df.iloc[idx+1]['atr'] < df.iloc[idx]['atr']
            smaller_body = df.iloc[idx+1]['body'] < df.iloc[idx]['body']

            results.append({
                'signal': 'Signal_A_short',
                'pair': df.iloc[idx]['pair'],
                'timestamp': df.iloc[idx]['time'],
                'future_return_bps': future_return,
                'success': success,
                'failed_followthrough': failed_followthrough,
                'close_inside_bb': close_inside_bb,
                'pin_bar': False,
                'atr_contraction': atr_contraction,
                'smaller_body': smaller_body,
            })

    return pd.DataFrame(results)


def run_phase4():
    """Execute Phase 4 analysis"""
    print(f"[{datetime.now()}] Starting Phase 4: Reversal Confirmation Pattern Analysis")

    # Get confirmation data
    confirm_df = analyze_confirmation_patterns()
    print(f"[{datetime.now()}] Analyzed {len(confirm_df)} signal occurrences")

    # Analyze each confirmation pattern
    confirmation_patterns = [
        'failed_followthrough',
        'close_inside_bb',
        'pin_bar',
        'atr_contraction',
        'smaller_body',
    ]

    summary = []
    for pattern in confirmation_patterns:
        # Analyze impact on win rate
        # Compare: with confirmation vs without
        with_confirm = confirm_df[confirm_df[pattern] == True]
        without_confirm = confirm_df[confirm_df[pattern] == False]

        if len(with_confirm) >= 30 and len(without_confirm) >= 30:
            win_with = with_confirm['success'].mean()
            win_without = without_confirm['success'].mean()
            improvement = win_with - win_without

            summary.append({
                'confirmation_pattern': pattern,
                'sample_with': len(with_confirm),
                'sample_without': len(without_confirm),
                'win_rate_with_pattern': win_with,
                'win_rate_without_pattern': win_without,
                'improvement_basis_points': improvement * 100,
                'mean_return_with_bps': with_confirm['future_return_bps'].mean(),
                'mean_return_without_bps': without_confirm['future_return_bps'].mean(),
            })

    # Also analyze combinations
    confirm_df['multiple_patterns'] = (
        confirm_df['failed_followthrough'].astype(int) +
        confirm_df['close_inside_bb'].astype(int) +
        confirm_df['atr_contraction'].astype(int) +
        confirm_df['smaller_body'].astype(int)
    )

    for n_patterns in [0, 1, 2, 3, 4]:
        subset = confirm_df[confirm_df['multiple_patterns'] == n_patterns]
        if len(subset) >= 30:
            summary.append({
                'confirmation_pattern': f'{n_patterns}_patterns',
                'sample_with': len(subset),
                'sample_without': 0,
                'win_rate_with_pattern': subset['success'].mean(),
                'win_rate_without_pattern': np.nan,
                'improvement_basis_points': np.nan,
                'mean_return_with_bps': subset['future_return_bps'].mean(),
                'mean_return_without_bps': np.nan,
            })

    summary_df = pd.DataFrame(summary)
    summary_df.to_csv(OUTPUT_DIR / 'reversal_confirmation_study.csv', index=False)

    print(f"\n✓ Saved reversal_confirmation_study.csv")
    print("\nConfirmation Pattern Analysis:")
    print(summary_df.to_string(index=False))

    print(f"\n[{datetime.now()}] Phase 4 analysis complete!")

if __name__ == '__main__':
    run_phase4()
