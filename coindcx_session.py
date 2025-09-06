import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime
import re

# Create SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_coindcx_with_session():
    """Fetch CoinDCX futures by mimicking browser behavior"""
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        futures_prices = {}
        
        # Headers to mimic browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"macOS"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1'
        }
        
        # First, get the main page to establish session
        try:
            print("Establishing session with CoinDCX...")
            async with session.get("https://coindcx.com", headers=headers) as resp:
                cookies = resp.cookies
                print(f"  Session established (Status: {resp.status})")
        except Exception as e:
            print(f"  Session error: {e}")
        
        # Now try to access the futures pages and their API endpoints
        print("\nTrying CoinDCX internal API endpoints...")
        
        # Possible API endpoints that the frontend might use
        api_endpoints = [
            ("https://api.coindcx.com/exchange/ticker", None),
            ("https://api.coindcx.com/exchange/v1/markets/details", None),
            ("https://api.coindcx.com/market_data/orderbook?pair=B-BTC_USDT", "B-BTC_USDT"),
            ("https://api.coindcx.com/market_data/trade?pair=B-BTC_USDT", "B-BTC_USDT"),
            ("https://coindcx.com/api/ticker?market=B-BTC_USDT", "B-BTC_USDT"),
            ("https://api.coindcx.com/api/v1/ticker", None)
        ]
        
        for endpoint, market_filter in api_endpoints:
            try:
                api_headers = headers.copy()
                api_headers['Accept'] = 'application/json, text/plain, */*'
                api_headers['Referer'] = 'https://coindcx.com/'
                
                async with session.get(endpoint, headers=api_headers, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        
                        if isinstance(data, list):
                            # Look through all tickers
                            for ticker in data:
                                market = ticker.get('market', ticker.get('pair', ''))
                                
                                # Check for futures markets
                                if 'B-BTC_USDT' in market or market == 'B-BTC_USDT':
                                    price = ticker.get('last_price', ticker.get('lastPrice', ticker.get('last', 'N/A')))
                                    futures_prices['BTC_FUTURES'] = price
                                    print(f"  Found BTC Futures: ${price}")
                                
                                elif 'B-ETH_USDT' in market or market == 'B-ETH_USDT':
                                    price = ticker.get('last_price', ticker.get('lastPrice', ticker.get('last', 'N/A')))
                                    futures_prices['ETH_FUTURES'] = price
                                    print(f"  Found ETH Futures: ${price}")
                        
                        elif isinstance(data, dict):
                            # Single market response
                            if market_filter == "B-BTC_USDT":
                                price = data.get('last_price', data.get('lastPrice', data.get('last', 'N/A')))
                                if price != 'N/A':
                                    futures_prices['BTC_FUTURES'] = price
                                    print(f"  Found BTC Futures: ${price}")
                        
                        if futures_prices:
                            break
                            
            except Exception as e:
                pass
        
        # If still no futures found, try parsing the HTML
        if not futures_prices:
            print("\nFetching futures pages directly...")
            
            for market, url in [('BTC', 'https://coindcx.com/futures/B-BTC_USDT'), 
                                ('ETH', 'https://coindcx.com/futures/B-ETH_USDT')]:
                try:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            html = await resp.text()
                            
                            # Look for price patterns in the HTML
                            # Pattern 1: JSON data
                            json_pattern = r'{"[^"]*price[^"]*":\s*"?([0-9.]+)"?[^}]*}'
                            matches = re.findall(json_pattern, html)
                            for match in matches:
                                try:
                                    price = float(match)
                                    if market == 'BTC' and price > 10000:
                                        futures_prices['BTC_FUTURES'] = str(price)
                                        print(f"  Found BTC Futures in HTML: ${price}")
                                        break
                                    elif market == 'ETH' and 1000 < price < 10000:
                                        futures_prices['ETH_FUTURES'] = str(price)
                                        print(f"  Found ETH Futures in HTML: ${price}")
                                        break
                                except:
                                    pass
                            
                            # Pattern 2: Look for __NEXT_DATA__
                            next_data_pattern = r'<script id="__NEXT_DATA__"[^>]*>([^<]+)</script>'
                            next_match = re.search(next_data_pattern, html)
                            if next_match:
                                try:
                                    next_data = json.loads(next_match.group(1))
                                    # Navigate through the data structure
                                    props = next_data.get('props', {}).get('pageProps', {})
                                    if 'marketData' in props:
                                        market_data = props['marketData']
                                        if market == 'BTC':
                                            futures_prices['BTC_FUTURES'] = market_data.get('last_price', 'N/A')
                                        else:
                                            futures_prices['ETH_FUTURES'] = market_data.get('last_price', 'N/A')
                                except:
                                    pass
                
                except Exception as e:
                    print(f"  Error fetching {market} futures page: {e}")
        
        return futures_prices

async def fetch_all_prices():
    """Fetch all prices from both exchanges"""
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        bybit_prices = {}
        coindcx_prices = {}
        
        # Fetch Bybit prices
        try:
            base_url = "https://api.bybit.com"
            
            # All Bybit API calls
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
            print(f"CoinDCX error: {e}")
        
        return bybit_prices, coindcx_prices

async def main():
    print("\n" + "="*70)
    print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Fetch regular API prices
    bybit_prices, coindcx_prices = await fetch_all_prices()
    
    # Try to fetch CoinDCX futures
    futures_prices = await fetch_coindcx_with_session()
    coindcx_prices.update(futures_prices)
    
    # Display results
    print("\n" + "="*70)
    print("LIVE PRICES")
    print("="*70)
    
    print("\nBYBIT:")
    print("-"*35)
    print(f"BTC Spot:       ${bybit_prices.get('BTC_SPOT', 'N/A')}")
    print(f"ETH Spot:       ${bybit_prices.get('ETH_SPOT', 'N/A')}")
    print(f"BTC Perpetual:  ${bybit_prices.get('BTC_PERP', 'N/A')}")
    print(f"ETH Perpetual:  ${bybit_prices.get('ETH_PERP', 'N/A')}")
    print(f"BTC Funding:    {bybit_prices.get('BTC_FUNDING', 'N/A')}")
    print(f"ETH Funding:    {bybit_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("\nCOINDCX:")
    print("-"*35)
    print(f"BTC Spot:       ${coindcx_prices.get('BTC_SPOT', 'N/A')}")
    print(f"ETH Spot:       ${coindcx_prices.get('ETH_SPOT', 'N/A')}")
    print(f"BTC Futures:    ${coindcx_prices.get('BTC_FUTURES', 'See website')}")
    print(f"ETH Futures:    ${coindcx_prices.get('ETH_FUTURES', 'See website')}")
    
    print("\n" + "*"*70)
    print("Note: CoinDCX futures require browser-based access.")
    print("Visit: https://coindcx.com/futures/B-BTC_USDT for BTC futures")
    print("Visit: https://coindcx.com/futures/B-ETH_USDT for ETH futures")
    print("*"*70)

if __name__ == "__main__":
    asyncio.run(main())