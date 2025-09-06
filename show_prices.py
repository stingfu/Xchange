#!/usr/bin/env python3
import asyncio
from redis_manager import RedisManager
from datetime import datetime

async def show_prices():
    redis_manager = RedisManager()
    await redis_manager.connect()
    
    print("\n" + "="*80)
    print(f"LIVE CRYPTO PRICES - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # Get all prices
    prices = await redis_manager.get_all_prices()
    
    if not prices:
        print("No prices available yet. Make sure main.py is running.")
        await redis_manager.close()
        return
    
    # Display Bybit prices
    print("\n🏦 BYBIT EXCHANGE")
    print("-"*40)
    
    if "bybit:spot:BTC" in prices:
        btc = prices["bybit:spot:BTC"]
        print(f"BTC/USDT Spot: ${btc.get('price', 'N/A')}")
        print(f"  24h Volume: {btc.get('volume_24h', 'N/A')} BTC")
    
    if "bybit:spot:ETH" in prices:
        eth = prices["bybit:spot:ETH"]
        print(f"\nETH/USDT Spot: ${eth.get('price', 'N/A')}")
        print(f"  24h Volume: {eth.get('volume_24h', 'N/A')} ETH")
    
    if "bybit:perpetual:BTC" in prices:
        btc_perp = prices["bybit:perpetual:BTC"]
        print(f"\nBTC Perpetual: ${btc_perp.get('price', 'N/A')}")
        if btc_perp.get('funding_rate'):
            print(f"  Funding Rate: {btc_perp.get('funding_rate', 'N/A')}")
    
    if "bybit:perpetual:ETH" in prices:
        eth_perp = prices["bybit:perpetual:ETH"]
        print(f"\nETH Perpetual: ${eth_perp.get('price', 'N/A')}")
        if eth_perp.get('funding_rate'):
            print(f"  Funding Rate: {eth_perp.get('funding_rate', 'N/A')}")
    
    # Display CoinDCX prices
    print("\n\n🏦 COINDCX EXCHANGE")
    print("-"*40)
    
    if "coindcx:spot:BTC" in prices:
        btc = prices["coindcx:spot:BTC"]
        print(f"BTC/USDT Spot: ${btc.get('price', 'N/A')}")
        if btc.get('volume_24h'):
            print(f"  24h Volume: {btc.get('volume_24h', 'N/A')}")
    
    if "coindcx:spot:ETH" in prices:
        eth = prices["coindcx:spot:ETH"]
        print(f"\nETH/USDT Spot: ${eth.get('price', 'N/A')}")
        if eth.get('volume_24h'):
            print(f"  24h Volume: {eth.get('volume_24h', 'N/A')}")
    
    if "coindcx:futures:BTC" in prices:
        btc_fut = prices["coindcx:futures:BTC"]
        print(f"\nBTC Futures: ${btc_fut.get('price', 'N/A')}")
    
    if "coindcx:futures:ETH" in prices:
        eth_fut = prices["coindcx:futures:ETH"]
        print(f"\nETH Futures: ${eth_fut.get('price', 'N/A')}")
    
    # Price comparison
    print("\n\n📊 PRICE COMPARISON")
    print("-"*40)
    
    if "bybit:spot:BTC" in prices and "coindcx:spot:BTC" in prices:
        bybit_btc = float(prices["bybit:spot:BTC"].get("price", 0))
        coindcx_btc = float(prices["coindcx:spot:BTC"].get("price", 0))
        if bybit_btc and coindcx_btc:
            diff = coindcx_btc - bybit_btc
            diff_pct = (diff / bybit_btc) * 100
            print(f"BTC Price Difference:")
            print(f"  Bybit:   ${bybit_btc:,.2f}")
            print(f"  CoinDCX: ${coindcx_btc:,.2f}")
            print(f"  Spread:  ${diff:,.2f} ({diff_pct:+.2f}%)")
    
    if "bybit:spot:ETH" in prices and "coindcx:spot:ETH" in prices:
        bybit_eth = float(prices["bybit:spot:ETH"].get("price", 0))
        coindcx_eth = float(prices["coindcx:spot:ETH"].get("price", 0))
        if bybit_eth and coindcx_eth:
            diff = coindcx_eth - bybit_eth
            diff_pct = (diff / bybit_eth) * 100
            print(f"\nETH Price Difference:")
            print(f"  Bybit:   ${bybit_eth:,.2f}")
            print(f"  CoinDCX: ${coindcx_eth:,.2f}")
            print(f"  Spread:  ${diff:,.2f} ({diff_pct:+.2f}%)")
    
    print("\n" + "="*80)
    await redis_manager.close()

if __name__ == "__main__":
    asyncio.run(show_prices())