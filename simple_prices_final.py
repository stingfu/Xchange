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
            
            # Note: CoinDCX appears to not have BTC/ETH USDT perpetual futures
            # They have WBTC and other wrapped versions but not standard futures
            prices['BTC_FUTURES'] = 'Not Available'
            prices['ETH_FUTURES'] = 'Not Available'
            prices['BTC_FUNDING'] = 'Not Available'
            prices['ETH_FUNDING'] = 'Not Available'
                        
        except Exception as e:
            print(f"CoinDCX error: {e}")
        
        return prices

async def main():
    """Main function to fetch and display prices"""
    print("\n" + "="*60)
    print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # Fetch from both exchanges
    bybit_prices, coindcx_prices = await asyncio.gather(
        fetch_bybit_prices(),
        fetch_coindcx_prices()
    )
    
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
    print(f"BTC Futures:  {coindcx_prices.get('BTC_FUTURES', 'N/A')}")
    print(f"ETH Futures:  {coindcx_prices.get('ETH_FUTURES', 'N/A')}")
    print(f"BTC Funding:  {coindcx_prices.get('BTC_FUNDING', 'N/A')}")
    print(f"ETH Funding:  {coindcx_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("\n" + "*"*60)
    print("Note: CoinDCX does not offer BTC/ETH USDT perpetual futures")
    print("Only spot trading is available for BTC/ETH on CoinDCX")
    print("*"*60)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped by user")