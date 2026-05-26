"""
2026-05-26 — EURUSD Asian Compression Regime Filter Integration
================================================================================
Integrates validated asian_range_pct < 30% hard entry filter
into the original London Asian Range Breakout strategy.

Usage:
    from integrated_eurusd_strategy_with_asian_filter import LondonAsianRangeBreakoutWithFilter
    
    df = pd.read_csv("EURUSD_M30.csv")
    strategy = LondonAsianRangeBreakoutWithFilter(df, use_filter=True)
    trades = strategy.run_backtest()
    trades_df = strategy.get_trades_df()
"""

import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional, Tuple
import warnings
warnings.filterwarnings("ignore")


@dataclass
class Trade:
    """Trade record"""
    trade_id: int
    entry_date: str
    entry_time: int
    entry_price: float
    side: str
    sl_price: float
    tp_price: float
    risk_pips: float
    exit_time: Optional[int] = None
    exit_price: Optional[float] = None
    exit_reason: Optional[str] = None
    pnl: float = 0.0
    r_multiple: float = 0.0
    asian_high: float = 0.0
    asian_low: float = 0.0
    asian_range_pips: float = 0.0
    is_compressed: bool = False
    compression_pct: float = 50.0
    filter_applied: bool = False


class AsianCompressionRegimeFilter:
    """
    Reusable Asian compression regime filter.
    Can be attached to ANY strategy that trades EURUSD.
    
    Checks: is today's Asian range compressed relative to history?
    If yes → allow entry (higher probability trend day)
    If no  → skip entry (avoid low-probability setups)
    
    NO LOOKAHEAD: percentile uses only PRIOR days' data.
    """
    
    def __init__(
        self,
        ohlc_data: pd.DataFrame,
        percentile_threshold: float = 30,
        asia_start_hour: int = 0,
        asia_end_hour: int = 7,
    ):
        self.percentile_threshold = percentile_threshold
        self.asia_start_hour = asia_start_hour
        self.asia_end_hour = asia_end_hour
        self._precompute_asian_ranges(ohlc_data)
    
    def _precompute_asian_ranges(self, ohlc_data: pd.DataFrame):
        """Compute daily Asian ranges and percentile ranks (no lookahead)"""
        df = ohlc_data.copy()
        df["datetime"] = pd.to_datetime(df["time"], unit="s")
        df["hour"] = df["datetime"].dt.hour
        df["date"] = df["datetime"].dt.date
        df["weekday"] = df["datetime"].dt.weekday
        
        asia_by_date = {}
        for date, day_data in df.groupby("date"):
            if day_data["weekday"].iloc[0] >= 5:
                continue
            asia_bars = day_data[
                (day_data["hour"] >= self.asia_start_hour) &
                (day_data["hour"] < self.asia_end_hour)
            ]
            if len(asia_bars) > 0:
                arange = (asia_bars["high"].max() - asia_bars["low"].min()) * 10000
                asia_by_date[date] = {
                    "range_pips": arange,
                    "high": asia_bars["high"].max(),
                    "low": asia_bars["low"].min(),
                }
        
        sorted_dates = sorted(asia_by_date.keys())
        self.asian_range_percentiles = {}
        prior_ranges = []
        
        for i, date in enumerate(sorted_dates):
            cur = asia_by_date[date]["range_pips"]
            if i == 0 or len(prior_ranges) < 10:
                pct = 50.0
            else:
                count_le = sum(1 for r in prior_ranges if r <= cur)
                pct = (count_le / len(prior_ranges)) * 100
            
            self.asian_range_percentiles[date] = {
                "percentile": pct,
                "range_pips": cur,
                "asian_high": asia_by_date[date]["high"],
                "asian_low": asia_by_date[date]["low"],
            }
            prior_ranges.append(cur)
        
        self.threshold_pips = float(np.percentile(prior_ranges, self.percentile_threshold)) if prior_ranges else float("inf")
    
    def is_compressed(self, trade_date) -> bool:
        """True if asian_range percentile < threshold (allow entry)"""
        if trade_date not in self.asian_range_percentiles:
            return True
        return self.asian_range_percentiles[trade_date]["percentile"] < self.percentile_threshold
    
    def get_compression_ratio(self, trade_date) -> Optional[float]:
        if trade_date not in self.asian_range_percentiles:
            return None
        return self.asian_range_percentiles[trade_date]["percentile"]


# Strategy configuration (from validated best params)
LONDON_START_HOUR = 7
LONDON_END_HOUR = 8
FORCE_EXIT_HOUR = 16
TP_R = 2.0
SL_PLACEMENT = "asia_opposite"
COST_SPREAD_PIPS = 2.0
COST_SLIPPAGE_PIPS = 1.0


