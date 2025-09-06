import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime
from bs4 import BeautifulSoup
import re

# Create SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_coindcx_futures_web():
    """Scrape CoinDCX futures prices from their web platform"""
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        futures_prices = {}
        
        # Headers to mimic a browser request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        
        # Try to fetch BTC futures page
        btc_url = "https://coindcx.com/futures/B-BTC_USDT"
        eth_url = "https://coindcx.com/futures/B-ETH_USDT"
        
        try:
            # Fetch BTC futures
            async with session.get(btc_url, headers=headers) as resp:
                if resp.status == 200:
                    html = await resp.text()
                    
                    # Try to find price in the HTML
                    # Look for patterns like price data in JSON or specific elements
                    
                    # Method 1: Look for JSON data in script tags
                    price_pattern = r'"last_price"[:\s]*"?([0-9.,]+)"?'
                    match = re.search(price_pattern, html)
                    if match:
                        futures_prices['BTC_FUTURES'] = match.group(1)
                    
                    # Method 2: Look for window.__INITIAL_STATE__ or similar
                    state_pattern = r'window\.__INITIAL_STATE__\s*=\s*({.*?});'
                    state_match = re.search(state_pattern, html, re.DOTALL)
                    if state_match:
                        try:
                            state_data = json.loads(state_match.group(1))
                            # Navigate through the state to find price
                            if 'market' in state_data:
                                futures_prices['BTC_FUTURES'] = state_data.get('market', {}).get('last_price', 'N/A')
                        except:
                            pass
                    
                    # Method 3: Parse with BeautifulSoup
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Look for price in meta tags
                    meta_price = soup.find('meta', {'property': 'product:price:amount'})
                    if meta_price:
                        futures_prices['BTC_FUTURES'] = meta_price.get('content', 'N/A')
                    
                    # Look for price in specific divs/spans
                    price_elements = soup.find_all(['div', 'span'], class_=re.compile(r'price|rate|last', re.I))
                    for elem in price_elements[:10]:  # Check first 10 elements
                        text = elem.get_text().strip()
                        if re.match(r'^\$?[0-9,]+\.?[0-9]*$', text):
                            if 'BTC_FUTURES' not in futures_prices:
                                futures_prices['BTC_FUTURES'] = text.replace('$', '').replace(',', '')
                                break
                    
                    print(f"BTC Futures page loaded (Status: {resp.status})")
                else:
                    print(f"Failed to load BTC futures page: {resp.status}")
            
            # Fetch ETH futures
            async with session.get(eth_url, headers=headers) as resp:
                if resp.status == 200:
                    html = await resp.text()
                    
                    # Similar parsing for ETH
                    price_pattern = r'"last_price"[:\s]*"?([0-9.,]+)"?'
                    match = re.search(price_pattern, html)
                    if match:
                        futures_prices['ETH_FUTURES'] = match.group(1)
                    
                    soup = BeautifulSoup(html, 'html.parser')
                    price_elements = soup.find_all(['div', 'span'], class_=re.compile(r'price|rate|last', re.I))
                    for elem in price_elements[:10]:
                        text = elem.get_text().strip()
                        if re.match(r'^\$?[0-9,]+\.?[0-9]*$', text):
                            if 'ETH_FUTURES' not in futures_prices:
                                futures_prices['ETH_FUTURES'] = text.replace('$', '').replace(',', '')
                                break
                    
                    print(f"ETH Futures page loaded (Status: {resp.status})")
                else:
                    print(f"Failed to load ETH futures page: {resp.status}")
                    
        except Exception as e:
            print(f"Error fetching futures from web: {e}")
        
        # Try alternative API endpoint that might work
        try:
            # Sometimes the web app makes API calls we can use
            api_url = "https://coindcx.com/api/futures/ticker"
            async with session.get(api_url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for item in data:
                        if item.get('symbol') == 'B-BTC_USDT':
                            futures_prices['BTC_FUTURES_API'] = item.get('last_price', 'N/A')
                        elif item.get('symbol') == 'B-ETH_USDT':
                            futures_prices['ETH_FUTURES_API'] = item.get('last_price', 'N/A')
        except:
            pass
        
        return futures_prices

async def fetch_all_prices():
    """Fetch prices from both Bybit API and CoinDCX"""
    base_url = "https://api.bybit.com"
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        # Bybit prices
        bybit_prices = {}
        try:
            # BTC spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    bybit_prices['BTC_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
            
            # ETH spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    bybit_prices['ETH_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
            
            # BTC perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    bybit_prices['BTC_PERP'] = data['result']['list'][0].get('lastPrice', 'N/A')
                    bybit_prices['BTC_FUNDING'] = data['result']['list'][0].get('fundingRate', 'N/A')
            
            # ETH perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    bybit_prices['ETH_PERP'] = data['result']['list'][0].get('lastPrice', 'N/A')
                    bybit_prices['ETH_FUNDING'] = data['result']['list'][0].get('fundingRate', 'N/A')
        except Exception as e:
            print(f"Bybit error: {e}")
        
        # CoinDCX spot prices from API
        coindcx_prices = {}
        try:
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                for ticker in data:
                    market = ticker.get('market', '')
                    if market == 'BTCUSDT':
                        coindcx_prices['BTC_SPOT'] = ticker.get('last_price', 'N/A')
                    elif market == 'ETHUSDT':
                        coindcx_prices['ETH_SPOT'] = ticker.get('last_price', 'N/A')
        except Exception as e:
            print(f"CoinDCX API error: {e}")
        
        # Get futures prices from web scraping
        futures_prices = await fetch_coindcx_futures_web()
        coindcx_prices.update(futures_prices)
        
        return bybit_prices, coindcx_prices

async def main():
    print("\n" + "="*70)
    print(f"FETCHING PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    print("\nAttempting to fetch CoinDCX futures from web platform...")
    
    bybit_prices, coindcx_prices = await fetch_all_prices()
    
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
    print(f"BTC Futures:    ${coindcx_prices.get('BTC_FUTURES', 'Check manually')}")
    print(f"ETH Futures:    ${coindcx_prices.get('ETH_FUTURES', 'Check manually')}")
    
    if 'BTC_FUTURES_API' in coindcx_prices:
        print(f"\nAlternative API found:")
        print(f"BTC Futures:    ${coindcx_prices.get('BTC_FUTURES_API', 'N/A')}")
        print(f"ETH Futures:    ${coindcx_prices.get('ETH_FUTURES_API', 'N/A')}")

if __name__ == "__main__":
    asyncio.run(main())