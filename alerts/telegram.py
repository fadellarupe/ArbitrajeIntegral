# ArbitrajeIntegral/alerts/telegram.py
import os
import requests
from utils.logger import get_logger

logger = get_logger(__name__)

class TelegramNotifier:
    def __init__(self, token: str = None, chat_id: str = None):
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", "")
        self.base_url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        self._active = bool(self.token and self.chat_id)
        if not self._active:
            logger.warning("TelegramNotifier: TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID no configurados")

    @property
    def active(self) -> bool:
        return self._active

    def send_alert(self, message: str) -> bool:
        if not self._active:
            logger.info("Telegram SIMULATED: %s...", message[:120])
            return False
        try:
            resp = requests.post(self.base_url, data={
                "chat_id": self.chat_id,
                "text": message,
                "disable_web_page_preview": True,
            }, timeout=10)
            resp.raise_for_status()
            logger.info("Alerta enviada: %s...", message[:60])
            return True
        except Exception as e:
            logger.error("Telegram send falló: %s", e)
            return False

    def notify_low_stock(self, platform: str, asset: str, current_val: float, threshold: float) -> bool:
        msg = (f"⚠️ LIQUIDEZ CRÍTICA\n"
               f"Plataforma: {platform}\n"
               f"Activo: {asset}\n"
               f"Saldo actual: {current_val}\n"
               f"Umbral mínimo: {threshold}")
        return self.send_alert(msg)
