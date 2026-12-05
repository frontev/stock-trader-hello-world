#!/usr/bin/env python3
"""Paper-trading simulator and backtesting utilities."""

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional

from strategies import Side, Strategy


@dataclass
class PaperPosition:
    symbol: str
    quantity: float = 0.0
    average_price: float = 0.0


@dataclass
class PaperTrade:
    symbol: str
    side: str
    quantity: float
    price: float


@dataclass
class PaperPortfolio:
    starting_cash: float
    cash: float = field(init=False)
    positions: dict[str, PaperPosition] = field(default_factory=dict)
    trades: list[PaperTrade] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.starting_cash < 0:
            raise ValueError("Starting cash cannot be negative")
        self.cash = float(self.starting_cash)

    def execute(self, symbol: str, side: Side | str, quantity: float, price: float) -> PaperTrade:
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if price <= 0:
            raise ValueError("Price must be positive")

        normalized = Side(side).value
        position = self.positions.setdefault(symbol, PaperPosition(symbol=symbol))

        if normalized == "buy":
            cost = quantity * price
            if cost > self.cash:
                raise ValueError("Insufficient simulated cash")
            total_quantity = position.quantity + quantity
            position.average_price = (
                (position.average_price * position.quantity + cost) / total_quantity
                if total_quantity
                else price
            )
            position.quantity = total_quantity
            self.cash -= cost
        elif normalized == "sell":
            if quantity > position.quantity:
                raise ValueError("Insufficient simulated position")
            position.quantity -= quantity
            self.cash += quantity * price
            if position.quantity == 0:
                position.average_price = 0.0
        else:
            raise ValueError("Paper trading supports buy and sell only")

        trade = PaperTrade(symbol=symbol, side=normalized, quantity=quantity, price=price)
        self.trades.append(trade)
        return trade

    def value(self, price: float, symbol: Optional[str] = None) -> float:
        if symbol:
            position = self.positions.get(symbol)
            position_value = position.quantity * price if position else 0.0
            return self.cash + position_value
        return self.cash + sum(position.quantity * price for position in self.positions.values())


@dataclass
class BacktestResult:
    starting_value: float
    final_value: float
    total_return_pct: float
    max_drawdown_pct: float
    trades: list[PaperTrade]


class Backtester:
    """Run a strategy over a chronological sequence of prices."""

    def __init__(self, starting_cash: float = 100_000.0, trade_fraction: float = 0.10) -> None:
        if starting_cash <= 0:
            raise ValueError("Starting cash must be positive")
        if not 0 < trade_fraction <= 1:
            raise ValueError("trade_fraction must be between 0 and 1")
        self.starting_cash = starting_cash
        self.trade_fraction = trade_fraction

    def run(self, strategy: Strategy, prices: Iterable[float], symbol: str = "ASSET") -> BacktestResult:
        price_history = [float(price) for price in prices]
        if not price_history:
            raise ValueError("Backtest requires at least one price")
        if any(price <= 0 for price in price_history):
            raise ValueError("All prices must be positive")

        portfolio = PaperPortfolio(self.starting_cash)
        peak = self.starting_cash
        max_drawdown = 0.0

        for index, price in enumerate(price_history):
            market = {"symbol": symbol, "price": price, "prices": price_history[: index + 1]}
            signal = strategy.analyze(market, {"cash": portfolio.cash})

            if signal.side == Side.BUY:
                budget = portfolio.cash * self.trade_fraction
                quantity = budget / price
                if quantity > 0:
                    try:
                        portfolio.execute(symbol, Side.BUY, quantity, price)
                    except ValueError:
                        pass
            elif signal.side == Side.SELL:
                position = portfolio.positions.get(symbol)
                if position and position.quantity > 0:
                    quantity = position.quantity * self.trade_fraction
                    portfolio.execute(symbol, Side.SELL, quantity, price)

            current_value = portfolio.value(price, symbol)
            peak = max(peak, current_value)
            max_drawdown = max(max_drawdown, (peak - current_value) / peak * 100)

        final_value = portfolio.value(price_history[-1], symbol)
        total_return = (final_value - self.starting_cash) / self.starting_cash * 100
        return BacktestResult(
            starting_value=self.starting_cash,
            final_value=final_value,
            total_return_pct=total_return,
            max_drawdown_pct=max_drawdown,
            trades=portfolio.trades,
        )
