# Puter AI Integration for V2 - Implementation Guide

## Quick Setup (5 minutes)

### Step 1: Add Import at Top of lariel_platform.py

Find the imports section (around line 10-20) and add:

```python
# Try to import Puter bridge
try:
    from puter_bridge import PuterBridge
    PUTER_AVAILABLE = True
except ImportError:
    PUTER_AVAILABLE = False
    print("⚠️ Puter bridge not available - install pywebview")
```

### Step 2: Initialize Puter in __init__ method

Find `def __init__(self):` and after the Claude API setup, add:

```python
        # Puter AI Setup (FREE alternative)
        self.puter_client = None
        self.use_puter = False
```

### Step 3: Add Toggle Button in setup_gui method

Find where NinjaTrader connection UI is created and add this toggle:

```python
        # Puter AI Toggle (FREE unlimited AI)
        if PUTER_AVAILABLE:
            puter_frame = tk.Frame(control_frame, bg='#2d2d2d')
            puter_frame.pack(pady=10)
            
            puter_toggle = tk.Checkbutton(
                puter_frame,
                text="🚀 Use Puter AI (FREE)",
                variable=tk.BooleanVar(value=False),
                command=self.toggle_puter,
                bg='#2d2d2d',
                fg='#00ff00',
                selectcolor='#1a1a1a',
                font=('Arial', 10, 'bold')
            )
            puter_toggle.pack()
            
            self.puter_status_label = tk.Label(
                puter_frame,
                text="💰 Zero API costs",
                bg='#2d2d2d',
                fg='#888888',
                font=('Arial', 8)
            )
            self.puter_status_label.pack()
```

### Step 4: Add Toggle Method

Add this new method anywhere in the class:

```python
    def toggle_puter(self):
        """Toggle between Claude and Puter AI"""
        self.use_puter = not self.use_puter
        
        if self.use_puter:
            # Activate Puter
            if not self.puter_client:
                try:
                    self.update_vision_text("🚀 Starting Puter AI bridge...\n")
                    self.puter_client = PuterBridge()
                    self.puter_client.start()
                    self.update_vision_text("✅ Puter AI activated (FREE unlimited)\n")
                    self.update_vision_text("💡 Using GPT-5 for vision analysis\n\n")
                    self.puter_status_label.config(text="✅ Active (FREE)", fg='#00ff00')
                except Exception as e:
                    self.update_vision_text(f"❌ Puter error: {str(e)}\n")
                    self.use_puter = False
                    self.puter_status_label.config(text="❌ Error", fg='#ff0000')
            else:
                self.update_vision_text("✅ Switched to Puter AI (FREE)\n")
                self.puter_status_label.config(text="✅ Active (FREE)", fg='#00ff00')
        else:
            # Back to Claude
            self.update_vision_text("⚠️ Switched to Claude API\n")
            self.puter_status_label.config(text="💰 Zero API costs", fg='#888888')
```

### Step 5: Modify analyze_vision_once Method

Find the `analyze_vision_once` method and replace the Claude vision call with:

```python
    def analyze_vision_once(self):
        """Analyze screenshot with AI (Claude or Puter)"""
        if not self.nt_connected:
            self.update_vision_text("⚠️ Connect to NinjaTrader first\n")
            return
        
        try:
            # Take screenshot
            screenshot_path = self.take_screenshot()
            if not screenshot_path:
                return
            
            # Check which AI to use
            if self.use_puter and self.puter_client:
                # 🚀 PUTER AI (FREE)
                self.update_vision_text("🤖 Puter analyzing chart...\n")
                
                result = self.puter_client.get_trading_signal(
                    image_path=screenshot_path,
                    symbol=self.current_symbol,
                    strategy=self.accounts['ai_trader']['strategy']
                )
                
                if result['success']:
                    signal = result['signal']
                    entry = result['entry']
                    stop = result['stop']
                    target = result['target']
                    confidence = result['confidence']
                    reason = result['reason']
                    
                    self.update_vision_text(f"\n{'='*50}\n")
                    self.update_vision_text(f"🎯 PUTER SIGNAL: {signal}\n")
                    self.update_vision_text(f"💰 Entry: ${entry:.2f}\n")
                    self.update_vision_text(f"🛑 Stop: ${stop:.2f}\n")
                    self.update_vision_text(f"🎯 Target: ${target:.2f}\n")
                    self.update_vision_text(f"📊 Confidence: {confidence}/10\n")
                    self.update_vision_text(f"💡 Reason: {reason}\n")
                    self.update_vision_text(f"{'='*50}\n\n")
                else:
                    self.update_vision_text("❌ Puter analysis failed\n")
            
            else:
                # 🔵 CLAUDE AI (Paid)
                self.update_vision_text("🤖 Claude analyzing chart...\n")
                
                # Your existing Claude vision code here
                with open(screenshot_path, 'rb') as f:
                    image_data = base64.b64encode(f.read()).decode('utf-8')
                
                # ... rest of Claude code ...
                
        except Exception as e:
            self.update_vision_text(f"❌ Error: {str(e)}\n")
```

## Testing

1. **Stop any running V2 instances**
2. **Make sure pywebview is installed**: `pip install pywebview`
3. **Copy Puter files to V2** (already done)
4. **Run V2**: `cd "c:\Users\sales\Desktop\LarielTraderPlatformV2" ; python lariel_platform.py`
5. **Check the toggle button** - You should see "🚀 Use Puter AI (FREE)"
6. **Click to activate** - Watch status change to "✅ Active (FREE)"
7. **Take screenshot** - Should use Puter instead of Claude

## Benefits

| Feature | Claude API | Puter AI |
|---------|-----------|----------|
| Cost | $$$ per call | FREE |
| Rate Limits | YES (killing you) | NONE |
| Models | Claude only | GPT-5, GPT-4o, o1 |
| Vision | Yes | Yes |
| Setup | API key | 1-click toggle |

## Troubleshooting

**If toggle doesn't appear:**
- Check: `PUTER_AVAILABLE` should be `True`
- Install: `pip install pywebview`
- Verify: Files `puter_bridge.py` and `puter_bridge.html` in V2 directory

**If Puter fails to start:**
- Try: Flask alternative instead of pywebview
- Check: Console for error messages
- Fallback: Toggle off, use Claude

**If vision analysis fails:**
- The response will show in console
- Check screenshot was taken successfully
- Verify Puter bridge is running (hidden window)

## Next Steps

Once integrated and tested:
1. Try both Claude and Puter with same chart
2. Compare results and speed
3. Decide if you want to remove Claude entirely
4. Enjoy FREE unlimited AI! 🎉

---

**Pro Tip**: Keep the toggle so you can A/B test both AIs and choose the best signals!
