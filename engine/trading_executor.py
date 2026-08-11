import os
import hashlib
import hmac
import time
import requests
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


class BinanceTradingExecutor:
    BASE_URL = "https://api.binance.com"

    def __init__(self, api_key: str = None, api_secret: str = None, test_mode: bool = True):
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")
        self.test_mode = test_mode

        if not self.api_key or not self.api_secret:
            logger.warning("BinanceTradingExecutor: BINANCE_API_KEY/SECRET no configurados. Modo simulación.")

        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "User-Agent": "Mozilla/5.0"
        })

    def _sign(self, params: dict) -> dict:
        query_string = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, signed: bool = False, **kwargs):
        url = f"{self.BASE_URL}{path}"
        if signed and self.api_key and self.api_secret:
            kwargs.setdefault("params", {})
            kwargs["params"]["timestamp"] = int(time.time() * 1000)
            kwargs["params"]["recvWindow"] = 5000
            self._sign(kwargs["params"])

        resp = self.session.request(method, url, timeout=10, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def get_balance(self, asset: str = "USDT") -> Optional[float]:
        try:
            data = self._request("GET", "/api/v3/account", signed=True)
            for balance in data.get("balances", []):
                if balance["asset"] == asset:
                    free = float(balance["free"])
                    locked = float(balance["locked"])
                    return free + locked
            return 0.0
        except Exception as e:
            logger.error("get_balance(%s): %s", asset, e)
            return None

    def get_price(self, symbol: str = "USDTARS") -> Optional[float]:
        try:
            data = self._request("GET", f"/api/v3/ticker/price", params={"symbol": symbol})
            return float(data["price"])
        except Exception as e:
            logger.error("get_price(%s): %s", symbol, e)
            return None

    def place_market_order(self, symbol: str, side: str, quote_order_qty: float) -> Optional[dict]:
        if self.test_mode:
            logger.info("SIMULATED %s %s USDT de %s", side, quote_order_qty, symbol)
            return {
                "symbol": symbol,
                "side": side,
                "executed_qty": quote_order_qty,
                "cummulative_quote_qty": quote_order_qty,
                "status": "SIMULATED",
                "order_id": "simulated"
            }

        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quoteOrderQty": quote_order_qty,
        }
        try:
            data = self._request("POST", "/api/v3/order", signed=True, json=params)
            return data
        except Exception as e:
            logger.error("place_market_order: %s", e)
            return None

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[dict]:
        if self.test_mode:
            logger.info("SIMULATED %s %s %s @ %s", side, quantity, symbol, price)
            return {
                "symbol": symbol,
                "side": side,
                "price": price,
                "orig_qty": quantity,
                "status": "SIMULATED",
                "order_id": "simulated"
            }

        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "timeInForce": "GTC",
            "quantity": quantity,
            "price": price,
        }
        try:
            data = self._request("POST", "/api/v3/order", signed=True, json=params)
            return data
        except Exception as e:
            logger.error("place_limit_order: %s", e)
            return None

    def get_order_status(self, symbol: str, order_id: int) -> Optional[dict]:
        try:
            params = {"symbol": symbol, "orderId": order_id}
            return self._request("GET", "/api/v3/order", signed=True, params=params)
        except Exception as e:
            logger.error("get_order_status: %s", e)
            return None

    def cancel_order(self, symbol: str, order_id: int) -> Optional[dict]:
        try:
            params = {"symbol": symbol, "orderId": order_id}
            return self._request("DELETE", "/api/v3/order", signed=True, params=params)
        except Exception as e:
            logger.error("cancel_order: %s", e)
            return None

    def get_account_info(self) -> Optional[dict]:
        try:
            return self._request("GET", "/api/v3/account", signed=True)
        except Exception as e:
            logger.error("get_account_info: %s", e)
            return None
