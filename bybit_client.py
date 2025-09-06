import json
import asyncio
import websockets
import ssl
import certifi
from datetime import datetime


class BybitWebSocketClient:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.spot_ws_url = "wss://stream.bybit.com/v5/public/spot"
        self.perp_ws_url = "wss://stream.bybit.com/v5/public/linear"
        
    async def connect_spot(self):
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        try:
            async with websockets.connect(self.spot_ws_url, ssl=ssl_context) as websocket:
                subscribe_msg = {
                    "op": "subscribe",
                    "args": [
                        "tickers.BTCUSDT",
                        "tickers.ETHUSDT"
                    ]
                }
                await websocket.send(json.dumps(subscribe_msg))
                print("Connected to Bybit Spot WebSocket")
                
                async for message in websocket:
                    data = json.loads(message)
                    await self.process_spot_data(data)
                    
        except Exception as e:
            print(f"Bybit Spot WebSocket error: {e}")
            await asyncio.sleep(5)
            await self.connect_spot()
    
    async def connect_perpetual(self):
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        try:
            async with websockets.connect(self.perp_ws_url, ssl=ssl_context) as websocket:
                subscribe_msg = {
                    "op": "subscribe",
                    "args": [
                        "tickers.BTCUSDT",
                        "tickers.ETHUSDT",
                        "tickers.BTCPERP",
                        "tickers.ETHPERP"
                    ]
                }
                await websocket.send(json.dumps(subscribe_msg))
                print("Connected to Bybit Perpetual WebSocket")
                
                async for message in websocket:
                    data = json.loads(message)
                    await self.process_perpetual_data(data)
                    
        except Exception as e:
            print(f"Bybit Perpetual WebSocket error: {e}")
            await asyncio.sleep(5)
            await self.connect_perpetual()
    
    async def fetch_funding_rates(self):
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        while True:
            try:
                async with websockets.connect(self.perp_ws_url, ssl=ssl_context) as websocket:
                    subscribe_msg = {
                        "op": "subscribe",
                        "args": [
                            "tickers.BTCUSDT",
                            "tickers.ETHUSDT"
                        ]
                    }
                    await websocket.send(json.dumps(subscribe_msg))
                    
                    async for message in websocket:
                        data = json.loads(message)
                        if "data" in data:
                            for item in data["data"]:
                                if "fundingRate" in item:
                                    symbol = item.get("symbol", "")
                                    funding_rate = item.get("fundingRate", "")
                                    next_funding_time = item.get("nextFundingTime", "")
                                    
                                    funding_data = {
                                        "funding_rate": funding_rate,
                                        "next_funding_time": next_funding_time,
                                        "timestamp": datetime.now().isoformat()
                                    }
                                    
                                    if "BTC" in symbol:
                                        await self.redis_client.set("bybit:funding:BTC", json.dumps(funding_data))
                                    elif "ETH" in symbol:
                                        await self.redis_client.set("bybit:funding:ETH", json.dumps(funding_data))
                                        
            except Exception as e:
                print(f"Bybit Funding Rate error: {e}")
                await asyncio.sleep(5)
    
    async def process_spot_data(self, data):
        if data.get("topic") and "tickers" in data["topic"]:
            if "data" in data:
                ticker_data = data["data"]
                symbol = ticker_data.get("symbol", "")
                
                price_data = {
                    "price": ticker_data.get("lastPrice", ""),
                    "bid": ticker_data.get("bid1Price", ""),
                    "ask": ticker_data.get("ask1Price", ""),
                    "volume_24h": ticker_data.get("volume24h", ""),
                    "timestamp": datetime.now().isoformat()
                }
                
                if symbol == "BTCUSDT":
                    await self.redis_client.set("bybit:spot:BTC", json.dumps(price_data))
                elif symbol == "ETHUSDT":
                    await self.redis_client.set("bybit:spot:ETH", json.dumps(price_data))
    
    async def process_perpetual_data(self, data):
        if data.get("topic") and "tickers" in data["topic"]:
            if "data" in data:
                ticker_data = data["data"]
                symbol = ticker_data.get("symbol", "")
                
                price_data = {
                    "price": ticker_data.get("lastPrice", ""),
                    "bid": ticker_data.get("bid1Price", ""),
                    "ask": ticker_data.get("ask1Price", ""),
                    "volume_24h": ticker_data.get("volume24h", ""),
                    "funding_rate": ticker_data.get("fundingRate", ""),
                    "next_funding_time": ticker_data.get("nextFundingTime", ""),
                    "timestamp": datetime.now().isoformat()
                }
                
                if "BTC" in symbol:
                    await self.redis_client.set("bybit:perpetual:BTC", json.dumps(price_data))
                elif "ETH" in symbol:
                    await self.redis_client.set("bybit:perpetual:ETH", json.dumps(price_data))
    
    async def start(self):
        await asyncio.gather(
            self.connect_spot(),
            self.connect_perpetual(),
            self.fetch_funding_rates()
        )