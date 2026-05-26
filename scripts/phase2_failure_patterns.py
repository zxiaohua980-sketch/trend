"""
PHASE 2: FAILURE PATTERN ANALYSIS
识别假突破 (Archetype)，分析WHY trades fail
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = Path(r"C:\Users\86640\mt5_data")
OUTPUT_DIR = Path(r"C:\Users\86640\london_breakout\research_output")


def _calculate_atr(df, period=14):
    """Calculate ATR"""
    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift(1)).abs(),
        (df['low'] - df['close'].shift(1)).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()


class FailurePatternAnalyzer:
    """分析失败交易的特征"""

    @staticmethod
    def analyze_wick_patterns(df: pd.DataFrame, trades: list) -> pd.DataFrame:
        """
        阶段2.1：Wick Analysis
        长上影是否意味着exhaustion breakout？
        """
        wick_data = []

        for trade in trades:
            signal_bar = trade['signal_bar']
            candle = df.iloc[signal_bar]

            # 计算wick比例
            high_to_close = candle['high'] - candle['close']
            close_to_low = candle['close'] - candle['low']
            range_hl = candle['high'] - candle['low']

            if range_hl > 0.00001:
                upper_wick_pct = high_to_close / range_hl
                lower_wick_pct = close_to_low / range_hl
                body_pct = abs(candle['close'] - candle['open']) / range_hl
                close_location = (candle['close'] - candle['low']) / range_hl
            else:
                upper_wick_pct = 0
                lower_wick_pct = 0
                body_pct = 0
                close_location = 0.5

            # 计算outcome
            entry_price = trade['entry_price']
            entry_bar = trade['entry_bar']
            profit_target = trade['take_profit']
            stop_loss = trade['stop_loss']

            # 5-bar outcome
            outcome_bar = min(entry_bar + 5, len(df) - 1)
            exit_price = df.iloc[outcome_bar]['close']

            if trade['type'] == 'LONG':
                hit_tp = exit_price >= profit_target
                hit_sl = exit_price <= stop_loss
                pnl = exit_price - entry_price
            else:
                hit_tp = exit_price <= profit_target
                hit_sl = exit_price >= stop_loss
                pnl = entry_price - exit_price

            wick_data.append({
                'type': trade['type'],
                'upper_wick_pct': upper_wick_pct,
                'lower_wick_pct': lower_wick_pct,
                'body_pct': body_pct,
                'close_location': close_location,
                'pnl': pnl,
                'hit_tp': hit_tp,
                'hit_sl': hit_sl,
                'profitable': pnl > 0,
            })

        return pd.DataFrame(wick_data)

    @staticmethod
    def analyze_overextension(df: pd.DataFrame, trades: list) -> pd.DataFrame:
        """
        阶段2.2：Overextension Analysis
        breakout时距离EMA200多远？
        是否存在"离均线太远的情绪高潮突破"？
        """
        extend_data = []

        for trade in trades:
            signal_bar = trade['signal_bar']
            entry_price = trade['entry_price']
            entry_bar = trade['entry_bar']

            ema = df.iloc[signal_bar]['ema']
            atr = trade['atr_value']

            if atr > 0:
                distance_atr = (entry_price - ema) / atr if trade['type'] == 'LONG' else (ema - entry_price) / atr
            else:
                distance_atr = 0

            # Categorize
            if distance_atr < 0.5:
                distance_regime = '0-0.5ATR'
            elif distance_atr < 1.0:
                distance_regime = '0.5-1ATR'
            elif distance_atr < 2.0:
                distance_regime = '1-2ATR'
            else:
                distance_regime = '>2ATR'

            # 5-bar outcome
            outcome_bar = min(entry_bar + 5, len(df) - 1)
            exit_price = df.iloc[outcome_bar]['close']

            if trade['type'] == 'LONG':
                pnl = exit_price - entry_price
            else:
                pnl = entry_price - exit_price

            extend_data.append({
                'type': trade['type'],
                'distance_atr': distance_atr,
                'distance_regime': distance_regime,
                'pnl': pnl,
                'profitable': pnl > 0,
            })

        return pd.DataFrame(extend_data)

    @staticmethod
    def analyze_atr_regime(df: pd.DataFrame, trades: list) -> pd.DataFrame:
        """
        阶段2.3：ATR Regime Analysis
        edge来自正常波动扩张，还是extreme volatility？
        """
        regime_data = []

        for trade in trades:
            signal_bar = trade['signal_bar']
            atr = trade['atr_value']
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']

            # ATR percentile
            atr_series = []
            for i in range(max(0, signal_bar - 252), signal_bar):
                if i < len(df):
                    # Rough ATR calculation for lookback
                    atr_series.append(df.iloc[i]['atr'])

            if atr_series:
                atr_pct = len([x for x in atr_series if x < atr]) / len(atr_series)
            else:
                atr_pct = 0.5

            if atr_pct < 0.25:
                regime = 'low_vol'
            elif atr_pct < 0.50:
                regime = 'normal_vol_low'
            elif atr_pct < 0.75:
                regime = 'normal_vol_high'
            else:
                regime = 'extreme_vol'

            # 5-bar outcome
            outcome_bar = min(entry_bar + 5, len(df) - 1)
            exit_price = df.iloc[outcome_bar]['close']

            if trade['type'] == 'LONG':
                pnl = exit_price - entry_price
            else:
                pnl = entry_price - exit_price

            regime_data.append({
                'type': trade['type'],
                'atr_value': atr,
                'atr_regime': regime,
                'atr_percentile': atr_pct,
                'pnl': pnl,
                'profitable': pnl > 0,
            })

        return pd.DataFrame(regime_data)

    @staticmethod
    def analyze_sequential_breakouts(df: pd.DataFrame, trades: list) -> pd.DataFrame:
        """
        阶段2.4：Sequential Breakout Analysis
        后期breakout是否容易exhaustion？
        """
        # 需要跟踪连续的breakouts
        trades_sorted = sorted(trades, key=lambda x: x['signal_bar'])

        # 寻找时间上的连续breakouts（例如within 20 bars）
        sequential_data = []

        for i, trade in enumerate(trades_sorted):
            # 统计这根bar前N根中有多少次breakouts
            signal_bar = trade['signal_bar']
            lookback = 20

            prev_count = 0
            for j in range(max(0, i - 5), i):
                if trades_sorted[j]['signal_bar'] > signal_bar - lookback:
                    prev_count += 1

            breakout_order = prev_count + 1

            # 5-bar outcome
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']
            outcome_bar = min(entry_bar + 5, len(df) - 1)
            exit_price = df.iloc[outcome_bar]['close']

            if trade['type'] == 'LONG':
                pnl = exit_price - entry_price
            else:
                pnl = entry_price - exit_price

            sequential_data.append({
                'type': trade['type'],
                'breakout_order': min(breakout_order, 4),  # Group 4+
                'pnl': pnl,
                'profitable': pnl > 0,
            })

        return pd.DataFrame(sequential_data)

    @staticmethod
    def analyze_session(df: pd.DataFrame, trades: list) -> pd.DataFrame:
        """
        阶段2.5：Session Analysis
        哪个session才是真正alpha来源？
        """
        session_data = []

        for trade in trades:
            entry_time = trade['entry_time']
            hour = pd.to_datetime(entry_time).hour

            # Rough session classification (UTC)
            if 0 <= hour < 8:
                session = 'Asian'
            elif 8 <= hour < 12:
                session = 'London-early'
            elif 12 <= hour < 16:
                session = 'London-NY-overlap'
            elif 16 <= hour < 21:
                session = 'NY'
            else:
                session = 'NY-Asian'

            # 5-bar outcome
            entry_bar = trade['entry_bar']
            entry_price = trade['entry_price']
            outcome_bar = min(entry_bar + 5, len(df) - 1)
            exit_price = df.iloc[outcome_bar]['close']

            if trade['type'] == 'LONG':
                pnl = exit_price - entry_price
            else:
                pnl = entry_price - exit_price

            session_data.append({
                'type': trade['type'],
                'session': session,
                'hour': hour,
                'pnl': pnl,
                'profitable': pnl > 0,
            })

        return pd.DataFrame(session_data)


def main():
    print("=" * 80)
    print("PHASE 2: FAILURE PATTERN ANALYSIS")
    print("=" * 80)
    print()

    # Load all existing trades
    trades_files = list(OUTPUT_DIR.glob("*_trades.csv"))

    for trades_file in trades_files:
        if 'phase' in trades_file.name:
            continue

        symbol_timeframe = trades_file.stem.replace('_trades', '')
        print(f"\n{symbol_timeframe}:")

        # Reconstruct data path
        parts = symbol_timeframe.split('_')
        symbol = parts[0]
        timeframe = parts[1]

        # Find data file
        data_path = None
        for candidate in [
            DATA_DIR / f"{symbol}_{timeframe}.csv",
            DATA_DIR / f"{symbol}_5m_95k.csv",
            DATA_DIR / f"{symbol}_M30.csv",
            DATA_DIR / f"{symbol}_M15.csv",
        ]:
            if candidate.exists():
                data_path = candidate
                break

        if data_path is None:
            print(f"  ⚠ Data file not found")
            continue

        # Load data and trades
        df = pd.read_csv(data_path)
        try:
            df['time'] = pd.to_datetime(df['time'], unit='s')
        except:
            df['time'] = pd.to_datetime(df['time'])
        df = df.reset_index(drop=True)

        # Calculate EMA for analysis
        df['ema'] = df['close'].ewm(span=200, adjust=False).mean()
        df['atr'] = _calculate_atr(df, 14)

        trades_df = pd.read_csv(trades_file)
        trades = trades_df.to_dict('records')

        if len(trades) == 0:
            print(f"  ⚠ No trades")
            continue

        print(f"  Analyzing {len(trades)} trades")

        analyzer = FailurePatternAnalyzer()

        # 2.1: Wick Analysis
        wick_df = analyzer.analyze_wick_patterns(df, trades)
        wick_df.to_csv(OUTPUT_DIR / f"{symbol_timeframe}_wick_analysis.csv", index=False)

        print(f"\n  2.1 Wick Analysis:")
        for trade_type in ['LONG', 'SHORT']:
            subset = wick_df[wick_df['type'] == trade_type]
            if len(subset) > 0:
                profitable = subset['profitable'].mean()
                avg_upper_wick = subset['upper_wick_pct'].mean()
                print(f"    {trade_type}: WR={profitable:.1%}, Avg Upper Wick={avg_upper_wick:.1%}")

        # 2.2: Overextension
        extend_df = analyzer.analyze_overextension(df, trades)
        extend_df.to_csv(OUTPUT_DIR / f"{symbol_timeframe}_overextension.csv", index=False)

        print(f"\n  2.2 Overextension (Distance from EMA200):")
        regimes = extend_df['distance_regime'].unique()
        for regime in ['0-0.5ATR', '0.5-1ATR', '1-2ATR', '>2ATR']:
            subset = extend_df[extend_df['distance_regime'] == regime]
            if len(subset) > 0:
                wr = subset['profitable'].mean()
                avg_pnl = subset['pnl'].mean()
                print(f"    {regime}: WR={wr:.1%}, Avg PNL={avg_pnl:.4f} ({len(subset)})")

        # 2.3: ATR Regime
        regime_df = analyzer.analyze_atr_regime(df, trades)
        regime_df.to_csv(OUTPUT_DIR / f"{symbol_timeframe}_atr_regime.csv", index=False)

        print(f"\n  2.3 ATR Regime Analysis:")
        regimes = ['low_vol', 'normal_vol_low', 'normal_vol_high', 'extreme_vol']
        for regime in regimes:
            subset = regime_df[regime_df['atr_regime'] == regime]
            if len(subset) > 0:
                wr = subset['profitable'].mean()
                print(f"    {regime}: WR={wr:.1%} ({len(subset)})")

        # 2.4: Sequential
        seq_df = analyzer.analyze_sequential_breakouts(df, trades)
        seq_df.to_csv(OUTPUT_DIR / f"{symbol_timeframe}_sequential.csv", index=False)

        print(f"\n  2.4 Sequential Breakout Order:")
        for order in [1, 2, 3, 4]:
            subset = seq_df[seq_df['breakout_order'] == order]
            if len(subset) > 0:
                wr = subset['profitable'].mean()
                print(f"    Order {order}: WR={wr:.1%} ({len(subset)})")

        # 2.5: Session
        session_df = analyzer.analyze_session(df, trades)
        session_df.to_csv(OUTPUT_DIR / f"{symbol_timeframe}_session.csv", index=False)

        print(f"\n  2.5 Session Analysis:")
        sessions = session_df['session'].unique()
        for session in sorted(sessions):
            subset = session_df[session_df['session'] == session]
            if len(subset) > 0:
                wr = subset['profitable'].mean()
                print(f"    {session}: WR={wr:.1%} ({len(subset)})")

    print(f"\n{'='*80}")
    print(f"✓ Phase 2 complete")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
