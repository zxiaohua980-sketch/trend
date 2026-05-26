"""
Breakout Strategy Edge Research Framework - V2
Clean implementation for rigorous edge validation
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

# Config
DATA_DIR = Path(r"C:\Users\86640\mt5_data")
OUTPUT_DIR = Path(r"C:\Users\86640\london_breakout\research_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# Fixed Strategy Parameters (DO NOT OPTIMIZE)
STRATEGY_PARAMS = {
    'bb_period': 20,
    'bb_std': 2.0,
    'breakout_lookback': 50,
    'ema_period': 200,
}


class BreakoutStrategy:
    """Breakout strategy: BB + Previous N-bar high/low + EMA filter"""

    def __init__(self, bb_period=20, bb_std=2.0, breakout_lookback=50, ema_period=200):
        self.bb_period = bb_period
        self.bb_std = bb_std
        self.breakout_lookback = breakout_lookback
        self.ema_period = ema_period

    def calculate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all indicators and signals"""
        df = df.copy()

        # === Bollinger Bands ===
        bb_mid = df['close'].rolling(self.bb_period).mean()
        bb_std_val = df['close'].rolling(self.bb_period).std()
        df['bb_upper'] = bb_mid + self.bb_std * bb_std_val
        df['bb_lower'] = bb_mid - self.bb_std * bb_std_val
        df['bb_mid'] = bb_mid
        df['bb_std_val'] = bb_std_val

        # === Previous N-bar high/low ===
        df['prev_high'] = df['high'].rolling(self.breakout_lookback).max().shift(1)
        df['prev_low'] = df['low'].rolling(self.breakout_lookback).min().shift(1)

        # === EMA Trend Filter ===
        df['ema'] = df['close'].ewm(span=self.ema_period, adjust=False).mean()

        # === ATR for position sizing ===
        df['atr'] = self._calculate_atr(df, period=14)

        # === Breakout Detection ===
        # BB breakouts
        df['bb_up_breakout'] = (df['close'] > df['bb_upper']) & \
                                (df['close'].shift(1) <= df['bb_upper'].shift(1))
        df['bb_dn_breakout'] = (df['close'] < df['bb_lower']) & \
                                (df['close'].shift(1) >= df['bb_lower'].shift(1))

        # Previous high/low breakouts
        df['high_breakout'] = (df['close'] > df['prev_high']) & \
                              (df['high'].shift(1) <= df['prev_high'].shift(1))
        df['low_breakout'] = (df['close'] < df['prev_low']) & \
                             (df['low'].shift(1) >= df['prev_low'].shift(1))

        # === Combined signals with EMA filter ===
        df['long_signal'] = (df['bb_up_breakout'] & df['high_breakout'] &
                            (df['close'] > df['ema']))
        df['short_signal'] = (df['bb_dn_breakout'] & df['low_breakout'] &
                             (df['close'] < df['ema']))

        return df

    @staticmethod
    def _calculate_atr(df, period=14):
        """Calculate ATR"""
        tr = pd.concat([
            df['high'] - df['low'],
            (df['high'] - df['close'].shift(1)).abs(),
            (df['low'] - df['close'].shift(1)).abs()
        ], axis=1).max(axis=1)
        return tr.rolling(period).mean()

    def generate_trades(self, df: pd.DataFrame, risk_reward: float = 1.5) -> List[Dict]:
        """Generate trades from signals"""
        trades = []

        for idx in range(len(df) - 1):
            if not df.iloc[idx]['long_signal'] and not df.iloc[idx]['short_signal']:
                continue

            # Entry will be at next bar open
            entry_bar = idx + 1
            if entry_bar >= len(df):
                break

            entry_price = df.iloc[entry_bar]['open']
            entry_time = df.iloc[entry_bar]['time']
            atr_at_signal = df.iloc[idx]['atr']

            if pd.isna(atr_at_signal):
                continue

            # === LONG ===
            if df.iloc[idx]['long_signal']:
                stop_loss = df.iloc[idx]['prev_low']
                risk_points = entry_price - stop_loss

                if risk_points <= 0:  # Invalid setup
                    continue

                trade = {
                    'type': 'LONG',
                    'signal_bar': idx,
                    'entry_bar': entry_bar,
                    'entry_price': entry_price,
                    'entry_time': entry_time,
                    'stop_loss': stop_loss,
                    'take_profit': entry_price + risk_points * risk_reward,
                    'risk_points': risk_points,
                    'risk_r': risk_points / atr_at_signal,

                    # Edge characteristics
                    'ema_distance': (entry_price - df.iloc[idx]['ema']) / atr_at_signal,
                    'atr_value': atr_at_signal,
                    'bb_std_val': df.iloc[idx]['bb_std_val'],
                    'breakout_wick': (df.iloc[idx]['high'] - df.iloc[idx]['close']) /
                                     max(df.iloc[idx]['high'] - df.iloc[idx]['low'], 0.00001),
                    'body_ratio': (df.iloc[idx]['close'] - df.iloc[idx]['open']) /
                                  max(df.iloc[idx]['high'] - df.iloc[idx]['low'], 0.00001),
                }
                trades.append(trade)

            # === SHORT ===
            elif df.iloc[idx]['short_signal']:
                stop_loss = df.iloc[idx]['prev_high']
                risk_points = stop_loss - entry_price

                if risk_points <= 0:  # Invalid setup
                    continue

                trade = {
                    'type': 'SHORT',
                    'signal_bar': idx,
                    'entry_bar': entry_bar,
                    'entry_price': entry_price,
                    'entry_time': entry_time,
                    'stop_loss': stop_loss,
                    'take_profit': entry_price - risk_points * risk_reward,
                    'risk_points': risk_points,
                    'risk_r': risk_points / atr_at_signal,

                    # Edge characteristics
                    'ema_distance': (df.iloc[idx]['ema'] - entry_price) / atr_at_signal,
                    'atr_value': atr_at_signal,
                    'bb_std_val': df.iloc[idx]['bb_std_val'],
                    'breakout_wick': (df.iloc[idx]['close'] - df.iloc[idx]['low']) /
                                     max(df.iloc[idx]['high'] - df.iloc[idx]['low'], 0.00001),
                    'body_ratio': (df.iloc[idx]['open'] - df.iloc[idx]['close']) /
                                  max(df.iloc[idx]['high'] - df.iloc[idx]['low'], 0.00001),
                }
                trades.append(trade)

        return trades


