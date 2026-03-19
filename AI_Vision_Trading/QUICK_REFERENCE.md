# AI Trading Monitor - Quick Reference Guide

**Version:** 2.0 | **Date:** December 4, 2025 | **Status:** Production Ready ✅

---

## At-A-Glance

### Three-Way Competition

| Trader | Model | Capital | Style | Risk | Frequency | Win Condition |
|--------|-------|---------|-------|------|-----------|---------------|
| 🤖 **Aggressive** | GPT-4o-mini | $1,000 | High-frequency | 10% fixed | 1 trade/min | 10% profit ($100) |
| 🤖 **Conservative** | GPT-4o | $1,000 | Adaptive | 5-10% dynamic | No limit | No goal |
| 👤 **Human** | You | $1,000 | Manual | 10% fixed | Anytime | Beat the AIs! |

### Trading Parameters

| Parameter | Value | Notes |
|-----------|-------|-------|
| **Instrument** | ES 12-25 | E-mini S&P 500 December 2025 |
| **Contract Value** | $5 per point | ES multiplier |
| **Timeframe** | 1 minute | Candlestick interval |
| **AI Check Interval** | 10 seconds | How often AIs analyze |
| **1% Profit Target** | $10 | Auto-exit rule for all |
| **Human Stop** | 2 points | $10 risk per contract |
| **Human Target** | 5 points | $25 reward per contract |

---

## Quick Start Checklist

- [ ] **Install Python 3.8+** and dependencies: `pip install pythonnet openai matplotlib`
- [ ] **Set OpenAI API key**: `$env:OPENAI_API_KEY = "sk-your-key"`
- [ ] **Open NinjaTrader 8** and enable AT Interface (port 36973)
- [ ] **Load Market Replay** with ES 12-25 data
- [ ] **Run application**: `python ai_trading_monitor_api.py`
- [ ] **Click "Start Monitoring"** and watch the competition begin!

---

## Trading Rules

### Position Sizing Formula

```python
# Calculate how many contracts to trade
risk_amount = balance * risk_percentage
risk_per_contract = abs(entry_price - stop_price) * 5  # $5/point for ES
position_size = risk_amount / risk_per_contract

# Example: $1000 balance, 10% risk, 2pt stop
# risk_amount = $1000 * 0.10 = $100
# risk_per_contract = 2 * $5 = $10
# position_size = $100 / $10 = 10 contracts
```

### Exit Conditions (Priority Order)

1. **1% Profit Target**: Position P&L ≥ $10 → Auto-close
2. **Stop Loss Hit**: Price reaches stop level → Auto-close
3. **Profit Target Hit**: Price reaches target level → Auto-close  
4. **Manual Close**: Human clicks CLOSE button → Immediate exit
5. **Signal Reversal**: AI changes from LONG to SELL or SHORT to BUY → Close & reverse

### P&L Calculation

```python
# LONG position
pnl = (exit_price - entry_price) * contracts * 5

# SHORT position
pnl = (entry_price - exit_price) * contracts * 5

# Example: LONG 2 contracts @ 6868, exit @ 6873
# pnl = (6873 - 6868) * 2 * 5 = 5 * 2 * 5 = $50
```

---

## Candlestick Patterns at a Glance

| Pattern | Visual | Meaning | What AI Thinks |
|---------|--------|---------|----------------|
| **Doji** | `─┼─` | Body < 0.5pts | "Market is indecisive, could reverse" |
| **Hammer** | ` ┬ ` | Long lower wick | "Buyers fought back, bullish reversal" |
| **Hanging Man** | ` ┬ ` | At top | "Sellers coming in, bearish reversal" |
| **Shooting Star** | ` ┴ ` | Long upper wick | "Buyers rejected, bearish" |
| **Bullish Engulfing** | `█▓` | Green swallows red | "Strong buying pressure" |
| **Bearish Engulfing** | `▓█` | Red swallows green | "Strong selling pressure" |
| **Morning Star** | `▓─█` | 3-candle reversal | "Bullish reversal at bottom" |
| **Evening Star** | `█─▓` | 3-candle reversal | "Bearish reversal at top" |

---

## Human Trading Cheat Sheet

### When to BUY (Go LONG)

✅ **Look for:**
- Bullish engulfing pattern after pullback
- Hammer at support level
- Morning star at recent low
- Price bouncing off resistance-turned-support
- Aggressive AI just went LONG (follow the momentum)

