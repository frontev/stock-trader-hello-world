#!/usr/bin/env python3
"""Strategy framework for the AI-Trader hello-world bot.

Strategies consume market observations and return a trade Signal (buy/sell/hold).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass(frozen=True)
class Signal:
    """A normalized strategy decision."""

    side: Side
    confidence: float = 1.0
    reason: str = ""

    def __post_init__(self) -> None:
        confidence = max(0.0, min(1.0, float(self.confidence)))
        object.__setattr__(self, "confidence", confidence)


class Strategy(ABC):
    """Base interface implemented by all trading strategies."""

    name: str = "base"

    @abstractmethod
    def analyze(self, market: Mapping[str, Any], portfolio: Optional[Mapping[str, Any]] = None) -> Signal:
        """Analyze a market snapshot and return a signal."""
        raise NotImplementedError


class AlwaysBuyStrategy(Strategy):
    """The original hello-world behavior, retained as a simple strategy."""

    name = "always_buy"

    def analyze(self, market: Mapping[str, Any], portfolio: Optional[Mapping[str, Any]] = None) -> Signal:
        symbol = market.get("symbol", "asset")
        return Signal(Side.BUY, reason=f"Hello-world buy signal for {symbol}")


class MovingAverageCrossStrategy(Strategy):
    """Use short and long moving averages to identify trend changes."""

    name = "moving_average_cross"

    def __init__(self, short_window: int = 5, long_window: int = 20) -> None:
        if short_window <= 0 or long_window <= 0:
            raise ValueError("Moving-average windows must be positive")
        if short_window >= long_window:
            raise ValueError("short_window must be smaller than long_window")
        self.short_window = short_window
        self.long_window = long_window

    def analyze(self, market: Mapping[str, Any], portfolio: Optional[Mapping[str, Any]] = None) -> Signal:
        prices = market.get("prices")
        if not isinstance(prices, (list, tuple)) or len(prices) < self.long_window:
            return Signal(Side.HOLD, reason="Not enough prices for moving-average analysis")

        try:
            values = [float(price) for price in prices]
        except (TypeError, ValueError):
            return Signal(Side.HOLD, reason="Prices must contain numeric values")

        short_average = sum(values[-self.short_window :]) / self.short_window
        long_average = sum(values[-self.long_window :]) / self.long_window
        confidence = min(abs(short_average - long_average) / max(long_average, 1e-9), 1.0)

        if short_average > long_average:
            return Signal(Side.BUY, confidence, "Short moving average is above the long moving average")
        if short_average < long_average:
            return Signal(Side.SELL, confidence, "Short moving average is below the long moving average")
        return Signal(Side.HOLD, reason="Moving averages are equal")


class StrategyRegistry:
    """Register strategies and construct them by name."""

    _strategies: dict[str, type[Strategy]] = {
        "always_buy": AlwaysBuyStrategy,
        "moving_average_cross": MovingAverageCrossStrategy,
    }

    @classmethod
    def get(cls, name: str, **kwargs: Any) -> Strategy:
        normalized = name.strip().lower()
        strategy_type = cls._strategies.get(normalized)
        if strategy_type is None:
            available = ", ".join(sorted(cls._strategies))
            raise ValueError(f"Unknown strategy '{name}'. Available strategies: {available}")
        return strategy_type(**kwargs)

    @classmethod
    def available(cls) -> tuple[str, ...]:
        return tuple(sorted(cls._strategies))
