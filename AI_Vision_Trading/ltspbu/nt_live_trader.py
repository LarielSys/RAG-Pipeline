"""
NinjaTrader Live Trading Module
Handles real order execution via NinjaTrader 8 ATM Strategy
"""
import clr
import sys
from datetime import datetime

# Add NinjaTrader DLL path
sys.path.append(r"C:\Program Files\NinjaTrader 8\bin")
clr.AddReference("NinjaTrader.Client")
from NinjaTrader.Client import Client


class NTLiveTrader:
    """
    Manages live trading through NinjaTrader 8
    Places real orders with ATM strategies (auto-attached stops/targets)
    """
    
    def __init__(self, host="127.0.0.1", port=36973, account="Sim101", atm_strategy="MyATM"):
        self.host = host
        self.port = port
        self.account = account
        self.atm_strategy = atm_strategy
        self.client = None
        self.connected = False
        self.active_positions = {}  # Track positions by AI account
        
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
            print(f"✅ Connected to NinjaTrader on {self.host}:{self.port}")
            print(f"📊 Using account: {self.account}")
            return True
        except Exception as e:
            raise Exception(f"NT connection failed: {e}")
    
    def disconnect(self):
        """Disconnect from NinjaTrader"""
        if self.client:
            self.client.TearDown()
            self.connected = False
            print("🔌 Disconnected from NinjaTrader")
    
    def place_order(self, ai_account, instrument, action, quantity, stop_loss, profit_target):
        """
        Place live order with ATM strategy
        
        Args:
            ai_account: 'gpt-4o-mini' or 'gpt-4o' (for tracking)
            instrument: 'ES 03-25' (E-Mini S&P March 2025)
            action: 'BUY' or 'SELL'
            quantity: Number of contracts (int, round down from float)
            stop_loss: Stop price
            profit_target: Target price
        
        Returns:
            order_id if successful, None if failed
        """
        if not self.connected:
            raise Exception("Not connected to NinjaTrader")
        
        # Round quantity to nearest integer (NT requires whole contracts)
        qty = int(quantity)
        if qty < 1:
            print(f"⚠️ Quantity {quantity} rounds to 0, skipping order")
            return None
        
        try:
            # Build order command string
            # Format: PLACE;<account>;<instrument>;<action>;<qty>;<orderType>;<limitPrice>;<stopPrice>;<strategy>;<stopLoss>;<profitTarget>
            order_command = (
                f"PLACE;{self.account};{instrument};{action};{qty};MARKET;0;0;"
                f"{self.atm_strategy};{stop_loss};{profit_target}"
            )
            
            print(f"\n🔥 [LIVE ORDER] {ai_account} → {action} {qty} {instrument}")
            print(f"   Entry: MARKET, Stop: {stop_loss:.2f}, Target: {profit_target:.2f}")
            
            # Send order to NinjaTrader
            result = self.client.Command("ORDER", order_command)
            
            if result == 0:
                # Generate order ID for tracking
                order_id = f"{ai_account}_{datetime.now().strftime('%H%M%S')}"
                
                # Track position
                self.active_positions[ai_account] = {
                    'order_id': order_id,
                    'instrument': instrument,
                    'action': action,
                    'quantity': qty,
                    'stop': stop_loss,
                    'target': profit_target,
                    'timestamp': datetime.now()
                }
                
                print(f"✅ Order sent successfully! Order ID: {order_id}")
                return order_id
            else:
                print(f"❌ Order failed with code: {result}")
                return None
                
        except Exception as e:
            print(f"❌ Order error: {e}")
            return None
    
    def cancel_order(self, ai_account):
        """Cancel active orders for an AI account"""
        if ai_account not in self.active_positions:
            return False
        
        try:
            # Send cancel command to NT
            cancel_command = f"CANCEL;{self.account};ALL"
            result = self.client.Command("ORDER", cancel_command)
            
            if result == 0:
                print(f"🛑 Cancelled orders for {ai_account}")
                del self.active_positions[ai_account]
                return True
            else:
                print(f"❌ Cancel failed with code: {result}")
                return False
        except Exception as e:
            print(f"❌ Cancel error: {e}")
            return False
    
    def get_account_value(self):
        """Get current account balance from NinjaTrader"""
        if not self.connected:
            return None
        
        try:
            # Request account data
            result = self.client.AccountValue(self.account, "TotalCashBalance")
            return result if result > 0 else None
        except Exception as e:
            print(f"❌ Account query error: {e}")
            return None
    
    def get_position_size(self, instrument):
        """Get current position size for instrument"""
        if not self.connected:
            return 0
        
        try:
            result = self.client.MarketPosition(instrument)
            return result
        except Exception as e:
            print(f"❌ Position query error: {e}")
            return 0
    
    def flatten_all(self):
        """Emergency flatten all positions"""
        try:
            flatten_command = f"FLATTENEVERYTHING;{self.account}"
            result = self.client.Command("ORDER", flatten_command)
            
            if result == 0:
                print("🚨 EMERGENCY FLATTEN: All positions closed!")
                self.active_positions.clear()
                return True
            else:
                print(f"❌ Flatten failed with code: {result}")
                return False
        except Exception as e:
            print(f"❌ Flatten error: {e}")
            return False


# Test connection
if __name__ == "__main__":
    print("Testing NinjaTrader Live Trading Connection...")
    print("="*60)
    
    trader = NTLiveTrader(account="Sim101", atm_strategy="MyATM")
    
    try:
        trader.connect()
        print("\n✅ Connection successful!")
        
        # Get account value
        balance = trader.get_account_value()
        if balance:
            print(f"💰 Account Balance: ${balance:,.2f}")
        
        # Test position query
        pos = trader.get_position_size("ES 03-25")
        print(f"📊 Current Position: {pos} contracts")
        
        trader.disconnect()
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure NinjaTrader 8 is RUNNING")
        print("2. Enable 'Automated Trading Interface' in Tools → Options")
        print("3. Set correct port (default 36973)")
        print("4. Create an ATM strategy named 'MyATM' (or change the name above)")
