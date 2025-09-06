import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime

# Create SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_bybit_prices():
    """Fetch current prices from Bybit REST API"""
    base_url = "https://api.bybit.com"
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        prices = {}
        
        try:
            # Fetch BTC spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    prices['BTC_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
            
            # Fetch ETH spot
            url = f"{base_url}/v5/market/tickers?category=spot&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    prices['ETH_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
            
            # Fetch BTC perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=BTCUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    prices['BTC_PERP'] = data['result']['list'][0].get('lastPrice', 'N/A')
                    prices['BTC_FUNDING'] = data['result']['list'][0].get('fundingRate', 'N/A')
            
            # Fetch ETH perpetual
            url = f"{base_url}/v5/market/tickers?category=linear&symbol=ETHUSDT"
            async with session.get(url) as resp:
                data = await resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    prices['ETH_PERP'] = data['result']['list'][0].get('lastPrice', 'N/A')
                    prices['ETH_FUNDING'] = data['result']['list'][0].get('fundingRate', 'N/A')
                    
        except Exception as e:
            print(f"Bybit error: {e}")
        
        return prices

async def fetch_coindcx_prices():
    """Fetch current prices from CoinDCX REST API"""
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        prices = {}
        
        try:
            # Fetch all markets from main API
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                
                for ticker in data:
                    market = ticker.get('market', '')
                    
                    # BTC Spot
                    if market == 'BTCUSDT':
                        prices['BTC_SPOT'] = ticker.get('last_price', 'N/A')
                    # ETH Spot
                    elif market == 'ETHUSDT':
                        prices['ETH_SPOT'] = ticker.get('last_price', 'N/A')
            
            # Note about futures
            prices['BTC_FUTURES'] = 'API not available*'
            prices['ETH_FUTURES'] = 'API not available*'
            prices['BTC_FUNDING'] = 'API not available*'
            prices['ETH_FUNDING'] = 'API not available*'
                        
        except Exception as e:
            print(f"CoinDCX error: {e}")
        
        return prices

async def main():
    """Main function to fetch and display prices"""
    print("\n" + "="*70)
    print(f"LIVE CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Fetch from both exchanges
    bybit_prices, coindcx_prices = await asyncio.gather(
        fetch_bybit_prices(),
        fetch_coindcx_prices()
    )
    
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
    print(f"BTC Futures:    {coindcx_prices.get('BTC_FUTURES', 'N/A')}")
    print(f"ETH Futures:    {coindcx_prices.get('ETH_FUTURES', 'N/A')}")
    print(f"BTC Funding:    {coindcx_prices.get('BTC_FUNDING', 'N/A')}")
    print(f"ETH Funding:    {coindcx_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("\n" + "*"*70)
    print("* CoinDCX has futures trading on their platform but doesn't expose")
    print("  futures data through their public API. Only spot prices are available.")
    print("*"*70)

if __name__ == "__main__":
    asyncio.run(main())