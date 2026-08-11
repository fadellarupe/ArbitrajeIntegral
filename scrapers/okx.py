# ArbitrajeIntegral/scrapers/okx.py
import requests
from config import MIN_REPUTATION, MIN_ORDERS_BASIC
from utils.logger import get_logger

logger = get_logger(__name__)

class OKXP2PScraper:
    API_URL = "https://www.okx.com/v3/c2c/tradingOrders/books"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

    def fetch_ads(self, trade_type, asset="USDT", fiat="ARS", pages=1):
        """
        Fetches ads from OKX P2P API.
        trade_type: "BUY" (Advertisers Buying, Taker Sells) or "SELL" (Advertisers Selling, Taker Buys)
        """
        # OKX API: side 'sell' means advertisers selling (Taker buys -> our "BUY")
        # OKX API: side 'buy' means advertisers buying (Taker sells -> our "SELL")
        side = "sell" if trade_type == "BUY" else "buy"
        
        params = {
            "quoteCurrency": fiat.lower(),
            "baseCurrency": asset.lower(),
            "side": side,
            "paymentMethod": "all",
            "userType": "all",
            "showTrade": "false",
            "receivingAds": "false",
            "amount": "0",
            "numberPerPage": 20 * pages
        }

        all_ads = []
        try:
            response = self.session.get(self.API_URL, params=params, timeout=15)

            if response.status_code != 200:
                logger.warning("OKX Status: %s", response.status_code)
                return []

            data = response.json()

            if data.get('code') != '0' and data.get('code') != 0:
                logger.warning("OKX bad response code: %s", data.get('code'))
                return []

            ads_list = data.get("data", {}).get(side, [])
            logger.debug("OKX ads found on side %s: %s", side, len(ads_list))

            for ad in ads_list:
                try:
                    # completedRate comes as "0.9921" or similar
                    rate = float(ad.get("completedRate", "0.0")) * 100

                    all_ads.append({
                        "price": float(ad["price"]),
                        "advertiser_name": ad["nickName"],
                        "advertiser_no": ad.get("publicUserId", ad["nickName"]),
                        "advertiser_reputation": rate,
                        "advertiser_orders": int(ad.get("completedOrderQuantity", 0)),
                        "available": float(ad["availableAmount"]),
                        "min_limit": float(ad["quoteMinAmountPerOrder"]),
                        "max_limit": float(ad["quoteMaxAmountPerOrder"]),
                        "methods": ad.get("paymentMethods", [])
                    })
                except Exception as e:
                    logger.warning("Error parsing OKX ad: %s", e)
                    continue
        except Exception as e:
            logger.error("Error al consultar OKX API P2P: %s", e)
            return []

        return all_ads

    def filter_safe_ads(self, ads):
        return [
            ad for ad in ads 
            if ad['advertiser_reputation'] >= MIN_REPUTATION 
            and ad['advertiser_orders'] >= MIN_ORDERS_BASIC
        ]
