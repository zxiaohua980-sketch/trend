"""
Breakout Strategy Edge Research Framework
机构级量化研究：Edge Validation & Production Readiness

阶段1：Edge Decay Analysis
阶段2：Failure Pattern Analysis
阶段3：Monte Carlo & Robustness
阶段4：Production Readiness
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

# 配置
DATA_DIR = Path(r"C:\Users\86640\mt5_data")
OUTPUT_DIR = Path(r"C:\Users\86640\london_breakout\research_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# 核心策略参数（固定）
STRATEGY_PARAMS = {
    'bb_period': 20,
    'bb_std': 2.0,
    'breakout_lookback': 50,
    'ema_period': 200,
    'risk_reward': 1.5,
}

class BreakoutStrategy:
    """Breakout strategy implementation"""

    def __init__(self, bb_period=20, bb_std=2.0, breakout_lookback=50, ema_period=200):
        self.bb_period = bb_period
        self.bb_std = bb_std
        self.breakout_lookback = breakout_lookback
        self.ema_period = ema_period

    def calculate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算策略信号"""
        df = df.copy()

        # Bollinger Bands
        bb_mid = df['close'].rolling(self.bb_period).mean()
        bb_std = df['close'].rolling(self.bb_period).std()
        df['bb_upper'] = bb_mid + self.bb_std * bb_std
        df['bb_lower'] = bb_mid - self.bb_std * bb_std
        df['bb_mid'] = bb_mid

        # Previous 50-bar high/low
        df['prev_high'] = df['high'].rolling(self.breakout_lookback).max().shift(1)
        df['prev_low'] = df['low'].rolling(self.breakout_lookback).min().shift(1)

        # EMA200 trend filter
        df['ema'] = df['close'].ewm(span=self.ema_period, adjust=False).mean()
        df['trend'] = df['close'] > df['ema']  # True = uptrend

        # ATR for position sizing
        df['atr'] = self.calculate_atr(df, period=14)

        # Core breakout signals
        df['bb_breakout_up'] = (df['close'] > df['bb_upper']) & (df['close'].shift(1) <= df['bb_upper'].shift(1))
        df['bb_breakout_down'] = (df['close'] < df['bb_lower']) & (df['close'].shift(1) >= df['bb_lower'].shift(1))

        df['high_breakout'] = (df['close'] > df['prev_high']) & (df['high'].shift(1) <= df['prev_high'].shift(1))
        df['low_breakout'] = (df['close'] < df['prev_low']) & (df['low'].shift(1) >= df['prev_low'].shift(1))

        # Combined signals with EMA filter
        df['long_signal'] = df['bb_breakout_up'] & df['high_breakout'] & df['trend']
        df['short_signal'] = df['bb_breakout_down'] & df['low_breakout'] & ~df['trend']

        return df

    @staticmethod
    def calculate_atr(df, period=14):
        """计算ATR"""
        tr = pd.concat([
            df['high'] - df['low'],
            abs(df['high'] - df['close'].shift(1)),
            abs(df['low'] - df['close'].shift(1))
        ], axis=1).max(axis=1)
        return tr.rolling(period).mean()

    def generate_trades(self, df: pd.DataFrame, risk_reward=1.5) -> pd.DataFrame:
        """生成交易列表"""
        trades = []

        for idx in range(1, len(df)):
            # Long entry
            if df.iloc[idx]['long_signal']:
                entry_idx = idx
                entry_price = df.iloc[idx + 1]['open'] if idx + 1 < len(df) else None

                if entry_price is None:
                    continue

                stop_loss = df.iloc[idx]['prev_low']
                position_size_r = (entry_price - stop_loss) / df.iloc[idx]['atr']
                take_profit = entry_price + (entry_price - stop_loss) * risk_reward

                trades.append({
                    'type': 'LONG',
                    'entry_bar': entry_idx,
                    'entry_price': entry_price,
                    'entry_time': df.iloc[idx + 1]['time'],
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_r': position_size_r,
                    'ema_distance': (entry_price - df.iloc[idx]['ema']) / df.iloc[idx]['atr'],
                    'atr_regime': df.iloc[idx]['atr'],
                    'bb_upper': df.iloc[idx]['bb_upper'],
                    'bb_std': df.iloc[idx]['close'].rolling(self.bb_period).std().iloc[idx],
                    'breakout_wick': (df.iloc[idx]['high'] - df.iloc[idx]['close']) / (df.iloc[idx]['high'] - df.iloc[idx]['low']) if df.iloc[idx]['high'] > df.iloc[idx]['low'] else 0,
                })

            # Short entry
            if df.iloc[idx]['short_signal']:
                entry_idx = idx
                entry_price = df.iloc[idx + 1]['open'] if idx + 1 < len(df) else None

                if entry_price is None:
                    continue

                stop_loss = df.iloc[idx]['prev_high']
                position_size_r = (stop_loss - entry_price) / df.iloc[idx]['atr']
                take_profit = entry_price - (stop_loss - entry_price) * risk_reward

                trades.append({
                    'type': 'SHORT',
                    'entry_bar': entry_idx,
                    'entry_price': entry_price,
                    'entry_time': df.iloc[idx + 1]['time'],
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'risk_r': position_size_r,
                    'ema_distance': (df.iloc[idx]['ema'] - entry_price) / df.iloc[idx]['atr'],
                    'atr_regime': df.iloc[idx]['atr'],
                    'bb_upper': df.iloc[idx]['bb_upper'],
                    'bb_std': df.iloc[idx]['close'].rolling(self.bb_period).std().iloc[idx],
                    'breakout_wick': (df.iloc[idx]['close'] - df.iloc[idx]['low']) / (df.iloc[idx]['high'] - df.iloc[idx]['low']) if df.iloc[idx]['high'] > df.iloc[idx]['low'] else 0,
                })

        return pd.DataFrame(trades)


