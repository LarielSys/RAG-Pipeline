"""
Test different instrument name formats
"""
import clr
import sys
import time

sys.path.append(r"C:\Program Files\NinjaTrader 8\bin")
clr.AddReference("NinjaTrader.Client")
from NinjaTrader.Client import Client

# Try different instrument naming conventions
instruments_to_try = [
    "ES 12-25",
    "ES 03-25", 
    "ESZ25",
    "ESH25",
    "ES=F",
    "ES ##-##",
    "@ES",
    "ES",
]

try:
    client = Client()
    
    print("Connecting to NinjaTrader...")
    client.SetUp("127.0.0.1", 36973)
    conn_status = client.Connected(0)
    
    if conn_status != 0:
        print(f"✗ Not connected")
        exit(1)
    
    print("✓ Connected!\n")
    
    for instrument in instruments_to_try:
        print(f"\n{'='*60}")
        print(f"Testing: {instrument}")
        print(f"{'='*60}")
        
        sub_result = client.SubscribeMarketData(instrument)
        print(f"Subscribe result: {sub_result}", end="")
        
        if sub_result == 0:
            print(" ✓ Success!")
            
            # Wait for data
            time.sleep(1)
            
            # Try to get Last price
            result = client.MarketData(instrument, 0)
            print(f"  MarketData result: {result}")
            
            # The result might actually BE the price!
            if result > 100:  # Prices are typically > 100 for ES
                print(f"  ✓✓✓ RESULT IS THE PRICE: {result}")
                last_price = result
                
                # Try to get Bid/Ask
                bid_result = client.MarketData(instrument, 1)
                ask_result = client.MarketData(instrument, 2)
                print(f"  Bid: {bid_result}, Ask: {ask_result}")
                
                if bid_result > 100 and ask_result > 100:
                    print(f"  ✓✓✓ GOT LIVE DATA! Use format: '{instrument}'")
            else:
                # Try GetDouble method
                try:
                    last = client.GetDouble("Last")
                    print(f"  Last from GetDouble: {last}")
                    if last > 0:
                        print(f"  ✓ Got data via GetDouble")
                except Exception as e:
                    print(f"  GetDouble error: {e}")
            
            # Unsubscribe
            client.UnsubscribeMarketData(instrument)
        else:
            print(f" ✗ Failed (code: {sub_result})")
    
    client.TearDown()
    print("\n✓ Test complete!")

except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
