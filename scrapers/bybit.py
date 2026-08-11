# ArbitrajeIntegral/scrapers/bybit.py
import requests
from config import MIN_REPUTATION, MIN_ORDERS_BASIC
from utils.logger import get_logger

logger = get_logger(__name__)

class BybitP2PScraper:
    API_URL = "https://api2.bybit.com/fiat/otc/item/online"
    
    PAYMENT_MAP = {
        "14": "Mercado Pago",
        "128": "Brubank",
        "123": "Lemon Cash",
        "196": "Personal Pay",
        "134": "Reba",
        "60": "Bank Transfer (Arg)",
        "1": "Bank Transfer",
        "142": "Prex",
        "129": "Santander",
        "130": "Galicia",
        "131": "BBVA",
        "132": "Macro",
        "133": "Patagonia",
        "135": "ICBC",
        "136": "HSBC",
        "137": "Provincia",
        "138": "Ciudad",
        "139": "Credicoop",
        "150": "Ualá"
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/json"
        })

    def fetch_ads(self, trade_type, asset="USDT", fiat="ARS", pages=1):
        """
        Fetches ads from Bybit P2P API.
        trade_type: "BUY" (Advertisers Buying, Taker Sells) or "SELL" (Advertisers Selling, Taker Buys)
        """
        # side: "1" (Sell - Merchant sells, User buys -> our "BUY")
        # side: "0" (Buy - Merchant buys, User sells -> our "SELL")
        side = "1" if trade_type == "BUY" else "0"
        
        payload = {
            "userId": "",
            "tokenId": asset.upper(),
            "currencyId": fiat.upper(),
            "payment": [],
            "side": side,
            "size": str(10 * pages),
            "page": "1",
            "authMaker": False,
            "canTrade": False
        }

        all_ads = []
        try:
            response = self.session.post(self.API_URL, json=payload, timeout=15)
            if response.status_code != 200:
                logger.error("Bybit API returned status %s", response.status_code)
                return []

            data = response.json()
            if data.get('ret_code') != 0:
                logger.error("Bybit API error: %s", data.get('ret_msg'))
                return []


            items = data.get("result", {}).get("items", [])
            
            for item in items:
                try:
                    # Mapeo de IDs de pago a nombres
                    payment_ids = item.get("payments", [])
                    friendly_methods = [self.PAYMENT_MAP.get(str(pid), f"ID:{pid}") for pid in payment_ids]
                    
                    all_ads.append({
                        "price": float(item["price"]),
                        "advertiser_name": item["nickName"],
                        "advertiser_no": item.get("userId", item["nickName"]),
                        "advertiser_reputation": float(item.get("recentExecuteRate", 0)) * 100,
                        "advertiser_orders": int(item.get("recentOrderNum", 0)),
                        "available": float(item["lastQuantity"]),
                        "min_limit": float(item["minAmount"]),
                        "max_limit": float(item["maxAmount"]),
                        "methods": friendly_methods
                    })
                except Exception as e:
                    continue
        except Exception as e:
            logger.error("Error al consultar Bybit API P2P: %s", e)
            return []

        return all_ads

    def filter_safe_ads(self, ads):
        return [
            ad for ad in ads 
            if ad['advertiser_reputation'] >= MIN_REPUTATION 
            and ad['advertiser_orders'] >= MIN_ORDERS_BASIC
        ]
