# ArbitrajeIntegral/dashboard/server.py
import os
import sys
import json
import logging
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import uvicorn
from dotenv import load_dotenv
import litellm

load_dotenv()

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from portfolio.inventory import InventoryManager
from portfolio.movements import MovementLogger
from scrapers.binance import BinanceP2PScraper
from scrapers.bybit import BybitP2PScraper
from scrapers.okx import OKXP2PScraper
from engine.decision_engine import DecisionEngine
from engine.trading_executor import BinanceTradingExecutor
from state.state_registry import state_registry
from analytics.bq_client import BigQueryManager
from alerts.telegram import TelegramNotifier
from utils.logger import setup_logger, get_logger

import config

setup_logger(level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO))
logger = get_logger(__name__)

# Instanciar Scrapers
binance_scraper = BinanceP2PScraper()
bybit_scraper = BybitP2PScraper()
okx_scraper = OKXP2PScraper()

# Instanciar Managers
inv_manager = InventoryManager()
mov_logger = MovementLogger()
engine = DecisionEngine(inv_manager)
bq_manager = BigQueryManager()
notifier = TelegramNotifier()
trading_executor = BinanceTradingExecutor(test_mode=config.DRY_RUN)

# --- BUCLES DE MONITOREO CONCURRENTE ---

async def run_exchange_loop(name: str, scraper, interval: int):
    logger.info("Iniciando bucle concurrente %s P2P...", name)
    while True:
        try:
            buy_ads = await asyncio.to_thread(scraper.fetch_ads, "BUY", pages=1)
            sell_ads = await asyncio.to_thread(scraper.fetch_ads, "SELL", pages=1)
            state_registry.update_exchange(name, buy_ads, sell_ads, "Activo")

            if buy_ads and sell_ads:
                best_buy = buy_ads[0]['price']
                best_sell = sell_ads[0]['price']
                spread = best_buy - best_sell
                await asyncio.to_thread(bq_manager.log_market_data, spread, best_buy, best_sell, name)

        except Exception as e:
            state_registry.update_status(name, f"Error: {e}")
            logger.error("%s loop: %s", name, e)
        await asyncio.sleep(interval)

