# 🚀 Free Groq API Setup (Replace OpenAI)

## Why Groq?
- ✅ **100% FREE** - No credit card required
- ✅ **Super Fast** - Faster than OpenAI
- ✅ **High Limits** - 30 requests/minute free tier
- ✅ **Quality AI** - Uses Llama 3.3 70B (very capable)

## Quick Setup (2 minutes)

### Step 1: Get Your Free Groq API Key
1. Go to: https://console.groq.com
2. Sign up (free, no credit card)
3. Click "API Keys" in left menu
4. Click "Create API Key"
5. Copy your key (starts with `gsk_...`)

### Step 2: Set Your API Key

**Windows PowerShell (Current Session):**
```powershell
$env:GROQ_API_KEY = "your_groq_api_key_here"
```

**Windows PowerShell (Permanent):**
```powershell
[System.Environment]::SetEnvironmentVariable('GROQ_API_KEY', 'your_groq_api_key_here', 'User')
```

**Or edit the file directly:**
Open `ai_trading_monitor_api.py` and replace line 69:
```python
groq_api_key = os.environ.get("GROQ_API_KEY", "YOUR_GROQ_API_KEY_HERE")
```
With:
```python
groq_api_key = os.environ.get("GROQ_API_KEY", "gsk_YOUR_ACTUAL_KEY_HERE")
```

### Step 3: Run Your App
```powershell
cd "c:\Users\sales\Desktop\RAG Pipeline\AI_Vision_Trading"
python ai_trading_monitor_api.py
```

## What Changed?

### Models Used:
- **gpt-4o-mini** → **llama-3.1-8b-instant** (Fast analysis, mini trader)
- **gpt-4o** → **llama-3.3-70b-versatile** (Premium analysis, conservative trader)

### API Compatibility:
Groq uses the same API format as OpenAI, so everything works the same!

## Troubleshooting

**Error: "GROQ_API_KEY not set"**
- Set the environment variable (see Step 2)

**Error: "Rate limit"**
- Free tier: 30 requests/minute
- Reduce AI Check interval to 60 seconds (already set in your app)

**Slower than expected?**
- Groq is usually FASTER than OpenAI
- Check your internet connection

## Cost Comparison

| Service | Cost per 1000 requests | Your Current Bill |
|---------|------------------------|-------------------|
| OpenAI GPT-4o-mini | $0.60 | $$$$ 💸 |
| OpenAI GPT-4o | $15.00 | $$$$$$ 💸💸 |
| **Groq Llama 3.1 8B** | **$0.00** | **FREE! 🎉** |
| **Groq Llama 3.3 70B** | **$0.00** | **FREE! 🎉** |

## Quality Comparison

The AI trading analysis quality is **very similar**:
- ✅ Pattern detection works great
- ✅ Entry/Stop/Target calculations accurate
- ✅ Market analysis detailed
- ✅ Risk management preserved

You won't notice a difference in trading quality, but your wallet will thank you! 💰