class LondonAsianRangeBreakoutWithFilter:
    """
    EURUSD London Asian Range Breakout
    + Asian Compression Regime Filter integration.
    
    Original strategy logic preserved in full.
    Filter only blocks entries on non-compressed Asian sessions.
    """
    
    def __init__(self, ohlc_data: pd.DataFrame, use_filter: bool = True):
        self.data = ohlc_data.copy()
        self.use_filter = use_filter
        
        self.data["datetime"] = pd.to_datetime(self.data["time"], unit="s")
        self.data["hour"] = self.data["datetime"].dt.hour
        self.data["date"] = self.data["datetime"].dt.date
        self.data["weekday"] = self.data["datetime"].dt.weekday
        self.data["atr"] = self._calc_atr(14)
        
        if use_filter:
            self.regime_filter = AsianCompressionRegimeFilter(
                ohlc_data=self.data,
                percentile_threshold=30,
            )
        
        self.trades: List[Trade] = []
        self.skipped_dates: List[str] = []
        self.trade_counter = 0
    
    def _calc_atr(self, period: int) -> pd.Series:
        high, low = self.data["high"], self.data["low"]
        close = self.data["close"].shift(1)
        tr = pd.concat([high - low, (high - close).abs(), (low - close).abs()], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()
    
    def _price_diff_pips(self, p1, p2):
        return abs(p1 - p2) * 10000
    
    def run_backtest(self) -> List[Trade]:
        """Run backtest"""
        for date, day_data in self.data.groupby("date"):
            if day_data["weekday"].iloc[0] >= 5:
                continue
            
            # === ASIAN COMPRESSION FILTER ===
            if self.use_filter:
                if not self.regime_filter.is_compressed(date):
                    self.skipped_dates.append(str(date))
                    continue
                comp_pct = self.regime_filter.get_compression_ratio(date) or 50.0
            else:
                comp_pct = 50.0
            
            # === ORIGINAL STRATEGY ===
            asia_bars = day_data[(day_data["hour"] >= 0) & (day_data["hour"] < 7)]
            if len(asia_bars) == 0:
                continue
            
            asian_high = asia_bars["high"].max()
            asian_low = asia_bars["low"].min()
            asian_range_pips = self._price_diff_pips(asian_high, asian_low)
            
            london_bars = day_data[(day_data["hour"] >= LONDON_START_HOUR) & 
                                    (day_data["hour"] < LONDON_END_HOUR)]
            if len(london_bars) == 0:
                continue
            
            for bar_idx, bar in london_bars.iterrows():
                if bar["close"] > asian_high:
                    self._create_trade(bar_idx, bar, "long", asian_high, asian_low,
                                       asian_range_pips, date, comp_pct)
                    break
                elif bar["close"] < asian_low:
                    self._create_trade(bar_idx, bar, "short", asian_high, asian_low,
                                       asian_range_pips, date, comp_pct)
                    break
        
        self._process_exits()
        return self.trades
    
    def _create_trade(self, bar_idx, bar, side, asian_high, asian_low,
                      asian_range_pips, trade_date, comp_pct):
        self.trade_counter += 1
        entry_price = bar["close"]
        sl_price = asian_low if side == "long" else asian_high
        risk_pips = self._price_diff_pips(entry_price, sl_price)
        
        if side == "long":
            tp_price = entry_price + (risk_pips / 10000) * TP_R
            entry_price += (COST_SPREAD_PIPS + COST_SLIPPAGE_PIPS) / 10000
        else:
            tp_price = entry_price - (risk_pips / 10000) * TP_R
            entry_price -= (COST_SPREAD_PIPS + COST_SLIPPAGE_PIPS) / 10000
        
        self.trades.append(Trade(
            trade_id=self.trade_counter, entry_date=str(trade_date),
            entry_time=int(bar["time"]), entry_price=entry_price, side=side,
            sl_price=sl_price, tp_price=tp_price, risk_pips=risk_pips,
            asian_high=asian_high, asian_low=asian_low,
            asian_range_pips=asian_range_pips, is_compressed=self.use_filter,
            compression_pct=comp_pct, filter_applied=self.use_filter,
        ))
    
    def _process_exits(self):
        for trade in self.trades:
            exit_bars = self.data[(self.data["time"] > trade.entry_time) &
                                   (self.data["date"] == pd.to_datetime(trade.entry_date).date())]
            if len(exit_bars) == 0:
                trade.exit_reason = "no_exit_bars"
                continue
            
            for _, bar in exit_bars.iterrows():
                if bar["hour"] >= FORCE_EXIT_HOUR:
                    trade.exit_time, trade.exit_price = int(bar["time"]), bar["close"]
                    trade.exit_reason = "force_exit"
                    break
                if trade.side == "long" and bar["high"] >= trade.tp_price:
                    trade.exit_time, trade.exit_price = int(bar["time"]), trade.tp_price
                    trade.exit_reason = "tp_hit"
                    break
                if trade.side == "short" and bar["low"] <= trade.tp_price:
                    trade.exit_time, trade.exit_price = int(bar["time"]), trade.tp_price
                    trade.exit_reason = "tp_hit"
                    break
                if trade.side == "long" and bar["low"] <= trade.sl_price:
                    trade.exit_time, trade.exit_price = int(bar["time"]), trade.sl_price
                    trade.exit_reason = "sl_hit"
                    break
                if trade.side == "short" and bar["high"] >= trade.sl_price:
                    trade.exit_time, trade.exit_price = int(bar["time"]), trade.sl_price
                    trade.exit_reason = "sl_hit"
                    break
            
            if trade.exit_time is None:
                lb = exit_bars.iloc[-1]
                trade.exit_time, trade.exit_price = int(lb["time"]), lb["close"]
                trade.exit_reason = "eod_exit"
            
            if trade.exit_price is not None:
                pnl = self._price_diff_pips(trade.exit_price, trade.entry_price)
                if trade.side == "short":
                    pnl = -pnl
                pnl -= (COST_SPREAD_PIPS + COST_SLIPPAGE_PIPS)
                trade.pnl = pnl / 10000
                if trade.risk_pips > 0:
                    trade.r_multiple = pnl / trade.risk_pips
    
    def get_trades_df(self) -> pd.DataFrame:
        records = [{**t.__dict__} for t in self.trades]
        df = pd.DataFrame(records)
        if len(df) > 0:
            df["entry_datetime"] = pd.to_datetime(df["entry_time"], unit="s")
            df["year"] = df["entry_datetime"].dt.year
            df["month"] = df["entry_datetime"].dt.month
            df["is_winner"] = df["r_multiple"] > 0
        return df
