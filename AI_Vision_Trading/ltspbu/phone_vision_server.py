"""
Phone Vision Server - AI Glasses Prototype
Mobile web interface for camera-based vision analysis with RAG document context
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import base64
import io
from PIL import Image
from openai import OpenAI
import os
import sys

# Import existing RAG engine
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
try:
    from rag_engine import RAGEngine
except ImportError:
    RAGEngine = None
    print("⚠ RAG engine not found - will work without document context")

app = Flask(__name__)
CORS(app)

# Initialize OpenAI and RAG
openai_api_key = os.environ.get('OPENAI_API_KEY', '')
openai_client = OpenAI(api_key=openai_api_key)
rag_engine = None

# Initialize RAG engine
try:
    if RAGEngine:
        # Use same OpenAI key for RAG
        rag_engine = RAGEngine(
            api_key=openai_api_key,
            collection_name="manual_rag"
        )
        print("✓ RAG Engine initialized - document context available")
    else:
        rag_engine = None
        print("⚠ RAG Engine module not found")
except Exception as e:
    rag_engine = None
    print(f"⚠ RAG Engine not available: {e}")
    print("  Vision analysis will work without document context")

@app.route('/')
def index():
    """Serve mobile-friendly interface"""
    return render_template('phone_vision.html')

@app.route('/analyze', methods=['POST'])
def analyze_image():
    """Process captured image with AI vision + RAG context"""
    try:
        data = request.json
        image_data = data.get('image')
        user_query = data.get('query', 'What am I looking at?')
        
        if not image_data:
            return jsonify({'error': 'No image provided'}), 400
        
        # Remove data URL prefix if present
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        # Get RAG context if available
        rag_context = ""
        if rag_engine:
            try:
                # Search documents for relevant context
                results = rag_engine.query(user_query, n_results=3)
                if results:
                    rag_context = "\n\n📚 RELEVANT DOCUMENT CONTEXT:\n"
                    for i, result in enumerate(results, 1):
                        rag_context += f"\n{i}. {result['text'][:300]}...\n"
            except Exception as e:
                print(f"RAG query error: {e}")
        
        # Step 1: Intelligent content detection - determine what type of image this is
        detection_prompt = """Analyze this image and classify it into ONE of these categories:

1. CANDLESTICK_CHART - Trading chart with candlesticks, price bars, or financial data
2. TECHNICAL_DIAGRAM - Electrical schematic, engineering drawing, blueprint, wiring diagram
3. DOCUMENT - Text document, manual page, instructions, written content
4. COMPONENT - Physical object, part, tool, equipment, device
5. PERSON - Face, person, people (for identification/recognition)
6. OTHER - Anything else not fitting above categories

Respond with ONLY the category name (e.g., "CANDLESTICK_CHART" or "COMPONENT"), nothing else."""

        # Quick classification call
        detection_response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": detection_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                ]
            }],
            max_tokens=50
        )
        
        content_type = detection_response.choices[0].message.content.strip().upper()
        print(f"🔍 Detected content type: {content_type}")
        
        # Step 2: Build context-appropriate prompt based on detected type
        base_prompt = f"{user_query}\n\n"
        
        if "CANDLESTICK" in content_type or "CHART" in content_type:
            # Trading chart analysis mode with 3-AI system
            
            # STEP 1: Get base chart analysis (pattern recognition)
            base_analysis_prompt = """
📊 CANDLESTICK CHART ANALYSIS:

Analyze this trading chart and extract:

**Chart Data:**
- Visible price levels (current price, recent highs/lows)
- Timeframe (5min, 15min, 1hr, daily, etc.)
- Number of candles visible
- Any price labels or numbers visible

**Patterns Identified:**
- Specific patterns: doji, hammer, inverted hammer, shooting star, hanging man, engulfing (bullish/bearish), morning star, evening star, three white soldiers, three black crows, harami, piercing pattern, dark cloud cover
- Pattern location relative to trend
- Pattern strength and reliability

**Trend Analysis:**
- Current trend direction (bullish/bearish/sideways)
- Trend strength (strong/weak/consolidating)
- Recent price action and momentum

**Support & Resistance:**
- Key support levels (specific price if visible)
- Key resistance levels (specific price if visible)
- Recent breakouts or rejections

**Volume Analysis:**
- Volume trends (increasing/decreasing/average) if visible
- Volume confirmation of price moves
- Divergences between price and volume

Provide SPECIFIC price levels if visible on chart!
"""

            # Get base analysis
            base_response = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": base_prompt + base_analysis_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                    ]
                }],
                max_tokens=600
            )
            
            base_analysis = base_response.choices[0].message.content
            print(f"📊 Base chart analysis complete")
            
            # STEP 2: Conservative AI (GPT-4o) - Risk-averse analysis
            conservative_prompt = f"""You are a CONSERVATIVE day trader analyzing this chart.

Base Chart Analysis:
{base_analysis}

{base_prompt}

Provide CONSERVATIVE trading analysis:

🛡️ **CONSERVATIVE TRADE SIGNAL:**
- Signal: BUY / SELL / HOLD (choose one)
- Entry Price: [specific level if visible, or "at support/resistance"]
- Stop Loss: [tight, 1-2% from entry]
- Profit Target: [conservative, 2-3% from entry]
- Risk Assessment: [what could invalidate this trade]
- Confidence: [Low/Medium/High based on pattern strength]

