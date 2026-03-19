# AI Trading Monitor - Vision-Based Trading System

**Status:** Fully Operational ✅  
**Version:** 3.0  
**Date:** December 6, 2025

## 🎯 Project Overview

An autonomous AI trading system that uses **computer vision** to read live trading charts and make real-time trading decisions. The system captures screenshots of embedded TradingView charts, analyzes them using Ollama's llava vision model, and executes simulated trades through NinjaTrader API.

**Current Configuration:**
- **Instrument:** ETHUSD (Ethereum spot trading)
- **Vision Model:** Ollama llava (local, free)
- **Trading AIs:** GPT-4o-mini (aggressive), GPT-4o (conservative)
- **Starting Balance:** $100 per AI trader
- **Chart Source:** TradingView embedded browser

## 🚀 Current Features

### ✅ Vision-Based Trading
- **Embedded Chart Capture**: Embeds TradingView browser window directly in GUI
- **Ollama llava Vision**: Local AI vision model analyzes chart screenshots (free, no API costs)
- **Screenshot Debugging**: Saves debug screenshots to verify capture accuracy
- **ETHUSD Trading**: Configured for Ethereum spot price analysis (~$3,000-$4,500 range)

### 📊 AI Trading Features
- **Dual AI Traders**: GPT-4o-mini (aggressive) vs GPT-4o (conservative)
- **Pattern Recognition**: Identifies candlestick patterns from chart images
- **Trend Analysis**: Detects bullish/bearish/sideways market conditions
- **Support/Resistance**: Extracts key price levels from visual data
- **Real-time Price Extraction**: Reads current price directly from chart
- **Automated Trade Execution**: AI generates signals, system executes via NinjaTrader API

### 🛡️ Risk Management
- **Daily Loss Limit**: $50 per trader (configurable)
- **Race Condition Guards**: Thread-safe loss limit checking
- **Position Tracking**: Real-time P&L calculation
- **Win/Loss Ratio**: Tracks trading performance metrics
- **Paper Mode**: Safe testing without real money (default)

### 🎨 User Interface
- **Trading Dashboard**: Real-time balance, P&L, W/L ratio per trader
- **Pattern Detection Panel**: Visual display of identified chart patterns
- **AI Trade Signal Panel**: Live trade recommendations from AI models
- **Chart Embedding**: Embeds external browser window for seamless integration
- **Mode Toggle**: PAPER ↔ LIVE trading switch (requires confirmation)
- **Instrument Display**: Shows current trading instrument (ETHUSD)
- **Emergency Flatten**: One-click position closure (LIVE mode only)
- **Analysis Log**: Scrollable history of AI decisions and trade executions

## 📁 Project Structure

```
AI_Vision_Trading/
├── ai_trading_monitor_api.py      # Main application (3,694 lines)
├── ninjatrader_client.py          # NinjaTrader API interface
├── screen_monitor.py              # Legacy screen capture utility
├── chart_display.py               # Chart display utilities
├── AI_Screen_Monitor.vbs          # Desktop launcher
├── CHART_INTEGRATION_LOG.md       # Development history
├── LIVE_TRADING_SETUP.md          # Live trading configuration guide
├── QUICK_REFERENCE.md             # Quick start guide
├── TRADING_MONITOR_DOCUMENTATION.md  # Detailed technical docs
├── trader_balances.json           # Persistent trader state
├── debug_screenshot.png           # Latest captured chart image
└── README.md                      # This file
```

## 🔧 Technical Architecture

### Core Dependencies
```python
tkinter           # GUI framework
PIL (Pillow)      # Image processing
mss               # Fast screenshot capture
pygetwindow       # Window management for embedding
requests          # API communication
openai            # GPT-4o-mini & GPT-4o trading signals
groq              # Additional AI model support
ollama            # Local llava vision model (primary)
```

### Vision Pipeline
```
1. TradingView Chart (Browser)
   ↓
2. Window Embedding (pygetwindow)
   ↓
3. Screenshot Capture (mss)
   ↓
4. Debug Screenshot Save (debug_screenshot.png)
   ↓
5. Ollama llava Analysis (local vision model)
   ↓
6. Data Extraction (price, patterns, trends)
   ↓
7. AI Signal Generation (GPT-4o-mini/GPT-4o)
   ↓
8. Trade Execution (NinjaTrader API)
```

