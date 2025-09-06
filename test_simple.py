import asyncio
import redis.asyncio as redis

async def test_redis():
    try:
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        await client.ping()
        print("Redis connection successful!")
        await client.close()
    except Exception as e:
        print(f"Redis error: {e}")

async def test_websocket():
    import websockets
    try:
        uri = "wss://stream.bybit.com/v5/public/spot"
        async with websockets.connect(uri) as websocket:
            print("WebSocket connection successful!")
    except Exception as e:
        print(f"WebSocket error: {e}")

async def main():
    await test_redis()
    await test_websocket()

if __name__ == "__main__":
    asyncio.run(main())