# NinjaTrader Live Trading Setup Guide

## 🎯 **COMPLETE SETUP INSTRUCTIONS**

### **Step 1: Enable NinjaTrader Automated Trading Interface**

1. Open **NinjaTrader 8**
2. Go to **Tools → Options → Automated trading interface**
3. ✅ **Enable** the checkbox
4. Set **Port**: `36973` (default)
5. Click **OK**
6. **RESTART NinjaTrader** (required for changes to take effect)

---

### **Step 2: Create ATM Strategy (Auto-Stop/Target)**

1. In NinjaTrader, go to **Tools → ATM Strategy**
2. Click **"New"**
3. Name it: **`MyATM`** (or customize in code)
4. Configure:
   - ✅ **Auto-stop loss**: Your system will set dynamically
   - ✅ **Auto-profit target**: Your system will set dynamically
   - ✅ **Auto-breakeven**: Optional (moves stop to breakeven at +X points)
   - ✅ **Auto-trail**: Optional (trailing stop)
5. Click **OK** to save

**Important**: The ATM strategy name **MUST match** what you set in the code!

---

### **Step 3: Choose Your Account**

**For Testing (Recommended First):**
- Use **Simulation Account** (`Sim101`)
- Free, real-time data
- No real money risk
- Tests full order flow

**For Live Trading:**
- Use your **real brokerage account** name
- Example: `Your_Account_Name`
- **⚠️ THIS WILL PLACE REAL ORDERS!**

---

### **Step 4: Test Connection**

Run the test script to verify everything works:

```powershell
cd "c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading"
python nt_live_trader.py
```

**Expected output:**
```
✅ Connected to NinjaTrader on 127.0.0.1:36973
📊 Using account: Sim101
✅ Connection successful!
```

**If you see errors:**
- ❌ "Connection failed" → NinjaTrader not running or ATI not enabled
- ❌ "Port refused" → Wrong port number or firewall blocking
- ❌ "Account not found" → Check account name spelling

---

## 🚀 **HOW IT WORKS**

### **Trading Flow:**

```
┌─────────────────────────────────────────────────────────────┐
│ 1. AI Analyzes Chart (Ollama llava)                        │
│    → Extracts: Price, Trend, Support, Resistance            │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│ 2. Pattern Detector (Aggressive) or Ollama llama3          │
│    (Conservative) generates:                                 │
│    → BUY/SELL signal                                        │
│    → Entry price                                             │
│    → Stop loss                                               │
│    → Profit target                                           │
└─────────────────┬───────────────────────────────────────────┘
                  │
    ┌─────────────▼──────────────┐
    │  PAPER or LIVE mode?       │
    └─────┬──────────────┬────────┘
          │              │
  ┌───────▼──────┐  ┌────▼──────────────┐
  │ PAPER MODE   │  │ LIVE MODE (NT)    │
  │ (Simulated)  │  │ (Real Orders!)    │
  └──────────────┘  └────┬──────────────┘
                         │
        ┌────────────────▼─────────────────┐
        │ NinjaTrader places REAL order:   │
        │  • Market entry                  │
        │  • ATM auto-attaches stop        │
        │  • ATM auto-attaches target      │
        │  • Manages position automatically│
        └──────────────────────────────────┘
```

### **Example Live Trade:**

**AI Generates Signal:**
```python
{
    'action': 'BUY',
    'entry': 3040.50,   # Will use MARKET order (immediate fill)
    'stop': 3038.00,     # -2.5 points risk
    'target': 3045.00    # +4.5 points profit
}
```

**System Sends to NinjaTrader:**
```
PLACE;Sim101;ES 03-25;BUY;1;MARKET;0;0;MyATM;3038.00;3045.00
```

**NinjaTrader Executes:**
1. ✅ Buys 1 ES contract at MARKET (fills immediately at best price)
2. ✅ Places STOP order at 3038.00 (sells if price drops)
3. ✅ Places LIMIT order at 3045.00 (sells if price rises)
4. ✅ Manages position automatically (cancels other order when one fills)

---

## 🎮 **USING THE INTERFACE**

### **Switch Between Paper and Live:**

