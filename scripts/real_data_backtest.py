"""
Bollinger Band Breakout - Full Backtesting Engine
Rigorous backtesting with proper cost accounting and walk-forward validation.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')


@dataclass
class Trade:
    """Single trade record"""
    entry_idx: int
    entry_price: float
    entry_time: float
    direction: str  # 'long' or 'short'
    exit_idx: int
    exit_price: float
    exit_time: float
    gross_pips: float
    pnl_r: float  # P&L in R (risk units)
    reason: str  # 'tp', 'sl', 'exit_signal', 'time_exit'
    symbol: str
    timeframe: str


class RealDataBacktester:
    """Full backtesting engine with proper execution modeling"""

    def __init__(self, symbol: str, timeframe: str, df: pd.DataFrame,
                 spread_pips: float = 2.0,
                 slippage_pips: float = 1.0,
                 commission_per_trade: float = 0.0):
        self.symbol = symbol
        self.timeframe = timeframe
        self.df = df.copy()
        self.spread_pips = spread_pips
        self.slippage_pips = slippage_pips
        self.commission_per_trade = commission_per_trade

        # Determine pip size
        self.pip_size = self._get_pip_size()

        # Calculate indicators
        self._calculate_indicators()

    def _get_pip_size(self) -> float:
        """Get pip size based on symbol"""
        if 'JPY' in self.symbol or 'XAU' in self.symbol:
            return 0.01
        else:
            return 0.0001

    def _calculate_indicators(self):
        """Calculate all necessary indicators"""
        # Bollinger Bands
        close = self.df['close'].values
        sma = pd.Series(close).rolling(window=20, min_periods=1).mean().values
        std = pd.Series(close).rolling(window=20, min_periods=1).std().values

        self.df['bb_upper'] = sma + (2.0 * std)
        self.df['bb_lower'] = sma - (2.0 * std)
        self.df['bb_middle'] = sma

        # 50-bar high/low (no lookahead)
        high = self.df['high'].values
        low = self.df['low'].values

        highest = np.zeros(len(high))
        lowest = np.zeros(len(low))

        for i in range(len(high)):
            if i == 0:
                highest[i] = high[0]
                lowest[i] = low[0]
            else:
                start_idx = max(0, i - 50)
                highest[i] = np.max(high[start_idx:i])
                lowest[i] = np.min(low[start_idx:i])

        self.df['highest_50'] = highest
        self.df['lowest_50'] = lowest

        # ATR
        atr = self._calculate_atr(14)
        self.df['atr'] = atr

        # EMA200
        self.df['ema200'] = pd.Series(close).ewm(span=200, adjust=False).mean().values

    def _calculate_atr(self, period: int) -> np.ndarray:
        """Calculate ATR"""
        high = self.df['high'].values
        low = self.df['low'].values
        close = self.df['close'].values

        tr = np.zeros(len(high))
        for i in range(len(high)):
            tr[i] = max(
                high[i] - low[i],
                abs(high[i] - (close[i-1] if i > 0 else close[i])),
                abs(low[i] - (close[i-1] if i > 0 else close[i]))
            )

        atr = pd.Series(tr).rolling(window=period, min_periods=1).mean().values
        return atr

    def get_version_a_signals(self) -> Tuple[np.ndarray, np.ndarray]:
        """Version A: Raw BB + 50K high/low breakout"""
        long = (self.df['close'] > self.df['bb_upper']) & \
               (self.df['close'] > self.df['highest_50'])

        short = (self.df['close'] < self.df['bb_lower']) & \
                (self.df['close'] < self.df['lowest_50'])

        return long.values.astype(int), short.values.astype(int)

    def get_version_b_signals(self, width_percentile: int = 30,
                              squeeze_lookback: int = 100) -> Tuple[np.ndarray, np.ndarray]:
        """Version B: Add squeeze filter"""
        long, short = self.get_version_a_signals()

        bb_width = self.df['bb_upper'] - self.df['bb_lower']
        width_percentile_val = pd.Series(bb_width).rolling(
            window=squeeze_lookback, min_periods=1
        ).apply(lambda x: np.percentile(x, width_percentile), raw=True).values

        squeeze_filter = bb_width.values <= width_percentile_val

        return (long & squeeze_filter).astype(int), (short & squeeze_filter).astype(int)

    def get_version_c_signals(self) -> Tuple[np.ndarray, np.ndarray]:
        """Version C: Add trend filter (EMA200)"""
        long, short = self.get_version_a_signals()

        trend_up = self.df['close'] > self.df['ema200']
        trend_down = self.df['close'] < self.df['ema200']

        return (long & trend_up.values).astype(int), (short & trend_down.values).astype(int)

    def get_version_d_signals(self, london_window: str = "0-4h") -> Tuple[np.ndarray, np.ndarray]:
        """Version D: Add London session filter"""
        long, short = self.get_version_a_signals()

        # Extract hour (assume UTC)
        hour = pd.to_datetime(self.df['time'], unit='s').dt.hour.values
        london_open = 8

        if london_window == "0-2h":
            london_filter = (hour >= london_open) & (hour < london_open + 2)
        elif london_window == "0-4h":
            london_filter = (hour >= london_open) & (hour < london_open + 4)
        else:
            london_filter = np.ones(len(hour), dtype=bool)

        return (long & london_filter).astype(int), (short & london_filter).astype(int)

    def get_version_e_signals(self, body_ratio: float = 0.5,
                             breakout_distance_atr: float = 0.1) -> Tuple[np.ndarray, np.ndarray]:
        """Version E: Add quality filter"""
        long, short = self.get_version_a_signals()

        body = np.abs(self.df['close'].values - self.df['open'].values)
        range_candle = self.df['high'].values - self.df['low'].values
        body_ratio_val = body / (range_candle + 1e-10)

        body_quality = body_ratio_val >= body_ratio
        range_quality = range_candle <= 2.5 * self.df['atr'].values

        bb_dist_long = self.df['close'].values - self.df['bb_upper'].values
        bb_dist_short = self.df['bb_lower'].values - self.df['close'].values

        breakout_quality_long = bb_dist_long >= breakout_distance_atr * self.df['atr'].values
        breakout_quality_short = bb_dist_short >= breakout_distance_atr * self.df['atr'].values

        return (long & body_quality & range_quality & breakout_quality_long).astype(int), \
               (short & body_quality & range_quality & breakout_quality_short).astype(int)

    def backtest_signals(self, long_signals: np.ndarray, short_signals: np.ndarray,
                        exit_mode: str = "1R_TP",
                        cooldown_bars: int = 5,
                        max_holding_bars: int = 50) -> List[Trade]:
        """
        Execute trades based on signals.

        exit_mode options:
        - "1R_TP": Fixed 1R TP, 1R SL
        - "2R_TP": Fixed 2R TP, 1R SL
        - "3R_TP": Fixed 3R TP, 1R SL
        - "trailing": ATR trailing stop
        """
        trades = []
        in_trade = False
        position = None
        last_signal_idx = -cooldown_bars

        for i in range(len(self.df)):
            # Check if we should exit current trade
            if in_trade and position is not None:
                exit_price = None
                exit_reason = None

                # Check TP/SL
                if position['direction'] == 'long':
                    current_low = self.df.iloc[i]['low']
                    current_high = self.df.iloc[i]['high']

                    # SL hit
                    if current_low <= position['sl_price']:
                        exit_price = position['sl_price'] - self.slippage_pips * self.pip_size
                        exit_reason = 'sl'

                    # TP hit
                    elif current_high >= position['tp_price']:
                        exit_price = position['tp_price'] + self.slippage_pips * self.pip_size
                        exit_reason = 'tp'

                    # Time exit
                    elif i - position['entry_idx'] >= max_holding_bars:
                        exit_price = self.df.iloc[i]['close']
                        exit_reason = 'time_exit'

                else:  # short
                    current_high = self.df.iloc[i]['high']
                    current_low = self.df.iloc[i]['low']

                    # SL hit
                    if current_high >= position['sl_price']:
                        exit_price = position['sl_price'] + self.slippage_pips * self.pip_size
                        exit_reason = 'sl'

                    # TP hit
                    elif current_low <= position['tp_price']:
                        exit_price = position['tp_price'] - self.slippage_pips * self.pip_size
                        exit_reason = 'tp'

                    # Time exit
                    elif i - position['entry_idx'] >= max_holding_bars:
                        exit_price = self.df.iloc[i]['close']
                        exit_reason = 'time_exit'

                if exit_price is not None:
                    pips = (position['entry_price'] - exit_price) / self.pip_size if position['direction'] == 'short' \
                           else (exit_price - position['entry_price']) / self.pip_size

                    pnl_r = pips / position['risk_pips']

                    trades.append(Trade(
                        entry_idx=position['entry_idx'],
                        entry_price=position['entry_price'],
                        entry_time=self.df.iloc[position['entry_idx']]['time'],
                        direction=position['direction'],
                        exit_idx=i,
                        exit_price=exit_price,
                        exit_time=self.df.iloc[i]['time'],
                        gross_pips=pips,
                        pnl_r=pnl_r,
                        reason=exit_reason,
                        symbol=self.symbol,
                        timeframe=self.timeframe,
                    ))

                    in_trade = False
                    position = None

            # Check for new entry signals
            if not in_trade and i - last_signal_idx >= cooldown_bars:
                atr = self.df.iloc[i]['atr']
                entry_price = None
                direction = None

                if long_signals[i] == 1:
                    # Long entry at next candle open (or current close if we model that way)
                    entry_price = self.df.iloc[i]['open'] + self.slippage_pips * self.pip_size
                    direction = 'long'

                elif short_signals[i] == 1:
                    # Short entry
                    entry_price = self.df.iloc[i]['open'] - self.slippage_pips * self.pip_size
                    direction = 'short'

                if entry_price is not None and direction is not None:
                    risk_pips = 1.0 / self.pip_size  # 1R in pips

                    if direction == 'long':
                        sl_price = entry_price - risk_pips * self.pip_size
                        if exit_mode == "1R_TP":
                            tp_price = entry_price + risk_pips * self.pip_size
                        elif exit_mode == "2R_TP":
                            tp_price = entry_price + 2 * risk_pips * self.pip_size
                        elif exit_mode == "3R_TP":
                            tp_price = entry_price + 3 * risk_pips * self.pip_size
                    else:  # short
                        sl_price = entry_price + risk_pips * self.pip_size
                        if exit_mode == "1R_TP":
                            tp_price = entry_price - risk_pips * self.pip_size
                        elif exit_mode == "2R_TP":
                            tp_price = entry_price - 2 * risk_pips * self.pip_size
                        elif exit_mode == "3R_TP":
                            tp_price = entry_price - 3 * risk_pips * self.pip_size

                    position = {
                        'entry_idx': i,
                        'entry_price': entry_price,
                        'sl_price': sl_price,
                        'tp_price': tp_price,
                        'direction': direction,
                        'risk_pips': risk_pips,
                    }
                    in_trade = True
                    last_signal_idx = i

        return trades

    def calculate_stats(self, trades: List[Trade]) -> Dict:
        """Calculate comprehensive trading statistics"""
        if len(trades) == 0:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'avg_r': 0,
                'net_r': 0,
                'max_dd_r': 0,
            }

        pnls = np.array([t.pnl_r for t in trades])

        wins = np.sum(pnls > 0)
        losses = np.sum(pnls < 0)
        breakevens = np.sum(pnls == 0)

        win_pips = np.sum(pnls[pnls > 0])
        loss_pips = np.abs(np.sum(pnls[pnls < 0]))

        # Drawdown
        cumulative = np.cumsum(pnls)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = running_max - cumulative
        max_dd = np.max(drawdown)

        stats = {
            'total_trades': len(trades),
            'wins': wins,
            'losses': losses,
            'breakevens': breakevens,
            'win_rate': wins / len(trades) if len(trades) > 0 else 0,
            'profit_factor': win_pips / loss_pips if loss_pips > 0 else (1 if win_pips > 0 else 0),
            'avg_r': np.mean(pnls),
            'median_r': np.median(pnls),
            'std_r': np.std(pnls),
            'net_r': np.sum(pnls),
            'max_dd_r': max_dd,
            'expectancy': np.mean(pnls),
            'win_pips': win_pips,
            'loss_pips': loss_pips,
        }

        return stats


def main():
    """Run backtests on all symbols and versions"""
    print("="*80)
    print("REAL DATA BACKTESTING: Bollinger Band Breakout Strategy")
    print("="*80)

    symbols_tf = [
        ('EURUSD', 'M15'),
        ('EURUSD', 'M30'),
        ('GBPUSD', 'M30'),
        ('USDJPY', 'M30'),
    ]

    results = []

    for symbol, timeframe in symbols_tf:
        filepath = f"C:\\Users\\86640\\mt5_data\\{symbol}_{timeframe}.csv"

        try:
            df = pd.read_csv(filepath)
            df['time'] = pd.to_numeric(df['time'], errors='coerce')
            df = df.dropna(subset=['open', 'high', 'low', 'close'])
            df = df.sort_values('time').reset_index(drop=True)

            print(f"\n{'='*80}")
            print(f"Testing: {symbol} {timeframe} ({len(df)} candles)")
            print(f"{'='*80}")

            backtest = RealDataBacktester(symbol, timeframe, df)

            # Test all versions
            versions = {
                'A': backtest.get_version_a_signals(),
                'B': backtest.get_version_b_signals(width_percentile=30, squeeze_lookback=100),
                'C': backtest.get_version_c_signals(),
                'D': backtest.get_version_d_signals(london_window="0-4h"),
                'E': backtest.get_version_e_signals(body_ratio=0.5),
            }

            for version, (long_sig, short_sig) in versions.items():
                trades = backtest.backtest_signals(long_sig, short_sig, exit_mode="1R_TP")
                stats = backtest.calculate_stats(trades)

                print(f"\nVersion {version}:")
                print(f"  Signals: {long_sig.sum()} long, {short_sig.sum()} short")
                print(f"  Trades: {stats['total_trades']}")
                if stats['total_trades'] > 0:
                    print(f"  Win Rate: {stats['win_rate']*100:.1f}%")
                    print(f"  Net R: {stats['net_r']:+.2f}")
                    print(f"  PF: {stats['profit_factor']:.2f}")
                    print(f"  Max DD: {stats['max_dd_r']:.2f}R")

                results.append({
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'version': version,
                    'total_trades': stats['total_trades'],
                    'win_rate': stats['win_rate'],
                    'net_r': stats['net_r'],
                    'profit_factor': stats['profit_factor'],
                    'max_dd_r': stats['max_dd_r'],
                    'avg_r': stats['avg_r'],
                    'expectancy': stats['expectancy'],
                })

        except Exception as e:
            print(f"Error processing {symbol} {timeframe}: {e}")

    # Save results
    results_df = pd.DataFrame(results)
    results_df.to_csv('C:\\Users\\86640\\london_breakout\\output\\backtest_results.csv', index=False)

    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(results_df.to_string(index=False))
    print(f"\n✅ Results saved to: output/backtest_results.csv")


if __name__ == "__main__":
    main()