### Key Technical Decisions

**Why Ollama llava?**
- ✅ **Free**: No API costs (vs Claude/GPT-4 Vision)
- ✅ **Local**: Fast, private, no rate limits
- ✅ **Proven**: Worked perfectly before NinjaTrader integration
- ✅ **Reliable**: Accurate chart reading for ETHUSD

**Why ETHUSD?**
- ✅ **Data Availability**: TradingView has excellent crypto data
- ✅ **No Subscription**: Free real-time prices (vs CME futures requiring paid data)
- ✅ **Chart Reliability**: MET futures had blank chart issues in NinjaTrader
- ✅ **Price Range**: ~$3,000-$4,500 (easy for vision model to validate)

## 🐛 Major Debugging Journey (Dec 6, 2025)

### The Problem
System was showing correct TradingView chart with MET1! at $3,023, but trading at completely wrong price ($3,500 - S&P 500 data!). 15.8% price error could cause catastrophic losses.

### Investigation Timeline

**❌ False Lead #1**: Thought Ollama was hallucinating
- Switched to Claude 3.5 Sonnet API
- User corrected: "you tried to put the anthropic key, instead of keeping it ollama"

**✅ Critical Insight**: "we had no issue with ollama before, it was fine until we tied it in to NT"
- Problem wasn't vision model accuracy
- Issue was NinjaTrader integration breaking chart capture

**🔍 Debug Approach**: Added screenshot saving
- System now saves `debug_screenshot.png` for verification
- Would prove if capture worked or failed

**💡 Root Cause Discovered**: NinjaTrader MET futures chart was **completely blank/white**
- No market data loading
- CME data subscription issue
- System reading **cached S&P 500 data** from previous sessions

**✅ Solution**: Switched to ETHUSD on TradingView
- Better data availability
- Free real-time prices
- Chart actually loads with candlesticks
- Ollama working perfectly again

### Lessons Learned
1. **Trust user domain knowledge**: "ollama was fine before NT" was the smoking gun
2. **Visual proof is essential**: Debug screenshots would've caught blank chart immediately
3. **Data source matters**: Free TradingView > Paid CME data that doesn't load
4. **Integration bugs are subtle**: Problem wasn't where we first looked

### Results
- **gpt-4o-mini**: $128.08 balance, 30.5% goal, 5-2 W/L ✅
- **gpt-4o**: $98.18 balance (conservative playing it safe)
- **System stable**: Reading ETHUSD correctly from TradingView

---

## 📖 Original Technical Details (Legacy)

### Window Management Flow (Old Method)

1. **Target Window Activation**
```python
screenshot = pyautogui.screenshot(region=(left, top, width, height))
```

3. **Monitor Window Restoration**
```python
def restore_window():
    self.root.lift()
    self.root.focus_force()
    self.root.attributes('-topmost', True)
    self.root.after(100, lambda: self.root.attributes('-topmost', False))

self.root.after(0, restore_window)  # Schedule on GUI thread
```

### AI Vision Integration

**API Endpoint**: OpenAI GPT-4 Vision  
**Model**: `gpt-4o` (Vision-enabled)

**Prompt Structure**:
```python
{
    "role": "user",
    "content": [
        {
            "type": "text",
            "text": """Analyze this trading chart and provide:
1. Candlestick patterns (doji, hammer, engulfing, etc.)
2. Trend direction (bullish, bearish, sideways)
3. Support/resistance levels
4. Volume trends
5. Trade prediction"""
        },
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{base64_image}"
            }
        }
    ]
}
```

**Image Processing**:
- Screenshots converted to PNG format
- Base64 encoded for API transmission
- Max detail setting for better pattern recognition

## 🐛 Known Issues & Limitations

### Critical Issues
1. **Screen Capture Reliability** ⚠️ PRIMARY ISSUE
   - Currently captures whatever is visibly rendered on screen
   - If other windows cover the chart, they get captured instead
   - Window must be in foreground and unobscured for accurate capture
   - **Status**: Needs alternative capture method

2. **Firefox/Edge GPU Hardware Acceleration** 
   - Win32 PrintWindow API returns black images
   - Cannot capture GPU-accelerated browser content via traditional Windows API
   - **Workaround**: Using screen capture fallback
   - **Status**: No current solution for browser capture

