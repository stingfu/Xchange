# Crypto Price Fetcher 📈

A complete Python application that fetches real-time cryptocurrency prices (BTC & ETH) from Bybit and CoinDCX exchanges, including spot and futures/perpetual prices with funding rates.

## Features ✨

- **Bybit Exchange**: Fetches spot and perpetual prices with funding rates via API
- **CoinDCX Exchange**: 
  - Spot prices via API
  - Futures prices via web scraping (browser automation)
- **Redis Storage**: Stores all price data in Redis for real-time access
- **Continuous Monitoring**: Option to run continuously with customizable intervals
- **Clean Display**: Formatted output showing all prices at a glance

## Installation 📦

### 1. Prerequisites

```bash
# Install Redis (macOS)
brew install redis
brew services start redis

# Install Redis (Ubuntu/Debian)
sudo apt-get install redis-server
sudo systemctl start redis
```

### 2. Install Python Dependencies

```bash
# Clone or create the project directory
cd /Users/drac/crypto_price_fetcher

# Install required packages
pip3 install -r requirements.txt

# Install Playwright browser (for CoinDCX futures scraping)
playwright install chromium
```

## Usage 🚀

### Basic Usage (Run Once)

```bash
python3 complete_price_fetcher.py
```

### Continuous Monitoring

```bash
# Run continuously with default 30-second interval
python3 complete_price_fetcher.py --continuous

# Run with custom interval (e.g., 60 seconds)
python3 complete_price_fetcher.py --continuous --interval 60

# Short form
python3 complete_price_fetcher.py -c -i 60
```

### Without Redis

```bash
# Run without Redis storage (display only)
python3 complete_price_fetcher.py --no-redis
```

## Data Structure 📊

### Prices Fetched

#### Bybit
- BTC Spot Price (BTCUSDT)
- ETH Spot Price (ETHUSDT)
- BTC Perpetual Price with Funding Rate
- ETH Perpetual Price with Funding Rate

#### CoinDCX
- BTC Spot Price (BTCUSDT)
- ETH Spot Price (ETHUSDT)
- BTC Futures Price (B-BTC_USDT) - via web scraping
- ETH Futures Price (B-ETH_USDT) - via web scraping

### Redis Keys

Data is stored in Redis with the following structure:

```
bybit:spot:BTC          -> {"price": "112798.8", "timestamp": "2025-01-09T19:08:43"}
bybit:spot:ETH          -> {"price": "4452.01", "timestamp": "2025-01-09T19:08:43"}
bybit:perpetual:BTC     -> {"price": "112750.50", "funding_rate": "0.0001", "timestamp": "..."}
bybit:perpetual:ETH     -> {"price": "4449.75", "funding_rate": "0.0001", "timestamp": "..."}

coindcx:spot:BTC        -> {"price": "112792.3", "timestamp": "2025-01-09T19:08:43"}
coindcx:spot:ETH        -> {"price": "4452.77", "timestamp": "2025-01-09T19:08:43"}
coindcx:futures:BTC     -> {"price": "112710.1", "timestamp": "2025-01-09T19:08:43"}
coindcx:futures:ETH     -> {"price": "4440.5", "timestamp": "2025-01-09T19:08:43"}
```

## Output Example 📋

```
======================================================================
CRYPTO PRICES - 2025-01-09 19:08:43
======================================================================

📊 BYBIT EXCHANGE:
-----------------------------------
  BTC Spot:       $112,798.80
  ETH Spot:       $4,452.01
  BTC Perpetual:  $112,750.50
  ETH Perpetual:  $4,449.75
  BTC Funding:    0.01%
  ETH Funding:    0.01%

📊 COINDCX EXCHANGE:
-----------------------------------
  BTC Spot:       $112,792.30
  ETH Spot:       $4,452.77
  BTC Futures:    $112,710.10
  ETH Futures:    $4,440.50
======================================================================
```

## Architecture 🏗️

The application consists of several components:

1. **RedisManager**: Handles Redis connections and data storage
2. **BybitClient**: Fetches prices from Bybit REST API
3. **CoinDCXClient**: Fetches spot prices via API and futures via web scraping
4. **CryptoPriceFetcher**: Main coordinator class that manages all components

## Troubleshooting 🔧

### Redis Connection Error
```bash
# Make sure Redis is running
brew services start redis  # macOS
sudo systemctl start redis  # Linux
```

### Playwright Browser Error
```bash
# Reinstall Playwright browsers
playwright install chromium
```

### CoinDCX Futures Not Loading
- The futures prices are scraped from the web platform
- If they fail to load, you can view them directly at:
  - BTC: https://coindcx.com/futures/B-BTC_USDT
  - ETH: https://coindcx.com/futures/B-ETH_USDT

## Notes 📝

- **Bybit API**: Full public API access for all market data
- **CoinDCX API**: Public API only provides spot prices
- **CoinDCX Futures**: Retrieved via browser automation as they're not available in public API
- **Rate Limits**: Be mindful of API rate limits when setting update intervals

## Requirements 📋

- Python 3.7+
- Redis server
- Chrome/Chromium browser (installed via Playwright)
- Internet connection

## License

MIT License - Feel free to use and modify as needed.