❌ **Avoid:**
- Shooting star at resistance
- Evening star at recent high
- Strong downtrend (don't catch falling knife)
- Both AIs are SHORT (market probably bearish)

### When to SELL (Go SHORT)

✅ **Look for:**
- Bearish engulfing pattern after rally
- Hanging man at resistance
- Evening star at recent high
- Price rejecting support-turned-resistance
- Both AIs went SHORT (strong bearish signal)

❌ **Avoid:**
- Hammer at support
- Morning star at recent low
- Strong uptrend (don't fight the trend)
- Both AIs are LONG (market probably bullish)

### When to CLOSE

✅ **Close immediately if:**
- Price approaching your stop (cut losses quick)
- Pattern reverses (Doji after strong move = exit)
- Both AIs closed positions (something changed)
- Profit target nearly hit (lock in gains)
- Market slowing down (volume drying up)

❌ **Don't close if:**
- Small profit and trend still strong (let winners run)
- Just entered and price slightly against you (give it room)
- Approaching profit target (be patient)

### Pro Tips

1. **Watch "What AI Sees"** - Read the layman explanation before trading
2. **Follow the Conservative AI** - It only trades high-confidence setups
3. **Fade the Aggressive AI** - If it's losing, do the opposite
4. **Respect Your Stops** - Losses are part of the game
5. **Let Targets Work** - Don't exit early with small profit
6. **Take Breaks** - Don't revenge trade after losses

---

## Chart Color Codes

### Position Lines

| Color | Trader | Line Style |
|-------|--------|------------|
| **Cyan** (`#00ffff`) | Aggressive AI | Solid entry, dashed stop/target |
| **Magenta** (`#ff00ff`) | Conservative AI | Solid entry, dashed stop/target |
| **Orange** (`#ffa657`) | Human | Solid entry, dotted stop/target |

### Stop/Target Lines

| Color | Meaning |
|-------|---------|
| **Red** (`#ff4444`) | Stop loss level |
| **Green** (`#00ff88`) | Profit target level |

### Candles

| Color | Meaning |
|-------|---------|
| **Green** (`#00ff88`) | Bullish candle (close > open) |
| **Red** (`#ff4444`) | Bearish candle (close < open) |

---

## Keyboard Shortcuts (Coming Soon)

| Key | Action |
|-----|--------|
| `B` | BUY (go LONG) |
| `S` | SELL (go SHORT) |
| `C` | CLOSE position |
| `Space` | Pause/Resume monitoring |
| `R` | Refresh chart |
| `+` | Zoom in chart |
| `-` | Zoom out chart |

*Note: Not yet implemented in v2.0*

---

## Performance Metrics Explained

### Balance
Current account value = Starting balance ($1000) + Total P&L

### Total P&L  
Sum of all closed trade profits/losses

**Example:** Won $25, $30, $15, lost $20, $10 = Total P&L = +$40

### W/L Record
Wins-Losses format (e.g., "5-2" = 5 winning trades, 2 losing trades)

**Win Rate:** 5 / (5+2) = 71.4%

### Current Position
Shows open trade details:
- Type: LONG or SHORT
- Size: Number of contracts (e.g., "2 contracts")
- Entry: Price where position opened
- P&L: Current unrealized profit/loss

**Example:** "LONG 2 @ 6868.00 (+$10.00)"  
= Long 2 contracts, entered at 6868, currently up $10

### Goal Progress (Aggressive AI Only)
Percentage toward 10% profit target ($100)

**Example:** Total P&L = $35 → Goal Progress = 35%

---

## Common Mistakes to Avoid

### 1. Over-Trading
❌ **Wrong:** Clicking BUY/SELL every few seconds  
✅ **Right:** Wait for clear setup, quality over quantity

### 2. Moving Stops
❌ **Wrong:** Price near stop, move it further away  
✅ **Right:** If stop will be hit, let it hit. That's risk management.

### 3. Taking Small Profits Too Early
❌ **Wrong:** Exit with $5 profit when target is $25  
✅ **Right:** Let target work unless pattern reverses

### 4. Revenge Trading
❌ **Wrong:** Just lost $20, immediately enter bigger position  
✅ **Right:** Take a break, analyze what went wrong

### 5. Ignoring AI Analysis
❌ **Wrong:** Trade based on gut feeling alone  
✅ **Right:** Read "What AI Sees" panel first

### 6. Fighting the Trend
❌ **Wrong:** Go LONG in strong downtrend because "it's oversold"  
✅ **Right:** Trade with the trend, fade at extremes

### 7. No Position Sizing Discipline
❌ **Wrong:** Sometimes trade 1 contract, sometimes 10  
✅ **Right:** Consistent risk per trade (system uses 10%)

---

## API Cost Estimate

### OpenAI API Pricing (as of Dec 2025)

| Model | Input | Output | Typical Call Cost |
|-------|-------|--------|-------------------|
| **GPT-4o** | $2.50/1M tokens | $10/1M tokens | ~$0.02 per call |
| **GPT-4o-mini** | $0.15/1M tokens | $0.60/1M tokens | ~$0.001 per call |

### Estimated Session Costs

**Aggressive AI** (1 call/min):
- 60 calls/hour × $0.001 = **$0.06/hour**

**Conservative AI** (1 call/10sec):  
- 360 calls/hour × $0.001 = **$0.36/hour**

**Pattern Analysis** (GPT-4o, 1 call/30sec):
- 120 calls/hour × $0.02 = **$2.40/hour**

**Total: ~$2.82/hour** for full system

**4-hour session: ~$11.28**  
**Daily testing (8 hours): ~$22.56**

*Tip: Use shorter AI check intervals during development, longer during testing*

---

## Troubleshooting Quick Fixes

### "NinjaTrader: Disconnected"
1. Check NinjaTrader 8 is running
2. Tools → Options → Automated Trading → Enable AT Interface
3. Verify port 36973
4. Restart both apps

### "No market data updating"
1. Start Market Replay (Ctrl+R in NinjaTrader)
2. Verify ES 12-25 selected
3. Check replay is not paused
4. Look at bottom status bar in NinjaTrader

### "AI not trading"
1. Check OpenAI API key set: `$env:OPENAI_API_KEY`
2. Verify internet connection
3. Check API usage limits at platform.openai.com
4. Look for error messages in console

### "BUY button doesn't work"
1. Check if you already have position open (CLOSE first)
2. Verify market data streaming
3. Ensure balance > $50
4. Look for popup error message

### "Pattern stuck on same pattern"
1. Restart application (fixed in v2.0)
2. Check candles are updating on chart
3. Verify enough candles formed (need 3+ completed)

### "Chart not displaying"
1. Check matplotlib installed: `pip show matplotlib`
2. Verify enough data loaded (need 10+ candles)
3. Resize window to trigger redraw
4. Restart application

---

## File Locations

### Main Application
```
c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading\ai_trading_monitor_api.py
```

### NinjaTrader Client Wrapper
```
c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading\ninjatrader_client.py
```

### Documentation
```
c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading\README.md
c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading\TRADING_MONITOR_DOCUMENTATION.md
```

---

## Support & Resources

### Official Links
- **OpenAI Platform**: https://platform.openai.com/
- **NinjaTrader Download**: https://ninjatrader.com/
- **Python Download**: https://www.python.org/downloads/

### Key Documentation
- **OpenAI API Docs**: https://platform.openai.com/docs/
- **NinjaTrader AT Interface**: https://ninjatrader.com/support/helpGuides/nt8/
- **Matplotlib Docs**: https://matplotlib.org/stable/contents.html

### Community
- **NinjaTrader Forum**: https://ninjatrader.com/support/forum/
- **OpenAI Forum**: https://community.openai.com/

---

## License & Disclaimer

### License
This project is for **educational purposes only**. Not financial advice.

### Disclaimer
⚠️ **IMPORTANT**: This is a simulation tool for learning trading strategies.

**Do NOT use for live trading without:**
- Proper understanding of futures trading risks
- Adequate capital and risk management
- Regulatory compliance
- Thorough testing and validation

**Key Risks:**
- Futures trading involves substantial risk of loss
- Leverage amplifies gains AND losses
- Past performance ≠ future results
- AI can make incorrect predictions
- Technical failures can occur

**Use at your own risk. Developers assume no liability for losses.**

---

## Version History

### v2.0 (December 4, 2025) - Current
✅ Added human trader with BUY/SELL/CLOSE controls  
✅ Human position visualization (orange lines)  
✅ 1% profit target auto-exit for all traders  
✅ Fixed pattern detection (completed candles, 0.5pt threshold)  
✅ Split market data panel 50/50 (Raw + AI explanation)  
✅ Layman pattern explanations added  
✅ Three-way competition fully operational

### v1.0 (December 3, 2025)
✅ Initial AI trading monitor  
✅ Two AI models (GPT-4o, GPT-4o-mini)  
✅ NinjaTrader AT Interface integration  
✅ Real-time candlestick chart  
✅ Position tracking & P&L  
✅ ATM strategy (stop/target)

---

**Quick Start:** `python ai_trading_monitor_api.py` → Click "Start Monitoring" → Compete!

**Support:** Check console for errors, review troubleshooting section above.

**Have Fun!** May the best trader win! 🏆