3. **Preview Window Off-Screen**
   - Positioned at x=3000 to prevent recursive capture (monitor window appearing in screenshots)
   - User cannot see what's being captured
   - **Status**: Functional but not user-friendly

### Minor Issues
- Window dropdown sometimes shows duplicate entries
- No indication of successful capture (only status text)
- No way to manually trigger single capture
- Cannot pause monitoring without stopping entirely
- No export/save functionality for analysis history

## 📝 Phase 1 Accomplishments

### What Works Well ✅
1. **AI Pattern Recognition**: GPT-4 Vision accurately identifies:
   - Candlestick patterns (doji, hammer, engulfing, morning star)
   - Trend directions (bearish, bullish, consolidation)
   - Support/resistance levels (with specific price points)
   - Volume availability status
   - Trade predictions with reasoning

2. **User Interface**: Clean, professional dark theme with:
   - Intuitive controls
   - Real-time status updates
   - Scrollable analysis history
   - Resizable window

3. **Automation**: Seamless window switching every 5 seconds
4. **Desktop Integration**: Easy-launch shortcut with custom icon

### What Needs Work 🔧
1. **Capture Method**: Need reliable way to capture selected window regardless of visibility
2. **Preview Display**: User needs to see what's being captured
3. **Error Handling**: Better handling of window not found scenarios
4. **Validation**: Way to verify correct chart is being analyzed

## 🔍 Research: How AnyDesk/Remote Desktop Tools Capture Windows

**Key Insight**: AnyDesk can record specific application windows even when minimized or obscured. Need to investigate their capture methodology.

### Potential Technologies They Use:

#### 1. **Windows Desktop Duplication API** (Windows 8+)
- Part of DirectX (DXGI)
- Can capture desktop/monitor output at GPU level
- Used by OBS, Discord screen sharing
- **Research**: `IDXGIOutputDuplication` interface
- **Python Libraries**: `dxcam`, `python-mss` (has DXGI backend)

#### 2. **Windows Graphics Capture API** (Windows 10 1903+)
- Modern replacement for BitBlt/PrintWindow
- Can capture specific windows including GPU-accelerated content
- Works with DWM (Desktop Window Manager)
- **Research**: `Windows.Graphics.Capture` namespace
- **Python**: May need `pythonnet` or C++ wrapper

#### 3. **Mirror Driver** (Legacy, pre-Windows 8)
- Kernel-mode driver that mirrors display output
- Used by older remote desktop software
- **Status**: Deprecated, not available on modern Windows

#### 4. **DWM Thumbnail API**
- Desktop Window Manager thumbnails
- Can get live preview of any window
- **Research**: `DwmRegisterThumbnail`, `DwmUpdateThumbnailProperties`
- May be read-only or low resolution

#### 5. **Screen Capture via Browser Automation**
- Use Selenium/Playwright to control browser
- Take screenshots directly from browser context
- **Pros**: Works with any browser, no GPU issues
- **Cons**: Only works for browser-based charts

### Action Items for Tomorrow:

#### Priority 1: Screen Capture Fix
1. **Test DXGI/Desktop Duplication API**
   ```bash
   pip install dxcam
   # Test if it can capture specific windows
   ```

2. **Research Windows.Graphics.Capture**
   - Check if accessible from Python
   - May need C# wrapper or ctypes

3. **Try MSS Library with DXGI Backend**
   ```python
   import mss
   # Test advanced capture modes
   ```

4. **Investigate OBS Virtual Camera Source Code**
   - OBS can capture specific windows reliably
   - Open source, can study their implementation

5. **Browser Automation Approach**
   - Test Playwright with screenshot capabilities
   - May be most reliable for web-based charts

#### Priority 2: Voice/TTS Integration 🔊
**Goal**: Hear AI pattern analysis in real-time while watching charts

**TTS Options to Evaluate**:

1. **OpenAI TTS API** (Recommended - Best Quality)
   - `tts-1` or `tts-1-hd` model
   - Multiple voices: alloy, echo, fable, onyx, nova, shimmer
   - Natural sounding, fast response
   - Already have OpenAI API key
   ```python
   response = client.audio.speech.create(
       model="tts-1",
       voice="onyx",  # Deep, authoritative voice for trading alerts
       input="Bullish engulfing pattern detected at 8,610 resistance level"
   )
   ```

