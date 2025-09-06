import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime

# Create SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_coindcx_futures():
    """Try to fetch CoinDCX futures using different approaches"""
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        
        # Browser headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://coindcx.com/',
            'Origin': 'https://coindcx.com'
        }
        
        # List of potential internal API endpoints CoinDCX might use
        endpoints = [
            "https://api.coindcx.com/exchange/v1/futures/active_orders_count/B-BTC_USDT",
            "https://api.coindcx.com/market_data/trade/B-BTC_USDT",
            "https://api.coindcx.com/market_data/candles?pair=B-BTC_USDT&interval=1m&limit=1",
            "https://public.coindcx.com/market_data/trade/B-BTC_USDT",
            "https://api.coindcx.com/api/ticker/B-BTC_USDT",
            "https://api.coindcx.com/exchange/v1/markets/B-BTC_USDT",
            "https://coindcx.com/api/market/ticker/B-BTC_USDT",
            "https://api.coindcx.com/exchange/v1/ticker?market=B-BTC_USDT"
        ]
        
        print("Testing various API endpoints for futures data:\n")
        
        for endpoint in endpoints:
            print(f"Testing: {endpoint.split('/')[-1]}...")
            try:
                async with session.get(endpoint, headers=headers, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        print(f"  SUCCESS! Response: {json.dumps(data, indent=2)[:200]}")
                        return data
                    else:
                        print(f"  Status: {resp.status}")
            except Exception as e:
                print(f"  Error: {str(e)[:50]}")
        
        # Try regular ticker API but look for B- prefixed markets
        print("\nChecking regular ticker for B- markets:")
        try:
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    futures_found = False
                    for ticker in data:
                        market = ticker.get('market', '')
                        # Look for B- prefix (futures) markets
                        if market.startswith('B-'):
                            if 'BTC' in market and 'USDT' in market:
                                print(f"  Found BTC Futures: {market} = ${ticker.get('last_price')}")
                                futures_found = True
                            elif 'ETH' in market and 'USDT' in market:
                                print(f"  Found ETH Futures: {market} = ${ticker.get('last_price')}")
                                futures_found = True
                    
                    if not futures_found:
                        print("  No B- prefixed futures markets found in ticker API")
        except Exception as e:
            print(f"  Error: {e}")

async def fetch_all_prices():
    """Fetch all prices including futures"""
    
    # Fetch Bybit prices
    base_url = "https://api.bybit.com"
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        bybit_prices = {}
        coindcx_prices = {}
        
        # Bybit API calls
        try:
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
            print(f"Bybit error: {e}")
        
        # CoinDCX spot prices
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
    
    # Try to find futures API
    await fetch_coindcx_futures()
    
    # Fetch regular prices
    bybit_prices, coindcx_prices = await fetch_all_prices()
    
    print("\n" + "="*70)
    print("CURRENT PRICES")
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
    
    print("\n" + "*"*70)
    print("Note: CoinDCX futures are available on their platform but")
    print("not accessible via their public API endpoints.")
    print("*"*70)

if __name__ == "__main__":
    asyncio.run(main())