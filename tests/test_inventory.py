import sys
import os
import json
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from unittest.mock import patch, MagicMock
from portfolio.inventory import InventoryManager


class TestInventoryManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "inventory.json")
        self.patcher = patch("portfolio.inventory.DB_PATH", self.db_path)
        self.patcher.start()
        self.inv = InventoryManager()

    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()

    def test_initial_stock_has_expected_platforms(self):
        stock = self.inv.get_stock()
        self.assertIn("Binance", stock)
        self.assertIn("MercadoPago", stock)
        self.assertIn("Lemon", stock)

    def test_update_balance_set(self):
        result = self.inv.update_balance("Binance", "USDT", 1000.0, operation="SET")
        self.assertTrue(result)
        self.assertEqual(self.inv.stock["Binance"]["USDT"], 1000.0)

    def test_update_balance_add(self):
        self.inv.update_balance("Binance", "USDT", 500.0, operation="SET")
        result = self.inv.update_balance("Binance", "USDT", 100.0, operation="ADD")
        self.assertTrue(result)
        self.assertEqual(self.inv.stock["Binance"]["USDT"], 600.0)

    def test_update_balance_unknown_operation(self):
        result = self.inv.update_balance("Binance", "USDT", 100.0, operation="MULTIPLY")
        self.assertFalse(result)

    def test_update_balance_new_platform(self):
        result = self.inv.update_balance("NuevaPlataforma", "USDT", 50.0, operation="SET")
        self.assertTrue(result)
        self.assertIn("NuevaPlataforma", self.inv.stock)

    def test_execute_trade_compra(self):
        self.inv.update_balance("Binance", "USDT", 100.0, operation="SET")
        self.inv.update_balance("MercadoPago", "ARS", 500000.0, operation="SET")
        result = self.inv.execute_trade("COMPRA", 50.0, 50000.0, "Binance", "MercadoPago")
        self.assertTrue(result)
        self.assertEqual(self.inv.stock["Binance"]["USDT"], 150.0)
        self.assertEqual(self.inv.stock["MercadoPago"]["ARS"], 450000.0)

    def test_execute_trade_venta(self):
        self.inv.update_balance("Binance", "USDT", 100.0, operation="SET")
        self.inv.update_balance("MercadoPago", "ARS", 500000.0, operation="SET")
        result = self.inv.execute_trade("VENTA", 30.0, 30000.0, "Binance", "MercadoPago")
        self.assertTrue(result)
        self.assertEqual(self.inv.stock["Binance"]["USDT"], 70.0)
        self.assertEqual(self.inv.stock["MercadoPago"]["ARS"], 530000.0)

    def test_execute_trade_invalid_type(self):
        result = self.inv.execute_trade("SWAP", 10.0, 10000.0, "Binance", "MercadoPago")
        self.assertFalse(result)

    def test_execute_trade_new_platforms(self):
        result = self.inv.execute_trade("COMPRA", 10.0, 10000.0, "ExchangeA", "WalletB")
        self.assertTrue(result)
        self.assertIn("ExchangeA", self.inv.stock)
        self.assertIn("WalletB", self.inv.stock)

    def test_delete_platform_existing(self):
        self.inv.update_balance("TempWallet", "USDT", 100.0, operation="SET")
        result = self.inv.delete_platform("TempWallet")
        self.assertTrue(result)
        self.assertNotIn("TempWallet", self.inv.stock)

    def test_delete_platform_missing(self):
        result = self.inv.delete_platform("NoExiste")
        self.assertFalse(result)

    def test_stock_persists_across_instances(self):
        self.inv.update_balance("Binance", "USDT", 999.0, operation="SET")
        inv2 = InventoryManager()
        self.assertEqual(inv2.stock["Binance"]["USDT"], 999.0)


if __name__ == "__main__":
    unittest.main()
