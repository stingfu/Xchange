import asyncio
import sys
import signal
from redis_manager import RedisManager
from bybit_client import BybitWebSocketClient
from coindcx_client import CoinDCXWebSocketClient

async def test_components():
    print("Testing components individually...")
    
    # Test Redis Manager
    print("\n1. Testing Redis Manager...")
    try:
        redis_manager = RedisManager()
        await redis_manager.connect()
        print("   ✓ Redis Manager connected")
        await redis_manager.set("test:key", "test_value")
        value = await redis_manager.get("test:key")
        print(f"   ✓ Redis set/get working: {value}")
    except Exception as e:
        print(f"   ✗ Redis Manager error: {e}")
        return False
    
    # Test Bybit Client initialization
    print("\n2. Testing Bybit Client initialization...")
    try:
        bybit_client = BybitWebSocketClient(redis_manager)
        print("   ✓ Bybit Client initialized")
    except Exception as e:
        print(f"   ✗ Bybit Client error: {e}")
        return False
    
    # Test CoinDCX Client initialization
    print("\n3. Testing CoinDCX Client initialization...")
    try:
        coindcx_client = CoinDCXWebSocketClient(redis_manager)
        print("   ✓ CoinDCX Client initialized")
    except Exception as e:
        print(f"   ✗ CoinDCX Client error: {e}")
        return False
    
    print("\n✓ All components initialized successfully!")
    
    # Clean up
    await redis_manager.close()
    return True

async def main():
    print("="*60)
    print("CRYPTO PRICE FETCHER - COMPONENT TEST")
    print("="*60)
    
    success = await test_components()
    
    if success:
        print("\n✅ All tests passed! The application should work.")
    else:
        print("\n❌ Some tests failed. Please check the errors above.")

if __name__ == "__main__":
    asyncio.run(main())