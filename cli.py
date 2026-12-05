#!/usr/bin/env python3
"""Command-line interface for the stock-trading hello-world project."""

import argparse
import csv
import sys

from paper_trading import Backtester
from strategies import StrategyRegistry


def read_prices(path: str) -> list[float]:
    with open(path, "r", newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header")

        price_column = "close" if "close" in reader.fieldnames else "price"
        if price_column not in reader.fieldnames:
            raise ValueError("CSV must contain a 'close' or 'price' column")

        prices = []
        for row_number, row in enumerate(reader, start=2):
            try:
                price = float(row[price_column])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid price in row {row_number}") from error
            prices.append(price)
    return prices


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stock-trading hello-world CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    backtest = subparsers.add_parser("backtest", help="Backtest a strategy on CSV prices")
    backtest.add_argument("csv_file", help="CSV containing close or price column")
    backtest.add_argument("--strategy", default="moving_average_cross", choices=StrategyRegistry.available())
    backtest.add_argument("--symbol", default="ASSET")
    backtest.add_argument("--cash", type=float, default=100_000.0)
    backtest.add_argument("--trade-fraction", type=float, default=0.10)

    subparsers.add_parser("strategies", help="List available strategies")
    subparsers.add_parser("paper", help="Run a built-in paper-trading example")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    try:
        if args.command == "strategies":
            print("Available strategies:")
            for name in StrategyRegistry.available():
                print(f"- {name}")
            return 0

        if args.command == "paper":
            from paper_trading import PaperPortfolio
            from strategies import Side

            portfolio = PaperPortfolio(starting_cash=10_000)
            portfolio.execute("BTC", Side.BUY, 0.1, 50_000)
            portfolio.execute("BTC", Side.SELL, 0.05, 55_000)
            print(f"Cash: ${portfolio.cash:,.2f}")
            print(f"BTC position: {portfolio.positions['BTC'].quantity:.4f}")
            print(f"Portfolio value: ${portfolio.value(55_000, 'BTC'):,.2f}")
            print(f"Trades: {len(portfolio.trades)}")
            return 0

        prices = read_prices(args.csv_file)
        strategy_kwargs = {}
        if args.strategy == "moving_average_cross":
            strategy_kwargs = {"short_window": 5, "long_window": 20}
        strategy = StrategyRegistry.get(args.strategy, **strategy_kwargs)
        result = Backtester(args.cash, args.trade_fraction).run(strategy, prices, args.symbol)

        print(f"Strategy: {args.strategy}")
        print(f"Starting value: ${result.starting_value:,.2f}")
        print(f"Final value: ${result.final_value:,.2f}")
        print(f"Total return: {result.total_return_pct:.2f}%")
        print(f"Max drawdown: {result.max_drawdown_pct:.2f}%")
        print(f"Executed trades: {len(result.trades)}")
        return 0
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
