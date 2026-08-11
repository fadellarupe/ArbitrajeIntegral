import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from unittest.mock import MagicMock
from engine.decision_engine import DecisionEngine


class TestDecisionEngine(unittest.TestCase):
    def setUp(self):
        self.mock_inv = MagicMock()
        self.mock_inv.get_stock.return_value = {
            "Binance": {"USDT": 500.0, "ARS": 100000.0},
            "MercadoPago": {"ARS": 50000.0},
        }
        self.engine = DecisionEngine(self.mock_inv)

    def _make_state(self, buy_price=990.0, sell_price=1010.0):
        return {
            "Binance": {
                "buy_ads": [{"price": buy_price, "advertiser_name": "Seller1"}],
                "sell_ads": [{"price": sell_price, "advertiser_name": "Buyer1"}],
                "price_history": [1000.0, 1005.0, 1008.0],
                "status": "Activo",
            },
            "Bybit": {
                "buy_ads": [{"price": buy_price - 5, "advertiser_name": "Seller2"}],
                "sell_ads": [{"price": sell_price + 5, "advertiser_name": "Buyer2"}],
                "price_history": [1000.0, 1002.0, 1003.0],
                "status": "Activo",
            },
        }

    def test_detect_trend_lateral(self):
        trend = self.engine.detect_trend([1000.0, 1001.0, 1000.5])
        self.assertEqual(trend, "lateral")

    def test_detect_trend_alcista(self):
        trend = self.engine.detect_trend([1000.0, 1010.0, 1020.0])
        self.assertEqual(trend, "alcista")

    def test_detect_trend_bajista(self):
        trend = self.engine.detect_trend([1020.0, 1005.0, 990.0])
        self.assertEqual(trend, "bajista")

    def test_detect_trend_short_history(self):
        trend = self.engine.detect_trend([1000.0])
        self.assertEqual(trend, "lateral")

    def test_detect_trend_empty(self):
        trend = self.engine.detect_trend([])
        self.assertEqual(trend, "lateral")

    def test_calculate_net_roi_taker(self):
        result = self.engine.calculate_net_roi(1000.0, 1015.0, amount_usdt=100.0, is_taker=True)
        self.assertGreater(result["profit_ars"], 0)
        self.assertAlmostEqual(result["comision_total_ars"], 0.0)
        self.assertEqual(result["roi_pct"], 1.5)

    def test_calculate_net_roi_maker(self):
        result = self.engine.calculate_net_roi(1000.0, 1015.0, amount_usdt=100.0, is_taker=False)
        self.assertGreater(result["comision_total_ars"], 0)
        self.assertLess(result["roi_pct"], 1.5)

    def test_calculate_net_roi_negative(self):
        result = self.engine.calculate_net_roi(1015.0, 1000.0, amount_usdt=100.0)
        self.assertLess(result["profit_ars"], 0)

    def test_get_all_opportunities_returns_sorted(self):
        state = self._make_state()
        opps = self.engine.get_all_opportunities(state)
        self.assertGreater(len(opps), 0)
        for i in range(len(opps) - 1):
            roi_i = opps[i].get("roi_pct", -100) or -100
            roi_j = opps[i + 1].get("roi_pct", -100) or -100
            self.assertGreaterEqual(roi_i, roi_j)

    def test_get_all_opportunities_taker_detected(self):
        state = self._make_state(buy_price=1000.0, sell_price=1050.0)
        opps = self.engine.get_all_opportunities(state)
        types = [o["type"] for o in opps]
        self.assertIn("TAKER", types)
        for opp in opps:
            if opp["type"] == "TAKER":
                self.assertGreater(opp["sell_price"], opp["buy_price"])

    def test_get_all_opportunities_empty_state(self):
        opps = self.engine.get_all_opportunities({})
        self.assertEqual(opps, [])

    def test_get_all_opportunities_no_inventory(self):
        engine_no_inv = DecisionEngine(None)
        state = self._make_state()
        opps = engine_no_inv.get_all_opportunities(state)
        self.assertGreater(len(opps), 0)


if __name__ == "__main__":
    unittest.main()
