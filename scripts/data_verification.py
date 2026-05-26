"""
Quick verification of Phase 1 calculations
Check for bugs in trade generation or forward return calculation
"""

import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR = Path(r"C:\Users\86640\mt5_data")
OUTPUT_DIR = Path(r"C:\Users\86640\london_breakout\research_output")

# Load one dataset and inspect
df = pd.read_csv(DATA_DIR / "GBPUSD_M30.csv")
try:
    df['time'] = pd.to_datetime(df['time'], unit='s')
except:
    df['time'] = pd.to_datetime(df['time'])

trades_df = pd.read_csv(OUTPUT_DIR / "GBPUSD_M30_trades.csv")

print("Data Verification: GBPUSD_M30")
print("=" * 80)
print()

# Sample 5 trades and manually calculate their forward returns
sample_trades = trades_df.head(5).copy()

for idx, trade in sample_trades.iterrows():
    entry_bar = int(trade['entry_bar'])
    entry_price = trade['entry_price']
    trade_type = trade['type']

    print(f"Trade {idx}: {trade_type} at bar {entry_bar}")
    print(f"  Entry price: {entry_price:.5f}")

    # Calculate 1-bar and 5-bar return
    if entry_bar + 1 < len(df):
        price_1bar = df.iloc[entry_bar + 1]['close']
        if trade_type == 'LONG':
            ret_1bar = price_1bar - entry_price
        else:
            ret_1bar = entry_price - price_1bar
        print(f"  +1 bar close: {price_1bar:.5f}, return: {ret_1bar:+.6f}")

    if entry_bar + 5 < len(df):
        price_5bar = df.iloc[entry_bar + 5]['close']
        if trade_type == 'LONG':
            ret_5bar = price_5bar - entry_price
        else:
            ret_5bar = entry_price - price_5bar
        print(f"  +5 bar close: {price_5bar:.5f}, return: {ret_5bar:+.6f}")

    if 'risk_points' in trade.index and trade['risk_points'] > 0:
        if entry_bar + 1 < len(df):
            price_1bar = df.iloc[entry_bar + 1]['close']
            if trade_type == 'LONG':
                ret_1bar_r = (price_1bar - entry_price) / trade['risk_points']
            else:
                ret_1bar_r = (entry_price - price_1bar) / trade['risk_points']
            print(f"  +1 bar in R: {ret_1bar_r:+.6f}R")

    print()

# Now verify against the phase1 CSV data
print("=" * 80)
print("Decay CSV check (from phase1_edge_decay.csv):")
decay_df = pd.read_csv(OUTPUT_DIR / "phase1_edge_decay.csv")
gbp_long = decay_df[(decay_df['symbol'] == 'GBPUSD') &
                    (decay_df['timeframe'] == 'M30') &
                    (decay_df['type'] == 'LONG')].copy()

print(f"\nFrom phase1_edge_decay.csv (GBPUSD M30 LONG):")
for bars in [1, 5, 10]:
    row = gbp_long[gbp_long['bars'] == bars]
    if len(row) > 0:
        row = row.iloc[0]
        print(f"  +{bars}bar: mean_r={row['mean_r']:+.6f}R, wr={row['win_rate']:.1%}, n={row['count']}")

# Detailed check: manually recalculate expectancy for one bar
print(f"\n{'='*80}")
print(f"Manual recalculation of +1 bar expectancy:")

exp_list = []
for _, trade in trades_df[trades_df['type'] == 'LONG'].iterrows():
    entry_bar = int(trade['entry_bar'])
    if entry_bar + 1 >= len(df):
        continue

    exit_price = df.iloc[entry_bar + 1]['close']
    entry_price = trade['entry_price']

    ret = exit_price - entry_price
    if trade['risk_points'] > 0:
        ret_r = ret / trade['risk_points']
        exp_list.append(ret_r)

print(f"Calculated mean expectancy @ +1 bar: {np.mean(exp_list):+.6f}R (n={len(exp_list)})")
print(f"Calculated median expectancy @ +1 bar: {np.median(exp_list):+.6f}R")
print(f"Calculated win rate @ +1 bar: {(np.array(exp_list) > 0).mean():.1%}")
