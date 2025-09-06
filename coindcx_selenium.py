import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
import re

# Create SSL context for regular API calls
ssl_context = ssl.create_default_context(cafile=certifi.where())

def fetch_coindcx_futures_selenium():
    """Use Selenium to fetch CoinDCX futures prices from web pages"""
    
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Run in background
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
    
    futures_prices = {}
    
    try:
        # Initialize the driver
        driver = webdriver.Chrome(options=chrome_options)
        wait = WebDriverWait(driver, 10)
        
        # Fetch BTC Futures
        print("Fetching BTC Futures from CoinDCX...")
        driver.get("https://coindcx.com/futures/B-BTC_USDT")
        time.sleep(3)  # Wait for JavaScript to load
        
        try:
            # Try different possible selectors for the price
            price_selectors = [
                "//span[contains(@class, 'price')]",
                "//div[contains(@class, 'last-price')]",
                "//div[contains(@class, 'market-price')]",
                "//span[contains(@class, 'last')]",
                "//div[contains(@class, 'current-price')]",
                "//*[contains(text(), '$')]",
                "//div[@class='styles__LastPrice-sc-1h1zqz-2']",
                "//span[@class='styles__Price-sc-1h1zqz-3']"
            ]
            
            for selector in price_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        # Look for price pattern (number with optional $ and commas)
                        if re.match(r'^\$?[\d,]+\.?\d*$', text) and len(text) > 4:
                            price = text.replace('$', '').replace(',', '')
                            if float(price) > 10000:  # BTC price should be > 10000
                                futures_prices['BTC_FUTURES'] = price
                                print(f"  Found BTC Futures price: ${price}")
                                break
                    if 'BTC_FUTURES' in futures_prices:
                        break
                except:
                    pass
            
            # Also check page source for price data
            if 'BTC_FUTURES' not in futures_prices:
                page_source = driver.page_source
                # Look for price in JSON data
                price_pattern = r'"last_price"[:\s]*["\']?([\d.]+)["\']?'
                match = re.search(price_pattern, page_source)
                if match:
                    futures_prices['BTC_FUTURES'] = match.group(1)
                    print(f"  Found BTC Futures price in source: ${match.group(1)}")
            
            # Try to find funding rate
            funding_pattern = r'"funding_rate"[:\s]*["\']?([\d.-]+)["\']?'
            funding_match = re.search(funding_pattern, driver.page_source)
            if funding_match:
                futures_prices['BTC_FUNDING'] = funding_match.group(1)
        
        except Exception as e:
            print(f"  Error fetching BTC futures: {e}")
        
        # Fetch ETH Futures
        print("Fetching ETH Futures from CoinDCX...")
        driver.get("https://coindcx.com/futures/B-ETH_USDT")
        time.sleep(3)  # Wait for JavaScript to load
        
        try:
            for selector in price_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    for elem in elements:
                        text = elem.text.strip()
                        if re.match(r'^\$?[\d,]+\.?\d*$', text) and len(text) > 3:
                            price = text.replace('$', '').replace(',', '')
                            if float(price) > 1000 and float(price) < 10000:  # ETH price range
                                futures_prices['ETH_FUTURES'] = price
                                print(f"  Found ETH Futures price: ${price}")
                                break
                    if 'ETH_FUTURES' in futures_prices:
                        break
                except:
                    pass
            
            # Check page source for ETH price
            if 'ETH_FUTURES' not in futures_prices:
                page_source = driver.page_source
                price_pattern = r'"last_price"[:\s]*["\']?([\d.]+)["\']?'
                match = re.search(price_pattern, page_source)
                if match:
                    futures_prices['ETH_FUTURES'] = match.group(1)
                    print(f"  Found ETH Futures price in source: ${match.group(1)}")
            
            # Try to find funding rate
            funding_pattern = r'"funding_rate"[:\s]*["\']?([\d.-]+)["\']?'
            funding_match = re.search(funding_pattern, driver.page_source)
            if funding_match:
                futures_prices['ETH_FUNDING'] = funding_match.group(1)
        
        except Exception as e:
            print(f"  Error fetching ETH futures: {e}")
        
    except Exception as e:
        print(f"Selenium error: {e}")
        print("Note: Chrome/Chromium driver may need to be installed")
    
    finally:
        try:
            driver.quit()
        except:
            pass
    
    return futures_prices

