import sys
import os
import json
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import Mock, patch, MagicMock
from scrapers.binance import BinanceP2PScraper
from scrapers.bybit import BybitP2PScraper
from scrapers.okx import OKXP2PScraper

SAMPLE_BINANCE_RESPONSE = {
    "code": "000000",
    "data": [
        {
            "adv": {
                "price": "1492.00",
                "tradableQuantity": "50.0",
                "minSingleTransAmount": "50000.0",
                "maxSingleTransAmount": "500000.0",
                "tradeMethods": [{"tradeMethodName": "Mercado Pago"}]
            },
            "advertiser": {
                "nickName": "TestUser",
                "userNo": "12345",
                "monthFinishRate": 0.99,
                "monthOrderCount": 500
            }
        }
    ]
}

SAMPLE_BYBIT_RESPONSE = {
    "ret_code": 0,
    "result": {
        "items": [
            {
                "price": "1495.00",
                "nickName": "BybitUser",
                "userId": "67890",
                "recentExecuteRate": 0.98,
                "recentOrderNum": 200,
                "lastQuantity": "30.0",
                "minAmount": "30000.0",
                "maxAmount": "300000.0",
                "payments": ["14", "128"]
            }
        ]
    }
}

SAMPLE_OKX_RESPONSE = {
    "code": "0",
    "data": {
        "sell": [
            {
                "price": "1490.00",
                "nickName": "OKXUser",
                "publicUserId": "11111",
                "completedRate": "0.97",
                "completedOrderQuantity": 150,
                "availableAmount": "40.0",
                "quoteMinAmountPerOrder": "40000.0",
                "quoteMaxAmountPerOrder": "400000.0",
                "paymentMethods": ["Mercado Pago"]
            }
        ],
        "buy": []
    }
}


class TestBinanceScraper(unittest.TestCase):
    def setUp(self):
        self.scraper = BinanceP2PScraper()

    @patch("scrapers.binance.requests.Session.post")
    def test_fetch_buy_ads(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = SAMPLE_BINANCE_RESPONSE
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 1
        assert ads[0]["price"] == 1492.0
        assert ads[0]["advertiser_name"] == "TestUser"
        assert ads[0]["available"] == 50.0
        mock_post.assert_called_once()

    @patch("scrapers.binance.requests.Session.post")
    def test_fetch_top_ads(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = SAMPLE_BINANCE_RESPONSE
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_top_ads("SELL", limit=5)
        assert len(ads) == 1

    @patch("scrapers.binance.requests.Session.post")
    def test_filter_safe_ads(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = SAMPLE_BINANCE_RESPONSE
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        safe = self.scraper.filter_safe_ads(ads)
        assert len(safe) == 1

    @patch("scrapers.binance.requests.Session.post")
    def test_api_error_handling(self, mock_post):
        mock_resp = Mock()
        mock_resp.json.return_value = {"code": "999999", "message": "Error"}
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 0

    @patch("scrapers.binance.requests.Session.post")
    def test_network_error_handling(self, mock_post):
        mock_post.side_effect = Exception("Connection error")
        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 0


class TestBybitScraper(unittest.TestCase):
    def setUp(self):
        self.scraper = BybitP2PScraper()

    @patch("scrapers.bybit.requests.Session.post")
    def test_fetch_sell_ads(self, mock_post):
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = SAMPLE_BYBIT_RESPONSE
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("SELL", pages=1)
        assert len(ads) == 1
        assert ads[0]["price"] == 1495.0
        assert ads[0]["advertiser_name"] == "BybitUser"
        assert "Mercado Pago" in ads[0]["methods"]

    @patch("scrapers.bybit.requests.Session.post")
    def test_api_error_handling(self, mock_post):
        mock_resp = Mock()
        mock_resp.status_code = 500
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 0

    @patch("scrapers.bybit.requests.Session.post")
    def test_filter_safe_ads(self, mock_post):
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = SAMPLE_BYBIT_RESPONSE
        mock_post.return_value = mock_resp

        ads = self.scraper.fetch_ads("SELL", pages=1)
        safe = self.scraper.filter_safe_ads(ads)
        assert len(safe) == 1


class TestOKXScraper(unittest.TestCase):
    def setUp(self):
        self.scraper = OKXP2PScraper()

    @patch("scrapers.okx.requests.Session.get")
    def test_fetch_buy_ads(self, mock_get):
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = SAMPLE_OKX_RESPONSE
        mock_get.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 1
        assert ads[0]["price"] == 1490.0
        assert ads[0]["advertiser_name"] == "OKXUser"
        assert ads[0]["advertiser_reputation"] == 97.0

    @patch("scrapers.okx.requests.Session.get")
    def test_empty_response(self, mock_get):
        empty_resp = {"code": "0", "data": {"sell": [], "buy": []}}
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = empty_resp
        mock_get.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 0

    @patch("scrapers.okx.requests.Session.get")
    def test_http_error(self, mock_get):
        mock_resp = Mock()
        mock_resp.status_code = 403
        mock_get.return_value = mock_resp

        ads = self.scraper.fetch_ads("BUY", pages=1)
        assert len(ads) == 0