class EdgeDecayAnalyzer:
    """Edge Decay Analysis: 分析breakout后alpha如何衰减"""

    @staticmethod
    def analyze_forward_returns(df: pd.DataFrame, trades: pd.DataFrame,
                               max_bars: int = 50) -> Dict:
        """分析forward returns"""
        results = {'long': {}, 'short': {}}

        for trade_type in ['LONG', 'SHORT']:
            type_trades = trades[trades['type'] == trade_type].copy()

            forward_returns = {i: [] for i in range(1, max_bars + 1)}
            forward_expectancy = {i: [] for i in range(1, max_bars + 1)}
            forward_wr = {i: [] for i in range(1, max_bars + 1)}

            for _, trade in type_trades.iterrows():
                entry_bar = int(trade['entry_bar'])
                entry_price = trade['entry_price']

                for bars_ahead in range(1, max_bars + 1):
                    if entry_bar + bars_ahead >= len(df):
                        break

                    exit_price = df.iloc[entry_bar + bars_ahead]['close']

                    if trade_type == 'LONG':
                        ret = exit_price - entry_price
                        expectancy = ret / trade['risk_r'] if trade['risk_r'] != 0 else 0
                        wr = 1 if ret > 0 else 0
                    else:
                        ret = entry_price - exit_price
                        expectancy = ret / trade['risk_r'] if trade['risk_r'] != 0 else 0
                        wr = 1 if ret > 0 else 0

                    forward_returns[bars_ahead].append(ret)
                    forward_expectancy[bars_ahead].append(expectancy)
                    forward_wr[bars_ahead].append(wr)

            # 统计结果
            results[trade_type]['forward_returns'] = {}
            results[trade_type]['forward_expectancy'] = {}
            results[trade_type]['forward_wr'] = {}

            for bars in range(1, max_bars + 1):
                if forward_returns[bars]:
                    results[trade_type]['forward_returns'][bars] = {
                        'mean': np.mean(forward_returns[bars]),
                        'median': np.median(forward_returns[bars]),
                        'std': np.std(forward_returns[bars]),
                        'count': len(forward_returns[bars]),
                    }
                    results[trade_type]['forward_expectancy'][bars] = {
                        'mean': np.mean(forward_expectancy[bars]),
                        'median': np.median(forward_expectancy[bars]),
                        'count': len(forward_expectancy[bars]),
                    }
                    results[trade_type]['forward_wr'][bars] = {
                        'rate': np.mean(forward_wr[bars]),
                        'count': len(forward_wr[bars]),
                    }

        return results


