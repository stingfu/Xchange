import redis.asyncio as redis
import json
from datetime import datetime


class RedisManager:
    def __init__(self, host='localhost', port=6379, db=0):
        self.redis_url = f"redis://{host}:{port}/{db}"
        self.client = None
        
    async def connect(self):
        self.client = await redis.from_url(self.redis_url)
        print(f"Connected to Redis at {self.redis_url}")
        return self
    
    async def set(self, key, value):
        if self.client:
            await self.client.set(key, value)
    
    async def get(self, key):
        if self.client:
            value = await self.client.get(key)
            return value.decode('utf-8') if value else None
    
    async def get_all_prices(self):
        """Retrieve all current prices from Redis"""
        if not self.client:
            return {}
        
        keys = [
            # Bybit keys
            "bybit:spot:BTC",
            "bybit:spot:ETH",
            "bybit:perpetual:BTC",
            "bybit:perpetual:ETH",
            "bybit:funding:BTC",
            "bybit:funding:ETH",
            
            # CoinDCX keys
            "coindcx:spot:BTC",
            "coindcx:spot:ETH",
            "coindcx:futures:BTC",
            "coindcx:futures:ETH",
            "coindcx:funding:BTC",
            "coindcx:funding:ETH"
        ]
        
        result = {}
        for key in keys:
            value = await self.get(key)
            if value:
                result[key] = json.loads(value)
        
        return result
    
    async def display_prices(self):
        """Display current prices in a formatted way"""
        prices = await self.get_all_prices()
        
        print("\n" + "="*80)
        print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # Bybit Prices
        print("\nBYBIT EXCHANGE:")
        print("-"*40)
        
        # BTC Spot
        if "bybit:spot:BTC" in prices:
            btc_spot = prices["bybit:spot:BTC"]
            print(f"BTC Spot: ${btc_spot.get('price', 'N/A')}")
            print(f"  Bid: ${btc_spot.get('bid', 'N/A')} | Ask: ${btc_spot.get('ask', 'N/A')}")
            print(f"  24h Volume: {btc_spot.get('volume_24h', 'N/A')}")
        
        # ETH Spot
        if "bybit:spot:ETH" in prices:
            eth_spot = prices["bybit:spot:ETH"]
            print(f"\nETH Spot: ${eth_spot.get('price', 'N/A')}")
            print(f"  Bid: ${eth_spot.get('bid', 'N/A')} | Ask: ${eth_spot.get('ask', 'N/A')}")
            print(f"  24h Volume: {eth_spot.get('volume_24h', 'N/A')}")
        
        # BTC Perpetual
        if "bybit:perpetual:BTC" in prices:
            btc_perp = prices["bybit:perpetual:BTC"]
            print(f"\nBTC Perpetual: ${btc_perp.get('price', 'N/A')}")
            print(f"  Bid: ${btc_perp.get('bid', 'N/A')} | Ask: ${btc_perp.get('ask', 'N/A')}")
            print(f"  Funding Rate: {btc_perp.get('funding_rate', 'N/A')}")
        
        # ETH Perpetual
        if "bybit:perpetual:ETH" in prices:
            eth_perp = prices["bybit:perpetual:ETH"]
            print(f"\nETH Perpetual: ${eth_perp.get('price', 'N/A')}")
            print(f"  Bid: ${eth_perp.get('bid', 'N/A')} | Ask: ${eth_perp.get('ask', 'N/A')}")
            print(f"  Funding Rate: {eth_perp.get('funding_rate', 'N/A')}")
        
        # CoinDCX Prices
        print("\n\nCOINDCX EXCHANGE:")
        print("-"*40)
        
        # BTC Spot
        if "coindcx:spot:BTC" in prices:
            btc_spot = prices["coindcx:spot:BTC"]
            print(f"BTC Spot: ${btc_spot.get('price', 'N/A')}")
            print(f"  Bid: ${btc_spot.get('bid', 'N/A')} | Ask: ${btc_spot.get('ask', 'N/A')}")
            print(f"  24h Volume: {btc_spot.get('volume_24h', 'N/A')}")
        
        # ETH Spot
        if "coindcx:spot:ETH" in prices:
            eth_spot = prices["coindcx:spot:ETH"]
            print(f"\nETH Spot: ${eth_spot.get('price', 'N/A')}")
            print(f"  Bid: ${eth_spot.get('bid', 'N/A')} | Ask: ${eth_spot.get('ask', 'N/A')}")
            print(f"  24h Volume: {eth_spot.get('volume_24h', 'N/A')}")
        
        # BTC Futures
        if "coindcx:futures:BTC" in prices:
            btc_fut = prices["coindcx:futures:BTC"]
            print(f"\nBTC Futures: ${btc_fut.get('price', 'N/A')}")
            print(f"  Bid: ${btc_fut.get('bid', 'N/A')} | Ask: ${btc_fut.get('ask', 'N/A')}")
        
        # ETH Futures
        if "coindcx:futures:ETH" in prices:
            eth_fut = prices["coindcx:futures:ETH"]
            print(f"\nETH Futures: ${eth_fut.get('price', 'N/A')}")
            print(f"  Bid: ${eth_fut.get('bid', 'N/A')} | Ask: ${eth_fut.get('ask', 'N/A')}")
        
        # Funding Rates
        print("\n\nFUNDING RATES:")
        print("-"*40)
        
        if "bybit:funding:BTC" in prices:
            btc_funding = prices["bybit:funding:BTC"]
            print(f"Bybit BTC: {btc_funding.get('funding_rate', 'N/A')}")
        
        if "bybit:funding:ETH" in prices:
            eth_funding = prices["bybit:funding:ETH"]
            print(f"Bybit ETH: {eth_funding.get('funding_rate', 'N/A')}")
        
        if "coindcx:funding:BTC" in prices:
            btc_funding = prices["coindcx:funding:BTC"]
            print(f"CoinDCX BTC: {btc_funding.get('funding_rate', 'N/A')}")
        
        if "coindcx:funding:ETH" in prices:
            eth_funding = prices["coindcx:funding:ETH"]
            print(f"CoinDCX ETH: {eth_funding.get('funding_rate', 'N/A')}")
        
        print("="*80 + "\n")
    
    async def close(self):
        if self.client:
            await self.client.aclose()