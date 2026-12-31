import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
from stockagent.models import Position, Portfolio
from stockagent.providers import CsvPortfolioProvider
from stockagent.risk import audit

NOW = datetime(2026, 12, 30, 12, 30, tzinfo=timezone.utc)

def position(ticker="DEMO", price=D("12"), as_of=NOW):
    return Position(ticker, "Industrial", 100, D("10"), price, as_of, "synthetic")

class SnapshotTests(unittest.TestCase):
    def test_value_and_pnl(self):
        result = audit(Portfolio((position(),), D("800")), NOW)
        self.assertEqual(result["portfolio_value_egp"], D("2000"))
        self.assertEqual(result["unrealized_pnl_egp"], D("200"))
        self.assertEqual(result["positions"][0]["weight"], D(".6"))
        self.assertEqual(result["sector_weights"]["Industrial"], D(".6"))
        self.assertEqual(result["stress_loss_egp"], D("120"))
        self.assertEqual(result["stress_loss_fraction"], D(".06"))
        self.assertIsNone(result["drawdown"])
        self.assertTrue(any("allocation" in flag for flag in result["flags"]))

    def test_stale_and_future(self):
        for ts in (NOW - timedelta(days=4), NOW + timedelta(seconds=1)):
            result = audit(Portfolio((position(as_of=ts),), D(0)), NOW)
            self.assertFalse(result["positions"][0]["fresh_by_age_rule"])

    def test_invalid_price_and_timestamp(self):
        for price in (D("NaN"), D("-1"), D("Infinity"), D(0)):
            with self.assertRaises(ValueError):
                position(price=price)
        with self.assertRaises(ValueError):
            position(as_of=NOW.replace(tzinfo=None))

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            Portfolio((position(), position("demo")), D(0))

    def test_csv(self):
        p = Path(__file__).resolve().parents[1] / "examples/synthetic_portfolio.csv"
        portfolio = CsvPortfolioProvider(p, D("400")).load()
        self.assertEqual(portfolio.value, D("3000"))
        self.assertEqual(len(portfolio.positions), 2)

    def test_missing_columns(self):
        with TemporaryDirectory() as temp:
            p = Path(temp) / "input.csv"
            p.write_text("ticker,price\nDEMO,12\n")
            with self.assertRaises(ValueError):
                CsvPortfolioProvider(p, D(0)).load()

    def test_cash_only(self):
        self.assertEqual(audit(Portfolio((), D("100")), NOW)["stress_loss_egp"], D(0))

if __name__ == "__main__":
    unittest.main()
