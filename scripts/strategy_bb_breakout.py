"""
Bollinger Band Breakout + 50-bar High/Low Breakout Strategy Research
Rigorous hypothesis testing: does combined BB + structural breakout filter fake breaks?
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import warnings

warnings.filterwarnings('ignore')


@dataclass
class BBConfig:
    """Bollinger Band parameters"""
    period: int = 20
    std_dev: float = 2.0


@dataclass
class BreakoutConfig:
    """Breakout signal parameters"""
    lookback: int = 50  # bars for high/low breakout
    bb_config: BBConfig = field(default_factory=BBConfig)


@dataclass
class SqueezeFilter:
    """Squeeze filter for Version B"""
    enabled: bool = False
    bb_lookback: int = 50  # look back N bars for BB width percentile
    width_percentile: int = 20  # 20%, 30%, 40%
    lookback_period: int = 50  # percentile over M bars


@dataclass
class TrendFilter:
    """Trend filter for Version C"""
    enabled: bool = False
    ema_period: int = 200
    use_higher_tf: bool = False  # Use H1/H4 for trend confirmation


@dataclass
class LondonSessionFilter:
    """London session filter for Version D"""
    enabled: bool = False
    session_window: str = "0-2h"  # "0-2h", "0-4h", "london_ny_overlap"
    timezone: str = "UTC+2"  # Broker timezone


@dataclass
class BreakoutQualityFilter:
    """Breakout quality filter for Version E"""
    enabled: bool = False
    body_range_ratio: float = 0.5  # body/range >= 0.5
    breakout_distance_atr: float = 0.1  # distance >= 0.1 ATR
    max_candle_range_atr: float = 2.5  # exclude > 2.5 ATR candles


@dataclass
class ExitConfig:
    """Exit configuration"""
    mode: str = "fixed_r"  # "fixed_r", "runner_70_30", "trailing_ma", "time_exit", "reverse_signal"
    sl_r: float = 1.0
    tp_r: float = 1.0
    runner_tp_r: float = 2.0
    runner_ma_length: int = 60
    trail_atr_multiplier: float = 2.0
    time_exit_bars: int = 20
    cooldown_bars: int = 5  # prevent rapid re-entry


@dataclass
class CostConfig:
    """Execution costs"""
    spread_pips: float = 2.0
    slippage_pips: float = 1.0
    commission_pips: float = 0.0


@dataclass
class Trade:
    """Trade record"""
    trade_id: int
    entry_date: str
    entry_time: int
    entry_price: float
    entry_bar_index: int
    side: str  # "long" or "short"

    sl_price: float
    tp_price: float
    risk_pips: float

    exit_time: Optional[int] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl: float = 0.0
    r_multiple: float = 0.0

    # Signal context
    bb_upper: float = 0.0
    bb_lower: float = 0.0
    bb_middle: float = 0.0
    breakout_high_50: float = 0.0
    breakout_low_50: float = 0.0
    atr: float = 0.0

    # Quality metrics
    mae_pips: float = 0.0
    mfe_pips: float = 0.0
    session: str = ""  # "london", "london_ny", "other"

    # Version filter info
    version: str = "A"
    squeeze_active: bool = False
    trend_filter_passed: bool = True


class BBBreakoutStrategy:
    """Bollinger Band Breakout + 50K High/Low strategy"""

    def __init__(
        self,
        data: pd.DataFrame,
        symbol: str,
        breakout_config: BreakoutConfig,
        exit_config: ExitConfig,
        cost_config: CostConfig,
        squeeze_filter: SqueezeFilter = None,
        trend_filter: TrendFilter = None,
        london_filter: LondonSessionFilter = None,
        quality_filter: BreakoutQualityFilter = None,
        version: str = "A"
    ):
        self.data = data.reset_index(drop=True).copy()
        self.symbol = symbol
        self.breakout_config = breakout_config
        self.exit_config = exit_config
        self.cost_config = cost_config
        self.squeeze_filter = squeeze_filter or SqueezeFilter(enabled=False)
        self.trend_filter = trend_filter or TrendFilter(enabled=False)
        self.london_filter = london_filter or LondonSessionFilter(enabled=False)
        self.quality_filter = quality_filter or BreakoutQualityFilter(enabled=False)
        self.version = version

        # Data validation
        self._validate_data()

        # Prepare indicators
        self._calculate_indicators()

    def _validate_data(self):
        """Validate OHLC data"""
        required = ['open', 'high', 'low', 'close', 'time']
        for col in required:
            if col not in self.data.columns:
                # Try common variations
                if col == 'open' and 'Open' in self.data.columns:
                    self.data.rename(columns={'Open': 'open'}, inplace=True)
                elif col == 'high' and 'High' in self.data.columns:
                    self.data.rename(columns={'High': 'high'}, inplace=True)
                elif col == 'low' and 'Low' in self.data.columns:
                    self.data.rename(columns={'Low': 'low'}, inplace=True)
                elif col == 'close' and 'Close' in self.data.columns:
                    self.data.rename(columns={'Close': 'close'}, inplace=True)
                elif col == 'time' and 'Time' in self.data.columns:
                    self.data.rename(columns={'Time': 'time'}, inplace=True)

    def _calculate_indicators(self):
        """Calculate all technical indicators"""
        n = len(self.data)

        # ATR (14)
        self.data['atr'] = self._calculate_atr(14)

        # Bollinger Bands
        bb_period = self.breakout_config.bb_config.period
        bb_std = self.breakout_config.bb_config.std_dev
        self.data['bb_middle'] = self.data['close'].rolling(bb_period).mean()
        bb_std_series = self.data['close'].rolling(bb_period).std()
        self.data['bb_upper'] = self.data['bb_middle'] + (bb_std_series * bb_std)
        self.data['bb_lower'] = self.data['bb_middle'] - (bb_std_series * bb_std)
        self.data['bb_width'] = self.data['bb_upper'] - self.data['bb_lower']

        # 50K High/Low (exclude current bar) - CRITICAL: no lookahead
        lookback = self.breakout_config.lookback
        self.data['highest_50'] = np.nan
        self.data['lowest_50'] = np.nan

        for i in range(lookback, n):
            # Only look at bars from i-lookback to i-1 (NOT including current bar i)
            self.data.loc[i, 'highest_50'] = self.data.loc[i-lookback:i-1, 'high'].max()
            self.data.loc[i, 'lowest_50'] = self.data.loc[i-lookback:i-1, 'low'].min()

        # EMA200 for trend filter
        self.data['ema_200'] = self.data['close'].ewm(span=200, adjust=False).mean()
        self.data['ema_20'] = self.data['close'].ewm(span=20, adjust=False).mean()
        self.data['ema_60'] = self.data['close'].ewm(span=60, adjust=False).mean()

        # BB width percentile (for squeeze filter)
        def check_bb_squeeze(x):
            if len(x) < self.squeeze_filter.lookback_period:
                return np.nan
            return 1.0 if x[-1] <= np.percentile(x, self.squeeze_filter.width_percentile) else 0.0

        self.data['bb_width_percentile'] = self.data['bb_width'].rolling(
            self.squeeze_filter.lookback_period
        ).apply(check_bb_squeeze, raw=True)

    def _calculate_atr(self, period: int = 14) -> pd.Series:
        """Calculate ATR"""
        tr = pd.DataFrame({
            'tr1': self.data['high'] - self.data['low'],
            'tr2': abs(self.data['high'] - self.data['close'].shift(1)),
            'tr3': abs(self.data['low'] - self.data['close'].shift(1))
        })
        tr = tr.max(axis=1)
        return tr.rolling(period).mean()

    def _get_london_session(self, time_val: int) -> str:
        """Determine London session window"""
        hour = (time_val // 100) % 24
        # Assuming UTC+2 timezone, London open = 07:00
        if 7 <= hour < 9:
            return "london_early"
        elif 7 <= hour < 11:
            return "london_early_extended"
        elif 13 <= hour < 17:
            return "london_ny_overlap"
        else:
            return "other"

    def _check_london_filter(self, time_val: int) -> bool:
        """Check if time passes London session filter"""
        if not self.london_filter.enabled:
            return True

        session = self._get_london_session(time_val)

        if self.london_filter.session_window == "0-2h":
            return session == "london_early"
        elif self.london_filter.session_window == "0-4h":
            return session in ["london_early", "london_early_extended"]
        elif self.london_filter.session_window == "london_ny_overlap":
            return session == "london_ny_overlap"
        else:
            return True

    def _generate_signals(self) -> Tuple[List[int], List[str]]:
        """Generate entry signals (all filters included here)"""
        signal_bars = []
        signal_sides = []

        n = len(self.data)
        last_signal_bar = -self.exit_config.cooldown_bars

        for i in range(self.breakout_config.lookback, n):
            if i <= last_signal_bar + self.exit_config.cooldown_bars:
                continue

            row = self.data.iloc[i]
            prev_row = self.data.iloc[i-1]

            # Version A: Raw signal
            long_signal = (
                row['close'] > row['bb_upper'] and
                row['close'] > row['highest_50']
            )
            short_signal = (
                row['close'] < row['bb_lower'] and
                row['close'] < row['lowest_50']
            )

            if not (long_signal or short_signal):
                continue

            # Version B: Squeeze filter
            if self.squeeze_filter.enabled:
                if pd.isna(row['bb_width_percentile']) or row['bb_width_percentile'] == 0:
                    continue

            # Version C: Trend filter
            if self.trend_filter.enabled:
                if long_signal and row['close'] <= row['ema_200']:
                    continue
                if short_signal and row['close'] >= row['ema_200']:
                    continue

            # Version D: London session filter
            if self.london_filter.enabled:
                if not self._check_london_filter(int(row['time'])):
                    continue

            # Version E: Breakout quality filter
            if self.quality_filter.enabled:
                candle_range = row['high'] - row['low']
                if candle_range > self.quality_filter.max_candle_range_atr * row['atr']:
                    continue

                if long_signal:
                    body = row['close'] - row['open']
                    if body / candle_range < self.quality_filter.body_range_ratio:
                        continue
                    breakout_dist = row['close'] - row['bb_upper']
                    if breakout_dist < self.quality_filter.breakout_distance_atr * row['atr']:
                        continue

                elif short_signal:
                    body = row['open'] - row['close']
                    if body / candle_range < self.quality_filter.body_range_ratio:
                        continue
                    breakout_dist = row['bb_lower'] - row['close']
                    if breakout_dist < self.quality_filter.breakout_distance_atr * row['atr']:
                        continue

            # Signal confirmed
            if long_signal:
                signal_bars.append(i)
                signal_sides.append("long")
                last_signal_bar = i
            elif short_signal:
                signal_bars.append(i)
                signal_sides.append("short")
                last_signal_bar = i

        return signal_bars, signal_sides

    def _execute_trade(
        self,
        signal_bar: int,
        side: str,
        entry_bar_index: int
    ) -> Optional[Trade]:
        """Execute a trade from signal bar"""

        if entry_bar_index >= len(self.data):
            return None

        entry_row = self.data.iloc[entry_bar_index]

        # Entry price: next open, or signal close if using close execution
        entry_price = entry_row['open'] + self.cost_config.slippage_pips * 0.0001
        if side == "short":
            entry_price = entry_row['open'] - self.cost_config.slippage_pips * 0.0001

        signal_row = self.data.iloc[signal_bar]
        atr = entry_row['atr']

        if side == "long":
            sl_price = entry_price - self.exit_config.sl_r * atr
            tp_price = entry_price + self.exit_config.tp_r * atr
        else:  # short
            sl_price = entry_price + self.exit_config.sl_r * atr
            tp_price = entry_price - self.exit_config.tp_r * atr

        risk_pips = abs(entry_price - sl_price) / 0.0001

        trade = Trade(
            trade_id=0,
            entry_date=entry_row.get('date', str(entry_bar_index)),
            entry_time=int(entry_row.get('time', entry_bar_index)),
            entry_price=entry_price,
            entry_bar_index=entry_bar_index,
            side=side,
            sl_price=sl_price,
            tp_price=tp_price,
            risk_pips=risk_pips,
            bb_upper=signal_row['bb_upper'],
            bb_lower=signal_row['bb_lower'],
            bb_middle=signal_row['bb_middle'],
            breakout_high_50=signal_row['highest_50'],
            breakout_low_50=signal_row['lowest_50'],
            atr=atr,
            session=self._get_london_session(int(entry_row.get('time', 0))),
            version=self.version
        )

        return trade

    def _close_trade(
        self,
        trade: Trade,
        exit_bar: int,
        exit_price: float,
        exit_reason: str
    ) -> Trade:
        """Close a trade"""
        exit_row = self.data.iloc[exit_bar]

        trade.exit_time = int(exit_row.get('time', exit_bar))
        trade.exit_price = exit_price
        trade.exit_reason = exit_reason

        if trade.side == "long":
            trade.pnl = (exit_price - trade.entry_price) / 0.0001  # in pips
        else:
            trade.pnl = (trade.entry_price - exit_price) / 0.0001

        trade.r_multiple = trade.pnl / trade.risk_pips if trade.risk_pips > 0 else 0

        # MAE/MFE
        if trade.side == "long":
            trade.mae_pips = (trade.entry_price - exit_row['low']) / 0.0001
            trade.mfe_pips = (exit_row['high'] - trade.entry_price) / 0.0001
        else:
            trade.mae_pips = (exit_row['high'] - trade.entry_price) / 0.0001
            trade.mfe_pips = (trade.entry_price - exit_row['low']) / 0.0001

        return trade

    def run_backtest(self) -> List[Trade]:
        """Run complete backtest"""
        signal_bars, signal_sides = self._generate_signals()

        trades = []
        trade_counter = 0
        open_trades = {}  # side -> trade

        for signal_idx, signal_bar in enumerate(signal_bars):
            side = signal_sides[signal_idx]

            # Entry on next bar
            entry_bar = signal_bar + 1
            if entry_bar >= len(self.data):
                break

            # Check if already in trade (same direction)
            if side in open_trades:
                continue

            # Create trade
            trade = self._execute_trade(signal_bar, side, entry_bar)
            if trade is None:
                continue

            trade_counter += 1
            trade.trade_id = trade_counter
            open_trades[side] = (trade, entry_bar)

        # Exit trades
        for exit_bar in range(1, len(self.data)):
            row = self.data.iloc[exit_bar]

            # Check open trades
            for side in list(open_trades.keys()):
                trade, entry_bar = open_trades[side]

                # Check exit conditions
                exit_price = None
                exit_reason = None

                if self.exit_config.mode == "fixed_r":
                    if side == "long":
                        if row['low'] <= trade.sl_price:
                            exit_price = trade.sl_price
                            exit_reason = "SL"
                        elif row['high'] >= trade.tp_price:
                            exit_price = trade.tp_price
                            exit_reason = "TP"
                    else:  # short
                        if row['high'] >= trade.sl_price:
                            exit_price = trade.sl_price
                            exit_reason = "SL"
                        elif row['low'] <= trade.tp_price:
                            exit_price = trade.tp_price
                            exit_reason = "TP"

                elif self.exit_config.mode == "reverse_signal":
                    # Exit on reverse signal
                    long_signal = (
                        row['close'] > row['bb_upper'] and
                        row['close'] > row['highest_50']
                    )
                    short_signal = (
                        row['close'] < row['bb_lower'] and
                        row['close'] < row['lowest_50']
                    )

                    if (side == "long" and short_signal) or (side == "short" and long_signal):
                        exit_price = row['close']
                        exit_reason = "REVERSE_SIGNAL"

                elif self.exit_config.mode == "time_exit":
                    bars_open = exit_bar - entry_bar
                    if bars_open >= self.exit_config.time_exit_bars:
                        exit_price = row['close']
                        exit_reason = "TIME_EXIT"

                # Process exit
                if exit_price is not None:
                    trade = self._close_trade(trade, exit_bar, exit_price, exit_reason)
                    trades.append(trade)
                    del open_trades[side]

        # Force close remaining trades at last bar
        last_bar = len(self.data) - 1
        for side, (trade, entry_bar) in open_trades.items():
            last_row = self.data.iloc[last_bar]
            trade = self._close_trade(trade, last_bar, last_row['close'], "END_OF_DATA")
            trades.append(trade)

        return trades
