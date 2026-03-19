# Live Trading with Daily Loss Limit - Quick Start Guide

## ✅ What's New

Your AI trading system now has **LIVE trading execution** via NinjaTrader with **automatic daily loss protection**!

### New Features:
1. **📄 PAPER / 🔴 LIVE Toggle** - Switch between simulated and live trading
2. **$100 Daily Loss Limit** - Automatic trading shutdown when limit is reached
3. **⚠️ FLATTEN ALL Button** - Emergency close all positions instantly
4. **Real-time P&L Tracking** - See daily profit/loss vs limit
5. **Auto-reset at Midnight** - Fresh start every trading day

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Enable NinjaTrader ATI (One-time Setup)

1. Open **NinjaTrader 8**
2. Go to **Tools → Options → Automated trading interface**
3. ✅ Check **"Enable"**
4. Port: **36973** (default)
5. Click **OK**

### Step 2: Create ATM Strategy (One-time Setup)

1. In NinjaTrader Control Panel, click **Templates → ATM Strategy**
2. Click **Add** → Name it: **MyATM**
3. Configure auto-stops:
   - **Stop Loss**: 2.0 points (or your preference)
   - **Profit Target**: 5.0 points (or your preference)
4. Click **OK** to save

### Step 3: Choose Your Account

In the trading monitor GUI, you'll use:
- **Sim101** - For testing (recommended first!)
- **Your Live Account** - For real trading (after testing)

The account is set in the code:
```python
self.nt_account = 'Sim101'  # Change to your live account name when ready
```

### Step 4: Start Trading!

1. **Run the monitor**: `python ai_trading_monitor_api.py`
2. **Test in PAPER mode first** - Verify signals are good
3. **Switch to LIVE mode**:
   - Click the **🔴 LIVE** radio button
   - Confirm the warning dialog
   - System connects to NinjaTrader
4. **Watch it trade** - AI signals → NinjaTrader → Broker

---

## 🛡️ Safety Features

### 1. Daily Loss Limit ($100)

**What it does:**
- Tracks all P&L across all trades today
- When you hit **-$100 loss**, trading automatically stops
- All positions are closed immediately
- Resets at midnight for fresh start

**Display:**
```
Daily P&L: -$45.50 / -$100.00
```
- **Green**: Profitable day
- **Orange**: Moderate losses
- **Red**: Near limit

### 2. LIVE Mode Confirmation

When switching to LIVE, you get a warning:
```
⚠️ WARNING ⚠️

You are about to switch to LIVE trading mode.
Real money will be at risk!

Account: Sim101
Daily Loss Limit: $100

Make sure:
1. NinjaTrader is running
2. ATI is enabled (port 36973)
3. ATM strategy 'MyATM' is created
4. You've tested in SIM first

Continue to LIVE mode?
```

Click **Yes** only if you're ready!

### 3. Emergency FLATTEN ALL Button

**Red button in top-right corner:**
- Only active in LIVE mode
- Instantly closes ALL open positions
- No questions asked (after confirmation)
- Use if you need to exit NOW

**When to use:**
- Market conditions change suddenly
- System acting weird
- Need to step away urgently
- Stop trading immediately

---

## 📊 How It Works

### PAPER Mode (Default):
```
AI Signal → Simulated Trade → Paper P&L → GUI Display
```
- No real money
- Test strategies
- Verify everything works
- Build confidence

### LIVE Mode:
```
AI Signal → NinjaTrader Order → Broker Execution → Real P&L
                     ↓
              ATM Strategy (Auto Stop/Target)
                     ↓
              Your Account Balance
```
- Real money at risk
- Actual fills may vary (slippage)
- ATM strategy manages stop/target
- Positions tracked in NT + GUI

---

## 🎯 Trading Flow Example

**Morning startup:**
1. Open NinjaTrader (ATI enabled)
2. Start AI monitor in PAPER mode
3. Watch for 30 minutes - verify signals are good
4. Switch to LIVE mode
5. Daily P&L resets to $0.00

**During trading:**
- AI generates BUY/SELL signals
- Orders sent to NinjaTrader instantly
- ATM strategy attaches stop/target
- P&L tracked in real-time
- Display updates every 3 seconds

**Loss limit scenario:**
```
Trade 1: -$20 → Daily P&L: -$20
Trade 2: -$35 → Daily P&L: -$55
Trade 3: -$25 → Daily P&L: -$80
Trade 4: -$30 → Daily P&L: -$110 ⚠️ LIMIT HIT!
```
→ Trading disabled automatically
→ All positions closed
→ Warning dialog shown
→ Resets tomorrow

**Next day:**
- Midnight: Daily P&L resets to $0.00
- Trading re-enabled automatically
- Fresh start with clean slate

---

## ⚙️ Configuration Options

