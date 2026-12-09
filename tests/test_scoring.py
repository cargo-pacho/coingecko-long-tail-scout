import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from scout.scoring import TokenSnapshot, momentum_score, risk_flags, why_moving
from scout.solana import valid_address


def healthy() -> TokenSnapshot:
    return TokenSnapshot(
        name="Healthy", symbol="HLT", address="Mint111", price_usd=2.0,
        price_change_24h=4.0, volume_24h_usd=300_000, liquidity_usd=1_500_000,
        market_cap_usd=40_000_000, holders=20_000, txns_24h=5_000,
        pool_age_hours=24 * 90)


class MomentumScore(unittest.TestCase):
    def test_bounds(self):
        s = momentum_score(healthy())
        self.assertGreaterEqual(s["total"], 0)
        self.assertLessEqual(s["total"], 100)
        self.assertEqual(s["max_possible"], 100)

    def test_missing_data_scores_zero_and_is_reported(self):
        s = momentum_score(TokenSnapshot(name="X", symbol="X"))
        self.assertEqual(s["total"], 0)
        self.assertEqual(s["max_possible"], 0)
        self.assertTrue(all(v is None for v in s["components"].values()))

    def test_extreme_move_capped(self):
        t = healthy(); t.price_change_24h = 900
        self.assertEqual(momentum_score(t)["components"]["price_move"], 25)

    def test_turnover_capped(self):
        t = healthy(); t.volume_24h_usd = t.liquidity_usd * 50
        self.assertEqual(momentum_score(t)["components"]["turnover"], 25)

    def test_active_beats_dead(self):
        dead = healthy(); dead.volume_24h_usd = 10; dead.txns_24h = 2
        dead.price_change_24h = 0.1
        self.assertGreater(momentum_score(healthy())["total"],
                           momentum_score(dead)["total"])


class RiskFlags(unittest.TestCase):
    def titles(self, t):
        return [f["title"] for f in risk_flags(t)]

    def test_healthy_has_only_info(self):
        flags = risk_flags(healthy())
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["severity"], "info")

    def test_thin_liquidity_high(self):
        t = healthy(); t.liquidity_usd = 5_000
        self.assertIn("Very thin liquidity", self.titles(t))

    def test_extreme_move_and_new_pool(self):
        t = healthy(); t.price_change_24h = -80; t.pool_age_hours = 3
        titles = " | ".join(self.titles(t))
        self.assertIn("Extreme 24h move", titles)
        self.assertIn("less than a day old", titles)

    def test_missing_address_and_holders(self):
        t = healthy(); t.address = ""; t.holders = 12
        titles = " | ".join(self.titles(t))
        self.assertIn("No contract address", titles)
        self.assertIn("Very few holders", titles)

    def test_unknown_liquidity_flagged_not_guessed(self):
        t = healthy(); t.liquidity_usd = None
        self.assertIn("Liquidity unknown", self.titles(t))


class WhyMovingAndAddress(unittest.TestCase):
    def test_why_moving_mentions_numbers(self):
        text = why_moving(healthy())
        self.assertIn("+4.0%", text)
        self.assertIn("$300,000", text)

    def test_why_moving_no_data(self):
        self.assertIn("Not enough data",
                      why_moving(TokenSnapshot(name="X", symbol="X")))

    def test_solana_address_validation(self):
        self.assertTrue(valid_address("11111111111111111111111111111111"))
        self.assertFalse(valid_address("not an address!"))
        self.assertFalse(valid_address(""))


if __name__ == "__main__":
    unittest.main()
