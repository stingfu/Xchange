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
        
        print("Initialization complete!")
        
    async def display_loop(self):
        """Periodically display current prices"""
        while self.running:
            await asyncio.sleep(5)  # Display every 5 seconds
            await self.redis_manager.display_prices()
    
    async def run(self):
        await self.initialize()
        
        # Create tasks for each component
        tasks = [
            asyncio.create_task(self.bybit_client.start()),
            asyncio.create_task(self.coindcx_client.start()),
            asyncio.create_task(self.display_loop())
        ]
        
        try:
            # Run all tasks concurrently
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            self.running = False
            for task in tasks:
                task.cancel()
            await self.redis_manager.close()
            print("Cleanup complete")


def signal_handler(signum, frame):
    print("\nReceived interrupt signal. Shutting down...")
    sys.exit(0)


async def main():
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    fetcher = CryptoPriceFetcher()
    
    print("="*80)
    print("CRYPTO PRICE FETCHER")
    print("="*80)
    print("Fetching BTC and ETH prices from Bybit and CoinDCX exchanges")
    print("Data stored in Redis and displayed every 5 seconds")
    print("Press Ctrl+C to stop\n")
    
    await fetcher.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nProgram terminated by user")