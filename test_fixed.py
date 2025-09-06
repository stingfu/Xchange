import asyncio
import redis.asyncio as redis
import websockets
import ssl
import certifi

async def test_redis():
    try:
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        await client.ping()
        print("✓ Redis connection successful!")
        await client.aclose()
    except Exception as e:
        print(f"✗ Redis error: {e}")

async def test_websocket():
    try:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        uri = "wss://stream.bybit.com/v5/public/spot"
        async with websockets.connect(uri, ssl=ssl_context) as websocket:
            print("✓ WebSocket connection successful!")
    except Exception as e:
        print(f"✗ WebSocket error: {e}")

async def main():
    print("Testing connections...")
    await test_redis()
    await test_websocket()
    print("\nAll tests completed!")

if __name__ == "__main__":
    asyncio.run(main())