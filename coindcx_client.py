import json
import asyncio
import websockets
import ssl
import certifi
from datetime import datetime


class CoinDCXWebSocketClient:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.ws_url = "wss://stream.coindcx.com"
        
    async def connect(self):
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        try:
            async with websockets.connect(self.ws_url, ssl=ssl_context) as websocket:
                # Subscribe to BTC and ETH spot markets
                subscribe_spot = {
                    "channelName": "ticker",
                    "marketPair": ["B-BTC_USDT", "B-ETH_USDT"],
                    "action": "subscribe"
                }
                await websocket.send(json.dumps(subscribe_spot))
                
                # Subscribe to BTC and ETH futures markets
                subscribe_futures = {
                    "channelName": "ticker",
                    "marketPair": ["F-BTC_USDT", "F-ETH_USDT"],
                    "action": "subscribe"
                }
                await websocket.send(json.dumps(subscribe_futures))
                
                # Subscribe to funding rates
                subscribe_funding = {
                    "channelName": "funding",
                    "marketPair": ["F-BTC_USDT", "F-ETH_USDT"],
                    "action": "subscribe"
                }
                await websocket.send(json.dumps(subscribe_funding))
                
                print("Connected to CoinDCX WebSocket")
                
                async for message in websocket:
                    data = json.loads(message)
                    await self.process_data(data)
                    
        except Exception as e:
            print(f"CoinDCX WebSocket error: {e}")
            await asyncio.sleep(5)
            await self.connect()
    
    async def process_data(self, data):
        channel = data.get("channelName", "")
        
        if channel == "ticker":
            await self.process_ticker_data(data)
        elif channel == "funding":
            await self.process_funding_data(data)
    
    async def process_ticker_data(self, data):
        if "data" in data:
            ticker_data = data["data"]
            market_pair = ticker_data.get("marketPair", "")
            
            price_data = {
                "price": ticker_data.get("lastPrice", ""),
                "bid": ticker_data.get("bestBid", ""),
                "ask": ticker_data.get("bestAsk", ""),
                "volume_24h": ticker_data.get("volume24h", ""),
                "high_24h": ticker_data.get("high24h", ""),
                "low_24h": ticker_data.get("low24h", ""),
                "timestamp": datetime.now().isoformat()
            }
            
            # Spot markets
            if market_pair == "B-BTC_USDT":
                await self.redis_client.set("coindcx:spot:BTC", json.dumps(price_data))
            elif market_pair == "B-ETH_USDT":
                await self.redis_client.set("coindcx:spot:ETH", json.dumps(price_data))
            
            # Futures markets
            elif market_pair == "F-BTC_USDT":
                await self.redis_client.set("coindcx:futures:BTC", json.dumps(price_data))
            elif market_pair == "F-ETH_USDT":
                await self.redis_client.set("coindcx:futures:ETH", json.dumps(price_data))
    
    async def process_funding_data(self, data):
        if "data" in data:
            funding_data_raw = data["data"]
            market_pair = funding_data_raw.get("marketPair", "")
            
            funding_data = {
                "funding_rate": funding_data_raw.get("fundingRate", ""),
                "next_funding_time": funding_data_raw.get("nextFundingTime", ""),
                "timestamp": datetime.now().isoformat()
            }
            
            if "BTC" in market_pair:
                await self.redis_client.set("coindcx:funding:BTC", json.dumps(funding_data))
            elif "ETH" in market_pair:
                await self.redis_client.set("coindcx:funding:ETH", json.dumps(funding_data))
    
    async def start(self):
        await self.connect()