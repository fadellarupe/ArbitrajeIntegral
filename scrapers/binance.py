# ArbitrajeIntegral/scrapers/binance.py
import requests
from config import MIN_REPUTATION, MIN_ORDERS_BASIC
from utils.logger import get_logger

logger = get_logger(__name__)

class BinanceP2PScraper:
    URL = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/json"
        })

    def fetch_ads(self, trade_type, asset="USDT", fiat="ARS", pages=5):
        all_ads = []
        for page in range(1, pages + 1):
            payload = {
                "fiat": fiat, "asset": asset, "tradeType": trade_type,
                "page": page, "rows": 20, "publisherType": None, "payTypes": [],
                "classifies": ["mass", "profession", "fiat_merchant", "crypto_merchant"]
            }
            try:
                response = self.session.post(self.URL, json=payload, timeout=10)
                response.raise_for_status()
                data = response.json()
                if data.get("code") == "000000":
                    page_ads = data.get("data", [])
                    all_ads.extend(self._parse_ads(page_ads))
                else:
                    logger.error("API Binance: %s", data.get('message'))
            except Exception as e:
                logger.error("Fallo en scraping página %s: %s", page, e)
        return all_ads

    def fetch_top_ads(self, trade_type: str, asset: str = "USDT", fiat: str = "ARS", limit: int = 20) -> list:
        """Fetch una página de anuncios con interfaz simplificada."""
        return self.fetch_ads(trade_type, asset, fiat, pages=1)[:limit]

    def _parse_ads(self, raw_ads):
        parsed = []
        for item in raw_ads:
            adv = item.get("adv", {})
            advertiser = item.get("advertiser", {})
            parsed.append({
                "price": float(adv.get("price")),
                "advertiser_name": advertiser.get("nickName"),
                "advertiser_no": advertiser.get("userNo"),
                "advertiser_reputation": float(advertiser.get("monthFinishRate", 0)) * 100,
                "advertiser_orders": int(advertiser.get("monthOrderCount", 0)),
                "available": float(adv.get("tradableQuantity")),
                "min_limit": float(adv.get("minSingleTransAmount")),
                "max_limit": float(adv.get("maxSingleTransAmount")),
                "methods": [m.get("tradeMethodName") for m in adv.get("tradeMethods", [])]
            })
        return parsed

    def filter_safe_ads(self, ads):
        return [
            ad for ad in ads 
            if ad['advertiser_reputation'] >= MIN_REPUTATION 
            and ad['advertiser_orders'] >= MIN_ORDERS_BASIC
        ]
