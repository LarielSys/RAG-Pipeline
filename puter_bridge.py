"""
Puter AI Bridge - Python client that uses Puter.js via embedded webview
Provides free access to GPT-5.1, GPT-5, GPT-4o without API keys
"""

import os
import base64
import json
import time
from pathlib import Path
try:
    import webview
    WEBVIEW_AVAILABLE = True
except ImportError:
    WEBVIEW_AVAILABLE = False
    print("⚠️ pywebview not installed. Install with: pip install pywebview")


class PuterBridge:
    """Bridge to Puter.js AI via embedded webview"""
    
    def __init__(self):
        """Initialize Puter bridge"""
        if not WEBVIEW_AVAILABLE:
            raise ImportError("pywebview is required. Install with: pip install pywebview")
        
        self.window = None
        self.ready = False
        self.bridge_html = Path(__file__).parent / "puter_bridge.html"
        
        if not self.bridge_html.exists():
            raise FileNotFoundError(f"Bridge HTML not found: {self.bridge_html}")
    
    def start(self):
        """Start the Puter bridge window (hidden)"""
        if self.window is None:
            self.window = webview.create_window(
                'Puter AI Bridge',
                str(self.bridge_html),
                width=400,
                height=300,
                hidden=True  # Run in background
            )
            webview.start(self._check_ready, self.window)
            
            # Wait for window to be ready
            timeout = 10
            start_time = time.time()
            while not self.ready and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            
            if not self.ready:
                raise TimeoutError("Puter bridge failed to initialize")
    
    def _check_ready(self, window):
        """Check if Puter.js is loaded"""
        try:
            # Check if window title changed to "Ready"
            if "Ready" in window.title:
                self.ready = True
        except:
            pass
    
    def analyze_chart(self, image_path: str, prompt: str, model: str = 'gpt-5'):
        """
        Analyze trading chart using Puter AI vision
        
        Args:
            image_path: Path to chart screenshot
            prompt: Analysis instructions
            model: Model to use (gpt-5, gpt-5.1, gpt-4o)
            
        Returns:
            Analysis result dict
        """
        if not self.ready:
            self.start()
        
        # Load and encode image
        with open(image_path, 'rb') as f:
            image_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        # Call JavaScript function
        js_code = f"""
        (async () => {{
            const result = await window.analyzeTradingChart(
                `{image_base64}`,
                `{prompt.replace('`', '\\`')}`,
                '{model}'
            );
            return result;
        }})();
        """
        
        try:
            result = self.window.evaluate_js(js_code)
            return result
        except Exception as e:
            return {'error': str(e), 'success': False}
    
    def chat(self, message: str, model: str = 'gpt-5-nano'):
        """
        Send chat message to Puter AI
        
        Args:
            message: Message to send
            model: Model to use
            
        Returns:
            Response dict
        """
        if not self.ready:
            self.start()
        
        js_code = f"""
        (async () => {{
            const result = await window.sendChatMessage(
                `{message.replace('`', '\\`')}`,
                '{model}'
            );
            return result;
        }})();
        """
        
        try:
            result = self.window.evaluate_js(js_code)
            return result
        except Exception as e:
            return {'error': str(e), 'success': False}
    
    def get_trading_signal(self, image_path: str, symbol: str, strategy: str = 'AGGRESSIVE'):
        """
        Get trading signal from chart analysis
        
        Args:
            image_path: Path to chart screenshot
            symbol: Trading symbol
            strategy: Trading strategy
            
        Returns:
            Trading signal dict
        """
        prompt = f"""Analyze this {symbol} trading chart.

Strategy: {strategy}

Provide a trading decision in this EXACT format:

SIGNAL: [BUY/SELL/HOLD/CLOSE]
ENTRY: [price]
STOP: [stop loss price]
TARGET: [take profit price]
CONFIDENCE: [1-10]
REASON: [brief explanation]

Focus on support/resistance, trends, patterns, and risk/reward."""

        result = self.analyze_chart(image_path, prompt, model='gpt-5')
        
        if result and not result.get('error'):
            # Parse the response
            content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
            return self._parse_signal(content)
        else:
            return {
                'success': False,
                'signal': 'HOLD',
                'entry': 0,
                'stop': 0,
                'target': 0,
                'error': result.get('error', 'Unknown error')
            }
    
    def _parse_signal(self, content: str):
        """Parse trading signal from AI response"""
        signal_data = {
            'success': True,
            'signal': 'HOLD',
            'entry': 0.0,
            'stop': 0.0,
            'target': 0.0,
            'confidence': 5,
            'reason': '',
            'raw_analysis': content
        }
        
        try:
            for line in content.split('\n'):
                line = line.strip()
                if line.startswith('SIGNAL:'):
                    signal_data['signal'] = line.split(':', 1)[1].strip().upper()
                elif line.startswith('ENTRY:'):
                    signal_data['entry'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                elif line.startswith('STOP:'):
                    signal_data['stop'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                elif line.startswith('TARGET:'):
                    signal_data['target'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                elif line.startswith('CONFIDENCE:'):
                    signal_data['confidence'] = int(line.split(':', 1)[1].strip().split('/')[0])
                elif line.startswith('REASON:'):
                    signal_data['reason'] = line.split(':', 1)[1].strip()
        except Exception as e:
            signal_data['parse_error'] = str(e)
        
        return signal_data
    
    def close(self):
        """Close the bridge window"""
        if self.window:
            self.window.destroy()
            self.window = None
            self.ready = False


# Simpler Flask-based bridge alternative
class PuterFlaskBridge:
    """Alternative: Flask server with Puter.js frontend"""
    
    def __init__(self, port=5555):
        """Initialize Flask bridge"""
        self.port = port
        self.server_thread = None
        self.app = None
    
    def start(self):
        """Start Flask server with Puter.js"""
        from flask import Flask, request, jsonify, send_file
        
        app = Flask(__name__)
        self.app = app
        
        @app.route('/')
        def index():
            bridge_html = Path(__file__).parent / "puter_bridge.html"
            return send_file(bridge_html)
        
        @app.route('/analyze', methods=['POST'])
        def analyze():
            # This endpoint receives results from JS
            data = request.json
            # Store result for retrieval
            return jsonify({'status': 'received'})
        
        # Run in background thread
        import threading
        self.server_thread = threading.Thread(
            target=lambda: app.run(host='127.0.0.1', port=self.port, debug=False)
        )
        self.server_thread.daemon = True
        self.server_thread.start()
        
        print(f"✅ Puter Bridge running at http://127.0.0.1:{self.port}")
        print("   Open this URL in your browser to use Puter AI")
        time.sleep(2)


# Test code
if __name__ == '__main__':
    print("🚀 Puter Bridge Test")
    print("=" * 50)
    
    if not WEBVIEW_AVAILABLE:
        print("\n⚠️  pywebview not installed")
        print("   Install it with: pip install pywebview")
        print("\n   Switching to Flask bridge mode...")
        
        bridge = PuterFlaskBridge(port=5555)
        bridge.start()
        
        print("\n✅ Flask bridge started!")
        print("   Open http://127.0.0.1:5555 in your browser")
        print("   This provides Puter AI access for your trading platform")
        
        input("\nPress Enter to stop server...")
    
    else:
        print("\n✅ pywebview is installed")
        print("   Testing Puter bridge...")
        
        try:
            bridge = PuterBridge()
            bridge.start()
            
            print("✅ Puter bridge initialized!")
            print("   Ready for chart analysis")
            
            # Test simple chat
            result = bridge.chat("Say 'Ready for trading!' in one word")
            print(f"\n📨 Test response: {result}")
            
            bridge.close()
            
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "=" * 50)
