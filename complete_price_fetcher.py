"""
Complete Crypto Price Fetcher
Fetches BTC and ETH prices (spot, futures/perpetual) from Bybit and CoinDCX exchanges
Stores data in Redis for real-time monitoring
"""

import asyncio
import aiohttp
import json
import ssl
import certifi
import redis.asyncio as redis
from datetime import datetime
from playwright.async_api import async_playwright
import re
import sys

# Create SSL context for API calls
ssl_context = ssl.create_default_context(cafile=certifi.where())


class RedisManager:
    """Manages Redis connections and data storage"""
    
    def __init__(self, host='localhost', port=6379, db=0):
        self.redis_url = f"redis://{host}:{port}/{db}"
        self.client = None
    
    async def connect(self):
        """Connect to Redis server"""
        try:
            self.client = await redis.from_url(self.redis_url)
            print(f"✓ Connected to Redis at {self.redis_url}")
            return self
        except Exception as e:
            print(f"✗ Redis connection failed: {e}")
            print("  Make sure Redis is running: brew services start redis")
            return None
    
    async def set(self, key, value):
        """Store data in Redis"""
        if self.client:
            await self.client.set(key, value)
    
    async def get(self, key):
        """Retrieve data from Redis"""
        if self.client:
            value = await self.client.get(key)
            return value.decode('utf-8') if value else None
    
    async def close(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()


class BybitClient:
    """Fetches prices from Bybit exchange"""
    
    def __init__(self, redis_manager=None):
        self.redis_manager = redis_manager
        self.base_url = "https://api.bybit.com"
    
    async def fetch_prices(self):
        """Fetch all Bybit prices"""
        prices = {}
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            try:
                # Fetch BTC Spot
                url = f"{self.base_url}/v5/market/tickers?category=spot&symbol=BTCUSDT"
                async with session.get(url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        prices['BTC_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
                
                # Fetch ETH Spot
                url = f"{self.base_url}/v5/market/tickers?category=spot&symbol=ETHUSDT"
                async with session.get(url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        prices['ETH_SPOT'] = data['result']['list'][0].get('lastPrice', 'N/A')
                
                # Fetch BTC Perpetual
                url = f"{self.base_url}/v5/market/tickers?category=linear&symbol=BTCUSDT"
                async with session.get(url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        item = data['result']['list'][0]
                        prices['BTC_PERP'] = item.get('lastPrice', 'N/A')
                        prices['BTC_FUNDING'] = item.get('fundingRate', 'N/A')
                
                # Fetch ETH Perpetual
                url = f"{self.base_url}/v5/market/tickers?category=linear&symbol=ETHUSDT"
                async with session.get(url) as resp:
                    data = await resp.json()
                    if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                        item = data['result']['list'][0]
                        prices['ETH_PERP'] = item.get('lastPrice', 'N/A')
                        prices['ETH_FUNDING'] = item.get('fundingRate', 'N/A')
                
                # Store in Redis if available
                if self.redis_manager and self.redis_manager.client:
                    timestamp = datetime.now().isoformat()
                    
                    await self.redis_manager.set('bybit:spot:BTC', json.dumps({
                        'price': prices.get('BTC_SPOT'),
                        'timestamp': timestamp
                    }))
                    
                    await self.redis_manager.set('bybit:spot:ETH', json.dumps({
                        'price': prices.get('ETH_SPOT'),
                        'timestamp': timestamp
                    }))
                    
                    await self.redis_manager.set('bybit:perpetual:BTC', json.dumps({
                        'price': prices.get('BTC_PERP'),
                        'funding_rate': prices.get('BTC_FUNDING'),
                        'timestamp': timestamp
                    }))
                    
                    await self.redis_manager.set('bybit:perpetual:ETH', json.dumps({
                        'price': prices.get('ETH_PERP'),
                        'funding_rate': prices.get('ETH_FUNDING'),
                        'timestamp': timestamp
                    }))
                
            except Exception as e:
                print(f"✗ Bybit API error: {e}")
        
        return prices


class CoinDCXClient:
    """Fetches prices from CoinDCX exchange"""
    
    def __init__(self, redis_manager=None):
        self.redis_manager = redis_manager
        self.api_url = "https://api.coindcx.com/exchange/ticker"
    
    async def fetch_spot_prices(self):
        """Fetch CoinDCX spot prices via API"""
        prices = {}
        
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session:
            try:
                async with session.get(self.api_url) as resp:
                    data = await resp.json()
                    
                    for ticker in data:
                        market = ticker.get('market', '')
                        if market == 'BTCUSDT':
                            prices['BTC_SPOT'] = ticker.get('last_price', 'N/A')
                        elif market == 'ETHUSDT':
                            prices['ETH_SPOT'] = ticker.get('last_price', 'N/A')
                    
                    # Store in Redis if available
                    if self.redis_manager and self.redis_manager.client:
                        timestamp = datetime.now().isoformat()
                        
                        if 'BTC_SPOT' in prices:
                            await self.redis_manager.set('coindcx:spot:BTC', json.dumps({
                                'price': prices.get('BTC_SPOT'),
                                'timestamp': timestamp
                            }))
                        
                        if 'ETH_SPOT' in prices:
                            await self.redis_manager.set('coindcx:spot:ETH', json.dumps({
                                'price': prices.get('ETH_SPOT'),
                                'timestamp': timestamp
                            }))
                    
            except Exception as e:
                print(f"✗ CoinDCX API error: {e}")
        
        return prices
    
    async def fetch_futures_prices(self):
        """Fetch CoinDCX futures prices using browser automation"""
        futures_prices = {}
        
        try:
            async with async_playwright() as p:
                # Launch browser in headless mode
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                )
                
                try:
                    page = await context.new_page()
                    
                    # Fetch BTC Futures
                    print("  Fetching BTC Futures from CoinDCX web...")
                    await page.goto('https://coindcx.com/futures/B-BTC_USDT', wait_until='networkidle')
                    await page.wait_for_timeout(3000)
                    
                    # Try to find price on the page
                    content = await page.content()
                    
                    # Look for price patterns in the HTML
                    price_patterns = [
                        r'"last_price"[:\s]*"?([0-9.,]+)"?',
                        r'"lastPrice"[:\s]*"?([0-9.,]+)"?',
                        r'"price"[:\s]*"?([0-9.,]+)"?',
                        r'>([0-9,]+\.[0-9]+)</span>',
                        r'>([0-9,]+\.[0-9]+)</div>'
                    ]
                    
                    for pattern in price_patterns:
                        matches = re.findall(pattern, content)
                        for match in matches:
                            try:
                                price = match.replace(',', '')
                                price_float = float(price)
                                if price_float > 10000:  # BTC price validation
                                    futures_prices['BTC_FUTURES'] = price
                                    print(f"    ✓ Found BTC Futures: ${price}")
                                    break
                            except:
                                pass
                        if 'BTC_FUTURES' in futures_prices:
                            break
                    
                    # Fetch ETH Futures
                    print("  Fetching ETH Futures from CoinDCX web...")
                    await page.goto('https://coindcx.com/futures/B-ETH_USDT', wait_until='networkidle')
                    await page.wait_for_timeout(3000)
                    
                    content = await page.content()
                    
                    for pattern in price_patterns:
                        matches = re.findall(pattern, content)
                        for match in matches:
                            try:
                                price = match.replace(',', '')
                                price_float = float(price)
                                if 1000 < price_float < 10000:  # ETH price validation
                                    futures_prices['ETH_FUTURES'] = price
                                    print(f"    ✓ Found ETH Futures: ${price}")
                                    break
                            except:
                                pass
                        if 'ETH_FUTURES' in futures_prices:
                            break
                    
                    # Store in Redis if available
                    if self.redis_manager and self.redis_manager.client:
                        timestamp = datetime.now().isoformat()
                        
                        if 'BTC_FUTURES' in futures_prices:
                            await self.redis_manager.set('coindcx:futures:BTC', json.dumps({
                                'price': futures_prices.get('BTC_FUTURES'),
                                'timestamp': timestamp
                            }))
                        
                        if 'ETH_FUTURES' in futures_prices:
                            await self.redis_manager.set('coindcx:futures:ETH', json.dumps({
                                'price': futures_prices.get('ETH_FUTURES'),
                                'timestamp': timestamp
                            }))
                    
                except Exception as e:
                    print(f"    ✗ Browser automation error: {e}")
                
                finally:
                    await browser.close()
        
        except Exception as e:
            print(f"  ✗ Playwright not available or browser error: {e}")
            print("    Install Playwright: pip install playwright && playwright install chromium")
        
        return futures_prices


class CryptoPriceFetcher:
    """Main class that coordinates all price fetching"""
    
    def __init__(self, use_redis=True):
        self.redis_manager = None if not use_redis else RedisManager()
        self.bybit_client = None
        self.coindcx_client = None
    
    async def initialize(self):
        """Initialize all components"""
        if self.redis_manager:
            await self.redis_manager.connect()
        
        self.bybit_client = BybitClient(self.redis_manager)
        self.coindcx_client = CoinDCXClient(self.redis_manager)
        
        return self
    
    async def fetch_all_prices(self):
        """Fetch prices from all sources"""
        print("\nFetching prices from exchanges...")
        
        # Fetch Bybit prices
        print("• Fetching from Bybit API...")
        bybit_prices = await self.bybit_client.fetch_prices()
        
        # Fetch CoinDCX spot prices
        print("• Fetching from CoinDCX API...")
        coindcx_spot_prices = await self.coindcx_client.fetch_spot_prices()
        
        # Fetch CoinDCX futures prices
        print("• Fetching from CoinDCX web (futures)...")
        coindcx_futures_prices = await self.coindcx_client.fetch_futures_prices()
        
        # Combine CoinDCX prices
        coindcx_prices = {**coindcx_spot_prices, **coindcx_futures_prices}
        
        return bybit_prices, coindcx_prices
    
    def display_prices(self, bybit_prices, coindcx_prices):
        """Display prices in formatted output"""
        print("\n" + "="*70)
        print(f"CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # Bybit prices
        print("\n📊 BYBIT EXCHANGE:")
        print("-"*35)
        print(f"  BTC Spot:       ${bybit_prices.get('BTC_SPOT', 'N/A')}")
        print(f"  ETH Spot:       ${bybit_prices.get('ETH_SPOT', 'N/A')}")
        print(f"  BTC Perpetual:  ${bybit_prices.get('BTC_PERP', 'N/A')}")
        print(f"  ETH Perpetual:  ${bybit_prices.get('ETH_PERP', 'N/A')}")
        print(f"  BTC Funding:    {bybit_prices.get('BTC_FUNDING', 'N/A')}")
        print(f"  ETH Funding:    {bybit_prices.get('ETH_FUNDING', 'N/A')}")
        
        # CoinDCX prices
        print("\n📊 COINDCX EXCHANGE:")
        print("-"*35)
        print(f"  BTC Spot:       ${coindcx_prices.get('BTC_SPOT', 'N/A')}")
        print(f"  ETH Spot:       ${coindcx_prices.get('ETH_SPOT', 'N/A')}")
        print(f"  BTC Futures:    ${coindcx_prices.get('BTC_FUTURES', 'N/A')}")
        print(f"  ETH Futures:    ${coindcx_prices.get('ETH_FUTURES', 'N/A')}")
        
        if coindcx_prices.get('BTC_FUTURES') == 'N/A':
            print("\n  ℹ️  CoinDCX futures: https://coindcx.com/futures/B-BTC_USDT")
        if coindcx_prices.get('ETH_FUTURES') == 'N/A':
            print("  ℹ️  CoinDCX futures: https://coindcx.com/futures/B-ETH_USDT")
        
        print("="*70)
    
    async def get_redis_data(self):
        """Retrieve all data from Redis"""
        if not self.redis_manager or not self.redis_manager.client:
            return None
        
        keys = [
            'bybit:spot:BTC', 'bybit:spot:ETH',
            'bybit:perpetual:BTC', 'bybit:perpetual:ETH',
            'coindcx:spot:BTC', 'coindcx:spot:ETH',
            'coindcx:futures:BTC', 'coindcx:futures:ETH'
        ]
        
        data = {}
        for key in keys:
            value = await self.redis_manager.get(key)
            if value:
                data[key] = json.loads(value)
        
        return data
    
    async def run_once(self):
        """Fetch and display prices once"""
        bybit_prices, coindcx_prices = await self.fetch_all_prices()
        self.display_prices(bybit_prices, coindcx_prices)
        
        # Show Redis data if available
        if self.redis_manager and self.redis_manager.client:
            print("\n📦 Data stored in Redis successfully")
            redis_data = await self.get_redis_data()
            if redis_data:
                print(f"   Keys stored: {len(redis_data)}")
    
    async def run_continuous(self, interval=30):
        """Run continuously with specified interval"""
        print(f"\n🔄 Starting continuous price monitoring (updating every {interval} seconds)")
        print("   Press Ctrl+C to stop\n")
        
        while True:
            try:
                await self.run_once()
                await asyncio.sleep(interval)
            except KeyboardInterrupt:
                print("\n\n⛔ Stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
                await asyncio.sleep(5)
    
    async def cleanup(self):
        """Clean up resources"""
        if self.redis_manager:
            await self.redis_manager.close()


async def main():
    """Main entry point"""
    print("\n" + "="*70)
    print(" CRYPTO PRICE FETCHER - BTC & ETH from Bybit and CoinDCX")
    print("="*70)
    
    # Check command line arguments
    continuous = '--continuous' in sys.argv or '-c' in sys.argv
    no_redis = '--no-redis' in sys.argv
    interval = 30  # Default interval
    
    # Check for custom interval
    for i, arg in enumerate(sys.argv):
        if arg in ['--interval', '-i'] and i + 1 < len(sys.argv):
            try:
                interval = int(sys.argv[i + 1])
            except:
                pass
    
    # Initialize fetcher
    fetcher = CryptoPriceFetcher(use_redis=not no_redis)
    await fetcher.initialize()
    
    try:
        if continuous:
            await fetcher.run_continuous(interval)
        else:
            await fetcher.run_once()
            print("\n💡 Tip: Use --continuous or -c flag to run continuously")
            print("   Example: python complete_price_fetcher.py --continuous --interval 60")
    
    finally:
        await fetcher.cleanup()
        print("\n✅ Program completed successfully")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ Program terminated by user")