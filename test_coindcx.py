import asyncio
import aiohttp
import json
import ssl
import certifi

ssl_context = ssl.create_default_context(cafile=certifi.where())

async def explore_coindcx():
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
        # Check all available markets
        url = "https://api.coindcx.com/exchange/ticker"
        async with session.get(url) as resp:
            data = await resp.json()
            
            print("\nSearching for BTC and ETH futures/perpetual markets:\n")
            print("="*60)
            
            btc_markets = []
            eth_markets = []
            
            for ticker in data:
                market = ticker.get('market', '')
                # Look for any BTC or ETH markets that might be futures
                if 'BTC' in market.upper() and 'USDT' in market.upper():
                    if market != 'BTCUSDT':  # Exclude spot
                        btc_markets.append({
                            'market': market,
                            'price': ticker.get('last_price'),
                            'volume': ticker.get('volume')
                        })
                
                if 'ETH' in market.upper() and 'USDT' in market.upper():
                    if market != 'ETHUSDT':  # Exclude spot
                        eth_markets.append({
                            'market': market,
                            'price': ticker.get('last_price'),
                            'volume': ticker.get('volume')
                        })
            
            print("BTC Futures/Perp Markets Found:")
            for m in btc_markets[:5]:  # Show first 5
                print(f"  {m['market']}: ${m['price']}")
            
            print("\nETH Futures/Perp Markets Found:")
            for m in eth_markets[:5]:  # Show first 5
                print(f"  {m['market']}: ${m['price']}")
            
            # Try futures API
            print("\n" + "="*60)
            print("Trying CoinDCX Futures API:")
            try:
                futures_url = "https://api.coindcx.com/api/futures/ticker"
                async with session.get(futures_url) as resp:
                    if resp.status == 200:
                        futures_data = await resp.json()
                        print(f"Found {len(futures_data)} futures markets")
                        for item in futures_data[:10]:
                            if 'BTC' in str(item) or 'ETH' in str(item):
                                print(f"  {item}")
            except Exception as e:
                print(f"Futures API error: {e}")

if __name__ == "__main__":
    asyncio.run(explore_coindcx())