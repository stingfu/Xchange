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
            # Fetch all markets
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
                    # BTC Futures/Perpetual - check various possible market names
                    elif market in ['BTCUSDTFUTURES', 'B-BTC_USDT_F', 'F-BTCUSDT', 'BTCUSDT_PERP', 'BTCUSDT-PERP']:
                        if 'BTC_FUTURES' not in prices:
                            prices['BTC_FUTURES'] = ticker.get('last_price', 'N/A')
                    # ETH Futures/Perpetual
                    elif market in ['ETHUSDTFUTURES', 'B-ETH_USDT_F', 'F-ETHUSDT', 'ETHUSDT_PERP', 'ETHUSDT-PERP']:
                        if 'ETH_FUTURES' not in prices:
                            prices['ETH_FUTURES'] = ticker.get('last_price', 'N/A')
            
            # Try to fetch futures data from a different endpoint
            futures_url = "https://futures.coindcx.com/api/v1/ticker/24hr"
            try:
                async with session.get(futures_url) as resp:
                    if resp.status == 200:
                        futures_data = await resp.json()
                        for item in futures_data:
                            symbol = item.get('symbol', '')
                            if symbol == 'BTCUSDT':
                                prices['BTC_FUTURES'] = item.get('lastPrice', 'N/A')
                            elif symbol == 'ETHUSDT':
                                prices['ETH_FUTURES'] = item.get('lastPrice', 'N/A')
            except:
                pass
            
            # Try to get funding rates
            funding_url = "https://futures.coindcx.com/api/v1/fundingRate"
            try:
                async with session.get(funding_url) as resp:
                    if resp.status == 200:
                        funding_data = await resp.json()
                        for item in funding_data:
                            symbol = item.get('symbol', '')
                            if symbol == 'BTCUSDT':
                                prices['BTC_FUNDING'] = item.get('fundingRate', 'N/A')
                            elif symbol == 'ETHUSDT':
                                prices['ETH_FUNDING'] = item.get('fundingRate', 'N/A')
            except:
                pass
            
            # Also check derivatives endpoint
            deriv_url = "https://api.coindcx.com/derivatives/v1/contracts/ticker"
            try:
                async with session.get(deriv_url) as resp:
                    if resp.status == 200:
                        deriv_data = await resp.json()
                        for item in deriv_data:
                            symbol = item.get('symbol', '')
                            if 'BTCUSDT' in symbol and 'BTC_FUTURES' not in prices:
                                prices['BTC_FUTURES'] = item.get('last_price', 'N/A')
                                prices['BTC_FUNDING'] = item.get('funding_rate', 'N/A')
                            elif 'ETHUSDT' in symbol and 'ETH_FUTURES' not in prices:
                                prices['ETH_FUTURES'] = item.get('last_price', 'N/A')
                                prices['ETH_FUNDING'] = item.get('funding_rate', 'N/A')
            except:
                pass
                        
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
    print(f"BTC Futures:  ${coindcx_prices.get('BTC_FUTURES', 'N/A')}")
    print(f"ETH Futures:  ${coindcx_prices.get('ETH_FUTURES', 'N/A')}")
    print(f"BTC Funding:  {coindcx_prices.get('BTC_FUNDING', 'N/A')}")
    print(f"ETH Funding:  {coindcx_prices.get('ETH_FUNDING', 'N/A')}")
    
    print("="*60)

if __name__ == "__main__":
    asyncio.run(main())