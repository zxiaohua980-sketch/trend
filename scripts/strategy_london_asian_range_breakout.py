"""
London Open Asian Range Compression Breakout Strategy
Verifies statistical edge: Asian narrow range -> London breakout continuation
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import warnings

warnings.filterwarnings('ignore')


@dataclass
class SessionConfig:
    """Trading session configuration (all times in broker timezone UTC+2)"""
    asia_start: int = 0  # 00:00 UTC+2
    asia_end: int = 7    # 06:59 UTC+2 (last complete bar before 07:00)
    london_start: int = 7  # 07:00 UTC+2
    london_end: int = 10   # 10:00 UTC+2
    force_exit: int = 16  # 16:00 UTC+2
    timeframe_minutes: int = 15
    daily_max_trades: int = 1
    exclude_weekends: bool = True


@dataclass
class CompressionFilters:
    """Asian range compression filter parameters"""
    range_abs_filter_pips: Optional[float] = None  # e.g., 50 pips
    range_atr_ratio_filter: Optional[float] = None  # e.g., 0.5 (range <= 0.5*ATR)
    range_median_ratio_filter: Optional[float] = None  # e.g., 0.7 (range <= 0.7*median)
    bar_overlap_ratio_threshold: Optional[float] = None
    efficiency_ratio_threshold: Optional[float] = None


@dataclass
class BreakoutConfig:
    """Breakout entry configuration"""
    entry_mode: str = "close"  # "close" or "next_open"
    close_location_pct: Optional[float] = None  # e.g., 70 for top 30% of bar
    breakout_distance_multiplier: Optional[float] = None  # e.g., 2.0 (max 2*asian_range)
    confirm_bars: int = 0  # bars to confirm breakout before entry


@dataclass
class ExitConfig:
    """Exit configuration"""
    mode: str = "fixed_r"  # "fixed_r", "runner_70_30", "time_exit", "hybrid"
    sl_placement: str = "asia_opposite"  # "asia_opposite" or "breakout_bar_opposite"
    tp_r: float = 2.0  # Target in R multiples
    runner_tp_r: float = 2.0  # 70% takes profit at this R
    runner_ma_length: int = 20  # MA for 30% runner trailing stop
    trail_atr_multiplier: float = 2.0  # For MA trailing


@dataclass
class CostConfig:
    """Execution costs"""
    spread_pips: float = 2.0
    slippage_pips: float = 1.0
    commission_per_lot: float = 0.0  # in pips per lot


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

    # Context
    asian_high: float = 0.0
    asian_low: float = 0.0
    asian_range_pips: float = 0.0
    atr_value: float = 0.0
    range_atr_ratio: float = 0.0
    breakout_direction: str = ""  # "up" or "down"

    mae_pips: float = 0.0
    mfe_pips: float = 0.0


class LondonAsianRangeBreakout:
    """Core strategy class"""

    def __init__(
        self,
        ohlc_data: pd.DataFrame,
        symbol: str,
        session_config: SessionConfig = None,
        compression_filters: CompressionFilters = None,
        breakout_config: BreakoutConfig = None,
        exit_config: ExitConfig = None,
        cost_config: CostConfig = None,
    ):
        self.data = ohlc_data.copy()
        self.symbol = symbol
        self.session_config = session_config or SessionConfig()
        self.compression_filters = compression_filters or CompressionFilters()
        self.breakout_config = breakout_config or BreakoutConfig()
        self.exit_config = exit_config or ExitConfig()
        self.cost_config = cost_config or CostConfig()

        # Convert time from unix timestamp to datetime
        self.data['datetime'] = pd.to_datetime(self.data['time'], unit='s')
        self.data['hour'] = self.data['datetime'].dt.hour
        self.data['date'] = self.data['datetime'].dt.date
        self.data['weekday'] = self.data['datetime'].dt.weekday  # 0=Mon, 6=Sun

        # Calculate ATR (14-period)
        self.data['atr'] = self._calculate_atr(14)

        self.trades: List[Trade] = []
        self.trade_counter = 0

    def _calculate_atr(self, period: int) -> pd.Series:
        """Calculate Average True Range"""
        high = self.data['high']
        low = self.data['low']
        close = self.data['close'].shift(1)

        tr = pd.concat([
            high - low,
            (high - close).abs(),
            (low - close).abs()
        ], axis=1).max(axis=1)

        atr = tr.rolling(window=period).mean()
        return atr

    def _get_price_in_pips(self, price: float) -> float:
        """Convert price to pips (5 decimals = 1 pip for most pairs)"""
        return price * 10000

    def _price_diff_pips(self, price1: float, price2: float) -> float:
        """Calculate price difference in pips"""
        return abs(price1 - price2) * 10000

    def run_backtest(self) -> List[Trade]:
        """Run backtest"""

        # Group by date and process each trading day
        for date, day_data in self.data.groupby('date'):
            if self.session_config.exclude_weekends:
                weekday = day_data['weekday'].iloc[0]
                if weekday >= 5:  # Saturday or Sunday
                    continue

            # Get Asia session bars (00:00-06:59)
            asia_bars = day_data[
                (day_data['hour'] >= self.session_config.asia_start) &
                (day_data['hour'] < self.session_config.asia_end)
            ]

            if len(asia_bars) == 0:
                continue

            # Calculate Asian range
            asian_high = asia_bars['high'].max()
            asian_low = asia_bars['low'].min()
            asian_range_pips = self._price_diff_pips(asian_high, asian_low)

            # Get index of first Asia bar for median calculation
            bar_idx_first_asia = asia_bars.index[0] if len(asia_bars) > 0 else 0

            # Check compression filters
            if not self._check_compression_filters(asia_bars, asian_high, asian_low, asian_range_pips, bar_idx_first_asia):
                continue

            # Get London breakout window bars
            london_bars = day_data[
                (day_data['hour'] >= self.session_config.london_start) &
                (day_data['hour'] < self.session_config.london_end)
            ]

            if len(london_bars) == 0:
                continue

            # Detect breakouts in London window
            trades_before = len(self.trades)
            self._detect_and_execute_breakouts(
                london_bars, asia_bars, asian_high, asian_low, asian_range_pips, date
            )

            # Check max trades per day - skip this day if limit reached
            trades_today = len(self.trades) - trades_before
            if trades_today >= self.session_config.daily_max_trades:
                continue

        # Process exits (including MAE/MFE)
        self._process_exits()

        return self.trades

    def _check_compression_filters(
        self, asia_bars: pd.DataFrame, asian_high: float, asian_low: float, asian_range_pips: float,
        bar_idx_first_asia: int = 0
    ) -> bool:
        """Check if Asian range meets compression criteria"""

        # Filter 1: Absolute range limit
        if self.compression_filters.range_abs_filter_pips is not None:
            if asian_range_pips > self.compression_filters.range_abs_filter_pips:
                return False

        # Filter 2: Range/ATR ratio (range in price / ATR in price)
        if self.compression_filters.range_atr_ratio_filter is not None:
            atr_val = asia_bars['atr'].iloc[-1]
            asian_range_price = asian_high - asian_low
            if atr_val > 0:
                ratio = asian_range_price / atr_val
                if ratio > self.compression_filters.range_atr_ratio_filter:
                    return False

        # Filter 3: Range/Median ratio (rolling median of recent ranges)
        if self.compression_filters.range_median_ratio_filter is not None:
            # Get all previous Asian range data (20+ bars back)
            lookback_idx = max(0, bar_idx_first_asia - 400)  # ~20 days of M15 bars
            prev_bars = self.data.iloc[lookback_idx:bar_idx_first_asia]

            if len(prev_bars) > 0:
                prev_asian_ranges = []
                for date, day_data in prev_bars.groupby('date'):
                    prev_asia = day_data[
                        (day_data['hour'] >= self.session_config.asia_start) &
                        (day_data['hour'] < self.session_config.asia_end)
                    ]
                    if len(prev_asia) > 0:
                        prev_range = self._price_diff_pips(prev_asia['high'].max(), prev_asia['low'].min())
                        prev_asian_ranges.append(prev_range)

                if len(prev_asian_ranges) > 0:
                    median_range = np.median(prev_asian_ranges[-20:])  # Last 20 days
                    if median_range > 0:
                        ratio = asian_range_pips / median_range
                        if ratio > self.compression_filters.range_median_ratio_filter:
                            return False

        # Filter 4: Bar overlap ratio (consecutive bars with range overlap)
        if self.compression_filters.bar_overlap_ratio_threshold is not None:
            if len(asia_bars) >= 2:
                overlapping_pairs = 0
                for i in range(1, len(asia_bars)):
                    curr_high = asia_bars['high'].iloc[i]
                    curr_low = asia_bars['low'].iloc[i]
                    prev_high = asia_bars['high'].iloc[i-1]
                    prev_low = asia_bars['low'].iloc[i-1]

                    # Check if bars overlap (each bar within other's range)
                    if curr_low <= prev_high and curr_high >= prev_low:
                        overlapping_pairs += 1

                overlap_ratio = overlapping_pairs / (len(asia_bars) - 1)
                if overlap_ratio < self.compression_filters.bar_overlap_ratio_threshold:
                    return False

        # Filter 5: Directional efficiency ratio
        if self.compression_filters.efficiency_ratio_threshold is not None:
            if len(asia_bars) > 0:
                open_first = asia_bars['open'].iloc[0]
                close_last = asia_bars['close'].iloc[-1]
                range_total = asian_high - asian_low

                if range_total > 0:
                    efficiency = abs(close_last - open_first) / range_total
                    if efficiency > self.compression_filters.efficiency_ratio_threshold:
                        return False

        return True

    def _detect_and_execute_breakouts(
        self,
        london_bars: pd.DataFrame,
        asia_bars: pd.DataFrame,
        asian_high: float,
        asian_low: float,
        asian_range_pips: float,
        trade_date,
    ):
        """Detect breakouts and execute trades"""

        entry_executed = False

        for idx, (bar_idx, bar) in enumerate(london_bars.iterrows()):
            if entry_executed:
                break

            close = bar['close']

            # Check long breakout (close above asian_high)
            if close > asian_high and not entry_executed:
                self._create_trade(
                    bar_idx, bar, "long", asian_high, asian_low, asian_range_pips,
                    asia_bars, trade_date
                )
                entry_executed = True

            # Check short breakout (close below asian_low)
            elif close < asian_low and not entry_executed:
                self._create_trade(
                    bar_idx, bar, "short", asian_high, asian_low, asian_range_pips,
                    asia_bars, trade_date
                )
                entry_executed = True

    def _create_trade(
        self, bar_idx: int, bar: pd.Series, side: str,
        asian_high: float, asian_low: float, asian_range_pips: float,
        asia_bars: pd.DataFrame, trade_date
    ):
        """Create a trade"""

        self.trade_counter += 1

        # Entry price
        if self.breakout_config.entry_mode == "close":
            entry_price = bar['close']
        else:  # next_open - will be filled later
            entry_price = bar['close']  # Placeholder

        # SL placement
        if self.exit_config.sl_placement == "asia_opposite":
            if side == "long":
                sl_price = asian_low
            else:
                sl_price = asian_high
        else:  # breakout_bar_opposite
            if side == "long":
                sl_price = bar['low']
            else:
                sl_price = bar['high']

        # Risk calculation
        risk_pips = self._price_diff_pips(entry_price, sl_price)

        # TP price
        if side == "long":
            tp_price = entry_price + (risk_pips / 10000) * self.exit_config.tp_r
        else:
            tp_price = entry_price - (risk_pips / 10000) * self.exit_config.tp_r

        # Add costs
        if side == "long":
            entry_price += (self.cost_config.spread_pips + self.cost_config.slippage_pips) / 10000
        else:
            entry_price -= (self.cost_config.spread_pips + self.cost_config.slippage_pips) / 10000

        atr_val = asia_bars['atr'].iloc[-1] if len(asia_bars) > 0 else 0
        range_atr_ratio = (asian_range_pips / (atr_val * 10000)) if atr_val > 0 else 0

        trade = Trade(
            trade_id=self.trade_counter,
            entry_date=str(trade_date),
            entry_time=int(bar['time']),
            entry_price=entry_price,
            entry_bar_index=bar_idx,
            side=side,
            sl_price=sl_price,
            tp_price=tp_price,
            risk_pips=risk_pips,
            asian_high=asian_high,
            asian_low=asian_low,
            asian_range_pips=asian_range_pips,
            atr_value=atr_val,
            range_atr_ratio=range_atr_ratio,
            breakout_direction="up" if side == "long" else "down",
        )

        self.trades.append(trade)

    def _process_exits(self):
        """Process trade exits with MAE/MFE tracking"""

        for trade in self.trades:
            # Find exit bars (after entry, same day and force exit)
            exit_bars = self.data[
                (self.data['time'] > trade.entry_time) &
                (self.data['date'] == pd.to_datetime(trade.entry_date).date())
            ]

            if len(exit_bars) == 0:
                trade.exit_reason = "no_exit_bars"
                continue

            # Track MAE/MFE across all bars
            mae_pips = 0.0
            mfe_pips = 0.0

            # Simulate exit
            for idx, (bar_idx, bar) in enumerate(exit_bars.iterrows()):

                # Calculate MAE/MFE for this bar
                if trade.side == "long":
                    # MAE is how far low went below entry
                    bar_mae = max(0, self._price_diff_pips(trade.entry_price, bar['low']))
                    # MFE is how far high went above entry
                    bar_mfe = self._price_diff_pips(bar['high'], trade.entry_price)
                else:  # short
                    # MAE is how far high went above entry
                    bar_mae = max(0, self._price_diff_pips(bar['high'], trade.entry_price))
                    # MFE is how far low went below entry
                    bar_mfe = self._price_diff_pips(trade.entry_price, bar['low'])

                mae_pips = max(mae_pips, bar_mae)
                mfe_pips = max(mfe_pips, bar_mfe)

                # Check force exit time
                if bar['hour'] >= self.session_config.force_exit:
                    trade.exit_time = int(bar['time'])
                    trade.exit_price = bar['close']
                    trade.exit_reason = "force_exit"
                    break

                # Check TP
                if trade.side == "long" and bar['high'] >= trade.tp_price:
                    trade.exit_time = int(bar['time'])
                    trade.exit_price = trade.tp_price
                    trade.exit_reason = "tp_hit"
                    break
                elif trade.side == "short" and bar['low'] <= trade.tp_price:
                    trade.exit_time = int(bar['time'])
                    trade.exit_price = trade.tp_price
                    trade.exit_reason = "tp_hit"
                    break

                # Check SL
                if trade.side == "long" and bar['low'] <= trade.sl_price:
                    trade.exit_time = int(bar['time'])
                    trade.exit_price = trade.sl_price
                    trade.exit_reason = "sl_hit"
                    break
                elif trade.side == "short" and bar['high'] >= trade.sl_price:
                    trade.exit_time = int(bar['time'])
                    trade.exit_price = trade.sl_price
                    trade.exit_reason = "sl_hit"
                    break

            # If no exit found, exit at last bar
            if trade.exit_time is None:
                last_bar = exit_bars.iloc[-1]
                trade.exit_time = int(last_bar['time'])
                trade.exit_price = last_bar['close']
                trade.exit_reason = "eod_exit"

            # Calculate PnL and R multiple
            if trade.exit_price is not None:
                pnl_pips = self._price_diff_pips(trade.exit_price, trade.entry_price)
                if trade.side == "short":
                    pnl_pips = -pnl_pips

                # Subtract spread/slippage on exit
                pnl_pips -= (self.cost_config.spread_pips + self.cost_config.slippage_pips)

                trade.pnl = pnl_pips / 10000
                trade.mae_pips = mae_pips
                trade.mfe_pips = mfe_pips

                if trade.risk_pips > 0:
                    trade.r_multiple = pnl_pips / trade.risk_pips

    def _is_false_breakout(self, trade: Trade) -> bool:
        """Check if trade is a false breakout (re-enters Asian range after entry)"""
        if trade.exit_reason is None:
            return False

        # Get bars after entry until exit
        trade_bars = self.data[
            (self.data['time'] >= trade.entry_time) &
            (self.data['time'] <= trade.exit_time) &
            (self.data['date'] == pd.to_datetime(trade.entry_date).date())
        ]

        if len(trade_bars) <= 1:  # Entry bar only
            return False

        # Check if price moved back into Asian range
        for idx, (bar_idx, bar) in enumerate(trade_bars.iterrows()):
            if idx == 0:  # Skip entry bar
                continue

            if trade.side == "long":
                # For long, false breakout if price goes back below Asian low
                if bar['low'] < trade.asian_low:
                    return True
            else:  # short
                # For short, false breakout if price goes back above Asian high
                if bar['high'] > trade.asian_high:
                    return True

        return False

    def get_trades_df(self) -> pd.DataFrame:
        """Return trades as DataFrame with comprehensive metrics"""
        trades_data = []
        for t in self.trades:
            is_false_breakout = self._is_false_breakout(t)

            trades_data.append({
                'trade_id': t.trade_id,
                'entry_date': t.entry_date,
                'entry_time': t.entry_time,
                'entry_price': t.entry_price,
                'side': t.side,
                'sl_price': t.sl_price,
                'tp_price': t.tp_price,
                'risk_pips': t.risk_pips,
                'exit_time': t.exit_time,
                'exit_price': t.exit_price,
                'exit_reason': t.exit_reason,
                'pnl': t.pnl,
                'r_multiple': t.r_multiple,
                'asian_high': t.asian_high,
                'asian_low': t.asian_low,
                'asian_range_pips': t.asian_range_pips,
                'atr_value': t.atr_value,
                'range_atr_ratio': t.range_atr_ratio,
                'breakout_direction': t.breakout_direction,
                'mae_pips': t.mae_pips,
                'mfe_pips': t.mfe_pips,
                'is_false_breakout': is_false_breakout,
            })

        df = pd.DataFrame(trades_data)

        # Add derived columns for analysis
        if len(df) > 0:
            df['entry_datetime'] = pd.to_datetime(df['entry_time'], unit='s')
            df['entry_hour'] = df['entry_datetime'].dt.hour
            df['entry_weekday'] = df['entry_datetime'].dt.weekday
            df['is_winner'] = df['r_multiple'] > 0
            df['is_loser'] = df['r_multiple'] < 0

        return df
