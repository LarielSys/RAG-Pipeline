"""
Test NinjaTrader Client DLL connection using pythonnet
"""
import clr
import sys

# Add NinjaTrader DLL path
sys.path.append(r"C:\Program Files\NinjaTrader 8\bin")

try:
    # Load NinjaTrader.Client.dll
    clr.AddReference("NinjaTrader.Client")
    from NinjaTrader.Client import Client
    
    print("✓ Successfully loaded NinjaTrader.Client.dll")
    print("\nAvailable methods on Client class:")
    
    # List all methods
    methods = [method for method in dir(Client) if not method.startswith('_')]
    for method in sorted(methods):
        print(f"  - {method}")
    
    print("\n" + "="*60)
    print("Attempting connection to NinjaTrader...")
    print("="*60)
    
    # Create client instance (default constructor)
    client = Client()
    
    print(f"\nClient created: {client}")
    
    # SetUp needs host and port - NinjaTrader default is localhost:36973
    try:
        print("\nCalling SetUp('127.0.0.1', 36973)...")
        result = client.SetUp("127.0.0.1", 36973)
        print(f"SetUp() result: {result}")
    except Exception as e:
        print(f"SetUp() error: {e}")
        print("\nMake sure NinjaTrader 8 is running!")
    
    # Check connection status (needs an int parameter - use 0)
    try:
        connection_status = client.Connected(0)
        print(f"\nConnection status code: {connection_status}")
        
        if connection_status == 0:  # 0 = success
            print("\n✓ Successfully connected to NinjaTrader!")
            
            # Test market data subscription
            print("\nTesting market data access...")
            instrument = "ES 03-25"  # E-Mini S&P 500 March 2025
            
            try:
                # Subscribe to market data
                print(f"\nSubscribing to {instrument}...")
                sub_result = client.SubscribeMarketData(instrument)
                print(f"Subscribe result code: {sub_result}")
                
                if sub_result == 0:
                    print("✓ Subscribed successfully!")
                    
                    # Wait a moment for data
                    import time
                    time.sleep(1)
                    
                    # Get current market data using out parameters
                    # Signature: Int32 Last(String instrument, out Double price, Int32 ??? )
                    print("\nAttempting to get market data...")
                    print("(Note: Need to figure out proper out parameter syntax)")
                    
                    # Try using Command method to get data
                    try:
                        # Command might be more straightforward
                        cmd_result = client.Command("LASTTRADE", instrument, "")
                        print(f"Command result: {cmd_result}")
                    except Exception as e:
                        print(f"Command test: {e}")
                    
                    # Try GetDouble/GetString methods
                    try:
                        last_str = client.GetString()
                        print(f"GetString result: {last_str}")
                    except Exception as e:
                        print(f"GetString error: {e}")
                    
                    # Unsubscribe
                    unsub_result = client.UnsubscribeMarketData(instrument)
                    print(f"\nUnsubscribe result: {unsub_result}")
                else:
                    print(f"✗ Subscribe failed with code: {sub_result}")
                
            except Exception as e:
                print(f"Market data error: {e}")
                import traceback
                traceback.print_exc()
            
            # Tear down connection
            client.TearDown()
            print("\n✓ Connection closed")
        else:
            print(f"\n✗ Not connected (code: {connection_status})")
            print("   Make sure NinjaTrader 8 is running")
            print("   Go to Tools -> Options -> Automated Trading Interface")
            print("   Enable 'AT Interface' and set Port to 36973")
    except Exception as e:
        print(f"Connection check error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n✓ Test complete!")
    
except ImportError as e:
    print(f"✗ Failed to load NinjaTrader.Client.dll: {e}")
    print("\nMake sure pythonnet is installed:")
    print("  pip install pythonnet")
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