2. **Windows SAPI (pyttsx3)** (Free, Offline)
   - Built into Windows
   - No API costs
   - Lower quality but instant
   ```bash
   pip install pyttsx3
   ```

3. **ElevenLabs** (Premium Quality)
   - Most realistic voices
   - Custom voice cloning
   - Separate API/subscription

4. **Azure Cognitive Services TTS**
   - High quality, many languages
   - Neural voices available

**Implementation Plan**:
- Add checkbox: "🔊 Voice Alerts" (on/off toggle)
- Voice dropdown: Select voice/personality
- Speak only key insights (patterns detected, support/resistance breaks, predictions)
- Queue system to prevent voice overlap
- Option to mute during market hours vs after hours

**Voice Personality Ideas**:
- "Trader" - Deep, calm, authoritative (for serious analysis)
- "Excited" - Energetic, faster pace (for momentum plays)
- "Chill" - Relaxed, casual (for swing trading)

**Smart Features**:
- Only speak when new patterns detected (not repetitive)
- Louder/urgent tone for high-confidence signals
- Quiet background notifications for low-priority updates
- Speed up/slow down based on market volatility

## 🔮 Phase 2 Roadmap (Not Yet Implemented)

### Pattern Database System
- SQLite database to store successful patterns
- Fields: timestamp, pattern_type, chart_image, outcome, profit/loss
- Manual marking of successful vs failed predictions

### Machine Learning Integration
- Pattern matching against historical database
- Confidence scoring based on past accuracy
- Similarity detection for current chart vs stored patterns

### Advanced Features
- Multiple chart monitoring (track 3-5 symbols simultaneously)
- Alert system for high-confidence patterns
- Trade journaling integration
- Performance metrics dashboard
- Pattern success rate statistics

## 🛠️ Installation & Setup

### Prerequisites
```bash
pip install pillow pyautogui pygetwindow openai pywin32
```

### Configuration
1. **API Key**: Update OpenAI API key in `screen_monitor.py` line 25
   ```python
   self.client = OpenAI(api_key="your-api-key-here")
   ```

2. **Launch Options**:
   - **Direct**: `python screen_monitor.py`
   - **Desktop Shortcut**: Double-click "AI Trading Vision" icon
   - **VBS Script**: Run `AI_Screen_Monitor.vbs` for silent launch

### Usage
1. Open your trading chart in any browser/platform
2. Launch AI Screen Monitor
3. Select target window from dropdown
4. Adjust check interval (default 5 seconds)
5. Click "Start Monitoring"
6. Target window will flash to front every interval for capture
7. AI analysis appears in real-time in the text area

## 📊 Testing & Validation

### Tested Scenarios ✅
- Yahoo Finance interactive charts (S&P/ASX 200)
- Microsoft Edge browser
- 5-second monitoring interval
- Window activation/restoration cycle
- Pattern recognition accuracy

### Not Yet Tested
- Multiple monitors setup
- Minimized window capture
- TradingView platform
- MetaTrader platform
- Different chart types (line, OHLC, Heikin Ashi)

## 🔐 Security & Privacy

- API key stored in plain text (needs environment variable migration)
- Screenshots stored temporarily in memory only
- No data persistence except API logs
- No internet connection required except for OpenAI API calls

## 📈 Performance Metrics

- **Capture Speed**: ~300ms per screenshot
- **API Response Time**: 2-5 seconds per analysis
- **Memory Usage**: ~150MB baseline
- **CPU Usage**: Minimal (threading for monitoring loop)
- **Network**: ~500KB per API request (base64 image + response)

## 🤝 Future Improvements

### High Priority
1. **Solve capture reliability issue** - Primary blocker
   - Research alternative Windows APIs
   - Test Desktop Duplication API
   - Consider browser extensions
   - Evaluate screen recording libraries

2. **Preview window visibility** - User needs visual confirmation
3. **Capture validation** - Ensure correct window captured

### Medium Priority
4. Database integration for Phase 2
5. Multi-chart support
6. Alert system
7. Export functionality

### Low Priority
8. Dark/light theme toggle
9. Sound notifications
10. Hotkey support
11. System tray integration

## 🐞 Debug Information

### Logging
Current debug output to console:
- Window HWND on each capture
- Activation status
- Capture method used
- Preview window restoration status
- Canvas size and image placement

