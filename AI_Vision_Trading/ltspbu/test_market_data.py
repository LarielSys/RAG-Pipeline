"""
Test real-time market data retrieval from NinjaTrader
"""
import clr
import sys
import time

sys.path.append(r"C:\Program Files\NinjaTrader 8\bin")
clr.AddReference("NinjaTrader.Client")
from NinjaTrader.Client import Client

# Market data types (from NinjaTrader docs)
# 0 = Last
# 1 = Bid  
# 2 = Ask
# 3 = Opening
# 4 = Close
# 5 = High
# 6 = Low
# 7 = Volume
# 8 = OpenInterest

DATA_TYPES = {
    0: "Last",
    1: "Bid",
    2: "Ask",
    3: "Open",
    4: "Close",
    5: "High",
    6: "Low",
    7: "Volume",
    8: "OpenInterest"
}

try:
    client = Client()
    
    print("Connecting to NinjaTrader...")
    setup_result = client.SetUp("127.0.0.1", 36973)
    
    if setup_result != 0:
        print(f"✗ Setup failed with code: {setup_result}")
        exit(1)
    
    conn_status = client.Connected(0)
    if conn_status != 0:
        print(f"✗ Not connected (code: {conn_status})")
        exit(1)
    
    print("✓ Connected!\n")
    
    instrument = "ES 03-25"
    print(f"Subscribing to {instrument}...")
    sub_result = client.SubscribeMarketData(instrument)
    
    if sub_result != 0:
        print(f"✗ Subscribe failed with code: {sub_result}")
        client.TearDown()
        exit(1)
    
    print("✓ Subscribed!\n")
    print("Waiting 2 seconds for data...")
    time.sleep(2)
    
    print("\n" + "="*60)
    print(f"Market Data for {instrument}")
    print("="*60)
    
    # Try each market data type
    for data_type, name in DATA_TYPES.items():
        try:
            result = client.MarketData(instrument, data_type)
            
            if result == 0:  # Success
                # Try to get the value using GetDouble
                try:
                    value = client.GetDouble(name)
                    print(f"{name:15} = {value}")
                except Exception as e:
                    # Try GetString as fallback
                    try:
                        value = client.GetString(name)
                        print(f"{name:15} = {value}")
                    except:
                        print(f"{name:15} = (error retrieving value)")
            else:
                print(f"{name:15} = (error code: {result})")
        except Exception as e:
            print(f"{name:15} = Exception: {e}")
    
    print("\n" + "="*60)
    print("Testing continuous updates (5 iterations)...")
    print("="*60)
    
    for i in range(5):
        time.sleep(1)
        
        # Get Last, Bid, Ask
        try:
            client.MarketData(instrument, 0)  # Last
            last = client.GetDouble("Last")
            
            client.MarketData(instrument, 1)  # Bid
            bid = client.GetDouble("Bid")
            
            client.MarketData(instrument, 2)  # Ask
            ask = client.GetDouble("Ask")
            
            print(f"[{i+1}] Last: {last:8.2f}  Bid: {bid:8.2f}  Ask: {ask:8.2f}")
        except Exception as e:
            print(f"[{i+1}] Error: {e}")
    
    print("\n✓ Unsubscribing...")
    client.UnsubscribeMarketData(instrument)
    
    print("✓ Closing connection...")
    client.TearDown()
    
    print("\n✓ Test complete!")

except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
