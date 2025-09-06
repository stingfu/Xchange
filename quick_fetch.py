import asyncio
import aiohttp
import json
import ssl
import certifi
from datetime import datetime

# Create SSL context with certifi
ssl_context = ssl.create_default_context(cafile=certifi.where())

async def fetch_bybit_prices():
    """Fetch current prices from Bybit REST API"""
    base_url = "https://api-testnet.bybit.com"  # Using testnet for demo
    
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        spot_prices = {}
        perp_prices = {}
        
        try:
            # Fetch spot prices - individual calls
            for symbol in ['BTCUSDT', 'ETHUSDT']:
                spot_url = f"{base_url}/v5/market/tickers?category=spot&symbol={symbol}"
                async with session.get(spot_url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        item = data['result']['list'][0]
                        coin = 'BTC' if 'BTC' in symbol else 'ETH'
                        spot_prices[coin] = {
                            'price': item.get('lastPrice', 'N/A'),
                            'bid': item.get('bid1Price', 'N/A'),
                            'ask': item.get('ask1Price', 'N/A'),
                            'volume_24h': item.get('volume24h', 'N/A')
                        }
            
            # Fetch perpetual prices - individual calls
            for symbol in ['BTCUSDT', 'ETHUSDT']:
                perp_url = f"{base_url}/v5/market/tickers?category=linear&symbol={symbol}"
                async with session.get(perp_url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        item = data['result']['list'][0]
                        coin = 'BTC' if 'BTC' in symbol else 'ETH'
                        perp_prices[coin] = {
                            'price': item.get('lastPrice', 'N/A'),
                            'bid': item.get('bid1Price', 'N/A'),
                            'ask': item.get('ask1Price', 'N/A'),
                            'funding_rate': item.get('fundingRate', 'N/A'),
                            'volume_24h': item.get('volume24h', 'N/A')
                        }
        except Exception as e:
            print(f"Bybit API error: {e}")
        
        return spot_prices, perp_prices

async def fetch_coindcx_prices():
    """Fetch current prices from CoinDCX REST API"""
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        # Fetch all tickers
        url = "https://api.coindcx.com/exchange/ticker"
        async with session.get(url) as resp:
            data = await resp.json()
            
            spot_prices = {}
            futures_prices = {}
            
            for ticker in data:
                market = ticker.get('market', '')
                
                # BTC Spot
                if market == 'BTCUSDT':
                    spot_prices['BTC'] = {
                        'price': ticker.get('last_price'),
                        'bid': ticker.get('bid'),
                        'ask': ticker.get('ask'),
                        'volume': ticker.get('volume')
                    }
                # ETH Spot
                elif market == 'ETHUSDT':
                    spot_prices['ETH'] = {
                        'price': ticker.get('last_price'),
                        'bid': ticker.get('bid'),
                        'ask': ticker.get('ask'),
                        'volume': ticker.get('volume')
                    }
                # BTC Futures
                elif market in ['BTCUSDT_F', 'BTC-PERP']:
                    if 'BTC' not in futures_prices:
                        futures_prices['BTC'] = {
                            'price': ticker.get('last_price'),
                            'bid': ticker.get('bid'),
                            'ask': ticker.get('ask'),
                            'volume': ticker.get('volume')
                        }
                # ETH Futures
                elif market in ['ETHUSDT_F', 'ETH-PERP']:
                    if 'ETH' not in futures_prices:
                        futures_prices['ETH'] = {
                            'price': ticker.get('last_price'),
                            'bid': ticker.get('bid'),
                            'ask': ticker.get('ask'),
                            'volume': ticker.get('volume')
                        }
            
            return spot_prices, futures_prices

async def display_prices():
    """Fetch and display prices from both exchanges"""
    print("\n" + "="*80)
    print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # Fetch Bybit prices
    try:
        bybit_spot, bybit_perp = await fetch_bybit_prices()
        
        print("\nBYBIT EXCHANGE:")
        print("-"*40)
        
        if 'BTC' in bybit_spot:
            btc = bybit_spot['BTC']
            print(f"BTC Spot: ${btc['price']}")
            print(f"  Bid: ${btc['bid']} | Ask: ${btc['ask']}")
            print(f"  24h Volume: {btc['volume_24h']}")
        
        if 'ETH' in bybit_spot:
            eth = bybit_spot['ETH']
            print(f"\nETH Spot: ${eth['price']}")
            print(f"  Bid: ${eth['bid']} | Ask: ${eth['ask']}")
            print(f"  24h Volume: {eth['volume_24h']}")
        
        if 'BTC' in bybit_perp:
            btc = bybit_perp['BTC']
            print(f"\nBTC Perpetual: ${btc['price']}")
            print(f"  Bid: ${btc['bid']} | Ask: ${btc['ask']}")
            print(f"  Funding Rate: {btc['funding_rate']}")
        
        if 'ETH' in bybit_perp:
            eth = bybit_perp['ETH']
            print(f"\nETH Perpetual: ${eth['price']}")
            print(f"  Bid: ${eth['bid']} | Ask: ${eth['ask']}")
            print(f"  Funding Rate: {eth['funding_rate']}")
            
    except Exception as e:
        print(f"Error fetching Bybit prices: {e}")
    
    # Fetch CoinDCX prices
    try:
        coindcx_spot, coindcx_futures = await fetch_coindcx_prices()
        
        print("\n\nCOINDCX EXCHANGE:")
        print("-"*40)
        
        if 'BTC' in coindcx_spot:
            btc = coindcx_spot['BTC']
            print(f"BTC Spot: ${btc['price']}")
            print(f"  Bid: ${btc['bid']} | Ask: ${btc['ask']}")
            print(f"  Volume: {btc['volume']}")
        
        if 'ETH' in coindcx_spot:
            eth = coindcx_spot['ETH']
            print(f"\nETH Spot: ${eth['price']}")
            print(f"  Bid: ${eth['bid']} | Ask: ${eth['ask']}")
            print(f"  Volume: {eth['volume']}")
        
        if 'BTC' in coindcx_futures:
            btc = coindcx_futures['BTC']
            print(f"\nBTC Futures: ${btc['price']}")
            print(f"  Bid: ${btc['bid']} | Ask: ${btc['ask']}")
        
        if 'ETH' in coindcx_futures:
            eth = coindcx_futures['ETH']
            print(f"\nETH Futures: ${eth['price']}")
            print(f"  Bid: ${eth['bid']} | Ask: ${eth['ask']}")
            
    except Exception as e:
        print(f"Error fetching CoinDCX prices: {e}")
    
    print("="*80)

if __name__ == "__main__":
    asyncio.run(display_prices())