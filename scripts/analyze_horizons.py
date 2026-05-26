"""
Core Analysis: 7 Research Questions about Breakout Horizons
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ============================================
# LOAD PROCESSED DATA
# ============================================

df = pd.read_csv("C:\\Users\\86640\\london_breakout\\breakout_data_processed.csv")
df['time'] = pd.to_datetime(df['time'])

horizons = [5, 10, 20, 30, 50, 100]

print("="*70)
print("RESEARCH QUESTION 1: BREAKOUT CHARACTERISTICS BY HORIZON")
print("="*70)

# Store results
q1_results = []

for h in horizons:
    col_name = f'breakout_{h}'
    breakouts = df[df[col_name] != 0].copy()

    if len(breakouts) == 0:
        continue

    metrics = {
        'horizon': h,
        'total_breakouts': len(breakouts),
        'breakout_frequency_%': (len(breakouts) / len(df)) * 100,
        'up_breakouts': len(breakouts[breakouts[col_name] == 1]),
        'down_breakouts': len(breakouts[breakouts[col_name] == -1]),
        'up_ratio_%': (len(breakouts[breakouts[col_name] == 1]) / len(breakouts)) * 100,
    }

    # ATR expansion
    atr_at_breakout = breakouts['atr'].mean()
    atr_overall = df['atr'].mean()
    metrics['atr_at_breakout'] = atr_at_breakout
    metrics['atr_expansion_ratio'] = atr_at_breakout / atr_overall

    # Distance from EMA200 (overextension)
    breakouts['dist_pct'] = (abs(breakouts['close'] - breakouts['ema_200']) / breakouts['ema_200']) * 100
    metrics['avg_dist_from_ema_%'] = breakouts['dist_pct'].mean()
    metrics['max_dist_from_ema_%'] = breakouts['dist_pct'].max()

    # Wick size analysis (exhaustion indicator)
    # Upper wick / body for up breakouts
    up_bo = breakouts[breakouts['open'] <= breakouts['close']].copy()
    if len(up_bo) > 0:
        up_bo['wick'] = up_bo['high'] - up_bo['close']
        up_bo['body'] = up_bo['close'] - up_bo['open']
        up_bo['wick_body_ratio'] = np.where(up_bo['body'] > 0.00001, up_bo['wick'] / up_bo['body'], 0)
        metrics['avg_wick_body_ratio_up'] = up_bo['wick_body_ratio'].mean()

    # Volatility at breakout
    lookback_range = []
    for idx in breakouts.index:
        if idx >= h:
            period_high = df.loc[idx-h:idx, 'high'].max()
            period_low = df.loc[idx-h:idx, 'low'].min()
            lookback_range.append(period_high - period_low)

    if lookback_range:
        metrics['avg_lookback_range'] = np.mean(lookback_range)

    q1_results.append(metrics)

q1_df = pd.DataFrame(q1_results)
q1_df.to_csv("C:\\Users\\86640\\london_breakout\\horizon_comparison.csv", index=False)

print("\n✓ Q1: Horizon Characteristics")
print(q1_df.to_string())

print("\n" + "="*70)
print("RESEARCH QUESTION 2: BREAKOUT CLASSIFICATION")
print("="*70)

# Classify breakouts
classification = {
    'Continuation': [],
    'Exhaustion': [],
    'Stop-Run': [],
    'Mean Reversion': []
}

q2_results = []

for h in horizons:
    col_name = f'breakout_{h}'
    breakouts_idx = df[df[col_name] != 0].index.tolist()

    if len(breakouts_idx) == 0:
        continue

    # Classify each breakout by forward performance
    continuation_count = 0
    exhaustion_count = 0
    mean_reversion_count = 0

    for idx in breakouts_idx:
        if idx + 20 >= len(df):  # Need 20 bars forward
            continue

        signal = df.loc[idx, col_name]
        entry_price = df.loc[idx, 'close']

        # Forward movement: next 5, 10, 20 bars
        fwd_5_high = df.loc[idx:idx+5, 'high'].max()
        fwd_5_low = df.loc[idx:idx+5, 'low'].min()
        fwd_10_close = df.loc[idx+10, 'close']
        fwd_20_close = df.loc[idx+20, 'close']

        if signal == 1:  # Up breakout
            # Continuation: if keeps going up for 5+ bars
            if fwd_5_high > entry_price:
                continuation_count += 1
            # Exhaustion: immediately reverses
            elif fwd_5_low < entry_price and fwd_20_close < entry_price:
                exhaustion_count += 1
            # Mean reversion: bounces back toward EMA200
            elif abs(fwd_20_close - df.loc[idx, 'ema_200']) < abs(entry_price - df.loc[idx, 'ema_200']):
                mean_reversion_count += 1

    total_classified = continuation_count + exhaustion_count + mean_reversion_count

    if total_classified > 0:
        q2_results.append({
            'horizon': h,
            'continuation_%': (continuation_count / total_classified) * 100,
            'exhaustion_%': (exhaustion_count / total_classified) * 100,
            'mean_reversion_%': (mean_reversion_count / total_classified) * 100,
            'sample_size': total_classified
        })

q2_df = pd.DataFrame(q2_results)
q2_df.to_csv("C:\\Users\\86640\\london_breakout\\breakout_classification.csv", index=False)

print("\n✓ Q2: Breakout Classification")
print(q2_df.to_string())

print("\n" + "="*70)
print("RESEARCH QUESTION 3: FORWARD EDGE DECAY ANALYSIS")
print("="*70)

forward_periods = [1, 3, 5, 10, 20]
edge_decay = []

for h in horizons:
    col_name = f'breakout_{h}'
    breakouts_idx = df[df[col_name] != 0].index.tolist()

    if len(breakouts_idx) == 0:
        continue

    decay_row = {'horizon': h}

    for fwd_period in forward_periods:
        wins = 0
        total = 0

        for idx in breakouts_idx:
            if idx + fwd_period >= len(df):
                continue

            signal = df.loc[idx, col_name]
            entry = df.loc[idx, 'close']
            exit_price = df.loc[idx + fwd_period, 'close']

            if (signal == 1 and exit_price > entry) or (signal == -1 and exit_price < entry):
                wins += 1
            total += 1

        if total > 0:
            decay_row[f'fwd_{fwd_period}_winrate_%'] = (wins / total) * 100

    edge_decay.append(decay_row)

decay_df = pd.DataFrame(edge_decay)
decay_df.to_csv("C:\\Users\\86640\\london_breakout\\edge_decay_by_horizon.csv", index=False)

print("\n✓ Q3: Forward Edge Decay (Continuation Analysis)")
print(decay_df.to_string())

print("\n" + "="*70)
print("RESEARCH QUESTION 4: OVEREXTENSION STUDY")
print("="*70)

overextension = []

for h in horizons:
    col_name = f'breakout_{h}'
    breakouts = df[df[col_name] != 0].copy()

    if len(breakouts) == 0:
        continue

    breakouts['dist_pct'] = (abs(breakouts['close'] - breakouts['ema_200']) / breakouts['ema_200']) * 100

    overextension.append({
        'horizon': h,
        'avg_dist_pct': breakouts['dist_pct'].mean(),
        'median_dist_pct': breakouts['dist_pct'].median(),
        'std_dist_pct': breakouts['dist_pct'].std(),
        '75th_percentile_dist': breakouts['dist_pct'].quantile(0.75),
        '90th_percentile_dist': breakouts['dist_pct'].quantile(0.90),
        'is_overextended_%': (breakouts['dist_pct'] > breakouts['dist_pct'].mean() + breakouts['dist_pct'].std()).sum() / len(breakouts) * 100
    })

overext_df = pd.DataFrame(overextension)
overext_df.to_csv("C:\\Users\\86640\\london_breakout\\overextension_by_horizon.csv", index=False)

print("\n✓ Q4: Overextension Analysis")
print(overext_df.to_string())

print("\n" + "="*70)
print("RESEARCH QUESTION 5: SEQUENTIAL BREAKOUT DECAY")
print("="*70)

sequential = []

for h in horizons:
    col_name = f'breakout_{h}'
    breakout_idx = df[df[col_name] != 0].index.tolist()

    if len(breakout_idx) == 0:
        continue

    # Group into sequences (consecutive breakouts within 20 bars)
    sequences = []
    current_seq = []

    for i, idx in enumerate(breakout_idx):
        if i == 0:
            current_seq = [idx]
        else:
            if idx - breakout_idx[i-1] <= 20:
                current_seq.append(idx)
            else:
                sequences.append(current_seq)
                current_seq = [idx]

    if current_seq:
        sequences.append(current_seq)

    # Analyze 1st, 2nd, 3rd breakout in sequence
    row = {'horizon': h, 'total_sequences': len(sequences)}

    for seq_pos in range(1, 4):
        wins = 0
        total = 0

        for seq in sequences:
            if len(seq) >= seq_pos:
                idx = seq[seq_pos - 1]
                if idx + 5 >= len(df):
                    continue

                signal = df.loc[idx, col_name]
                entry = df.loc[idx, 'close']
                exit_5 = df.loc[idx + 5, 'close']

                if (signal == 1 and exit_5 > entry) or (signal == -1 and exit_5 < entry):
                    wins += 1
                total += 1

        if total > 0:
            row[f'breakout_{seq_pos}_winrate_%'] = (wins / total) * 100
            row[f'breakout_{seq_pos}_count'] = total

    sequential.append(row)

seq_df = pd.DataFrame(sequential)
seq_df.to_csv("C:\\Users\\86640\\london_breakout\\sequential_breakout_decay.csv", index=False)

print("\n✓ Q5: Sequential Breakout Decay (Is long-horizon more 'final push'?)")
print(seq_df.to_string())

print("\n" + "="*70)
print("RESEARCH QUESTION 6: SESSION DEPENDENCY (Simplified)")
print("="*70)

# For now, just show time-based distribution
df['hour'] = pd.to_datetime(df['time']).dt.hour
session_data = []

for h in horizons:
    col_name = f'breakout_{h}'

    for hour_start, hour_end, session_name in [(0, 8, 'Asian'), (8, 16, 'London'), (16, 24, 'NY')]:
        session_mask = df['hour'].between(hour_start, hour_end - 1)

        breakout_count = (df[session_mask][col_name] != 0).sum()
        total_bars = session_mask.sum()

        if total_bars > 0:
            session_data.append({
                'horizon': h,
                'session': session_name,
                'breakout_count': breakout_count,
                'breakout_frequency_%': (breakout_count / total_bars) * 100
            })

session_df = pd.DataFrame(session_data)
print("\n✓ Q6: Session Distribution")
print(session_df.to_string())

print("\n" + "="*70)
print("ALL ANALYSIS COMPLETE")
print("="*70)
print("\nGenerated files:")
print("  1. horizon_comparison.csv - Q1: Basic characteristics")
print("  2. breakout_classification.csv - Q2: Continuation vs Exhaustion")
print("  3. edge_decay_by_horizon.csv - Q3: Forward expectancy")
print("  4. overextension_by_horizon.csv - Q4: Distance from EMA200")
print("  5. sequential_breakout_decay.csv - Q5: Sequential performance")