### Change Daily Loss Limit:

In `ai_trading_monitor_api.py`:
```python
self.daily_loss_limit = 100.0  # Change to $200, $50, etc.
```

### Change Account:

```python
self.nt_account = 'Sim101'  # Or 'Live' or your account name
```

### Change ATM Strategy:

```python
# In toggle_trading_mode() method:
self.nt_trader = NTLiveTrader(
    host="127.0.0.1",
    port=36973,
    account=self.nt_account,
    atm_strategy="MyATM"  # Change to your strategy name
)
```

---

## 🔧 Troubleshooting

### "Could not connect to NinjaTrader"
**Fix:**
1. Make sure NinjaTrader is running
2. Check ATI is enabled (Tools → Options)
3. Verify port 36973 is open
4. Restart NinjaTrader

### "Orders not executing"
**Fix:**
1. Check ATM strategy "MyATM" exists
2. Verify account name is correct
3. Check account has sufficient funds
4. Look for NinjaTrader errors in Log tab

### "Daily loss limit hit immediately"
**Cause:** System remembered yesterday's losses
**Fix:** Automatic - wait until midnight for reset
**Manual override:** Restart monitor after midnight

### "Emergency flatten doesn't work"
**Fix:**
1. Must be in LIVE mode (not PAPER)
2. Check NinjaTrader connection
3. Manually flatten in NT if needed

---

## 📈 Best Practices

### 1. Start in PAPER Mode
- Test for at least 1 hour
- Verify signals match your strategy
- Check position sizing is correct
- Confirm stop/target logic

### 2. Start with Sim101
- Use NinjaTrader's simulated account
- Test LIVE mode connection
- Verify orders execute correctly
- Practice emergency flatten

### 3. Small Position Sizes
- System defaults: 0.1 to 2.0 contracts
- Start with 1 contract per trade
- Scale up after proving profitability

### 4. Monitor Closely at First
- Don't walk away immediately
- Watch first 5-10 trades
- Verify fills are reasonable
- Check stop/target placement

### 5. Set Realistic Loss Limit
- $100/day = Conservative (recommended)
- $200/day = Moderate risk
- $500/day = Aggressive (risky!)

### 6. Daily Review
- Check win rate (aim for >50%)
- Review losing trades
- Adjust strategy if needed
- Note market conditions

---

## 🎓 Understanding the Display

### Mode Indicator:
```
📄 Paper Trading   ← Safe mode, no real money
🔴 LIVE TRADING    ← Real money mode, be careful!
```

### Daily P&L Colors:
```
Daily P&L: +$25.50 / -$100.00   ← Green = Winning
Daily P&L: -$45.00 / -$100.00   ← Orange = Moderate loss
Daily P&L: -$85.00 / -$100.00   ← Red = Near limit
```

### Trading Status:
```
🛑 DAILY LOSS LIMIT HIT: -$105.50
Trading disabled for today. Resets at midnight.
```

### Live Order Logs:
```
[gpt-4o-mini] 🔥 LIVE ORDER: BUY 1 ES 12-25 @ 4525.00
   Stop: 4523.00, Target: 4530.00, Order ID: ord_12345
```

---

## ⚡ Advanced: Multiple Traders

Your system has 2 AI traders:
- **gpt-4o-mini** (Aggressive) - Pattern-based, fast trades
- **gpt-4o** (Conservative) - Ollama-based, careful analysis

**Both can trade simultaneously in LIVE mode!**

Daily loss limit applies to **combined P&L**:
```
Aggressive: -$30
Conservative: -$25
Human: -$50
──────────────────
Total: -$105  ← LIMIT HIT!
```

All traders stop when limit is reached.

---

## 📞 Need Help?

### Connection Issues:
1. Check NinjaTrader is running
2. Verify ATI enabled (port 36973)
3. Test connection: `python nt_live_trader.py`

### Order Issues:
1. Check ATM strategy exists
2. Verify account name/funds
3. Review NinjaTrader Log tab

### Loss Limit Issues:
1. Wait until midnight for reset
2. Check system clock is correct
3. Review trade logs for accuracy

---

## 🎉 You're Ready!

**Recommended first-time flow:**

1. ✅ Test in PAPER mode (30-60 min)
2. ✅ Switch to LIVE mode with Sim101 (1-2 hours)
3. ✅ Verify everything works perfectly
4. ✅ Switch to real account with small sizes
5. ✅ Monitor closely for first day
6. ✅ Scale up after proven success

**Your system now has:**
- ⚡ Lightning-fast NinjaTrader execution
- 🛡️ Automatic $100 daily loss protection
- 🚨 Emergency flatten button
- 📊 Real-time P&L tracking
- 🔄 Automatic midnight reset

**Start in PAPER, test in SIM, then GO LIVE! 🚀**