async def fetch_exchange_prices():
    """Fetch prices from Bybit API and CoinDCX API"""
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        bybit_prices = {}
        coindcx_prices = {}
        
        # Fetch Bybit prices
        try:
            base_url = "https://api.bybit.com"
            
            # BTC spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0:
                    bybit_prices['BTC_SPOT'] = data['result']['list'][0].get('lastPrice')
            
            # ETH spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0:
                    bybit_prices['ETH_SPOT'] = data['result']['list'][0].get('lastPrice')
            
            # BTC perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0:
                    bybit_prices['BTC_PERP'] = data['result']['list'][0].get('lastPrice')
                    bybit_prices['BTC_FUNDING'] = data['result']['list'][0].get('fundingRate')
            
            # ETH perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0:
                    bybit_prices['ETH_PERP'] = data['result']['list'][0].get('lastPrice')
                    bybit_prices['ETH_FUNDING'] = data['result']['list'][0].get('fundingRate')
        
        except Exception as e:
            print(f"Bybit API error: {e}")
        
        # Fetch CoinDCX spot prices
        try:
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                for ticker in data:
                    market = ticker.get('market', '')
                    if market == 'BTCUSDT':
                        coindcx_prices['BTC_SPOT'] = ticker.get('last_price')
                    elif market == 'ETHUSDT':
                        coindcx_prices['ETH_SPOT'] = ticker.get('last_price')
        
        except Exception as e:
            print(f"CoinDCX API error: {e}")
        
        return bybit_prices, coindcx_prices

async def main():
    print("\n" + "="*70)
    print(f"FETCHING CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Fetch API prices
    bybit_prices, coindcx_prices = await fetch_exchange_prices()
    
    # Fetch CoinDCX futures using Selenium
    print("\nFetching CoinDCX Futures (this may take a moment)...")
    futures_prices = fetch_coindcx_futures_selenium()
    
    # Add futures prices to coindcx_prices
    coindcx_prices.update(futures_prices)
    
    # Display results
    print("\n" + "="*70)
    print("LIVE CRYPTO PRICES")
    print("="*70)
    
    print("\nBYBIT EXCHANGE:")
    print("-"*35)
    print(f"BTC Spot:       ${bybit_prices.get('BTC_SPOT', 'N/A')}")
    print(f"ETH Spot:       ${bybit_prices.get('ETH_SPOT', 'N/A')}")
    print(f"BTC Perpetual:  ${bybit_prices.get('BTC_PERP', 'N/A')}")
    print(f"ETH Perpetual:  ${bybit_prices.get('ETH_PERP', 'N/A')}")
    print(f"BTC Funding:    {bybit_prices.get('BTC_FUNDING', 'N/A')}")
    print(f"ETH Funding:    {bybit_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("\nCOINDCX EXCHANGE:")
    print("-"*35)
    print(f"BTC Spot:       ${coindcx_prices.get('BTC_SPOT', 'N/A')}")
    print(f"ETH Spot:       ${coindcx_prices.get('ETH_SPOT', 'N/A')}")
    print(f"BTC Futures:    ${coindcx_prices.get('BTC_FUTURES', 'N/A')}")
    print(f"ETH Futures:    ${coindcx_prices.get('ETH_FUTURES', 'N/A')}")
    if 'BTC_FUNDING' in coindcx_prices:
        print(f"BTC Funding:    {coindcx_prices.get('BTC_FUNDING', 'N/A')}")
    if 'ETH_FUNDING' in coindcx_prices:
        print(f"ETH Funding:    {coindcx_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("="*70)

if __name__ == "__main__":
    asyncio.run(main())