### Common Error Messages
- `⚠️ Window not found` - Target window closed or title changed
- `❌ Error: [exception]` - Unexpected error in monitoring loop
- `⚠️ Could not activate window` - Window activation failed
- `⚠️ Could not restore monitor window` - Focus restoration failed

## 📞 Support & Troubleshooting

### Issue: AI sees wrong content (VS Code, desktop, etc.)
**Cause**: Other windows covering the chart  
**Solution**: Maximize chart window, minimize other windows  
**Status**: This is the core issue to be resolved

### Issue: Black preview window
**Cause**: Win32 capture returning black image  
**Solution**: Disabled Win32 capture, using screen capture  
**Status**: Resolved by switching methods

### Issue: Monitor window doesn't come back to front
**Cause**: `lift()` called from wrong thread  
**Solution**: Use `self.root.after(0, restore_window)` + topmost attribute  
**Status**: Resolved

### Issue: Preview window appears in captures (recursive capture)
**Cause**: Preview window overlapping chart window  
**Solution**: Moved preview to x=3000 (off-screen)  
**Status**: Working but needs better solution

## 🎓 Technical Learnings

### What We Discovered
1. **GPU Hardware Acceleration Blocks Win32 Capture**: Modern browsers render to GPU memory, inaccessible via GDI/Win32 PrintWindow
2. **Tkinter Threading**: GUI updates must happen on main thread via `root.after()`
3. **Window Focus**: `lift()` + `focus_force()` + temporary `-topmost` flag needed for reliable window restoration
4. **PhotoImage Garbage Collection**: Must store reference to prevent image disappearing from canvas

### Attempted Solutions (Failed)
- Win32 BitBlt → Failed with GPU-accelerated windows
- Win32 PrintWindow → Returned black images from Firefox/Edge
- Preview window `withdraw()` → Still appeared in captures
- Preview window `iconify()` → Caused window flashing

### Successful Solutions
- Screen capture with window activation → Works but requires window visible
- Off-screen preview positioning → Prevents recursive capture
- Topmost attribute toggle → Ensures monitor window returns to front

## 📅 Version History

### v1.0 (December 4, 2025) - Phase 1 Complete
- ✅ Real-time monitoring functional
- ✅ GPT-4 Vision integration working
- ✅ Window auto-switching implemented
- ✅ Desktop launcher created
- ⚠️ Known issue: Capture reliability needs work

### Development Timeline
- **Day 1**: Initial project setup, chart display utility
- **Day 2**: Screen capture implementation, Vision API integration
- **Day 3**: Window management, capture method troubleshooting
- **Day 4**: Win32 API attempts, fallback to screen capture, final tweaks

## 💡 Key Code Snippets

### Main Monitoring Loop
```python
def monitor_loop(self):
    while self.monitoring:
        try:
            # Activate target window
            self.selected_window.activate()
            time.sleep(0.3)
            
            # Capture screenshot
            left, top = self.selected_window.left, self.selected_window.top
            width, height = self.selected_window.width, self.selected_window.height
            screenshot = pyautogui.screenshot(region=(left, top, width, height))
            
            # Restore monitor window
            self.root.after(0, restore_window)
            
            # Analyze with AI
            self.analyze_screenshot(screenshot)
            
            time.sleep(self.interval)
        except Exception as e:
            # Error handling
```

### AI Analysis
```python
def analyze_screenshot(self, screenshot):
    buffered = io.BytesIO()
    screenshot.save(buffered, format="PNG")
    img_base64 = base64.b64encode(buffered.getvalue()).decode()
    
    response = self.client.chat.completions.create(
        model="gpt-4o",
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": ANALYSIS_PROMPT},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_base64}"}}
            ]
        }],
        max_tokens=1000
    )
```

## 🎯 Next Session Goals

1. **Research alternative capture methods**:
   - Windows Desktop Duplication API
   - Browser automation (Selenium/Playwright)
   - Screen recording libraries
   - DirectX capture methods

2. **Test capture validation**:
   - OCR to verify chart elements
   - Image comparison against expected chart
   - Color histogram analysis

3. **Improve user feedback**:
   - Show captured image in preview window
   - Visual indicator of successful capture
   - Confidence meter for AI analysis

---

**Project Status**: Phase 1 functional with known limitations. Ready for Phase 2 development pending resolution of capture reliability issue.

**Last Updated**: December 4, 2025  
**Next Review**: Determine optimal capture method for Phase 2 continuation