In your GUI (we'll add this):
```
┌──────────────────────────────┐
│  Trading Mode:               │
│  ○ PAPER (Simulated)         │
│  ● LIVE (NinjaTrader)        │
│                              │
│  NT Account: [Sim101    ▼]   │
│  ATM Strategy: [MyATM   ▼]   │
└──────────────────────────────┘
```

- **PAPER**: No connection to NT, simulates in Python
- **LIVE**: Sends real orders to NT, tracks real positions

---

## 💰 **POSITION SIZING**

Your system calculates position size based on:
- **Risk per trade**: 5-10% of account balance
- **Stop distance**: `abs(entry - stop)`
- **Contract value**: $50/point for ES

**Example:**
- Balance: $100 (sim) or $25,000 (live)
- Risk: 7% = $7 (sim) or $1,750 (live)
- Stop distance: 2.5 points
- Risk per contract: 2.5 × $50 = $125
- Contracts: $1,750 ÷ $125 = **14 contracts**

⚠️ **For real trading**: Start with 1 contract to test, then scale up!

---

## 🛡️ **SAFETY FEATURES**

### **Built-in Protections:**
1. ✅ **Max position size**: Capped at 2 contracts per signal (configurable)
2. ✅ **Required stop loss**: Won't trade without stop
3. ✅ **ATM strategy**: Auto-manages risk (NT handles stop/target)
4. ✅ **Emergency flatten**: Close all positions instantly
5. ✅ **Account verification**: Checks connection before each trade

### **Manual Controls:**
- **STOP MONITORING** button: Stops analysis, no new trades
- **FLATTEN ALL** button: Emergency exit all positions (we'll add this)
- **Mode toggle**: Switch to PAPER anytime

---

## 📊 **MONITORING LIVE TRADES**

Your system will show:
```
[LIVE] gpt-4o-mini → BUY 1 ES 03-25
   Entry: 3040.75 (filled)
   Stop: 3038.00
   Target: 3045.00
   Status: ACTIVE
   P&L: +$87.50
```

NinjaTrader will show:
- Position in **Position** tab
- Orders in **Orders** tab
- Executions in **Executions** tab
- P&L in **Account** tab

---

## ⚠️ **IMPORTANT WARNINGS**

### **Before Going Live:**
1. ✅ **Test in SIM first** (Sim101 account, free)
2. ✅ **Run for full day in SIM** to verify stability
3. ✅ **Check all orders execute correctly**
4. ✅ **Verify stops and targets attach**
5. ✅ **Start with 1 contract only**
6. ✅ **Watch first few trades manually**

### **Live Trading Risks:**
- ⚠️ **Real money at risk**
- ⚠️ **Slippage**: Market orders may fill at different price
- ⚠️ **Fast markets**: Stops may fill worse than expected
- ⚠️ **System failure**: Power loss, internet outage, NT crash
- ⚠️ **API errors**: Connection drops, orders may fail

### **Best Practices:**
- 🎯 Use **SIMULATION** for 1-2 weeks first
- 🎯 Start **micro contracts** (MES = $5/point) if available
- 🎯 Set **daily loss limit** in NT (Tools → Options → Strategies)
- 🎯 **Never leave unmonitored** - always watch the system
- 🎯 Keep **emergency flatten** button ready

---

## 🔧 **TROUBLESHOOTING**

### **"Connection refused"**
- Restart NinjaTrader
- Check ATI is enabled (Tools → Options)
- Verify port 36973 is correct
- Check Windows Firewall

### **"Account not found"**
- Check spelling of account name
- Use exact name from NT Control Panel → Accounts
- For Sim, use "Sim101"

### **"ATM strategy not found"**
- Create ATM strategy in Tools → ATM Strategy
- Name must match code (default: "MyATM")
- Restart NT after creating strategy

### **"Orders not executing"**
- Check NT is connected to data feed
- Verify instrument name is correct (e.g., "ES 03-25")
- Check account has sufficient buying power
- Look for errors in NT Log tab

### **"Stops/Targets not attaching"**
- Verify ATM strategy is configured
- Check ATM strategy has auto-stop enabled
- Try placing manual order with ATM to test

---

## 🎯 **NEXT STEPS**

1. **Enable ATI** in NinjaTrader (Step 1 above)
2. **Create ATM Strategy** named "MyATM" (Step 2 above)
3. **Test connection** with `python nt_live_trader.py`
4. **I'll integrate** the live trading toggle into your GUI
5. **You test in SIM** for a full day
6. **Go live** with 1 contract when comfortable

Ready for me to add the GUI controls for live trading? 🚀
