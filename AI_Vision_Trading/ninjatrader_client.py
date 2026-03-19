"""
NinjaTrader Market Data Client
Connects to NinjaTrader 8 via Automated Trading Interface
"""
import clr
import sys
from collections import deque
from datetime import datetime
import requests

# Add NinjaTrader DLL path
sys.path.append(r"C:\Program Files\NinjaTrader 8\bin")
clr.AddReference("NinjaTrader.Client")
from NinjaTrader.Client import Client


class NinjaTraderClient:
    """
    Client for retrieving real-time market data from NinjaTrader 8
    """
    
    # Market data types
    LAST = 0
    BID = 1
    ASK = 2
    OPEN = 3
    CLOSE = 4
    HIGH = 5
    LOW = 6
    VOLUME = 7
    OPEN_INTEREST = 8
    
    def __init__(self, host="127.0.0.1", port=36973):
        self.host = host
        self.port = port
        self.client = None
        self.connected = False
        self.subscribed_instruments = set()
        
    def connect(self):
        """Connect to NinjaTrader"""
        try:
            self.client = Client()
            result = self.client.SetUp(self.host, self.port)
            
            if result != 0:
                raise Exception(f"SetUp failed with code: {result}")
            
            conn_status = self.client.Connected(0)
            if conn_status != 0:
                raise Exception(f"Not connected (code: {conn_status})")
            
            self.connected = True
            return True
        except Exception as e:
            raise Exception(f"Connection failed: {e}")
    
    def disconnect(self):
        """Disconnect from NinjaTrader"""
        if self.client:
            # Unsubscribe from all instruments
            for instrument in list(self.subscribed_instruments):
                self.unsubscribe(instrument)
            
            self.client.TearDown()
            self.connected = False
    
    def subscribe(self, instrument):
        """Subscribe to market data for an instrument"""
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        result = self.client.SubscribeMarketData(instrument)
        if result == 0:
            self.subscribed_instruments.add(instrument)
            return True
        else:
            raise Exception(f"Subscribe failed for {instrument} (code: {result})")
    
    def unsubscribe(self, instrument):
        """Unsubscribe from market data"""
        if instrument in self.subscribed_instruments:
            self.client.UnsubscribeMarketData(instrument)
            self.subscribed_instruments.remove(instrument)
    
    def get_market_data(self, instrument):
        """
        Get current market data for an instrument
        Returns dict with Last, Bid, Ask, Volume
        """
        if instrument not in self.subscribed_instruments:
            raise Exception(f"Not subscribed to {instrument}")
        
        data = {}
        
        # Get Last
        last = self.client.MarketData(instrument, self.LAST)
        print(f"[DEBUG] {instrument} - Last: {last}")
        
        # Check if this is crypto and NT returns 0 (no API data available)
        if last == 0.0 and 'ETH' in instrument.upper():
            print(f"[DEBUG] NinjaTrader returned 0 for {instrument}, using fallback crypto API")
            return self.get_crypto_fallback_data(instrument)
        
        data['last'] = last if last > 0 else None
        
        # Get Bid
        bid = self.client.MarketData(instrument, self.BID)
        print(f"[DEBUG] {instrument} - Bid: {bid}")
        data['bid'] = bid if bid > 0 else None
        
        # Get Ask
        ask = self.client.MarketData(instrument, self.ASK)
        print(f"[DEBUG] {instrument} - Ask: {ask}")
        data['ask'] = ask if ask > 0 else None
        
        # Get Volume
        volume = self.client.MarketData(instrument, self.VOLUME)
        data['volume'] = volume if volume > 0 else None
        
        data['timestamp'] = datetime.now()
        
        return data
    
    def get_crypto_fallback_data(self, instrument):
        """
        Fallback method to get crypto data from public API when NT doesn't provide it
        """
        try:
            # Map instrument to crypto symbol
            if 'ETHUSD' in instrument.upper():
                symbol = 'ETH-USD'
            else:
                symbol = 'ETH-USD'  # default
            
            # Use Coinbase Pro API (free, no key required, works globally)
            url = f"https://api.coinbase.com/v2/prices/{symbol}/spot"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                json_data = response.json()
                price = float(json_data['data']['amount'])
                
                # Coinbase spot price doesn't include bid/ask, simulate small spread
                data = {
                    'last': price,
                    'bid': price - 1.0,  # $1 spread
                    'ask': price + 1.0,
                    'volume': 1000000,  # Placeholder
                    'timestamp': datetime.now()
                }
                print(f"[DEBUG] Coinbase API returned: Last={price:.2f}")
                return data
            else:
                print(f"[WARNING] Coinbase API failed with status {response.status_code}")
                return self.get_empty_data()
        except Exception as e:
            print(f"[WARNING] Crypto API error: {e}")
            return self.get_empty_data()
    
    def get_empty_data(self):
        """Return empty data structure"""
        return {
            'last': None,
            'bid': None,
            'ask': None,
            'volume': None,
            'timestamp': datetime.now()
        }
    
    def get_ohlc_data(self, instrument):
        """
        Get OHLC (Open, High, Low, Close) data
        """
        if instrument not in self.subscribed_instruments:
            raise Exception(f"Not subscribed to {instrument}")
        
        data = {}
        
        # Get Open
        open_price = self.client.MarketData(instrument, self.OPEN)
        data['open'] = open_price if open_price > 0 else None
        
        # Get High
        high = self.client.MarketData(instrument, self.HIGH)
        data['high'] = high if high > 0 else None
        
        # Get Low
        low = self.client.MarketData(instrument, self.LOW)
        data['low'] = low if low > 0 else None
        
        # Get Close (Last)
        close = self.client.MarketData(instrument, self.LAST)
        data['close'] = close if close > 0 else None
        
        # Get Volume
        volume = self.client.MarketData(instrument, self.VOLUME)
        data['volume'] = volume if volume > 0 else None
        
        return data
    
    def place_order(self, instrument, action, quantity, order_type='MARKET', price=0, account='Sim101'):
        """
        Place an order through NinjaTrader ATI
        
        Args:
            instrument: Trading instrument (e.g. "ES 12-25")
            action: 'BUY' or 'SELL'
            quantity: Number of contracts
            order_type: 'MARKET' or 'LIMIT' (default: 'MARKET')
            price: Limit price (only for LIMIT orders)
            account: NinjaTrader account name (default: 'Sim101')
        
        Returns:
            True if successful
        """
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        # Build order command string for ATI
        # Format: PLACE;AccountName;Instrument;Action;Quantity;OrderType;LimitPrice;StopPrice
        order_cmd = f"PLACE;{account};{instrument};{action};{quantity};{order_type}"
        
        if order_type == 'LIMIT':
            order_cmd += f";{price};0"
        else:
            order_cmd += ";0;0"
        
        # Send order command
        try:
            result = self.client.Command("ORDER", order_cmd)
            if result == 0:
                return True
            else:
                raise Exception(f"Order placement failed with code: {result}")
        except Exception as e:
            raise Exception(f"Order execution error: {e}")
    
    def flatten_position(self, instrument, account='Sim101'):
        """
        Flatten (close) all positions for an instrument
        
        Args:
            instrument: Trading instrument
            account: NinjaTrader account name
        """
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        # Build flatten command
        flatten_cmd = f"FLATTENEVERYTHING;{account}"
        
        try:
            result = self.client.Command("ORDER", flatten_cmd)
            if result == 0:
                return True
            else:
                raise Exception(f"Flatten failed with code: {result}")
        except Exception as e:
            raise Exception(f"Flatten error: {e}")
    
    def get_account_info(self, account='Sim101'):
        """
        Get account information from NinjaTrader
        
        Args:
            account: NinjaTrader account name
            
        Returns:
            dict with account info: balance, buying_power, realized_pnl, etc.
        """
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        try:
            # Query account command
            result = self.client.Command("ACCOUNT", account)
            
            # Parse the response
            # Format: Account;Balance;BuyingPower;CashValue;RealizedPnL;UnrealizedPnL
            if result and isinstance(result, str):
                parts = result.split(';')
                if len(parts) >= 6:
                    return {
                        'account': parts[0],
                        'balance': float(parts[1]) if parts[1] else 0.0,
                        'buying_power': float(parts[2]) if parts[2] else 0.0,
                        'cash_value': float(parts[3]) if parts[3] else 0.0,
                        'realized_pnl': float(parts[4]) if parts[4] else 0.0,
                        'unrealized_pnl': float(parts[5]) if parts[5] else 0.0
                    }
            
            # If parsing fails, return default
            return {
                'account': account,
                'balance': 0.0,
                'buying_power': 0.0,
                'cash_value': 0.0,
                'realized_pnl': 0.0,
                'unrealized_pnl': 0.0
            }
        except Exception as e:
            raise Exception(f"Account query error: {e}")
    
    def get_positions(self, account='Sim101'):
        """
        Get current positions from NinjaTrader
        
        Args:
            account: NinjaTrader account name
            
        Returns:
            list of position dicts with instrument, quantity, avg_price, etc.
        """
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        try:
            # Query positions command
            result = self.client.Command("POSITIONS", account)
            
            positions = []
            if result and isinstance(result, str):
                # Parse position data
                # Format: Instrument;Quantity;AvgPrice;MarketPosition
                lines = result.split('\n')
                for line in lines:
                    if line.strip():
                        parts = line.split(';')
                        if len(parts) >= 4:
                            positions.append({
                                'instrument': parts[0],
                                'quantity': int(parts[1]) if parts[1] else 0,
                                'avg_price': float(parts[2]) if parts[2] else 0.0,
                                'market_position': parts[3]  # 'Long' or 'Short'
                            })
            
            return positions
        except Exception as e:
            raise Exception(f"Position query error: {e}")


