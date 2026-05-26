"""
BB Exhaustion Reversal Research - Phase 5
Pseudo Strategy Validation
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = Path(r'C:\Users\86640\mt5_data')
OUTPUT_DIR = Path(r'C:\Users\86640\london_breakout')

def backtest_exhaustion_strategy():
    """
    Simple strategy rules based on Phase 1-4 findings:

    Entry: Exhaustion signal + confirmation patterns
    Exit: +5 bars forward or close back inside BB

    Position sizing: 1R per trade (fixed)
    Risk: entry_price - (entry_price + 1 ATR) [for long exhaustion expecting downside]
    """
    trades = []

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

        df['ema_dist'] = df['h'] - df['ema200']
        df['ema_dist_norm'] = np.where(df['atr'] > 0, df['ema_dist'] / df['atr'], 0)
        df['upper_wick'] = df['h'] - df['c']
        df['lower_wick'] = df['o'] - df['l']
        df['range'] = df['h'] - df['l']
        df['wick_pct'] = np.where(df['range'] > 0, df['upper_wick'] / df['range'], 0)
        df['body'] = abs(df['c'] - df['o'])

        df['hour'] = df['time'].dt.hour
        df['session'] = df['hour'].apply(
            lambda h: 'Asian' if 0 <= h < 8 else ('London' if 8 <= h < 13 else 'NewYork')
        )

        # Build signals
        # Strategy 1: Signal_A_Long (BB break + moderate overextension + wick)
        signal_a_long = (
            (df['c'] > df['bb_upper']) &
            (df['ema_dist_norm'] > 1.0) &
            (df['wick_pct'] > 0.40)
        )

        # Strategy 2: Signal_B_Long (50-bar structure + extreme extension + wick)
        df['high_50'] = df['h'].rolling(50).max().shift(1)
        signal_b_long = (
            (df['h'] > df['high_50']) &
            (df['ema_dist_norm'] > 2.0) &
            (df['wick_pct'] > 0.50)
        )

        # Strategy 3: Signal_A_Short (BB break downside)
        signal_a_short = (
            (df['c'] < df['bb_lower']) &
            (df['ema_dist_norm'] > 1.0)
        )

        # Backtest each signal
        for signal_name, signal_mask in [
            ('Signal_A_Long', signal_a_long),
            ('Signal_B_Long', signal_b_long),
            ('Signal_A_Short', signal_a_short)
        ]:
            for idx in np.where(signal_mask)[0]:
                if idx + 5 >= len(df) or idx + 1 >= len(df):
                    continue

                entry_price = df.iloc[idx]['c']
                entry_atr = df.iloc[idx]['atr']
                entry_time = df.iloc[idx]['time']
                entry_session = df.iloc[idx]['session']

                # Confirmation: check next bar
                next_high = df.iloc[idx+1]['h']
                next_low = df.iloc[idx+1]['l']
                next_close = df.iloc[idx+1]['c']
                next_in_bb = (next_close > df.iloc[idx+1]['bb_lower']) if 'Short' in signal_name else (next_close < df.iloc[idx+1]['bb_upper'])

                # Simple confirmations
                if 'Long' in signal_name:
                    failed_followthrough = next_high <= df.iloc[idx]['h']
                    close_inside = next_close < df.iloc[idx+1]['bb_upper']
                else:
                    failed_followthrough = next_low >= df.iloc[idx]['l']
                    close_inside = next_close > df.iloc[idx+1]['bb_lower']

                confirmations = (failed_followthrough.astype(int) if isinstance(failed_followthrough, np.bool_) else int(failed_followthrough)) + \
                               (close_inside.astype(int) if isinstance(close_inside, np.bool_) else int(close_inside))

                if confirmations < 1:
                    continue  # Skip if no confirmation

                # Exit logic: +5 bars or close back inside BB
                exit_time = df.iloc[idx+5]['time']
                exit_price = None
                exit_reason = 'time_based'

                # Check if close back inside BB within 5 bars
                for exit_idx in range(idx+1, min(idx+6, len(df))):
                    if 'Long' in signal_name:
                        if df.iloc[exit_idx]['c'] < df.iloc[exit_idx]['bb_upper'] or exit_idx == idx + 5:
                            exit_price = df.iloc[exit_idx]['c']
                            exit_time = df.iloc[exit_idx]['time']
                            if df.iloc[exit_idx]['c'] < df.iloc[exit_idx]['bb_upper'] and exit_idx < idx + 5:
                                exit_reason = 'bb_inside'
                            break
                    else:
                        if df.iloc[exit_idx]['c'] > df.iloc[exit_idx]['bb_lower'] or exit_idx == idx + 5:
                            exit_price = df.iloc[exit_idx]['c']
                            exit_time = df.iloc[exit_idx]['time']
                            if df.iloc[exit_idx]['c'] > df.iloc[exit_idx]['bb_lower'] and exit_idx < idx + 5:
                                exit_reason = 'bb_inside'
                            break

                if exit_price is None:
                    exit_price = df.iloc[min(idx+5, len(df)-1)]['c']

                # Calculate P&L
                if 'Long' in signal_name:
                    # Expecting downside
                    pnl_bps = (entry_price - exit_price) / entry_price * 10000
                    pnl_r = pnl_bps / 100  # Risk is 1 ATR = ~100 bps typically
                    win = pnl_bps > 0
                else:
                    # Expecting upside
                    pnl_bps = (exit_price - entry_price) / entry_price * 10000
                    pnl_r = pnl_bps / 100
                    win = pnl_bps > 0

                trades.append({
                    'pair': df.iloc[idx]['pair'],
                    'strategy': signal_name,
                    'session': entry_session,
                    'entry_time': entry_time,
                    'exit_time': exit_time,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'pnl_bps': pnl_bps,
                    'win': win,
                    'exit_reason': exit_reason,
                    'confirmations': confirmations,
                })

    return pd.DataFrame(trades)


def run_phase5():
    """Execute Phase 5 analysis"""
    print(f"[{datetime.now()}] Starting Phase 5: Pseudo Strategy Validation")

    # Run backtest
    trades_df = backtest_exhaustion_strategy()

    if len(trades_df) == 0:
        print("No trades generated!")
        return

    print(f"[{datetime.now()}] Backtested {len(trades_df)} trades")

    # Save raw trades
    trades_df.to_csv(OUTPUT_DIR / 'exhaustion_pseudo_strategy_raw.csv', index=False)

    # Calculate summary statistics
    summary_stats = []

    # Overall stats
    win_rate = trades_df['win'].mean()
    total_pnl = trades_df['pnl_bps'].sum()
    avg_pnl = trades_df['pnl_bps'].mean()
    wins_pnl = trades_df[trades_df['win'] == True]['pnl_bps'].sum() if (trades_df['win'] == True).any() else 0
    losses_pnl = trades_df[trades_df['win'] == False]['pnl_bps'].sum() if (trades_df['win'] == False).any() else 0

    profit_factor = abs(wins_pnl / losses_pnl) if losses_pnl != 0 else np.inf

    summary_stats.append({
        'strategy': 'All',
        'segment': 'Overall',
        'n_trades': len(trades_df),
        'win_rate': win_rate,
        'total_pnl_bps': total_pnl,
        'avg_pnl_bps': avg_pnl,
        'wins_pnl_bps': wins_pnl,
        'losses_pnl_bps': losses_pnl,
        'profit_factor': profit_factor,
        'max_loss': trades_df['pnl_bps'].min(),
        'max_win': trades_df['pnl_bps'].max(),
    })

    # By strategy
    for strategy in trades_df['strategy'].unique():
        subset = trades_df[trades_df['strategy'] == strategy]
        win_rate = subset['win'].mean()
        total_pnl = subset['pnl_bps'].sum()
        avg_pnl = subset['pnl_bps'].mean()
        wins_pnl = subset[subset['win'] == True]['pnl_bps'].sum() if (subset['win'] == True).any() else 0
        losses_pnl = subset[subset['win'] == False]['pnl_bps'].sum() if (subset['win'] == False).any() else 0
        profit_factor = abs(wins_pnl / losses_pnl) if losses_pnl != 0 else np.inf

        summary_stats.append({
            'strategy': strategy,
            'segment': 'ByStrategy',
            'n_trades': len(subset),
            'win_rate': win_rate,
            'total_pnl_bps': total_pnl,
            'avg_pnl_bps': avg_pnl,
            'wins_pnl_bps': wins_pnl,
            'losses_pnl_bps': losses_pnl,
            'profit_factor': profit_factor,
            'max_loss': subset['pnl_bps'].min(),
            'max_win': subset['pnl_bps'].max(),
        })

    # By session
    for session in trades_df['session'].unique():
        subset = trades_df[trades_df['session'] == session]
        win_rate = subset['win'].mean()
        total_pnl = subset['pnl_bps'].sum()
        avg_pnl = subset['pnl_bps'].mean()
        wins_pnl = subset[subset['win'] == True]['pnl_bps'].sum() if (subset['win'] == True).any() else 0
        losses_pnl = subset[subset['win'] == False]['pnl_bps'].sum() if (subset['win'] == False).any() else 0
        profit_factor = abs(wins_pnl / losses_pnl) if losses_pnl != 0 else np.inf

        summary_stats.append({
            'strategy': f'Session_{session}',
            'segment': 'BySession',
            'n_trades': len(subset),
            'win_rate': win_rate,
            'total_pnl_bps': total_pnl,
            'avg_pnl_bps': avg_pnl,
            'wins_pnl_bps': wins_pnl,
            'losses_pnl_bps': losses_pnl,
            'profit_factor': profit_factor,
            'max_loss': subset['pnl_bps'].min(),
            'max_win': subset['pnl_bps'].max(),
        })

    # By pair
    for pair in trades_df['pair'].unique():
        subset = trades_df[trades_df['pair'] == pair]
        win_rate = subset['win'].mean()
        total_pnl = subset['pnl_bps'].sum()
        avg_pnl = subset['pnl_bps'].mean()
        wins_pnl = subset[subset['win'] == True]['pnl_bps'].sum() if (subset['win'] == True).any() else 0
        losses_pnl = subset[subset['win'] == False]['pnl_bps'].sum() if (subset['win'] == False).any() else 0
        profit_factor = abs(wins_pnl / losses_pnl) if losses_pnl != 0 else np.inf

        summary_stats.append({
            'strategy': f'Pair_{pair}',
            'segment': 'ByPair',
            'n_trades': len(subset),
            'win_rate': win_rate,
            'total_pnl_bps': total_pnl,
            'avg_pnl_bps': avg_pnl,
            'wins_pnl_bps': wins_pnl,
            'losses_pnl_bps': losses_pnl,
            'profit_factor': profit_factor,
            'max_loss': subset['pnl_bps'].min(),
            'max_win': subset['pnl_bps'].max(),
        })

    summary_df = pd.DataFrame(summary_stats)
    summary_df.to_csv(OUTPUT_DIR / 'exhaustion_pseudo_strategy.csv', index=False)

    print(f"\n✓ Saved exhaustion_pseudo_strategy.csv")
    print("\nStrategy Performance Summary:")
    print(summary_df.to_string(index=False))

    print(f"\n[{datetime.now()}] Phase 5 analysis complete!")

if __name__ == '__main__':
    run_phase5()