Use HOLD if setup is not clear or risk/reward is poor. Only trade high-probability setups."""

            conservative_response = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": conservative_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                    ]
                }],
                max_tokens=300,
                temperature=0.3
            )
            
            conservative_analysis = conservative_response.choices[0].message.content
            print(f"🛡️ Conservative AI analysis complete")
            
            # STEP 3: Aggressive AI (GPT-4o-mini) - Momentum-focused analysis
            aggressive_prompt = f"""You are an AGGRESSIVE momentum trader analyzing this chart.

Base Chart Analysis:
{base_analysis}

{base_prompt}

Provide AGGRESSIVE trading analysis:

⚡ **AGGRESSIVE TRADE SIGNAL:**
- Signal: BUY / SELL / HOLD (choose one)
- Entry Price: [breakout level or momentum entry]
- Stop Loss: [wider, 2-4% to allow breathing room]
- Profit Target: [ambitious, 5-10% from entry]
- Momentum Assessment: [strength of move, volume confirmation]
- Confidence: [Low/Medium/High based on momentum]

Look for breakouts, strong momentum, and trend continuation. Trade more frequently."""

            aggressive_response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": aggressive_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                    ]
                }],
                max_tokens=300,
                temperature=0.7
            )
            
            aggressive_analysis = aggressive_response.choices[0].message.content
            print(f"⚡ Aggressive AI analysis complete")
            
            # STEP 4: Combine all analyses
            specialized_instructions = f"""
📊 **3-AI TRADING ANALYSIS COMPLETE:**

---

{base_analysis}

---

{conservative_analysis}

---

{aggressive_analysis}

---

💡 **RECOMMENDATION:**
Compare both signals. If both agree (both BUY or both SELL), that's a strong signal. If they disagree, the market may be indecisive - proceed with caution or wait for clearer setup.
"""
        
        elif "DIAGRAM" in content_type or "SCHEMATIC" in content_type:
            # Technical diagram analysis mode
            specialized_instructions = """
🔧 TECHNICAL DIAGRAM ANALYSIS:

**Component Identification:**
- List all visible components (resistors, capacitors, switches, relays, etc.)
- Component labels and reference designators (R1, C2, Q3, etc.)
- Component values and ratings

**Circuit/System Function:**
- Overall purpose of the circuit/system
- Signal flow or process flow
- Input/output connections

**Connection Details:**
- Wiring connections and terminal points
- Color codes or wire labels
- Grounding and power connections

**Specifications:**
- Voltage ratings
- Current ratings
- Power ratings
- Operating conditions
"""
        
        elif "DOCUMENT" in content_type:
            # Document reading mode
            specialized_instructions = """
📄 DOCUMENT ANALYSIS:

**Content Summary:**
- Main topic or subject
- Key points or instructions
- Section headings

**Specific Details:**
- Procedures or steps listed
- Important warnings or notes
- Reference numbers or codes

**Context:**
- Type of document (manual, instruction, specification, etc.)
- Intended audience
- Related systems or components mentioned
"""
        
        elif "COMPONENT" in content_type:
            # Physical component analysis mode
            specialized_instructions = """
🔩 COMPONENT IDENTIFICATION:

**Component Details:**
- Type of component/object
- Visible markings, labels, or part numbers
- Physical characteristics (size, color, material, condition)

**Specifications:**
- Ratings or specifications visible
- Model numbers or serial numbers
- Manufacturer information

**Context & Application:**
- Typical use or application
- Related systems or equipment
- Replacement or compatibility information
"""
        
        elif "PERSON" in content_type or "FACE" in content_type:
            # Person identification mode (for law enforcement use case)
            specialized_instructions = """
👤 PERSON IDENTIFICATION:

**Visible Characteristics:**
- Physical description (if appropriate for context)
- Clothing or distinctive features
- Context of setting

⚠️ Note: Facial recognition analysis requires proper authorization and compliance with privacy regulations.
"""
        
        else:
            # General analysis mode
            specialized_instructions = """
🔍 GENERAL ANALYSIS:

**What I See:**
- Describe the main subject or content
- Notable details, text, or features
- Context and setting

**Relevant Information:**
- Any identifiable elements
- Purpose or function (if determinable)
- Actionable insights
"""
        
        prompt = base_prompt + specialized_instructions
        
        # Add RAG context if available
        if rag_context:
            prompt += f"\n\n{rag_context}\n\n✅ Cross-reference the analysis above with any relevant information from the documents, especially looking for part numbers, procedures, or specifications that match what's visible in the image."
        else:
            prompt += "\n\n📋 Provide a clear, actionable analysis based on what's visible in the image."
        
        # Call GPT-4o Vision
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=800
        )
        
        analysis = response.choices[0].message.content
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'content_type': content_type,
            'has_rag_context': bool(rag_context)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health')
def health():
    """Check system status"""
    return jsonify({
        'status': 'online',
        'rag_available': rag_engine is not None,
        'vision_api': 'gpt-4o'
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🔮 PHONE VISION SERVER - AI Glasses Prototype")
    print("="*60)
    print("\n📱 Access from your phone:")
    print("   1. Connect phone to same WiFi as this PC")
    print("   2. Find your PC's IP address:")
    print("      Windows: ipconfig | findstr IPv4")
    print("   3. Open phone browser: http://[YOUR-PC-IP]:5000")
    print("\n💻 Or test locally: http://localhost:5000")
    print("\n" + "="*60 + "\n")
    
    # Run on all interfaces so phone can connect
    app.run(host='0.0.0.0', port=5000, debug=True)
