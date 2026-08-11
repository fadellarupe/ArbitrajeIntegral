# ArbitrajeIntegral/test_integration.py
import asyncio
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.binance import BinanceP2PScraper
from engine.decision_engine import DecisionEngine
from portfolio.inventory import InventoryManager
import litellm

load_dotenv()

async def test_scrapers():
    print("--- 1. Probando Scraper Binance ---")
    scraper = BinanceP2PScraper()
    try:
        buy_ads = scraper.fetch_ads("BUY", pages=1)
        print(f"[OK] Binance BUY Ads: {len(buy_ads)} encontrados. Top 1: {buy_ads[0]['price'] if buy_ads else 'N/A'}")
        return buy_ads
    except Exception as e:
        print(f"[ERROR] Scraper Binance falló: {e}")
        return None

def test_roi_logic():
    print("\n--- 2. Probando Lógica de ROI ---")
    engine = DecisionEngine()
    res_taker = engine.calculate_net_roi(1492, 1495, 100, is_taker=True)
    print(f"[TAKER] Spread: $3. Profit: {res_taker['profit_ars']} ARS. ROI: {res_taker['roi_pct']}%")

    res_maker = engine.calculate_net_roi(1492, 1495, 100, is_taker=False)
    print(f"[MAKER] Spread: $3. Profit: {res_maker['profit_ars']} ARS. ROI: {res_maker['roi_pct']}%")

    if res_taker['profit_ars'] == 300.0:
        print("[OK] Lógica Taker correcta (300 ARS ganancia bruta).")
    else:
        print(f"[ERROR] Lógica Taker falló. Esperado 300, obtenido {res_taker['profit_ars']}")

async def test_ai_gemini():
    print("\n--- 3. Probando Gemini 2.0 Flash (LiteLLM) ---")
    model = "gemini/gemini-2.0-flash-exp"
    try:
        response = await asyncio.to_thread(
            litellm.completion,
            model=model,
            messages=[{"role": "user", "content": "Responde solo 'OK'"}],
            api_key=os.getenv("GEMINI_API_KEY"),
            timeout=15
        )
        print(f"[OK] Gemini respondió: {response.choices[0].message.content}")
    except Exception as e:
        print(f"[WARN] Gemini falló: {e}")

async def test_bybit_scraper():
    print("\n--- 4. Probando Scraper Bybit ---")
    from scrapers.bybit import BybitP2PScraper
    scraper = BybitP2PScraper()
    try:
        sell_ads = scraper.fetch_ads("SELL", pages=1)
        print(f"[OK] Bybit SELL Ads: {len(sell_ads)} encontrados. Top 1: {sell_ads[0]['price'] if sell_ads else 'N/A'}")
    except Exception as e:
        print(f"[WARN] Bybit falló: {e}")

async def test_okx_scraper():
    print("\n--- 5. Probando Scraper OKX ---")
    from scrapers.okx import OKXP2PScraper
    scraper = OKXP2PScraper()
    try:
        buy_ads = scraper.fetch_ads("BUY", pages=1)
        print(f"[OK] OKX BUY Ads: {len(buy_ads)} encontrados. Top 1: {buy_ads[0]['price'] if buy_ads else 'N/A'}")
    except Exception as e:
        print(f"[WARN] OKX falló: {e}")

async def main():
    print("PRUEBA DE INTEGRACIÓN")
    await test_scrapers()
    await test_bybit_scraper()
    await test_okx_scraper()
    test_roi_logic()
    await test_ai_gemini()
    print("\n--- PRUEBA FINALIZADA ---")

if __name__ == "__main__":
    asyncio.run(main())