class MarketDataCollector:
    """
    Collects and maintains a rolling window of market data
    """
    
    def __init__(self, instrument, max_bars=50):
        self.instrument = instrument
        self.max_bars = max_bars
        self.bars = deque(maxlen=max_bars)
        self.client = NinjaTraderClient()
    
    def start(self):
        """Start collecting data"""
        self.client.connect()
        self.client.subscribe(self.instrument)
    
    def stop(self):
        """Stop collecting data"""
        self.client.disconnect()
    
    def collect_tick(self):
        """Collect one tick of market data"""
        data = self.client.get_market_data(self.instrument)
        
        # If we have existing data, check if we should create a new bar
        if len(self.bars) == 0:
            # First bar
            bar = {
                'open': data['last'],
                'high': data['last'],
                'low': data['last'],
                'close': data['last'],
                'volume': data.get('volume', 0),
                'timestamp': data['timestamp']
            }
            self.bars.append(bar)
        else:
            # Update current bar
            current_bar = self.bars[-1]
            current_bar['high'] = max(current_bar['high'], data['last']) if data['last'] else current_bar['high']
            current_bar['low'] = min(current_bar['low'], data['last']) if data['last'] else current_bar['low']
            current_bar['close'] = data['last']
            current_bar['volume'] = data.get('volume', current_bar['volume'])
        
        return data
    
    def get_bars(self, count=None):
        """Get the most recent bars"""
        if count is None:
            return list(self.bars)
        else:
            return list(self.bars)[-count:]
    
    def format_for_analysis(self, bar_count=20):
        """
        Format recent bars as text for OpenAI analysis
        """
        bars = self.get_bars(bar_count)
        
        if not bars:
            return "No data available"
        
        lines = []
        lines.append(f"Market Data for {self.instrument}")
        lines.append(f"Last {len(bars)} data points\n")
        lines.append("Timestamp           | Open    | High    | Low     | Close   | Change")
        lines.append("-" * 75)
        
        for i, bar in enumerate(bars):
            ts = bar['timestamp'].strftime("%H:%M:%S")
            
            # Calculate change from previous bar
            if i > 0:
                change = bar['close'] - bars[i-1]['close']
                change_pct = (change / bars[i-1]['close']) * 100
                change_str = f"{change:+6.2f} ({change_pct:+.2f}%)"
            else:
                change_str = "    --    "
            
            lines.append(
                f"{ts:19} | {bar['open']:7.2f} | {bar['high']:7.2f} | "
                f"{bar['low']:7.2f} | {bar['close']:7.2f} | {change_str}"
            )
        
        # Add summary statistics
        lines.append("\n" + "=" * 75)
        lines.append("Summary:")
        recent_high = max(bar['high'] for bar in bars)
        recent_low = min(bar['low'] for bar in bars)
        current_price = bars[-1]['close']
        start_price = bars[0]['open']
        total_change = current_price - start_price
        total_change_pct = (total_change / start_price) * 100
        
        lines.append(f"  Range: {recent_low:.2f} - {recent_high:.2f}")
        lines.append(f"  Current: {current_price:.2f}")
        lines.append(f"  Change: {total_change:+.2f} ({total_change_pct:+.2f}%)")
        
        return "\n".join(lines)


if __name__ == "__main__":
    # Test the client
    print("Testing NinjaTrader Client...")
    
    try:
        client = NinjaTraderClient()
        print("✓ Client created")
        
        print("\nConnecting to NinjaTrader...")
        client.connect()
        print("✓ Connected!")
        
        instrument = "ES 12-25"
        print(f"\nSubscribing to {instrument}...")
        client.subscribe(instrument)
        print("✓ Subscribed!")
        
        print(f"\nGetting market data for {instrument}...")
        data = client.get_market_data(instrument)
        print(f"  Last: {data['last']}")
        print(f"  Bid:  {data['bid']}")
        print(f"  Ask:  {data['ask']}")
        print(f"  Time: {data['timestamp']}")
        
        print("\n✓ Test successful!")
        
        client.disconnect()
        print("✓ Disconnected")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
