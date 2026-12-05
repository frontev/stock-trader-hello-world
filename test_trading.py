#!/usr/bin/env python3
"""Tests for paper trading and backtesting without external dependencies."""

import unittest

from paper_trading import Backtester, PaperPortfolio
from strategies import MovingAverageCrossStrategy, Side


class PaperTradingTests(unittest.TestCase):
    def test_buy_and_sell_updates_cash_and_position(self):
        portfolio = PaperPortfolio(starting_cash=10_000)
        portfolio.execute("BTC", Side.BUY, 0.1, 50_000)
        self.assertAlmostEqual(portfolio.cash, 5_000)
        portfolio.execute("BTC", Side.SELL, 0.05, 55_000)
        self.assertAlmostEqual(portfolio.cash, 7_750)
        self.assertAlmostEqual(portfolio.positions["BTC"].quantity, 0.05)

    def test_buy_rejects_insufficient_cash(self):
        portfolio = PaperPortfolio(starting_cash=100)
        with self.assertRaises(ValueError):
            portfolio.execute("AAPL", "buy", 2, 100)

    def test_backtest_returns_metrics(self):
        prices = [100 + index for index in range(30)]
        strategy = MovingAverageCrossStrategy(short_window=3, long_window=5)
        result = Backtester(starting_cash=10_000).run(strategy, prices)
        self.assertGreater(result.final_value, 0)
        self.assertEqual(result.starting_value, 10_000)
        self.assertGreaterEqual(result.max_drawdown_pct, 0)


if __name__ == "__main__":
    unittest.main()