# 主研究流程
def main():
    print("=" * 70)
    print("BREAKOUT STRATEGY EDGE RESEARCH FRAMEWORK")
    print("机构级量化研究：Edge Validation & Production Readiness")
    print("=" * 70)
    print()

    # 选择主要研究品种和时间框架
    study_instruments = [
        ('EURUSD_M15.csv', 'EURUSD', 'M15'),
        ('EURUSD_M30.csv', 'EURUSD', 'M30'),
        ('GBPUSD_M30.csv', 'GBPUSD', 'M30'),
        ('USDJPY_M30.csv', 'USDJPY', 'M30'),
        ('XAUUSD_5m_95k.csv', 'XAUUSD', '5M'),
    ]

    all_results = {}

    for filename, symbol, timeframe in study_instruments:
        print(f"\n{'='*70}")
        print(f"Analyzing: {symbol} {timeframe}")
        print(f"{'='*70}")

        data_path = DATA_DIR / filename
        if not data_path.exists():
            print(f"⚠ Data file not found: {filename}")
            continue

        try:
            # 加载数据
            df = pd.read_csv(data_path)
            # 处理时间列，支持多种格式
            try:
                df['time'] = pd.to_datetime(df['time'], unit='s')
            except:
                df['time'] = pd.to_datetime(df['time'])
            df = df.dropna()

            print(f"✓ Loaded {len(df)} bars")

            # 计算信号
            params = {k: v for k, v in STRATEGY_PARAMS.items() if k != 'risk_reward'}
            strategy = BreakoutStrategy(**params)
            df = strategy.calculate_signals(df)

            # 生成交易
            trades = strategy.generate_trades(df, risk_reward=1.5)

            if len(trades) == 0:
                print("⚠ No trades generated")
                continue

            print(f"✓ Generated {len(trades)} trades")
            print(f"  - Long: {len(trades[trades['type']=='LONG'])}")
            print(f"  - Short: {len(trades[trades['type']=='SHORT'])}")

            # 保存交易列表
            trades.to_csv(OUTPUT_DIR / f"{symbol}_{timeframe}_trades.csv", index=False)

            all_results[f"{symbol}_{timeframe}"] = {
                'df': df,
                'trades': trades,
                'strategy': strategy,
            }

        except Exception as e:
            print(f"✗ Error processing {filename}: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n{'='*70}")
    print(f"阶段1：Edge Decay Analysis")
    print(f"{'='*70}")

    # Edge Decay Analysis
    decay_analyzer = EdgeDecayAnalyzer()

    for key, data in all_results.items():
        print(f"\n{key}:")
        decay_results = decay_analyzer.analyze_forward_returns(
            data['df'],
            data['trades'],
            max_bars=50
        )

        # 保存decay分析结果
        decay_df_list = []
        for trade_type in ['LONG', 'SHORT']:
            for bars, metrics in decay_results[trade_type]['forward_expectancy'].items():
                decay_df_list.append({
                    'symbol_timeframe': key,
                    'trade_type': trade_type,
                    'bars_ahead': bars,
                    'exp_mean': metrics['mean'],
                    'exp_median': metrics['median'],
                    'wr': decay_results[trade_type]['forward_wr'][bars]['rate'],
                    'count': metrics['count'],
                })

        decay_df = pd.DataFrame(decay_df_list)
        decay_df.to_csv(OUTPUT_DIR / f"{key}_decay_analysis.csv", index=False)

        # 打印关键metrics
        print(f"  Forward expectancy (first 10 bars):")
        for bars in [1, 2, 3, 5, 10]:
            if bars in decay_results['LONG']['forward_expectancy']:
                long_exp = decay_results['LONG']['forward_expectancy'][bars]['mean']
                long_wr = decay_results['LONG']['forward_wr'][bars]['rate']
                print(f"    Bar+{bars}: {long_exp:.3f}R (WR: {long_wr:.1%})")

    print("\n✓ Research framework initialized. Ready for detailed analysis.")
    print(f"✓ Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
