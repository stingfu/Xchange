import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime
from playwright.async_api import async_playwright
import re

# Create SSL context for API calls
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_coindcx_futures_playwright():
    """Use Playwright to fetch CoinDCX futures prices"""
    
    futures_prices = {}
    
    async with async_playwright() as p:
        # Launch browser in headless mode
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        
        try:
            # Fetch BTC Futures
            print("Fetching BTC Futures from CoinDCX...")
            page = await context.new_page()
            
            # Navigate to BTC futures page
            await page.goto('https://coindcx.com/futures/B-BTC_USDT', wait_until='networkidle')
            await page.wait_for_timeout(3000)  # Wait for JS to load
            
            # Try multiple selectors to find the price
            selectors = [
                '[data-testid="last-price"]',
                '.last-price',
                '.market-price',
                '.current-price',
                '[class*="Price"]',
                '[class*="price"]',
                'span:has-text("$")',
                'div:has-text("$")'
            ]
            
            for selector in selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        text = await element.text_content()
                        if text:
                            text = text.strip()
                            # Look for price pattern
                            if re.match(r'^\$?[\d,]+\.?\d*$', text):
                                price = text.replace('$', '').replace(',', '')
                                try:
                                    price_float = float(price)
                                    if price_float > 10000:  # BTC price check
                                        futures_prices['BTC_FUTURES'] = price
                                        print(f"  Found BTC Futures price: ${price}")
                                        break
                                except:
                                    pass
                    if 'BTC_FUTURES' in futures_prices:
                        break
                except:
                    pass
            
            # Define price patterns for reuse
            price_patterns = [
                r'"last_price"[:\s]*"?([0-9.,]+)"?',
                r'"lastPrice"[:\s]*"?([0-9.,]+)"?',
                r'"price"[:\s]*"?([0-9.,]+)"?',
                r'<meta[^>]*content="([0-9.,]+)"[^>]*property="[^"]*price'
            ]
            
            # Also check page content for price data
            if 'BTC_FUTURES' not in futures_prices:
                content = await page.content()
                
                for pattern in price_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        try:
                            price = match.replace(',', '')
                            price_float = float(price)
                            if price_float > 10000:  # BTC price check
                                futures_prices['BTC_FUTURES'] = price
                                print(f"  Found BTC Futures price in source: ${price}")
                                break
                        except:
                            pass
                    if 'BTC_FUTURES' in futures_prices:
                        break
            
            # Fetch ETH Futures
            print("Fetching ETH Futures from CoinDCX...")
            await page.goto('https://coindcx.com/futures/B-ETH_USDT', wait_until='networkidle')
            await page.wait_for_timeout(5000)  # Give more time for ETH page
            
            for selector in selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        text = await element.text_content()
                        if text:
                            text = text.strip()
                            if re.match(r'^\$?[\d,]+\.?\d*$', text):
                                price = text.replace('$', '').replace(',', '')
                                try:
                                    price_float = float(price)
                                    if 1000 < price_float < 10000:  # ETH price check
                                        futures_prices['ETH_FUTURES'] = price
                                        print(f"  Found ETH Futures price: ${price}")
                                        break
                                except:
                                    pass
                    if 'ETH_FUTURES' in futures_prices:
                        break
                except:
                    pass
            
            # Check page content for ETH price
            if 'ETH_FUTURES' not in futures_prices:
                content = await page.content()
                for pattern in price_patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        try:
                            price = match.replace(',', '')
                            price_float = float(price)
                            if 1000 < price_float < 10000:  # ETH price check
                                futures_prices['ETH_FUTURES'] = price
                                print(f"  Found ETH Futures price in source: ${price}")
                                break
                        except:
                            pass
                    if 'ETH_FUTURES' in futures_prices:
                        break
            
        except Exception as e:
            print(f"Playwright error: {e}")
        
        finally:
            await browser.close()
    
    return futures_prices

async def fetch_exchange_prices():
    """Fetch prices from exchanges via API"""
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        bybit_prices = {}
        coindcx_prices = {}
        
        # Bybit API
        try:
            base_url = "https://api.bybit.com"
            
            endpoints = [
                ("spot", "BTCUSDT", "BTC_SPOT"),
                ("spot", "ETHUSDT", "ETH_SPOT"),
                ("linear", "BTCUSDT", "BTC_PERP"),
                ("linear", "ETHUSDT", "ETH_PERP")
            ]
            
            for category, symbol, key in endpoints:
                url = f"{base_url}/v5/market/tickers?category={category}&symbol={symbol}"
                async with session.get(url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        item = data['result']['list'][0]
                        bybit_prices[key] = item.get('lastPrice')
                        if category == "linear":
                            bybit_prices[key.replace('PERP', 'FUNDING')] = item.get('fundingRate')
        
        except Exception as e:
            print(f"Bybit error: {e}")
        
        # CoinDCX API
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
            print(f"CoinDCX error: {e}")
        
        return bybit_prices, coindcx_prices

async def main():
    print("\n" + "="*70)
    print(f"FETCHING CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Fetch API prices
    bybit_prices, coindcx_prices = await fetch_exchange_prices()
    
    # Fetch CoinDCX futures using Playwright
    print("\nFetching CoinDCX Futures (using browser automation)...")
    futures_prices = await fetch_coindcx_futures_playwright()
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
    print(f"BTC Futures:    ${coindcx_prices.get('BTC_FUTURES', 'Check website')}")
    print(f"ETH Futures:    ${coindcx_prices.get('ETH_FUTURES', 'Check website')}")
    
    if not futures_prices:
        print("\n" + "*"*70)
        print("Note: CoinDCX futures prices couldn't be fetched automatically.")
        print("Please visit the following URLs to view current prices:")
        print("  BTC Futures: https://coindcx.com/futures/B-BTC_USDT")
        print("  ETH Futures: https://coindcx.com/futures/B-ETH_USDT")
        print("*"*70)
    
    print("\n" + "="*70)

if __name__ == "__main__":
    asyncio.run(main())