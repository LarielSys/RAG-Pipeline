# AI Camera Vision - Quick Start Guide

**Simple camera apps that describe what they see using AI**

---

## 📹 Desktop Camera App

**File:** `ltspbu/camera_vision.py`

Point your webcam at anything and get instant AI descriptions.

### How to Run
```powershell
cd ltspbu
python camera_vision.py
```

### What It Does
- Shows live camera feed from your webcam
- Click "📸 Capture & Analyze" button
- GPT-4o Vision AI describes what it sees
- Works on objects, documents, text, people, scenes

### Interface
- **Left Panel:** Live camera preview
- **Right Panel:** AI descriptions
- **Status:** Shows when analyzing vs ready

---

## 📱 Phone Vision Server

**Files:** `ltspbu/phone_vision_server.py` + `ltspbu/templates/phone_vision.html`

Turn your phone into "AI glasses" - point and get instant descriptions.

### How to Run
```powershell
cd ltspbu
python phone_vision_server.py
```

Then open on your phone: `http://YOUR_COMPUTER_IP:5000`

### Features
- **Live Preview:** See what your phone camera sees
- **Auto-Capture Mode:** Automatically analyzes every 3 seconds
- **Manual Capture:** Tap to analyze specific moments
- **Custom Questions:** Ask specific things about what you're looking at

### How It Works
1. Server runs on your computer (port 5000)
2. Phone opens web interface in browser
3. Point camera at anything
4. AI describes what it sees in real-time

---

## 🔑 API Key Setup

Both apps use OpenAI's GPT-4o Vision API. You need an API key:

1. Get key from: https://platform.openai.com/api-keys
2. Replace the key in the code:
   - `camera_vision.py` line 24
   - `phone_vision_server.py` line 23

Or set environment variable:
```powershell
$env:OPENAI_API_KEY = "your-key-here"
```

---

## 💡 Use Cases

### Desktop Camera
- Identify objects on your desk
- Read text from documents
- Describe scenes or items
- General purpose vision assistant

### Phone Camera
- Hands-free identification while working
- Walking assistance (describe surroundings)
- Component identification (parts, tools)
- Document reading on the go
- Real-time scene analysis

---

## 🛠️ Requirements

```powershell
pip install opencv-python pillow openai flask flask-cors
```

**Python Version:** 3.8 or higher  
**Webcam:** Required for desktop app  
**Phone:** Any smartphone with camera and browser

---

## 📝 Quick Reference

| Feature | Desktop App | Phone App |
|---------|-------------|-----------|
| **Run Command** | `python camera_vision.py` | `python phone_vision_server.py` |
| **Interface** | Tkinter GUI | Web browser |
| **Camera** | Computer webcam | Phone camera |
| **Auto-capture** | Manual only | Optional auto-mode |
| **Access** | Local only | Network accessible |

---

## 🎯 That's It!

Two simple apps:
1. **Desktop:** Webcam → AI description
2. **Phone:** Phone camera → AI description

No trading, no complexity - just point and ask "what is this?"
