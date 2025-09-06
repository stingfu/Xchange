import asyncio
import aiohttp
import json
import ssl
import certifi

ssl_context = ssl.create_default_context(cafile=certifi.where())

async def test_apis():
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        
        # List of potential API endpoints for CoinDCX futures
        endpoints = [
            "https://api.coindcx.com/exchange/v1/futures/ticker",
            "https://api.coindcx.com/api/v1/futures/ticker", 
            "https://api.coindcx.com/futures/ticker",
            "https://futures-api.coindcx.com/ticker",
            "https://api.coindcx.com/exchange/v1/derivatives/ticker",
            "https://api.coindcx.com/exchange/v1/markets/details",
            "https://public.coindcx.com/exchange/v1/markets/details"
        ]
        
        for endpoint in endpoints:
            print(f"\nTrying: {endpoint}")
            print("-"*50)
            try:
                async with session.get(endpoint, timeout=5) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        print(f"SUCCESS! Status: {resp.status}")
                        
                        # Check if it's a list or dict
                        if isinstance(data, list):
                            print(f"Found {len(data)} items")
                            # Look for BTC/ETH futures
                            for item in data[:100]:  # Check first 100
                                if isinstance(item, dict):
                                    # Look for various key patterns
                                    market = item.get('market', item.get('symbol', item.get('pair', '')))
                                    if 'BTC' in str(market) and 'USDT' in str(market):
                                        if 'B-' in str(market) or 'F-' in str(market) or 'FUT' in str(market).upper():
                                            print(f"  Found BTC Futures: {market} - Price: {item.get('last_price', item.get('lastPrice', 'N/A'))}")
                                            break
                                    if 'ETH' in str(market) and 'USDT' in str(market):
                                        if 'B-' in str(market) or 'F-' in str(market) or 'FUT' in str(market).upper():
                                            print(f"  Found ETH Futures: {market} - Price: {item.get('last_price', item.get('lastPrice', 'N/A'))}")
                                            break
                        elif isinstance(data, dict):
                            print("Response is a dictionary")
                            print(f"Keys: {list(data.keys())[:10]}")  # Show first 10 keys
                    else:
                        print(f"Failed with status: {resp.status}")
            except Exception as e:
                print(f"Error: {e}")
        
        # Try the main ticker API and look more carefully
        print("\n\nChecking main ticker API in detail:")
        print("="*60)
        try:
            url = "https://api.coindcx.com/exchange/ticker"
            async with session.get(url) as resp:
                data = await resp.json()
                
                btc_markets = []
                eth_markets = []
                
                for ticker in data:
                    market = ticker.get('market', '')
                    # Collect ALL BTC and ETH markets to see naming patterns
                    if 'BTC' in market.upper():
                        btc_markets.append(market)
                    if 'ETH' in market.upper():
                        eth_markets.append(market)
                
                print(f"\nAll BTC markets ({len(btc_markets)}):")
                for m in sorted(btc_markets)[:20]:  # Show first 20
                    print(f"  {m}")
                
                print(f"\nAll ETH markets ({len(eth_markets)}):")
                for m in sorted(eth_markets)[:20]:  # Show first 20
                    print(f"  {m}")
                    
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_apis())