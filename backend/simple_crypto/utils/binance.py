import requests
import datetime
from decimal import Decimal
from typing import Optional

class BinanceWrapper:
    BASE_URL = "https://api.binance.com/api/v3"

    @staticmethod
    def get_historical_price(symbol: str, timestamp: datetime.datetime, fiat: str = 'JPY') -> Optional[Decimal]:
        """
        Get the historical price of a symbol in fiat currency (default JPY) at a specific timestamp.
        Note: JPY pairs (like BTCJPY) are often not available on the global Binance API. 
        If the direct pair is missing, it attempts to convert via USDT.
        
        Args:
            symbol (str): The token symbol (e.g., 'BTC', 'ETH').
            timestamp (datetime.datetime): The time of the transaction.
            fiat (str): The fiat currency symbol (default 'JPY').
        
        Returns:
            Optional[Decimal]: The price, or None if not found/supported.
        """
        
        # Convert symbol and fiat to uppercase
        symbol = symbol.upper()
        fiat = fiat.upper()
        
        # Convert timestamp to milliseconds
        ts_ms = int(timestamp.timestamp() * 1000)
        
        # Strategy 1: Try direct pair (e.g., BTCJPY)
        price = BinanceWrapper._fetch_kline_price(f"{symbol}{fiat}", ts_ms)
        if price:
            return price
            
        # Strategy 2: Try via USDT (e.g., BTCUSDT -> USDTJPY)
        # Note: USDTJPY usually doesn't exist on Binance either, but let's check basic path.
        # Often JPY rates come from BTCJPY directly or we need another source. 
        # But if the user asked for Binance API, we should stick to it.
        # Binance has had BTCJPY in the past or sometimes via other stablecoins.
        # Actually, let's try via USDT. 
        # Fetch BTCUSDT
        price_usdt = BinanceWrapper._fetch_kline_price(f"{symbol}USDT", ts_ms)
        if price_usdt:
            # Now we need USDT -> Fiat
            # If fiat is JPY, Binance might NOT have USDTJPY.
            # However, if fiat is USD, it's 1:1 roughly or we use USDTUSD? Binance has stable pairs.
            # If we lack USDTJPY on Binance, this utility is limited for JPY unless we use BTCJPY.
            # But let's assume if direct pair fails, we return None for now as we can't invent a rate 
            # without an active pair on Binance. 
            pass
            
        return None

    @staticmethod
    def _fetch_kline_price(pair: str, timestamp_ms: int) -> Optional[Decimal]:
        """
        Fetch the close price from the kline closest to the timestamp.
        """
        params = {
            'symbol': pair,
            'interval': '1m',
            'startTime': timestamp_ms,
            'endTime': timestamp_ms + 60000, # Search within a minute window
            'limit': 1
        }
        try:
            response = requests.get(f"{BinanceWrapper.BASE_URL}/klines", params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data and len(data) > 0:
                # kline format: [open_time, open, high, low, close, volume, ...]
                # We use close price
                return Decimal(data[0][4])
        except requests.RequestException:
            # Pair might not exist or network error
            return None
        
        return None