async def run_alert_and_stock_check():
    logger.info("Iniciando bucle de alertas y stock...")
    while True:
        try:
            state = state_registry.get_state()
            opportunities = engine.get_all_opportunities(state)
            if opportunities:
                best = opportunities[0]
                if best["roi_pct"] >= 0.8:
                    msg = f"OPORTUNIDAD {best['type']}: {best['buy_exchange']} -> {best['sell_exchange']} | ROI: {best['roi_pct']}% | Spread: ${best['spread_bruto']}"
                    await asyncio.to_thread(notifier.send_alert, msg)

            stock = inv_manager.get_stock()
            for platform, assets in stock.items():
                if platform == "last_update": continue
                for asset, val in assets.items():
                    threshold = config.THRESHOLD_ARS if asset == "ARS" else config.THRESHOLD_USDT
                    if val < threshold:
                        await asyncio.to_thread(notifier.notify_low_stock, platform, asset, val, threshold)

        except Exception as e:
            logger.error("Alert loop: %s", e)
        await asyncio.sleep(60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    exchanges = [
        ("Binance", binance_scraper, 12),
        ("Bybit", bybit_scraper, 20),
        ("OKX", okx_scraper, 20),
    ]
    bg_tasks = [
        asyncio.create_task(run_exchange_loop(name, scraper, interval))
        for name, scraper, interval in exchanges
    ]
    bg_tasks.append(asyncio.create_task(run_alert_and_stock_check()))
    yield
    for task in bg_tasks:
        task.cancel()
    await asyncio.gather(*bg_tasks, return_exceptions=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = FastAPI(lifespan=lifespan)
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# --- CONFIGURACIÓN DE IA ---
MD_PATH = Path(os.getenv("ARBITRAJE_KB_PATH", ""))
if not MD_PATH.exists():
    MD_PATH = Path(__file__).resolve().parent.parent / "docs" / "kb"
    MD_PATH.mkdir(parents=True, exist_ok=True)

def load_md_rules():
    files = ["ESTRATEGIA.md", "GESTION_RIESGO.md", "ERRORES_FRECUENTES.md"]
    return {f: (MD_PATH / f).read_text(encoding="utf-8") for f in files if (MD_PATH / f).exists()}

@app.get("/", response_class=HTMLResponse)
async def read_item(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/api/dashboard_data")
async def get_dashboard_data():
    inv_manager.stock = inv_manager._load()
    stock = inv_manager.get_stock()
    unified_state = state_registry.get_state()
    
    if not unified_state["Binance"]["buy_ads"] or not unified_state["Binance"]["sell_ads"]:
        try:
            buy_ads = binance_scraper.fetch_ads("BUY", pages=1)
            sell_ads = binance_scraper.fetch_ads("SELL", pages=1)
            state_registry.update_exchange("Binance", buy_ads, sell_ads, "Activo")
            unified_state = state_registry.get_state()
        except Exception as e:
            logger.warning("Inicialización síncrona fallida: %s", e)

    binance_buy = unified_state["Binance"]["buy_ads"]
    binance_sell = unified_state["Binance"]["sell_ads"]
    best_buy = binance_buy[0] if binance_buy else None
    best_sell = binance_sell[0] if binance_sell else None
    ref_price = best_buy['price'] if best_buy else 1000.0
    
    total_ars = 0.0
    total_usdt_equiv = 0.0
    for platform, assets in stock.items():
        if platform == "last_update": continue
        total_ars += assets.get("ARS", 0.0)
        total_ars += assets.get("USDT", 0.0) * ref_price
        total_usdt_equiv += assets.get("USDT", 0.0)
        total_usdt_equiv += assets.get("ARS", 0.0) / ref_price

    opportunities = engine.get_all_opportunities(unified_state)
    if opportunities:
        best_opp = opportunities[0]
        if best_opp["roi_pct"] > 0:
            best_buy = best_opp["best_buy_ad"]
            best_sell = best_opp["best_sell_ad"]

    return {
        "stock": stock,
        "buy_ads": binance_buy[:10],
        "sell_ads": binance_sell[:10],
        "best_buy": best_buy,
        "best_sell": best_sell,
        "unified_state": unified_state,
        "opportunities": opportunities,
        "metrics": {
            "total_ars": round(total_ars, 2),
            "total_usdt": round(total_usdt_equiv, 2),
            "spread": round(best_buy['price'] - best_sell['price'], 2) if best_buy and best_sell else 0,
            "ref_price": ref_price,
            "min_spread": config.MIN_SPREAD_GOLDEN_RULE
        },
        "movements": [m for m in mov_logger.get_recent(limit=100) if m.get("type") in ["COMPRA", "VENTA", "TRADE"]]
    }

@app.get("/api/ai_verdict")
async def get_ai_verdict(provider: str = "auto"):
    data = await get_dashboard_data()
    rules = load_md_rules()
    
    system_instruction = f"""
    ESTABLECER ROL: Eres "ArbitrajeIntegral-Core", un motor de inferencia lógica basado en Visual FoxPro/VB. Tu misión es auditar el mercado P2P.
    
    REGLAS DE NEGOCIO (Academia de Arbitraje):
    1. UMBRAL DE PROFIT: El spread neto (Precio Venta - Precio Compra - 0.40% Fees) DEBE ser > $10.80 ARS.
    2. LÓGICA DE POSICIONAMIENTO: No compitas por $0.01 si el margen es bajo. Si el spread es menor al umbral, tu sugerencia es "PESCA" (lejos del Top 1).
    3. PRIORIDAD DE ACCIÓN: 
       - Si Stock USDT > 10 -> Objetivo primordial: VENDER.
       - Si Saldo ARS > 50,000 -> Objetivo primordial: COMPRAR.
    
    CONTEXTO ESTRATÉGICO ({MD_PATH}):
    - ESTRATEGIA: {rules.get('ESTRATEGIA.md')}
    - RIESGO: {rules.get('GESTION_RIESGO.md')}
    - ERRORES: {rules.get('ERRORES_FRECUENTES.md')}

    DATOS MULTI-EXCHANGE ACTUALES (Binance, Bybit, OKX):
    - SALDOS: {json.dumps(data['stock'])}
    - OPORTUNIDADES DETECTADAS (ordenadas por ROI): {json.dumps(data['opportunities'][:5])}
    """

    user_prompt = """
    PROCESO DE PENSAMIENTO (CADENA DE LÓGICA MULTI-EXCHANGE):
    A) Identificar qué exchange ofrece la mejor compra y cuál la mejor venta según las oportunidades detectadas.
    B) Sugerir en qué exchange conviene COMPRAR y en cuál VENDER para maximizar spread y minimizar comisiones.
    C) Evaluar el "Spread Neto Real" de la mejor oportunidad cruzada.
    D) SI Spread < $10.80 -> Sugerir precio de PESCA en el exchange ideal.
    E) SI Spread > $10.80 -> Sugerir precio de COMPETENCIA (EJECUTAR en las puntas indicadas).

    RESPUESTA REQUERIDA (JSON PURO):
    {
      "estado": "PESCA | EJECUTAR | STAY",
      "sugerencia_compra": { "precio": 0.00, "exchange": "NombreExchange", "vs_top1": "diff" },
      "sugerencia_venta": { "precio": 0.00, "exchange": "NombreExchange", "vs_top1": "diff" },
      "spread_neto": 0.00,
      "alerta": "msg/null (indicar si hay stock insuficiente en la wallet de origen para realizar el cruce)",
      "sintesis": "Explicación breve de la oportunidad cruzada seleccionada (ej: Comprar en Bybit y vender en Binance)."
    }
    """

    model_map = {
        "gemini": "gemini/gemini-2.0-flash-exp",
        "nvidia": "nvidia_nim/meta/llama-3.1-8b-instruct",
    }

    auto_models = [
        "gemini/gemini-2.0-flash-exp",
        "nvidia_nim/meta/llama-3.1-8b-instruct",
    ]
    target_model = model_map.get(provider)
    models_to_try = [target_model] if target_model else auto_models

    for model_name in models_to_try:
        try:
            logger.debug("Intentando LiteLLM con modelo: %s...", model_name)

            kwargs = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_prompt}
                ],
                "response_format": {"type": "json_object"},
                "timeout": 15
            }

            if "gemini" in model_name:
                kwargs["api_key"] = os.getenv("GEMINI_API_KEY")
            elif "nvidia" in model_name:
                kwargs["api_key"] = os.getenv("NVIDIA_NIM_API_KEY")

            response = await asyncio.to_thread(litellm.completion, **kwargs)
            res_content = response.choices[0].message.content
            res = json.loads(res_content)
            res["fuente"] = f"LiteLLM ({model_name})"
            return res
        except Exception as e:
            logger.warning("Falló modelo %s: %s", model_name, e)
            continue
    return {"error": "Todos los modelos de IA fallaron tras los reintentos"}

@app.post("/api/execute_trade")
async def execute_trade(trade_type: str, usdt_amount: float, ars_amount: float, usdt_platform: str, ars_platform: str, timestamp: str = None):
    if trade_type not in ["COMPRA", "VENTA"]: return {"error": "Tipo de trade inválido"}
    if usdt_amount <= 0 or ars_amount <= 0: return {"error": "Montos deben ser positivos"}
    success = inv_manager.execute_trade(trade_type, usdt_amount, ars_amount, usdt_platform, ars_platform, timestamp)
    return {"success": success}

@app.post("/api/delete_wallet")
async def delete_wallet(platform: str):
    if not platform: return {"error": "Plataforma requerida"}
    success = inv_manager.delete_platform(platform)
    return {"success": success}

@app.post("/api/update_stock")
async def update_stock(platform: str, asset: str, amount: float, op: str = "SET"):
    if asset not in ["ARS", "USDT"]: return {"error": "Activo no soportado"}
    if op not in ["SET", "ADD"]: return {"error": "Operación no soportada"}
    success = inv_manager.update_balance(platform, asset, amount, operation=op)
    return {"success": success}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
