import time
import asyncio
import sys
import os

# Add parent dir to path to import local modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scrapers.binance import BinanceP2PScraper
from scrapers.bybit import BybitP2PScraper
from scrapers.okx import OKXP2PScraper

def measure_scraper(name, scraper):
    print(f"--- Measuring {name} ---")
    start = time.time()
    buy_ads = scraper.fetch_ads("BUY", pages=1)
    end = time.time()
    print(f"{name} BUY (1 page): {end - start:.2f}s, found {len(buy_ads)} ads")
    
    start = time.time()
    sell_ads = scraper.fetch_ads("SELL", pages=1)
    end = time.time()
    print(f"{name} SELL (1 page): {end - start:.2f}s, found {len(sell_ads)} ads")
    print()

def main():
    binance = BinanceP2PScraper()
    bybit = BybitP2PScraper()
    okx = OKXP2PScraper()
    
    measure_scraper("Binance", binance)
    measure_scraper("Bybit", bybit)
    measure_scraper("OKX", okx)
    
    # Measure Binance with multiple pages to check for sequential vs parallel
    print("--- Measuring Binance multiple pages ---")
    start = time.time()
    binance.fetch_ads("BUY", pages=5)
    end = time.time()
    print(f"Binance BUY (5 pages): {end - start:.2f}s")

if __name__ == "__main__":
    main()
