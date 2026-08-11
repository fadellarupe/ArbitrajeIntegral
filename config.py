# ArbitrajeIntegral/config.py
"""
Configuración centralizada del proyecto.
Las constantes de negocio viven aquí; las variables de entorno se cargan via .env.
"""

import os

# ── Seguridad y Filtros (Estándar ADA) ──────────────────────────────
MIN_REPUTATION = float(os.getenv("MIN_REPUTATION", "98.0"))
MIN_ORDERS_PRO = int(os.getenv("MIN_ORDERS_PRO", "350"))
MIN_ORDERS_BASIC = int(os.getenv("MIN_ORDERS_BASIC", "100"))
MAX_RELEASE_TIME = int(os.getenv("MAX_RELEASE_TIME", "15"))

# ── Comisiones Reales (Merchant Bronce) ─────────────────────────────
BINANCE_MAKER_FEE = float(os.getenv("BINANCE_MAKER_FEE", "0.0016"))
BINANCE_TAKER_FEE_FIXED = float(os.getenv("BINANCE_TAKER_FEE_FIXED", "0.05"))
BINANCE_P2P_COMMISSION_RATE = float(os.getenv("BINANCE_P2P_COMMISSION_RATE", "0.002"))

# ── Parámetros de "Pesca" ───────────────────────────────────────────
DEEP_SCAN_PAGES = int(os.getenv("DEEP_SCAN_PAGES", "10"))
MIN_SPREAD_ARS = float(os.getenv("MIN_SPREAD_ARS", "5.0"))

# ── Regla de Oro (Academia de Arbitraje) ────────────────────────────
MIN_SPREAD_GOLDEN_RULE = float(os.getenv("MIN_SPREAD_GOLDEN_RULE", "10.80"))

# ── Precios Competitivos ────────────────────────────────────────────
AD_PRICE_DELTA = float(os.getenv("AD_PRICE_DELTA", "0.50"))

# ── Umbrales de Alerta ──────────────────────────────────────────────
THRESHOLD_ARS = float(os.getenv("THRESHOLD_ARS", "100000.0"))
THRESHOLD_USDT = float(os.getenv("THRESHOLD_USDT", "100.0"))

# ── Modo Simulación ─────────────────────────────────────────────────
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

# ── Logging ─────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/arbitraje.log")