class EdgeAnalyzer:
    """Analyze edge decay, failure patterns, and robustness"""

    @staticmethod
    def analyze_forward_returns(df: pd.DataFrame, trades: List[Dict],
                               max_bars: int = 50) -> Dict:
        """阶段1：Edge Decay Analysis - Forward returns at different timeframes"""
        results = {'LONG': {}, 'SHORT': {}}

        for trade in trades:
            trade_type = trade['type']
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']

            if entry_bar + max_bars >= len(df):
                max_bars_local = len(df) - entry_bar - 1
            else:
                max_bars_local = max_bars

            if trade_type not in results:
                results[trade_type] = {}

            for bars_ahead in range(1, max_bars_local + 1):
                if bars_ahead not in results[trade_type]:
                    results[trade_type][bars_ahead] = []

                exit_price = df.iloc[entry_bar + bars_ahead]['close']

                if trade_type == 'LONG':
                    pnl_points = exit_price - entry_price
                    pnl_r = pnl_points / trade['risk_points']
                    win = 1 if pnl_points > 0 else 0
                else:  # SHORT
                    pnl_points = entry_price - exit_price
                    pnl_r = pnl_points / trade['risk_points']
                    win = 1 if pnl_points > 0 else 0

                results[trade_type][bars_ahead].append({
                    'pnl_points': pnl_points,
                    'pnl_r': pnl_r,
                    'win': win,
                })

        # Aggregate statistics
        stats = {}
        for trade_type in ['LONG', 'SHORT']:
            stats[trade_type] = {}
            for bars, pnl_list in results[trade_type].items():
                if pnl_list:
                    pnl_r_vals = [p['pnl_r'] for p in pnl_list]
                    win_vals = [p['win'] for p in pnl_list]
                    stats[trade_type][bars] = {
                        'mean_r': np.mean(pnl_r_vals),
                        'median_r': np.median(pnl_r_vals),
                        'std_r': np.std(pnl_r_vals),
                        'win_rate': np.mean(win_vals),
                        'count': len(pnl_list),
                    }

        return stats

    @staticmethod
    def analyze_mfe_mae(df: pd.DataFrame, trades: List[Dict],
                       max_bars: int = 50) -> pd.DataFrame:
        """阶段1：MFE/MAE Distribution - When does alpha appear?"""
        mae_mfe_data = []

        for trade in trades:
            trade_type = trade['type']
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']

            if entry_bar + max_bars >= len(df):
                max_bars_local = len(df) - entry_bar - 1
            else:
                max_bars_local = max_bars

            # Scan max adverse / favorable excursion
            mfe = 0
            mae = float('inf')

            for bars_ahead in range(1, max_bars_local + 1):
                high = df.iloc[entry_bar + bars_ahead]['high']
                low = df.iloc[entry_bar + bars_ahead]['low']

                if trade_type == 'LONG':
                    mfe = max(mfe, high - entry_price)
                    mae = min(mae, low - entry_price)
                else:  # SHORT
                    mfe = max(mfe, entry_price - low)
                    mae = min(mae, entry_price - high)

            # Final outcome
            final_price = df.iloc[entry_bar + max_bars_local]['close']
            if trade_type == 'LONG':
                final_pnl = final_price - entry_price
            else:
                final_pnl = entry_price - final_price

            mae_mfe_data.append({
                'type': trade_type,
                'mfe': mfe,
                'mae': mae,
                'final_pnl': final_pnl,
                'mfe_r': mfe / trade['risk_points'],
                'mae_r': mae / trade['risk_points'],
                'final_r': final_pnl / trade['risk_points'],
                'atr_val': trade['atr_value'],
                'ema_dist': trade['ema_distance'],
            })

        return pd.DataFrame(mae_mfe_data)

    @staticmethod
    def analyze_holding_time(df: pd.DataFrame, trades: List[Dict]) -> Dict:
        """How long should we hold? Where does profit come from?"""
        results = {'LONG': {}, 'SHORT': {}}

        for trade in trades:
            trade_type = trade['type']
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']

            # Find where to exit based on different criteria
            for holding_bars in [1, 2, 3, 5, 10, 20, 50]:
                if entry_bar + holding_bars >= len(df):
                    break

                exit_price = df.iloc[entry_bar + holding_bars]['close']

                if trade_type == 'LONG':
                    pnl_r = (exit_price - entry_price) / trade['risk_points']
                else:
                    pnl_r = (entry_price - exit_price) / trade['risk_points']

                if holding_bars not in results[trade_type]:
                    results[trade_type][holding_bars] = []

                results[trade_type][holding_bars].append(pnl_r)

        # Aggregate
        stats = {}
        for trade_type in ['LONG', 'SHORT']:
            stats[trade_type] = {}
            for holding_bars, pnl_list in sorted(results[trade_type].items()):
                if pnl_list:
                    stats[trade_type][holding_bars] = {
                        'mean_r': np.mean(pnl_list),
                        'median_r': np.median(pnl_list),
                        'total_r': np.sum(pnl_list),
                        'count': len(pnl_list),
                    }

        return stats


