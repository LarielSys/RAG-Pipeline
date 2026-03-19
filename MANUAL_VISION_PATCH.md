# Manual Vision Patch for Puter AI Integration

The automatic script added:
✅ Puter import
✅ Puter initialization
✅ Toggle button in GUI  
✅ Toggle method

⚠️ You need to manually add Puter check in `analyze_vision_once` method

## Find this section in analyze_vision_once:

Look for where it says:
```python
def analyze_vision_once(self):
    """Analyze screenshot with AI"""
    # ... screenshot code ...
    
    # Then Claude vision call starts like:
    response = self.client.messages.create(
        model="claude-3-5-sonnet-20241022",
        # ... rest of Claude call
```

## Add THIS CODE before the Claude API call:

```python
        # Check which AI to use
        if self.use_puter and self.puter_client:
            # 🚀 PUTER AI (FREE)
            self.update_vision_text("🤖 Puter AI analyzing chart...\n")
            
            try:
                result = self.puter_client.get_trading_signal(
                    image_path=screenshot_path,
                    symbol=self.current_symbol,
                    strategy=self.accounts.get('ai_trader', {}).get('strategy', 'AGGRESSIVE')
                )
                
                if result.get('success'):
                    signal = result.get('signal', 'HOLD')
                    entry = result.get('entry', 0)
                    stop = result.get('stop', 0)
                    target = result.get('target', 0)
                    confidence = result.get('confidence', 5)
                    reason = result.get('reason', 'No reason provided')
                    
                    self.update_vision_text(f"\n{'='*50}\n")
                    self.update_vision_text(f"🎯 PUTER SIGNAL: {signal}\n")
                    self.update_vision_text(f"💰 Entry: ${entry:.2f}\n")
                    self.update_vision_text(f"🛑 Stop: ${stop:.2f}\n")
                    self.update_vision_text(f"🎯 Target: ${target:.2f}\n")
                    self.update_vision_text(f"📊 Confidence: {confidence}/10\n")
                    self.update_vision_text(f"💡 {reason}\n")
                    self.update_vision_text(f"{'='*50}\n\n")
                    return  # Exit early, don't call Claude
                else:
                    self.update_vision_text("❌ Puter failed, using Claude...\n")
            except Exception as e:
                self.update_vision_text(f"❌ Puter error: {str(e)}, using Claude...\n")
        
        # 🔵 CLAUDE AI (if Puter not active or failed)
        self.update_vision_text("🤖 Claude analyzing chart...\n")
```

## Result:

After this manual patch, the flow will be:
1. If Puter toggle is ON → Use Puter AI (FREE)
2. If Puter fails or OFF → Fall back to Claude
3. You can switch between them anytime!

---

## Quick Test (Skip Manual Patch):

Want to test the toggle button first? Run V2 now and see if the toggle appears!

```powershell
cd "c:\Users\sales\Desktop\LarielTraderPlatformV2"
python lariel_platform.py
```

The toggle button will be there, you just need to add the vision routing later.
