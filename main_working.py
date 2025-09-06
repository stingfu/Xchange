#!/usr/bin/env python3
import asyncio
import signal
import sys
from redis_manager import RedisManager
from bybit_client import BybitWebSocketClient
from coindcx_client import CoinDCXWebSocketClient


class CryptoPriceFetcher:
    def __init__(self):
        self.redis_manager = None
        self.bybit_client = None
        self.coindcx_client = None
        self.running = True
        
    async def initialize(self):
        # Initialize Redis connection
        self.redis_manager = RedisManager()
        await self.redis_manager.connect()
        
        # Initialize exchange clients
        self.bybit_client = BybitWebSocketClient(self.redis_manager)
        self.coindcx_client = CoinDCXWebSocketClient(self.redis_manager)
        
        print("✅ Initialization complete!")
        
    async def display_loop(self):
        """Periodically display current prices"""
        while self.running:
            try:
                await asyncio.sleep(5)  # Display every 5 seconds
                await self.redis_manager.display_prices()
            except Exception as e:
                print(f"Display error: {e}")
    
    async def run(self):
        await self.initialize()
        
        # Create tasks for each component
        tasks = []
        
        try:
            # Start exchange clients with proper error handling
            bybit_task = asyncio.create_task(self.bybit_client.start())
            coindcx_task = asyncio.create_task(self.coindcx_client.start())
            display_task = asyncio.create_task(self.display_loop())
            
            tasks = [bybit_task, coindcx_task, display_task]
            
            print("\n🚀 Starting to fetch prices from exchanges...")
            print("📊 Prices will be displayed every 5 seconds")
            print("⌨️  Press Ctrl+C to stop\n")
            
            # Run all tasks concurrently
            await asyncio.gather(*tasks, return_exceptions=True)
            
        except KeyboardInterrupt:
            print("\n⚠️  Shutting down...")
        except Exception as e:
            print(f"\n❌ Error: {e}")
        finally:
            self.running = False
            for task in tasks:
                if not task.done():
                    task.cancel()
            await self.redis_manager.close()
            print("✅ Cleanup complete")


async def main():
    fetcher = CryptoPriceFetcher()
    
    print("="*80)
    print("                         CRYPTO PRICE FETCHER")
    print("="*80)
    print("📈 Fetching BTC and ETH prices from Bybit and CoinDCX exchanges")
    print("💾 Data stored in Redis and displayed every 5 seconds")
    print("="*80)
    
    try:
        await fetcher.run()
    except Exception as e:
        print(f"Fatal error: {e}")


if __name__ == "__main__":
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print("\n⚠️  Received interrupt signal. Shutting down...")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✅ Program terminated by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)