def main():
    print("=" * 80)
    print("BREAKOUT STRATEGY EDGE RESEARCH - V2")
    print("=" * 80)
    print()

    study_cases = [
        ('EURUSD_M15.csv', 'EURUSD', 'M15'),
        ('EURUSD_M30.csv', 'EURUSD', 'M30'),
        ('GBPUSD_M30.csv', 'GBPUSD', 'M30'),
        ('USDJPY_M30.csv', 'USDJPY', 'M30'),
        ('XAUUSD_5m_95k.csv', 'XAUUSD', '5M'),
    ]

    all_results = {}

    for filename, symbol, timeframe in study_cases:
        print(f"\n{'='*80}")
        print(f"Instrument: {symbol} {timeframe}")
        print(f"{'='*80}")

        data_path = DATA_DIR / filename
        if not data_path.exists():
            print(f"⚠ File not found: {filename}")
            continue

        try:
            # Load data
            df = pd.read_csv(data_path)

            # Parse time
            try:
                df['time'] = pd.to_datetime(df['time'], unit='s')
            except:
                df['time'] = pd.to_datetime(df['time'])

            df = df.dropna().reset_index(drop=True)
            print(f"✓ Loaded {len(df):,} bars")

            # Calculate signals
            strategy = BreakoutStrategy(**STRATEGY_PARAMS)
            df = strategy.calculate_signals(df)
            print(f"✓ Calculated signals")

            # Generate trades
            trades = strategy.generate_trades(df)
            print(f"✓ Generated {len(trades):,} trades")

            long_trades = [t for t in trades if t['type'] == 'LONG']
            short_trades = [t for t in trades if t['type'] == 'SHORT']
            print(f"  - LONG: {len(long_trades):,}")
            print(f"  - SHORT: {len(short_trades):,}")

            # Save trades
            trades_df = pd.DataFrame(trades)
            trades_df.to_csv(OUTPUT_DIR / f"{symbol}_{timeframe}_trades.csv", index=False)

            all_results[f"{symbol}_{timeframe}"] = {
                'df': df,
                'trades': trades,
                'symbol': symbol,
                'timeframe': timeframe,
            }

        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()

    # === PHASE 1: EDGE DECAY ANALYSIS ===
    print(f"\n{'='*80}")
    print(f"PHASE 1: EDGE DECAY ANALYSIS")
    print(f"{'='*80}")

    analyzer = EdgeAnalyzer()
    decay_data = []

    for key, data in all_results.items():
        print(f"\n{key}:")

        # Forward returns analysis
        forward_stats = analyzer.analyze_forward_returns(data['df'], data['trades'])

        for trade_type in ['LONG', 'SHORT']:
            for bars, stats in sorted(forward_stats[trade_type].items()):
                print(f"  {trade_type} +{bars}bar: {stats['mean_r']:+.3f}R (WR:{stats['win_rate']:>5.1%}, n={stats['count']})")

                decay_data.append({
                    'symbol': data['symbol'],
                    'timeframe': data['timeframe'],
                    'type': trade_type,
                    'bars': bars,
                    'mean_r': stats['mean_r'],
                    'median_r': stats['median_r'],
                    'std_r': stats['std_r'],
                    'win_rate': stats['win_rate'],
                    'count': stats['count'],
                })

        # MFE/MAE analysis
        print(f"\n  MFE/MAE Analysis:")
        mfe_mae_df = analyzer.analyze_mfe_mae(data['df'], data['trades'])
        mfe_mae_df.to_csv(OUTPUT_DIR / f"{key}_mfe_mae.csv", index=False)

        for trade_type in ['LONG', 'SHORT']:
            subset = mfe_mae_df[mfe_mae_df['type'] == trade_type]
            if len(subset) > 0:
                avg_mfe = subset['mfe_r'].mean()
                avg_mae = subset['mae_r'].mean()
                avg_final = subset['final_r'].mean()
                print(f"    {trade_type}: MFE={avg_mfe:+.3f}R, MAE={avg_mae:+.3f}R, Final={avg_final:+.3f}R")

    # Save decay analysis
    decay_df = pd.DataFrame(decay_data)
    decay_df.to_csv(OUTPUT_DIR / "phase1_edge_decay.csv", index=False)

    print(f"\n{'='*80}")
    print(f"✓ Phase 1 complete. Output files saved to {OUTPUT_DIR}")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
