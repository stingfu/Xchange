import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime

# Create SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_coindcx_all_markets():
    """Explore all CoinDCX markets including futures"""
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        try:
            # Fetch all markets
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                
                print("\n" + "="*60)
                print("CoinDCX Markets - Looking for Futures")
                print("="*60)
                
                # Look for futures markets with B- prefix or F- prefix
                futures_markets = []
                for ticker in data:
                    market = ticker.get('market', '')
                    # Check for futures markets (B- prefix seems to be futures based on your link)
                    if market.startswith('B-') or market.startswith('F-'):
                        if 'BTC' in market or 'ETH' in market:
                            if 'USDT' in market:
                                futures_markets.append({
                                    'market': market,
                                    'price': ticker.get('last_price'),
                                    'bid': ticker.get('bid'),
                                    'ask': ticker.get('ask'),
                                    'volume': ticker.get('volume'),
                                    'high': ticker.get('high'),
                                    'low': ticker.get('low')
                                })
                
                print("\nFutures Markets Found:")
                print("-"*40)
                for m in futures_markets:
                    print(f"\nMarket: {m['market']}")
                    print(f"  Price: ${m['price']}")
                    print(f"  Bid: ${m['bid']} | Ask: ${m['ask']}")
                    print(f"  24h High: ${m['high']} | 24h Low: ${m['low']}")
                    
        except Exception as e:
            print(f"Error: {e}")

async def fetch_prices():
    """Fetch current prices from both exchanges"""
    base_url = "https://api.bybit.com"
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        bybit_prices = {}
        coindcx_prices = {}
        
        # Fetch Bybit prices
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
        
        # Fetch CoinDCX prices including futures
        try:
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                
                for ticker in data:
                    market = ticker.get('market', '')
                    
                    # Spot markets
                    if market == 'BTCUSDT':
                        coindcx_prices['BTC_SPOT'] = ticker.get('last_price', 'N/A')
                    elif market == 'ETHUSDT':
                        coindcx_prices['ETH_SPOT'] = ticker.get('last_price', 'N/A')
                    
                    # Futures markets (B- prefix based on the URL you provided)
                    elif market == 'B-BTC_USDT':
                        coindcx_prices['BTC_FUTURES'] = ticker.get('last_price', 'N/A')
                    elif market == 'B-ETH_USDT':
                        coindcx_prices['ETH_FUTURES'] = ticker.get('last_price', 'N/A')
                    
                    # Alternative futures naming
                    elif market == 'F-BTC_USDT':
                        coindcx_prices['BTC_FUTURES'] = ticker.get('last_price', 'N/A')
                    elif market == 'F-ETH_USDT':
                        coindcx_prices['ETH_FUTURES'] = ticker.get('last_price', 'N/A')
        except Exception as e:
            print(f"CoinDCX error: {e}")
        
        # Display results
        print("\n" + "="*60)
        print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        print("\nBYBIT:")
        print("-"*30)
        print(f"BTC Spot:     ${bybit_prices.get('BTC_SPOT', 'N/A')}")
        print(f"ETH Spot:     ${bybit_prices.get('ETH_SPOT', 'N/A')}")
        print(f"BTC Perp:     ${bybit_prices.get('BTC_PERP', 'N/A')}")
        print(f"ETH Perp:     ${bybit_prices.get('ETH_PERP', 'N/A')}")
        print(f"BTC Funding:  {bybit_prices.get('BTC_FUNDING', 'N/A')}")
        print(f"ETH Funding:  {bybit_prices.get('ETH_FUNDING', 'N/A')}")
        
        print("\nCOINDCX:")
        print("-"*30)
        print(f"BTC Spot:     ${coindcx_prices.get('BTC_SPOT', 'N/A')}")
        print(f"ETH Spot:     ${coindcx_prices.get('ETH_SPOT', 'N/A')}")
        print(f"BTC Futures:  ${coindcx_prices.get('BTC_FUTURES', 'N/A')}")
        print(f"ETH Futures:  ${coindcx_prices.get('ETH_FUTURES', 'N/A')}")

async def main():
    # First explore markets
    await fetch_coindcx_all_markets()
    
    # Then fetch prices
    await fetch_prices()

if __name__ == "__main__":
    asyncio.run(main())